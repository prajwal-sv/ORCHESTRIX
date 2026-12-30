
import * as fs from 'fs';
import * as vscode from 'vscode';

import { AgentService } from '../services/agentService';
import { BackendClient } from '../services/backendClient';
import { ChatService } from '../services/chatService';
import { TaskService } from '../services/taskService';

type IncomingWebviewMessage =
    | { type: 'ready' }
    | { type: 'userMessage'; text: string }
    | { type: 'openTask'; taskId: string }
    | { type: 'cancelTask' }
    | { type: 'checkHealth' }
    | { type: 'refreshAgents' }
    | { type: 'clearConversation' };

export function isValidIncomingMessage(raw: unknown): raw is IncomingWebviewMessage {
    if (typeof raw !== 'object' || raw === null) {
        return false;
    }

    const msg = raw as { type?: unknown; text?: unknown; taskId?: unknown };
    if (typeof msg.type !== 'string') {
        return false;
    }

    switch (msg.type) {
        case 'ready':
        case 'cancelTask':
        case 'checkHealth':
        case 'refreshAgents':
        case 'clearConversation':
            return true;
        case 'userMessage':
            return typeof msg.text === 'string' && msg.text.trim().length > 0;
        case 'openTask':
            return typeof msg.taskId === 'string' &&
                /^[a-zA-Z0-9_-]+$/.test(msg.taskId.trim());
        default:
            return false;
    }
}

export class SidebarProvider implements vscode.WebviewViewProvider, vscode.Disposable {
    public static readonly viewType = 'orchestrix.chatView';

    private webviewView: vscode.WebviewView | undefined;
    private readonly disposables: vscode.Disposable[] = [];

    constructor(
        private readonly extensionUri: vscode.Uri,
        private readonly backendClient: BackendClient,
        private readonly taskService: TaskService,
        private readonly agentService: AgentService,
        private readonly chatService: ChatService
    ) {}

    public resolveWebviewView(webviewView: vscode.WebviewView): void {
        this.webviewView = webviewView;

        webviewView.webview.options = {
            enableScripts: true,
            localResourceRoots: [vscode.Uri.joinPath(this.extensionUri, 'media')]
        };

        webviewView.webview.html = this.getHtmlForWebview(webviewView.webview);

        const messageListener = webviewView.webview.onDidReceiveMessage(
            async (rawMessage: unknown) => {
                if (!isValidIncomingMessage(rawMessage)) {
                    await this.postMessage({
                        type: 'error',
                        text: 'Ignored invalid message from sidebar.'
                    });
                    return;
                }

                switch (rawMessage.type) {
                    case 'ready':
                        await this.checkAndPublishHealth();
                        break;
                    case 'userMessage':
                        await this.handleUserMessage(rawMessage.text);
                        break;
                    case 'openTask':
                        await this.publishTaskDetails(rawMessage.taskId);
                        break;
                    case 'cancelTask':
                        this.handleCancelTask();
                        break;
                    case 'checkHealth':
                        await this.checkAndPublishHealth();
                        break;
                    case 'refreshAgents':
                        await this.refreshAndPublishAgents();
                        break;
                    case 'clearConversation':
                        await this.clearConversation();
                        break;
                }
            }
        );

        const visibilityListener = webviewView.onDidChangeVisibility(() => {
            if (webviewView.visible) {
                void this.checkAndPublishHealth();
            }
        });

        const disposeListener = webviewView.onDidDispose(() => {
            this.webviewView = undefined;
        });

        this.disposables.push(messageListener, visibilityListener, disposeListener);
    }

    public async checkAndPublishHealth(): Promise<boolean> {
        try {
            const health = await this.backendClient.checkHealth();
            await this.postMessage({
                type: 'health',
                connected: true,
                ollamaConnected: health.ollama_connected,
                registeredAgents: health.registered_agents,
                statusText: health.ollama_connected
                    ? `Connected (${health.registered_agents} agents, Ollama online)`
                    : `Backend connected (${health.registered_agents} agents, Ollama offline)`
            });
            return true;
        } catch (error) {
            const text = error instanceof Error ? error.message : 'Backend unavailable.';
            await this.postMessage({
                type: 'health',
                connected: false,
                ollamaConnected: false,
                registeredAgents: 0,
                statusText: `Disconnected: ${text}`
            });
            return false;
        }
    }

