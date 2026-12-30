
import * as vscode from 'vscode';

import { CommandManager } from './commands/commandManager';
import { SidebarProvider } from './providers/sidebarProvider';
import { AgentService } from './services/agentService';
import { BackendClient } from './services/backendClient';
import { ChatService } from './services/chatService';
import { TaskService } from './services/taskService';

let activeTaskService: TaskService | undefined;
let activeAgentService: AgentService | undefined;
let activeChatService: ChatService | undefined;

export function activate(context: vscode.ExtensionContext): void {
    try {
        console.log('ORCHESTRIX extension is now active.');

        const config = vscode.workspace.getConfiguration('orchestrix');
        const backendUrl = config.get<string>('backendUrl', 'http://127.0.0.1:8000');
        const requestTimeoutMs = config.get<number>('requestTimeoutMs', 120000);

        const backendClient = new BackendClient(backendUrl, requestTimeoutMs);
        const taskService = new TaskService(backendClient);
        const agentService = new AgentService(backendClient);
        const chatService = new ChatService(backendClient);

        activeTaskService = taskService;
        activeAgentService = agentService;
        activeChatService = chatService;

        const sidebarProvider = new SidebarProvider(
            context.extensionUri,
            backendClient,
            taskService,
            agentService,
            chatService
        );

        context.subscriptions.push(
            sidebarProvider,
            vscode.window.registerWebviewViewProvider(
                SidebarProvider.viewType,
                sidebarProvider
            )
        );

        const commandManager = new CommandManager({
            backendClient,
            taskService,
            agentService,
            checkHealth: () => sidebarProvider.checkAndPublishHealth(),
            submitMessage: (message) => sidebarProvider.handleUserMessage(message),
            clearConversation: () => sidebarProvider.clearConversation(),
            openChatView: async () => {
                await vscode.commands.executeCommand('orchestrix.chatView.focus');
            }
        });
        commandManager.registerAll(context);

        // Non-blocking initial health check and agent cache warmup.
        void sidebarProvider.checkAndPublishHealth().then((connected) => {
            if (connected) {
                void agentService.getAgents().catch(() => undefined);
            }
        });
    } catch (error) {
        const message = error instanceof Error ? error.message : 'Unknown activation error.';
        console.error('ORCHESTRIX activation failed:', message);
        void vscode.window.showErrorMessage(`ORCHESTRIX failed to activate: ${message}`);
    }
}

export function deactivate(): void {
    activeChatService?.cancelActiveRequest();
    activeChatService = undefined;
    activeTaskService?.cancelActiveTask();
    activeTaskService = undefined;
    activeAgentService?.clearCache();
    activeAgentService = undefined;
}
