
import * as vscode from 'vscode';

import { BackendClient } from './services/backendClient';
import { TaskService } from './services/taskService';

export class OrchestrixChatProvider implements vscode.WebviewViewProvider {
    public static readonly viewType = 'orchestrix.chatView';

    private webviewView: vscode.WebviewView | undefined;

    constructor(
        private readonly extensionUri: vscode.Uri,
        private readonly backendClient: BackendClient,
        private readonly taskService: TaskService
    ) {}

    public resolveWebviewView(webviewView: vscode.WebviewView): void {
        this.webviewView = webviewView;

        webviewView.webview.options = {
            enableScripts: true
        };

        webviewView.webview.html = this.getHtmlForWebview();

        webviewView.webview.onDidReceiveMessage(async (message) => {
            switch (message.type) {
                case 'ready':
                    await this.checkAndPublishHealth();
                    break;
                case 'userMessage':
                    await this.handleUserMessage(String(message.text ?? ''));
                    break;
                case 'cancelTask':
                    this.handleCancelTask();
                    break;
                case 'checkHealth':
                    await this.checkAndPublishHealth();
                    break;
            }
        });

        webviewView.onDidDispose(() => {
            this.webviewView = undefined;
        });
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

    public async handleUserMessage(rawText: string): Promise<void> {
        const text = rawText.trim();
        if (!text) {
            return;
        }

        if (this.taskService.isRunning()) {
            await this.postMessage({
                type: 'error',
                text: 'A task is already running. Cancel it or wait for completion.'
            });
            return;
        }

        await this.postMessage({
            type: 'taskState',
            state: 'running',
            statusText: 'Selecting agents and executing workflow...'
        });

        try {
            const result = await this.taskService.submitTask(text);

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
                taskId: result.parent_task_id ?? result.execution_id
            });
        } catch (error) {
            const message = error instanceof Error ? error.message : 'Failed to execute task.';
            const cancelled = this.taskService.getActiveTask()?.status === 'cancelled';

            await this.postMessage({
                type: 'taskState',
                state: cancelled ? 'cancelled' : 'failed',
                statusText: cancelled ? 'Task cancelled.' : 'Task failed.'
            });

            await this.postMessage({
                type: 'error',
                text: message
            });
        } finally {
            this.taskService.clearCompletedTask();
        }
    }

    private handleCancelTask(): void {
        const cancelled = this.taskService.cancelActiveTask();
        if (!cancelled) {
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

    private getHtmlForWebview(): string {
        const nonce = getNonce();

        return /* html */ `
            <!DOCTYPE html>
            <html lang="en">
            <head>
                <meta charset="UTF-8">
                <meta
                    http-equiv="Content-Security-Policy"
                    content="default-src 'none'; style-src 'unsafe-inline'; script-src 'nonce-${nonce}';"
                >
                <meta name="viewport" content="width=device-width, initial-scale=1.0">
                <title>ORCHESTRIX</title>
                <style>
                    body {
                        padding: 12px;
                        color: var(--vscode-foreground);
                        background: var(--vscode-sideBar-background);
                        font-family: var(--vscode-font-family);
                        display: flex;
                        flex-direction: column;
                        gap: 10px;
                    }
                    .header {
                        display: flex;
                        justify-content: space-between;
                        align-items: center;
                    }
                    .title {
                        font-size: 16px;
                        font-weight: bold;
                    }
                    .badge {
                        font-size: 10px;
                        padding: 2px 6px;
                        border-radius: 10px;
                        background: var(--vscode-badge-background);
                        color: var(--vscode-badge-foreground);
                    }
                    .badge.offline {
                        background: var(--vscode-inputValidation-errorBackground);
                        color: var(--vscode-inputValidation-errorForeground);
                    }
                    .status-bar {
                        font-size: 11px;
                        color: var(--vscode-descriptionForeground);
                        padding: 6px 8px;
                        border-radius: 4px;
                        background: var(--vscode-editor-inactiveSelectionBackground);
                        overflow-wrap: anywhere;
                    }
                    .progress {
                        font-size: 11px;
                        color: var(--vscode-textLink-foreground);
                        min-height: 16px;
                    }
                    #messages {
                        display: flex;
                        flex-direction: column;
                        gap: 10px;
                        max-height: 420px;
                        overflow-y: auto;
                    }
                    .message {
                        padding: 9px;
                        border-radius: 6px;
                        background: var(--vscode-editor-inactiveSelectionBackground);
                        overflow-wrap: anywhere;
                        white-space: pre-wrap;
                        font-size: 12px;
                    }
                    .user {
                        border-left: 3px solid var(--vscode-button-background);
                    }
                    .assistant {
                        border-left: 3px solid var(--vscode-textLink-foreground);
                    }
                    .error {
                        border-left: 3px solid var(--vscode-inputValidation-errorBorder);
                    }
                    .meta {
                        font-size: 10px;
                        color: var(--vscode-descriptionForeground);
                        margin-top: 6px;
                    }
                    .label {
                        font-size: 11px;
                        font-weight: bold;
                        margin-bottom: 4px;
                    }
                    textarea {
                        width: 100%;
                        box-sizing: border-box;
                        resize: vertical;
                        min-height: 70px;
                        padding: 8px;
                        color: var(--vscode-input-foreground);
                        background: var(--vscode-input-background);
                        border: 1px solid var(--vscode-input-border);
                        border-radius: 5px;
                        font-family: inherit;
                    }
                    .actions {
                        display: flex;
                        gap: 8px;
                        margin-top: 8px;
                    }
                    button {
                        flex: 1;
                        padding: 8px;
                        border: none;
                        border-radius: 5px;
                        color: var(--vscode-button-foreground);
                        background: var(--vscode-button-background);
                        cursor: pointer;
                    }
                    button:hover:not(:disabled) {
                        background: var(--vscode-button-hoverBackground);
                    }
                    button.secondary {
                        background: var(--vscode-button-secondaryBackground);
                        color: var(--vscode-button-secondaryForeground);
                    }
                    button:disabled {
                        opacity: 0.6;
                        cursor: not-allowed;
                    }
                </style>
            </head>
            <body>
                <div class="header">
                    <div class="title">ORCHESTRIX</div>
                    <span id="connBadge" class="badge offline">Checking...</span>
                </div>

                <div id="statusBar" class="status-bar">Connecting to backend...</div>
                <div id="progressText" class="progress">Ready</div>

                <div id="messages">
                    <div class="message assistant">
                        <div class="label">ORCHESTRIX</div>
                        Hello! Send a request and I will coordinate the right specialist agents.
                    </div>
                </div>

                <form id="chatForm">
                    <textarea
                        id="userInput"
                        placeholder="Tell ORCHESTRIX what you want to build..."
                        required
                    ></textarea>
                    <div class="actions">
                        <button id="sendBtn" type="submit">Send</button>
                        <button id="cancelBtn" type="button" class="secondary" disabled>Cancel</button>
                    </div>
                </form>

                <script nonce="${nonce}">
                    const vscode = acquireVsCodeApi();
                    const form = document.getElementById('chatForm');
                    const input = document.getElementById('userInput');
                    const messages = document.getElementById('messages');
                    const sendBtn = document.getElementById('sendBtn');
                    const cancelBtn = document.getElementById('cancelBtn');
                    const connBadge = document.getElementById('connBadge');
                    const statusBar = document.getElementById('statusBar');
                    const progressText = document.getElementById('progressText');

                    function addMessage(sender, text, type, meta) {
                        const container = document.createElement('div');
                        container.className = 'message ' + type;

                        const label = document.createElement('div');
                        label.className = 'label';
                        label.textContent = sender;

                        const content = document.createElement('div');
                        content.textContent = text;

                        container.appendChild(label);
                        container.appendChild(content);

                        if (meta) {
                            const metaDiv = document.createElement('div');
                            metaDiv.className = 'meta';
                            metaDiv.textContent = meta;
                            container.appendChild(metaDiv);
                        }

                        messages.appendChild(container);
                        messages.scrollTop = messages.scrollHeight;
                    }

                    form.addEventListener('submit', (event) => {
                        event.preventDefault();
                        const text = input.value.trim();
                        if (!text) return;

                        addMessage('You', text, 'user');
                        vscode.postMessage({ type: 'userMessage', text });
                        input.value = '';
                    });

                    cancelBtn.addEventListener('click', () => {
                        vscode.postMessage({ type: 'cancelTask' });
                    });

                    window.addEventListener('message', (event) => {
                        const message = event.data;

                        if (message.type === 'health') {
                            connBadge.textContent = message.connected ? 'Online' : 'Offline';
                            connBadge.className = message.connected ? 'badge' : 'badge offline';
                            statusBar.textContent = message.statusText || '';
                        } else if (message.type === 'taskState') {
                            const running = message.state === 'running';
                            sendBtn.disabled = running;
                            cancelBtn.disabled = !running;
                            progressText.textContent = message.statusText || '';
                        } else if (message.type === 'response') {
                            const agents = Array.isArray(message.selectedAgents) && message.selectedAgents.length
                                ? 'Agents: ' + message.selectedAgents.join(' → ')
                                : '';
                            const taskInfo = message.taskId ? ' | Task: ' + message.taskId.slice(0, 8) : '';
                            addMessage('ORCHESTRIX', message.text, 'assistant', (agents + taskInfo).trim());
                        } else if (message.type === 'error') {
                            addMessage('Error', message.text, 'error');
                        }
                    });

                    vscode.postMessage({ type: 'ready' });
                </script>
            </body>
            </html>
        `;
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

let activeTaskService: TaskService | undefined;

export function activate(context: vscode.ExtensionContext): void {
    console.log('ORCHESTRIX extension is now active.');

    const backendClient = new BackendClient();
    const taskService = new TaskService(backendClient);
    activeTaskService = taskService;

    const provider = new OrchestrixChatProvider(
        context.extensionUri,
        backendClient,
        taskService
    );

    context.subscriptions.push(
        vscode.window.registerWebviewViewProvider(
            OrchestrixChatProvider.viewType,
            provider
        )
    );

    context.subscriptions.push(
        vscode.commands.registerCommand('orchestrix.checkHealth', async () => {
            const ok = await provider.checkAndPublishHealth();
            if (ok) {
                void vscode.window.showInformationMessage('ORCHESTRIX backend is connected.');
            } else {
                void vscode.window.showErrorMessage(
                    `Cannot connect to ORCHESTRIX backend at ${backendClient.getBaseUrl()}.`
                );
            }
        })
    );

    context.subscriptions.push(
        vscode.commands.registerCommand('orchestrix.startTask', async () => {
            const prompt = await vscode.window.showInputBox({
                prompt: 'Enter a task for ORCHESTRIX',
                placeHolder: 'e.g., Build a Python FastAPI endpoint'
            });
            if (prompt) {
                await provider.handleUserMessage(prompt);
            }
        })
    );
}

export function deactivate(): void {
    activeTaskService?.cancelActiveTask();
    activeTaskService = undefined;
}
