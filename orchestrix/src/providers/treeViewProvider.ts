
import * as fs from 'fs';
import * as path from 'path';
import * as vscode from 'vscode';

const EXCLUDED_DIRS = new Set([
    '.git', '.orchestrix', '.vscode-test', 'node_modules', '__pycache__', '.venv', 'venv', 'out', 'dist'
]);
const MAX_CHILDREN_PER_DIR = 300;

export class WorkspaceTreeItem extends vscode.TreeItem {
    constructor(
        public readonly label: string,
        public readonly fullPath: string,
        public readonly isDirectory: boolean,
        public readonly isRoot: boolean = false
    ) {
        super(
            label,
            isDirectory
                ? isRoot
                    ? vscode.TreeItemCollapsibleState.Expanded
                    : vscode.TreeItemCollapsibleState.Collapsed
                : vscode.TreeItemCollapsibleState.None
        );

        this.resourceUri = vscode.Uri.file(fullPath);
        this.contextValue = isDirectory ? 'orchestrixFolder' : 'orchestrixFile';

        if (!isDirectory) {
            this.command = {
                command: 'orchestrix.openWorkspaceFile',
                title: 'Open File',
                arguments: [this.resourceUri]
            };
            this.iconPath = this.getFileIcon(label);
        } else {
            this.iconPath = isRoot
                ? new vscode.ThemeIcon('root-folder')
                : new vscode.ThemeIcon('folder');
        }
    }

    private getFileIcon(fileName: string): vscode.ThemeIcon {
        const ext = path.extname(fileName).toLowerCase();
        switch (ext) {
            case '.ts':
            case '.js':
            case '.py':
            case '.java':
            case '.go':
            case '.rs':
                return new vscode.ThemeIcon('file-code');
            case '.json':
            case '.yaml':
            case '.yml':
            case '.toml':
                return new vscode.ThemeIcon('settings-gear');
            case '.md':
            case '.txt':
                return new vscode.ThemeIcon('book');
            default:
                return new vscode.ThemeIcon('file');
        }
    }
}

export class WorkspaceTreeViewProvider
    implements vscode.TreeDataProvider<WorkspaceTreeItem>, vscode.Disposable
{
    private readonly _onDidChangeTreeData = new vscode.EventEmitter<
        WorkspaceTreeItem | undefined | void
    >();
    public readonly onDidChangeTreeData = this._onDidChangeTreeData.event;
    private readonly watcher: vscode.Disposable;

    constructor() {
        this.watcher = vscode.workspace.onDidChangeWorkspaceFolders(() => {
            this.refresh();
        });
    }

    public refresh(): void {
        this._onDidChangeTreeData.fire();
    }

    public getTreeItem(element: WorkspaceTreeItem): vscode.TreeItem {
        return element;
    }

    public getChildren(element?: WorkspaceTreeItem): WorkspaceTreeItem[] {
        const folders = vscode.workspace.workspaceFolders;
        if (!folders || folders.length === 0) {
            return [];
        }

        if (!element) {
            return folders.map(
                (folder) => new WorkspaceTreeItem(folder.name, folder.uri.fsPath, true, true)
            );
        }

        if (!element.isDirectory) {
            return [];
        }

        let entries: fs.Dirent[];
        try {
            entries = fs.readdirSync(element.fullPath, { withFileTypes: true });
        } catch {
            return [];
        }

        const items = entries
            .filter((entry) => !EXCLUDED_DIRS.has(entry.name.toLowerCase()))
            .slice(0, MAX_CHILDREN_PER_DIR)
            .map(
                (entry) =>
                    new WorkspaceTreeItem(
                        entry.name,
                        path.join(element.fullPath, entry.name),
                        entry.isDirectory()
                    )
            );

        items.sort((a, b) => {
            if (a.isDirectory !== b.isDirectory) {
                return a.isDirectory ? -1 : 1;
            }
            return a.label.localeCompare(b.label);
        });

        return items;
    }

    public dispose(): void {
        this.watcher.dispose();
        this._onDidChangeTreeData.dispose();
    }
}