    public async refreshAndPublishAgents(): Promise<void> {
        try {
            const agents = await this.agentService.refreshAgents();
            await this.postMessage({
                type: 'agents',
                agents
            });
        } catch (error) {
            const text = error instanceof Error ? error.message : 'Failed to load agents.';
            await this.postMessage({
                type: 'error',
                text
            });
        }
    }

    public async handleUserMessage(rawText: string): Promise<void> {
        const text = rawText.trim();
        if (!text) {
            return;
        }

        if (this.chatService.isBusy() || this.taskService.isRunning()) {
            await this.postMessage({
                type: 'error',
                text: 'A request is already running. Cancel it or wait for completion.'
            });
            return;
        }

        await this.postMessage({
            type: 'taskState',
            state: 'running',
            statusText: 'Selecting agents and executing workflow...',
            requestText: text
        });

        try {
            const result = await this.chatService.sendMessage(text);

            await this.postMessage({
                type: 'taskState',
                state: result.success ? 'completed' : 'failed',
                statusText: result.success
                    ? `Completed (${result.selected_agents.length} agent${result.selected_agents.length === 1 ? '' : 's'})`
                    : `Failed: ${result.error ?? 'Unknown error'}`,
                taskId: result.parent_task_id ?? result.execution_id,
                selectedAgents: result.selected_agents
            });

            await this.postMessage({
                type: 'response',
                text: result.final_output || (result.error ?? 'Task completed with no text output.'),
                selectedAgents: result.selected_agents,
                taskId: result.parent_task_id ?? result.execution_id,
                agentResults: result.agent_results
            });
        } catch (error) {
            const message = error instanceof Error ? error.message : 'Failed to execute request.';
            const cancelled = message.toLowerCase().includes('cancelled');

            await this.postMessage({
                type: 'taskState',
                state: cancelled ? 'cancelled' : 'failed',
                statusText: cancelled ? 'Request cancelled.' : 'Request failed.'
            });

            await this.postMessage({
                type: 'error',
                text: message
            });
        }
    }

    public async clearConversation(): Promise<void> {
        this.chatService.clearConversation();
        await this.postMessage({ type: 'clear' });
    }

    private async publishTaskDetails(taskId: string): Promise<void> {
        try {
            const task = await this.backendClient.getTaskStatus(taskId);
            await this.postMessage({ type: 'taskDetails', task });
        } catch (error) {
            const message = error instanceof Error ? error.message : 'Failed to load task details.';
            await this.postMessage({ type: 'error', text: message });
        }
    }

    private handleCancelTask(): void {
        const cancelledChat = this.chatService.cancelActiveRequest();
        const cancelledTask = this.taskService.cancelActiveTask();
        if (!cancelledChat && !cancelledTask) {
            void this.postMessage({
                type: 'taskState',
                state: 'idle',
                statusText: 'Ready'
            });
        }
    }

    private async postMessage(payload: Record<string, unknown>): Promise<void> {
        if (this.webviewView) {
            await this.webviewView.webview.postMessage(payload);
        }
    }

    private getHtmlForWebview(webview: vscode.Webview): string {
        const htmlPath = vscode.Uri.joinPath(this.extensionUri, 'media', 'index.html').fsPath;
        const styleUri = webview.asWebviewUri(
            vscode.Uri.joinPath(this.extensionUri, 'media', 'styles.css')
        );
        const scriptUri = webview.asWebviewUri(
            vscode.Uri.joinPath(this.extensionUri, 'media', 'main.js')
        );
        const agentDetailsUri = webview.asWebviewUri(
            vscode.Uri.joinPath(this.extensionUri, 'media', 'components', 'agentDetailsPanel.js')
        );
        const nonce = getNonce();

        const template = fs.readFileSync(htmlPath, 'utf8');
        return template
            .replace(/\{\{cspSource\}\}/g, webview.cspSource)
            .replace(/\{\{nonce\}\}/g, nonce)
            .replace(/\{\{styleUri\}\}/g, styleUri.toString())
            .replace(/\{\{agentDetailsUri\}\}/g, agentDetailsUri.toString())
            .replace(/\{\{scriptUri\}\}/g, scriptUri.toString());
    }

    public dispose(): void {
        for (const disposable of this.disposables) {
            disposable.dispose();
        }
        this.disposables.length = 0;
        this.webviewView = undefined;
    }
}

function getNonce(): string {
    const possible = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789';
    let nonce = '';
    for (let i = 0; i < 32; i++) {
        nonce += possible.charAt(Math.floor(Math.random() * possible.length));
    }
    return nonce;
}
