
import * as vscode from 'vscode';
import * as fs from 'fs';
import * as os from 'os';
import * as path from 'path';

import { CommandManager } from './commands/commandManager';
import { SidebarProvider } from './providers/sidebarProvider';
import { WorkspaceTreeViewProvider } from './providers/treeViewProvider';
import { registerWorkspaceCommands } from './commands/workspaceCommands';
import { AgentService } from './services/agentService';
import { BackendClient } from './services/backendClient';
import { ChatService } from './services/chatService';
import { ConversationService } from './services/conversationService';
import { StorageService } from './services/storageService';
import { WorkspaceService } from './services/workspaceService';
import { NotificationService } from './services/notificationService';
import { TaskService } from './services/taskService';

let activeTaskService: TaskService | undefined;
let activeAgentService: AgentService | undefined;
let activeChatService: ChatService | undefined;

export function activate(context: vscode.ExtensionContext): void {
    try {
        console.log('ORCHESTRIX extension is now active.');

        const config = vscode.workspace.getConfiguration('orchestrix');
        const backendUrl = config.get<string>('backendUrl', 'http://127.0.0.1:8000');
        const requestTimeoutMs = config.get<number>('requestTimeoutMs', 300000);
        const configuredTokenPath = config.get<string>('authTokenFile', '').trim();
        const tokenPath = configuredTokenPath || process.env.ORCHESTRIX_AUTH_TOKEN_FILE || (
            process.platform === 'win32'
                ? path.join(process.env.LOCALAPPDATA || path.join(os.homedir(), 'AppData', 'Local'), 'ORCHESTRIX', 'auth.token')
                : path.join(process.env.XDG_CONFIG_HOME || path.join(os.homedir(), '.config'), 'orchestrix', 'auth.token')
        );

        const backendClient = new BackendClient(backendUrl, requestTimeoutMs, () => {
            try {
                return fs.readFileSync(tokenPath, 'utf8').trim();
            } catch {
                return undefined;
            }
        });
        const taskService = new TaskService(backendClient);
        const agentService = new AgentService(backendClient);
        const chatService = new ChatService(backendClient);
        const storageService = new StorageService(context);
        const conversationService = new ConversationService(chatService, storageService);
        const workspaceService = new WorkspaceService(backendClient);
        const notificationService = new NotificationService();

        activeTaskService = taskService;
        activeAgentService = agentService;
        activeChatService = chatService;

        const sidebarProvider = new SidebarProvider(
            context.extensionUri,
            backendClient,
            taskService,
            agentService,
            chatService,
            conversationService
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

        const treeProvider = new WorkspaceTreeViewProvider();
        context.subscriptions.push(
            treeProvider,
            vscode.window.registerTreeDataProvider('orchestrix.workspaceView', treeProvider)
        );
        registerWorkspaceCommands(context, {
            workspaceService,
            notificationService,
            refreshTree: () => treeProvider.refresh(),
            submitMessage: (message) => sidebarProvider.handleUserMessage(message),
            openChatView: async () => { await vscode.commands.executeCommand('orchestrix.chatView.focus'); }
        });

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
