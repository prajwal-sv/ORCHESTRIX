
import * as fs from 'fs';
import * as vscode from 'vscode';

import { AgentService } from '../services/agentService';
import { BackendClient } from '../services/backendClient';
import { ChatService } from '../services/chatService';
import { ConversationService } from '../services/conversationService';
import { TaskService } from '../services/taskService';
import { WorkflowInfo } from '../types/api';

type IncomingWebviewMessage =
    | { type: 'ready' }
    | { type: 'userMessage'; text: string }
    | { type: 'openTask'; taskId: string }
    | { type: 'copyCode'; text: string }
    | { type: 'cancelTask' }
    | { type: 'checkHealth' }
    | { type: 'refreshAgents' }
    | { type: 'clearConversation' }
    | { type: 'newConversation' }
    | { type: 'selectConversation'; conversationId: string }
    | { type: 'deleteConversation'; conversationId: string }
    | { type: 'retryLastMessage' }
    | { type: 'showChanges' }
    | { type: 'reviewChange'; changeId: string }
    | { type: 'approveChange'; changeId: string }
    | { type: 'rejectChange'; changeId: string }
    | { type: 'applyChange'; changeId: string };

export function isValidIncomingMessage(raw: unknown): raw is IncomingWebviewMessage {
    if (typeof raw !== 'object' || raw === null) {
        return false;
    }

    const msg = raw as { type?: unknown; text?: unknown; taskId?: unknown; conversationId?: unknown; changeId?: unknown };
    if (typeof msg.type !== 'string') {
        return false;
    }

    switch (msg.type) {
        case 'ready':
        case 'cancelTask':
        case 'checkHealth':
        case 'refreshAgents':
        case 'clearConversation':
        case 'newConversation':
        case 'retryLastMessage':
        case 'showChanges':
            return true;
        case 'selectConversation':
        case 'deleteConversation':
            return typeof msg.conversationId === 'string';
        case 'reviewChange':
        case 'approveChange':
        case 'rejectChange':
        case 'applyChange':
            return typeof msg.changeId === 'string';
        case 'userMessage':
            return typeof msg.text === 'string' && msg.text.trim().length > 0;
        case 'copyCode':
            return typeof msg.text === 'string' && msg.text.length <= 100000;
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
    private lastBackendConnected: boolean | undefined;
    private currentWorkflowProgress: WorkflowInfo | null = null;

    constructor(
        private readonly extensionUri: vscode.Uri,
        private readonly backendClient: BackendClient,
        private readonly taskService: TaskService,
        private readonly agentService: AgentService,
        private readonly chatService: ChatService,
        private readonly conversationService: ConversationService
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

                try {
                switch (rawMessage.type) {
                    case 'ready':
                        await this.checkAndPublishHealth();
                        await this.publishConversation();
                        await this.publishWorkflowHistory();
                        break;
                    case 'userMessage':
                        await this.handleUserMessage(rawMessage.text);
                        break;
                    case 'openTask':
                        await this.publishTaskDetails(rawMessage.taskId);
                        break;
                    case 'copyCode':
                        await vscode.env.clipboard.writeText(rawMessage.text);
                        await this.postMessage({ type: 'notice', text: 'Code copied to clipboard.' });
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
                    case 'newConversation':
                        await this.createConversation();
                        break;
                    case 'selectConversation':
                        await this.selectConversation(rawMessage.conversationId);
                        break;
                    case 'deleteConversation':
                        await this.deleteConversation(rawMessage.conversationId);
                        break;
                    case 'retryLastMessage':
                        await this.retryLastMessage();
                        break;
                    case 'showChanges':
                        await this.publishChanges();
                        break;
                    case 'reviewChange':
                        await this.reviewChange(rawMessage.changeId);
                        break;
                    case 'approveChange':
                        await this.approveChange(rawMessage.changeId);
                        break;
                    case 'rejectChange':
                        await this.rejectChange(rawMessage.changeId);
                        break;
                    case 'applyChange':
                        await this.applyChange(rawMessage.changeId);
                        break;
                }
                } catch (error) {
                    await this.postMessage({
                        type: 'error',
                        text: error instanceof Error ? error.message : 'The requested action failed.'
                    });
                }
            }
        );

        const visibilityListener = webviewView.onDidChangeVisibility(() => {
            if (webviewView.visible) {
                void this.checkAndPublishHealth();
                void this.publishConversation();
            }
        });

        const disposeListener = webviewView.onDidDispose(() => {
            this.webviewView = undefined;
        });

        this.disposables.push(messageListener, visibilityListener, disposeListener);
        const healthTimer = setInterval(() => {
            if (this.webviewView?.visible) {
                void this.checkAndPublishHealth();
            }
        }, 15000);
        this.disposables.push({ dispose: () => clearInterval(healthTimer) });
    }

    public async checkAndPublishHealth(): Promise<boolean> {
        try {
            const health = await this.backendClient.checkHealth();
            if (this.lastBackendConnected === false) {
                void vscode.window.showInformationMessage('ORCHESTRIX backend connection restored.');
            }
            this.lastBackendConnected = true;
            await this.postMessage({
                type: 'health',
                connected: true,
                ollamaConnected: health.ollama_connected,
                registeredAgents: health.registered_agents,
                statusText: health.ollama_connected
                    ? `Backend and Ollama connected · ${health.ollama_model} · ${health.registered_agents} agents`
                    : `Backend connected · Ollama offline · ${health.registered_agents} agents`
            });
            return true;
        } catch (error) {
            const text = error instanceof Error ? error.message : 'Backend unavailable.';
            if (this.lastBackendConnected === true) {
                void vscode.window.showWarningMessage('ORCHESTRIX lost its backend connection. It will retry automatically.');
            }
            this.lastBackendConnected = false;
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
        this.currentWorkflowProgress = null;

        try {
            const conversationId = this.conversationService.getActiveConversation().id;
            const request = this.conversationService.sendMessage(text, conversationId);
            const executionId = this.chatService.getActiveExecutionId();
            if (executionId) {
                void this.pollExecution(executionId);
            }
            const result = await request;
            this.currentWorkflowProgress = result.workflow_report;
            await this.conversationService.recordWorkflow(result.workflow_report);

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
                agentResults: result.agent_results,
                workflow: result.workflow_report,
                workflowHistory: this.toWorkflowReports(this.conversationService.getWorkflowHistory()),
                conversation: this.conversationService.getConversation(conversationId),
                conversations: this.conversationService.getRecentConversations()
            });
        } catch (error) {
            const message = error instanceof Error ? error.message : 'Failed to execute request.';
            const cancelled = message.toLowerCase().includes('cancelled');
            if (cancelled && this.currentWorkflowProgress) {
                const progress = this.currentWorkflowProgress;
                const now = new Date().toISOString();
                const cancelledStages = (progress.stages ?? [])
                    .filter((stage) => stage.status === 'running' || stage.status === 'pending')
                    .map((stage) => stage.agent_id);
                const cancelledWorkflow: WorkflowInfo = {
                    ...progress,
                    status: 'cancelled',
                    cancelled: true,
                    completed_at: now,
                    cancelled_stages: [...(progress.cancelled_stages ?? []), ...cancelledStages],
                    stages: progress.stages?.map((stage) => stage.status === 'running' || stage.status === 'pending'
                        ? { ...stage, status: 'cancelled', completed_at: now }
                        : stage)
                };
                await this.conversationService.recordWorkflow(cancelledWorkflow);
                await this.publishWorkflowHistory();
            }
            this.currentWorkflowProgress = null;

            await this.postMessage({
                type: 'taskState',
                state: cancelled ? 'cancelled' : 'failed',
                statusText: cancelled ? 'Request cancelled.' : 'Request failed.'
            });

            await this.postMessage({
                type: 'error',
                text: message
            });
            await this.publishConversation();
        }
    }

    public async clearConversation(): Promise<void> {
        await this.createConversation();
    }

    private async createConversation(): Promise<void> {
        this.chatService.clearConversation();
        const conversation = this.conversationService.createConversation();
        await this.postMessage({ type: 'conversation', conversation, conversations: this.conversationService.getRecentConversations() });
    }

    private async selectConversation(id: string): Promise<void> {
        const conversation = this.conversationService.selectConversation(id);
        if (conversation) {
            await this.postMessage({ type: 'conversation', conversation, conversations: this.conversationService.getRecentConversations() });
        }
    }

    private async deleteConversation(id: string): Promise<void> {
        const conversation = this.conversationService.getConversation(id);
        if (!conversation) {
            throw new Error('This conversation is no longer available. Refresh the list.');
        }
        const choice = await vscode.window.showWarningMessage(
            `Delete conversation "${conversation.title}" and its saved messages?`,
            { modal: true },
            'Delete'
        );
        if (choice !== 'Delete') {
            return;
        }
        await this.conversationService.deleteConversation(id);
        await this.postMessage({
            type: 'conversation',
            conversation: this.conversationService.getActiveConversation(),
            conversations: this.conversationService.getRecentConversations()
        });
        await this.postMessage({ type: 'notice', text: 'Conversation deleted.' });
    }

    private async publishConversation(): Promise<void> {
        const conversation = this.conversationService.getActiveConversation();
        await this.postMessage({ type: 'conversation', conversation, conversations: this.conversationService.getRecentConversations() });
    }

    private async publishWorkflowHistory(): Promise<void> {
        await this.postMessage({
            type: 'workflowHistory',
            workflows: this.toWorkflowReports(this.conversationService.getWorkflowHistory())
        });
    }

    private toWorkflowReports(records: ReturnType<ConversationService['getWorkflowHistory']>): Array<Record<string, unknown>> {
        return records.map((record) => ({
            workflow_id: record.id,
            request: '',
            status: record.status,
            cancelled: record.status === 'cancelled',
            started_at: record.startedAt,
            completed_at: record.completedAt,
            duration_ms: record.durationMs,
            stages: record.stages.map((stage, index) => ({
                stage_id: `${record.id}-${index + 1}`,
                agent_id: stage.agentId,
                status: stage.status,
                attempts: stage.attempts,
                started_at: stage.startedAt,
                completed_at: stage.completedAt,
                duration_ms: stage.durationMs,
                error: stage.error
            })),
            completed_stages: record.stages.filter((stage) => stage.status === 'completed').map((stage) => stage.agentId),
            failed_stages: record.stages.filter((stage) => stage.status === 'failed').map((stage) => stage.agentId),
            skipped_stages: record.stages.filter((stage) => stage.status === 'skipped').map((stage) => stage.agentId),
            cancelled_stages: record.stages.filter((stage) => stage.status === 'cancelled').map((stage) => stage.agentId)
        }));
    }

    private async retryLastMessage(): Promise<void> {
        const conversation = this.conversationService.getActiveConversation();
        const lastUser = [...conversation.messages].reverse().find((item) => item.role === 'user');
        if (lastUser) {
            await this.handleUserMessage(lastUser.content);
        }
    }

    private async pollExecution(executionId: string): Promise<void> {
        while (this.chatService.getActiveExecutionId() === executionId) {
            try {
                const progress = await this.backendClient.getExecutionProgress(executionId);
                this.currentWorkflowProgress = progress;
                await this.postMessage({ type: 'workflow', workflow: progress });
                const current = progress.current_agent_id
                    ? `Working with ${progress.current_agent_id}`
                    : 'Preparing workflow...';
                await this.postMessage({
                    type: 'taskState', state: 'running',
                    statusText: `${current} · ${progress.completed_stages.length}/${progress.stages?.length ?? 0} stages complete`,
                    selectedAgents: progress.stages?.map((stage) => stage.agent_id) ?? []
                });
            } catch {
                // A 404 is expected once execution finishes before the final chat response arrives.
            }
            await new Promise((resolve) => setTimeout(resolve, 1000));
        }
    }

    private async publishChanges(): Promise<void> {
        try {
            await this.postMessage({ type: 'changes', changes: await this.backendClient.getChanges() });
        } catch (error) {
            await this.postMessage({ type: 'error', text: error instanceof Error ? error.message : 'Unable to load proposed changes.' });
        }
    }

    private async reviewChange(changeId: string): Promise<void> {
        const change = (await this.backendClient.getChanges()).find((item) => item.change_id === changeId);
        if (!change) {
            throw new Error('This proposed change is no longer available. Refresh the changes list.');
        }
        const root = vscode.workspace.workspaceFolders?.[0]?.uri.fsPath;
        if (!root) {
            throw new Error('Open a workspace folder before reviewing file changes.');
        }
        const path = await import('path');
        const targetPath = path.resolve(root, change.file_path);
        const relative = path.relative(root, targetPath);
        if (relative === '..' || relative.startsWith(`..${path.sep}`) || path.isAbsolute(relative)) {
            throw new Error('The proposed path is outside the open workspace.');
        }
        let existingPath = targetPath;
        while (!fs.existsSync(existingPath)) {
            const parent = path.dirname(existingPath);
            if (parent === existingPath) {
                throw new Error('The proposed path has no valid workspace parent.');
            }
            existingPath = parent;
        }
        const canonicalRoot = fs.realpathSync(root);
        const canonicalExistingPath = fs.realpathSync(existingPath);
        const canonicalRelative = path.relative(canonicalRoot, canonicalExistingPath);
        if (
            canonicalRelative === '..' ||
            canonicalRelative.startsWith(`..${path.sep}`) ||
            path.isAbsolute(canonicalRelative)
        ) {
            throw new Error('The proposed path resolves outside the open workspace.');
        }
        const target = vscode.Uri.file(targetPath);
        let language = 'plaintext';
        let source: vscode.TextDocument;
        try {
            source = await vscode.workspace.openTextDocument(target);
            language = source.languageId;
        } catch {
            source = await vscode.workspace.openTextDocument({ language, content: '' });
        }
        const proposed = await vscode.workspace.openTextDocument({ language, content: change.proposed_content ?? '' });
        await vscode.commands.executeCommand('vscode.diff', source.uri, proposed.uri, `ORCHESTRIX: ${change.file_path}`);
    }

    private async approveChange(changeId: string): Promise<void> {
        await this.backendClient.approveChange(changeId);
        await this.postMessage({ type: 'notice', text: 'Proposal approved. Review it, then choose Apply to write it.' });
        await this.publishChanges();
    }

    private async rejectChange(changeId: string): Promise<void> {
        await this.backendClient.rejectChange(changeId);
        await this.publishChanges();
    }

    private async applyChange(changeId: string): Promise<void> {
        const change = (await this.backendClient.getChanges()).find((item) => item.change_id === changeId);
        const root = vscode.workspace.workspaceFolders?.[0]?.uri.fsPath;
        if (change && root) {
            const path = await import('path');
            const target = path.resolve(root, change.file_path);
            const openDocument = vscode.workspace.textDocuments.find((doc) =>
                doc.uri.scheme === 'file' && path.resolve(doc.uri.fsPath) === target
            );
            if (openDocument?.isDirty) {
                throw new Error('Save or revert the open file first, then create a fresh proposal so the backend can verify its base content.');
            }
        }
        const choice = await vscode.window.showWarningMessage('Apply this approved ORCHESTRIX file change?', { modal: true }, 'Apply');
        if (choice !== 'Apply') {
            return;
        }
        const result = await this.backendClient.applyChange(changeId);
        await this.postMessage({ type: 'notice', text: result.message });
        await this.publishChanges();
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
        } else {
            void this.postMessage({
                type: 'taskState',
                state: 'running',
                statusText: 'Cancellation requested. Waiting for the workflow to stop.'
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
