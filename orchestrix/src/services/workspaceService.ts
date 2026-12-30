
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

const EXCLUDED_DIRS = new Set(['.git', 'node_modules', '__pycache__', '.venv', 'out', 'dist']);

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
        const rootPath = this.getWorkspaceFolderPath();
        const absolutePath = path.isAbsolute(filePath)
            ? path.resolve(filePath)
            : path.resolve(rootPath, filePath);

        const relativePath = path.relative(rootPath, absolutePath);
        if (relativePath.startsWith('..') || path.isAbsolute(relativePath)) {
            throw new Error('Selected file is outside the current workspace.');
        }

        if (!fs.existsSync(absolutePath)) {
            throw new Error(`File does not exist: ${filePath}`);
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

                if (EXCLUDED_DIRS.has(entry.name)) {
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
