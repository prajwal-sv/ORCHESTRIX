
import * as vscode from 'vscode';

import { AgentService } from '../services/agentService';
import { BackendClient } from '../services/backendClient';
import { TaskService } from '../services/taskService';

export interface CommandDependencies {
    backendClient: BackendClient;
    taskService: TaskService;
    agentService: AgentService;
    checkHealth: () => Promise<boolean>;
    submitMessage: (message: string) => Promise<void>;
    clearConversation: () => Promise<void>;
    openChatView: () => Promise<void>;
}

export class CommandManager implements vscode.Disposable {
    private readonly disposables: vscode.Disposable[] = [];
    private readonly registeredIds = new Set<string>();

    constructor(private readonly deps: CommandDependencies) {}

    public registerAll(context: Pick<vscode.ExtensionContext, 'subscriptions'>): void {
        this.register('orchestrix.openChat', async () => {
            await this.deps.openChatView();
        });

        this.register('orchestrix.startTask', async () => {
            const prompt = await vscode.window.showInputBox({
                prompt: 'Enter a task for ORCHESTRIX',
                placeHolder: 'e.g., Build a Python FastAPI endpoint'
            });
            if (!prompt || !prompt.trim()) {
                return;
            }
            await this.deps.openChatView();
            await this.deps.submitMessage(prompt.trim());
        });

        this.register('orchestrix.checkHealth', async () => {
            const ok = await this.deps.checkHealth();
            if (ok) {
                const count = this.deps.agentService.getCachedAgentCount();
                void vscode.window.showInformationMessage(
                    `ORCHESTRIX backend is connected (${count} agents cached).`
                );
            } else {
                void vscode.window.showErrorMessage(
                    `Cannot connect to ORCHESTRIX backend at ${this.deps.backendClient.getBaseUrl()}.`
                );
            }
        });

        this.register('orchestrix.refreshAgents', async () => {
            const agents = await this.deps.agentService.refreshAgents();
            const activeCount = agents.filter((a) => a.is_active).length;
            void vscode.window.showInformationMessage(
                `Refreshed ORCHESTRIX agents: ${activeCount}/${agents.length} active.`
            );
        });

        this.register('orchestrix.clearConversation', async () => {
            await this.deps.clearConversation();
            void vscode.window.showInformationMessage('ORCHESTRIX conversation cleared.');
        });

        this.register('orchestrix.cancelTask', async () => {
            const cancelled = this.deps.taskService.cancelActiveTask();
            if (cancelled) {
                void vscode.window.showInformationMessage('Cancelled active ORCHESTRIX task.');
            } else {
                void vscode.window.showWarningMessage('No active ORCHESTRIX task to cancel.');
            }
        });

        this.register('orchestrix.openSettings', async () => {
            await vscode.commands.executeCommand(
                'workbench.action.openSettings',
                'orchestrix'
            );
        });

        context.subscriptions.push(this);
    }

    private register(
        commandId: string,
        handler: () => Promise<void>
    ): void {
        if (this.registeredIds.has(commandId)) {
            return;
        }

        const disposable = vscode.commands.registerCommand(commandId, async () => {
            try {
                await handler();
            } catch (error) {
                const message =
                    error instanceof Error ? error.message : 'Unexpected command error.';
                void vscode.window.showErrorMessage(`ORCHESTRIX error: ${message}`);
            }
        });

        this.registeredIds.add(commandId);
        this.disposables.push(disposable);
    }

    public dispose(): void {
        for (const disposable of this.disposables) {
            disposable.dispose();
        }
        this.disposables.length = 0;
        this.registeredIds.clear();
    }
}
