
import * as fs from 'fs';
import * as path from 'path';
import * as vscode from 'vscode';

import { BackendClient, FileChangeInfo } from './backendClient';

export interface WorkspaceInfo {
    name: string;
    rootPath: string;
    folderCount: number;
}

export interface WorkspaceFileDetails {
    relativePath: string;
    absolutePath: string;
    sizeBytes: number;
    extension: string;
}

const BLOCKED_PATH_PARTS = new Set([
    '.git', '.orchestrix', '.vscode-test', '.venv', 'venv', 'node_modules', '__pycache__'
]);

export function resolveWorkspaceFile(
    workspaceRoot: string,
    filePath: string
): WorkspaceFileDetails {
    const rootPath = fs.realpathSync(path.resolve(workspaceRoot));
    const requestedPath = path.isAbsolute(filePath)
        ? path.resolve(filePath)
        : path.resolve(rootPath, filePath);
    const requestedRelative = path.relative(rootPath, requestedPath);
    if (requestedRelative === '..' || requestedRelative.startsWith(`..${path.sep}`) || path.isAbsolute(requestedRelative)) {
        throw new Error('Selected file is outside the current workspace.');
    }

    const requestedParts = requestedRelative.split(/[\\/]/).map((part) => part.toLowerCase());
    const requestedName = path.basename(requestedPath).toLowerCase();
    if (
        requestedParts.some((part) => BLOCKED_PATH_PARTS.has(part)) ||
        requestedName === '.env' || requestedName.startsWith('.env.') ||
        ['.pem', '.key', '.p12', '.pfx'].includes(path.extname(requestedName))
    ) {
        throw new Error('This workspace file is protected from extension access.');
    }
    if (!fs.existsSync(requestedPath)) {
        throw new Error(`File does not exist: ${filePath}`);
    }

    const absolutePath = fs.realpathSync(requestedPath);
    const relativePath = path.relative(rootPath, absolutePath);
    if (relativePath === '..' || relativePath.startsWith(`..${path.sep}`) || path.isAbsolute(relativePath)) {
        throw new Error('Selected file resolves outside the current workspace.');
    }
    const canonicalParts = relativePath.split(/[\\/]/).map((part) => part.toLowerCase());
    const canonicalName = path.basename(absolutePath).toLowerCase();
    if (
        canonicalParts.some((part) => BLOCKED_PATH_PARTS.has(part)) ||
        canonicalName === '.env' || canonicalName.startsWith('.env.') ||
        ['.pem', '.key', '.p12', '.pfx'].includes(path.extname(canonicalName))
    ) {
        throw new Error('This workspace file is protected from extension access.');
    }

    const stat = fs.statSync(absolutePath);
    if (!stat.isFile()) {
        throw new Error(`Path is not a file: ${filePath}`);
    }
    return {
        relativePath,
        absolutePath,
        sizeBytes: stat.size,
        extension: path.extname(absolutePath).toLowerCase()
    };
}

export class WorkspaceService {
    private cachedInfo: WorkspaceInfo | null = null;
    private cachedFiles: string[] = [];

    constructor(private readonly backendClient: BackendClient) {}

    public getWorkspaceInfo(forceRefresh: boolean = false): WorkspaceInfo {
        if (this.cachedInfo && !forceRefresh) {
            return { ...this.cachedInfo };
        }

        const folders = vscode.workspace.workspaceFolders;
        if (!folders || folders.length === 0) {
            throw new Error('No workspace folder is currently open in VS Code.');
        }

        const primary = folders[0];
        this.cachedInfo = {
            name: primary.name,
            rootPath: primary.uri.fsPath,
            folderCount: folders.length
        };

        return { ...this.cachedInfo };
    }

    public getWorkspaceFolderPath(): string {
        return this.getWorkspaceInfo().rootPath;
    }

    public async getProjectFiles(forceRefresh: boolean = false): Promise<string[]> {
        if (this.cachedFiles.length > 0 && !forceRefresh) {
            return [...this.cachedFiles];
        }

        try {
            const files = await this.backendClient.get<string[]>('/workspace/files');
            if (!Array.isArray(files)) {
                throw new Error('Invalid file list returned by backend.');
            }
            this.cachedFiles = files.filter((item): item is string => typeof item === 'string');
            return [...this.cachedFiles];
        } catch {
            // Fallback to local workspace scan when the backend route is unavailable.
            const rootPath = this.getWorkspaceFolderPath();
            this.cachedFiles = this.scanDirectory(rootPath, rootPath, 500);
            return [...this.cachedFiles];
        }
    }

    public async getProposedChanges(): Promise<FileChangeInfo[]> {
        const changes = await this.backendClient.getChanges();
        if (!Array.isArray(changes)) {
            throw new Error('Invalid file changes data returned by backend.');
        }
        return changes;
    }

    public getFileDetails(filePath: string): WorkspaceFileDetails {
        return resolveWorkspaceFile(this.getWorkspaceFolderPath(), filePath);
    }

    public refresh(): WorkspaceInfo {
        this.cachedInfo = null;
        this.cachedFiles = [];
        return this.getWorkspaceInfo(true);
    }

    private scanDirectory(rootPath: string, currentDir: string, limit: number): string[] {
        const results: string[] = [];

        const walk = (dir: string): void => {
            if (results.length >= limit) {
                return;
            }

            let entries: fs.Dirent[];
            try {
                entries = fs.readdirSync(dir, { withFileTypes: true });
            } catch {
                return;
            }

            for (const entry of entries) {
                if (results.length >= limit) {
                    return;
                }

                if (BLOCKED_PATH_PARTS.has(entry.name.toLowerCase()) ||
                    ['out', 'dist'].includes(entry.name.toLowerCase())) {
                    continue;
                }

                const fullPath = path.join(dir, entry.name);
                if (entry.isDirectory()) {
                    walk(fullPath);
                } else if (entry.isFile()) {
                    results.push(path.relative(rootPath, fullPath));
                }
            }
        };

        walk(currentDir);
        return results;
    }
}
