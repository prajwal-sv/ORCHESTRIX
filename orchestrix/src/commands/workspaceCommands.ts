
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

function registerOnce(
    context: vscode.ExtensionContext,
    commandId: string,
    handler: (...args: unknown[]) => Promise<void> | void
): void {
    const disposable = vscode.commands.registerCommand(commandId, handler);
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

    registerOnce(context, 'orchestrix.inspectSelectedFile', (uriArg?: unknown) => {
        const editor = vscode.window.activeTextEditor;
        const filePath = uriArg instanceof vscode.Uri ? uriArg.fsPath : editor?.document.uri.fsPath;
        if (!filePath) {
            void deps.notificationService.warn('No file is currently open or selected.');
            return;
        }

        try {
            const details = deps.workspaceService.getFileDetails(filePath);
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
            const document = await vscode.workspace.openTextDocument(vscode.Uri.file(details.absolutePath));
            const selectedText = vscode.window.activeTextEditor?.document.uri.fsPath === details.absolutePath
                ? vscode.window.activeTextEditor.document.getText(vscode.window.activeTextEditor.selection)
                : '';
            const source = selectedText || document.getText();
            const truncated = source.length > 12000;
            const content = source.slice(0, 12000);
            const choice = await vscode.window.showWarningMessage(
                `Send ${selectedText ? 'the selected text' : 'file contents'} from ${details.relativePath} to the configured ORCHESTRIX backend?${truncated ? ' Only the first 12,000 characters will be included.' : ''}`,
                { modal: true },
                'Send context'
            );
            if (choice !== 'Send context') {
                return;
            }
            await deps.openChatView();
            await deps.submitMessage(
                `Analyze this ${selectedText ? 'selection' : 'file'} (${details.relativePath})${truncated ? '; content truncated to first 12,000 characters' : ''}:\n\n\`\`\`\n${content}\n\`\`\``
            );
        } catch (error) {
            const message = error instanceof Error ? error.message : 'Failed to analyze file.';
            void deps.notificationService.error(message);
        }
    });

    registerOnce(context, 'orchestrix.openWorkspaceFile', async (uriArg?: unknown) => {
        if (uriArg instanceof vscode.Uri) {
            try {
                const details = deps.workspaceService.getFileDetails(uriArg.fsPath);
                await vscode.window.showTextDocument(vscode.Uri.file(details.absolutePath));
            } catch (error) {
                const message = error instanceof Error ? error.message : 'Failed to open workspace file.';
                void deps.notificationService.error(message);
            }
        }
    });
}
