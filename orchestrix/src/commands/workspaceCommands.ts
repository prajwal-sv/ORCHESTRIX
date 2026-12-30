
import * as fs from 'fs';
import * as path from 'path';
import * as vscode from 'vscode';

import { NotificationService } from '../services/notificationService';
import { WorkspaceService } from '../services/workspaceService';

export interface WorkspaceCommandDependencies {
    workspaceService: WorkspaceService;
    notificationService: NotificationService;
    refreshTree: () => void;
    submitMessage: (message: string) => Promise<void>;
    openChatView: () => Promise<void>;
}

const registeredWorkspaceCommands = new Set<string>();

function registerOnce(
    context: vscode.ExtensionContext,
    commandId: string,
    handler: (...args: unknown[]) => Promise<void> | void
): void {
    if (registeredWorkspaceCommands.has(commandId)) {
        return;
    }

    const disposable = vscode.commands.registerCommand(commandId, handler);
    registeredWorkspaceCommands.add(commandId);
    context.subscriptions.push(disposable);
}

export function registerWorkspaceCommands(
    context: vscode.ExtensionContext,
    deps: WorkspaceCommandDependencies
): void {
    registerOnce(context, 'orchestrix.showWorkspaceInfo', () => {
        try {
            const info = deps.workspaceService.getWorkspaceInfo();
            void deps.notificationService.info(
                `Workspace: ${info.name} (${info.rootPath})`
            );
        } catch (error) {
            const message = error instanceof Error ? error.message : 'Unable to read workspace.';
            void deps.notificationService.error(message);
        }
    });

    registerOnce(context, 'orchestrix.refreshWorkspace', () => {
        try {
            const info = deps.workspaceService.refresh();
            deps.refreshTree();
            void deps.notificationService.success(`Workspace refreshed: ${info.name}`);
        } catch (error) {
            const message = error instanceof Error ? error.message : 'Failed to refresh workspace.';
            void deps.notificationService.error(message);
        }
    });

    registerOnce(context, 'orchestrix.showProjectFiles', async () => {
        try {
            const files = await deps.workspaceService.getProjectFiles();
            if (files.length === 0) {
                void deps.notificationService.warn('No project files found in the workspace.');
                return;
            }

            const picked = await vscode.window.showQuickPick(files, {
                placeHolder: 'Select a project file to open'
            });
            if (picked) {
                const root = deps.workspaceService.getWorkspaceFolderPath();
                const uri = vscode.Uri.file(path.join(root, picked));
                await vscode.window.showTextDocument(uri);
            }
        } catch (error) {
            const message = error instanceof Error ? error.message : 'Failed to list project files.';
            void deps.notificationService.error(message);
        }
    });

    registerOnce(context, 'orchestrix.inspectSelectedFile', () => {
        const editor = vscode.window.activeTextEditor;
        if (!editor) {
            void deps.notificationService.warn('No file is currently open or selected.');
            return;
        }

        try {
            const details = deps.workspaceService.getFileDetails(editor.document.uri.fsPath);
            void deps.notificationService.info(
                `${details.relativePath} (${details.sizeBytes} bytes)`
            );
        } catch (error) {
            const message = error instanceof Error ? error.message : 'Failed to inspect file.';
            void deps.notificationService.error(message);
        }
    });

    registerOnce(context, 'orchestrix.analyzeSelectedFile', async (uriArg?: unknown) => {
        let filePath: string | undefined;

        if (uriArg instanceof vscode.Uri) {
            filePath = uriArg.fsPath;
        } else if (vscode.window.activeTextEditor) {
            filePath = vscode.window.activeTextEditor.document.uri.fsPath;
        }

        if (!filePath || !fs.existsSync(filePath)) {
            void deps.notificationService.warn('Select or open a valid file to analyze.');
            return;
        }

        try {
            const details = deps.workspaceService.getFileDetails(filePath);
            const content = fs.readFileSync(details.absolutePath, 'utf8').slice(0, 8000);
            await deps.openChatView();
            await deps.submitMessage(
                `Analyze this file (${details.relativePath}):\n\n\`\`\`\n${content}\n\`\`\``
            );
        } catch (error) {
            const message = error instanceof Error ? error.message : 'Failed to analyze file.';
            void deps.notificationService.error(message);
        }
    });

    registerOnce(context, 'orchestrix.openWorkspaceFile', async (uriArg?: unknown) => {
        if (uriArg instanceof vscode.Uri) {
            await vscode.window.showTextDocument(uriArg);
        }
    });
}
