
import * as vscode from 'vscode';

export type LogLevel = 'debug' | 'info' | 'warn' | 'error';

export interface OrchestrixSettings {
    backendUrl: string;
    ollamaModel: string;
    requestTimeoutMs: number;
    maxTaskExecutionMs: number;
    autoApproveChanges: boolean;
    logLevel: LogLevel;
}

export type SettingsChangeListener = (settings: OrchestrixSettings) => void;

const DEFAULT_SETTINGS: OrchestrixSettings = {
    backendUrl: 'http://127.0.0.1:8000',
    ollamaModel: 'qwen2.5-coder:3b',
    requestTimeoutMs: 120000,
    maxTaskExecutionMs: 300000,
    autoApproveChanges: false,
    logLevel: 'info'
};

export class SettingsService implements vscode.Disposable {
    private readonly listeners = new Set<SettingsChangeListener>();
    private readonly configDisposable: vscode.Disposable;

    constructor() {
        this.configDisposable = vscode.workspace.onDidChangeConfiguration((event) => {
            if (event.affectsConfiguration('orchestrix')) {
                const updated = this.getAllSettings();
                for (const listener of this.listeners) {
                    listener(updated);
                }
            }
        });
    }

    public onDidChange(listener: SettingsChangeListener): () => void {
        this.listeners.add(listener);
        return () => {
            this.listeners.delete(listener);
        };
    }

    private getConfig(): vscode.WorkspaceConfiguration {
        return vscode.workspace.getConfiguration('orchestrix');
    }

    public getBackendUrl(): string {
        const raw = this.getConfig().get<string>('backendUrl', DEFAULT_SETTINGS.backendUrl);
        const trimmed = raw.trim().replace(/\/+$/, '');
        try {
            const parsed = new URL(trimmed);
            if (parsed.protocol === 'http:' || parsed.protocol === 'https:') {
                return trimmed;
            }
        } catch {
            // Fall through to default URL.
        }
        return DEFAULT_SETTINGS.backendUrl;
    }

    public getOllamaModel(): string {
        const raw = this.getConfig().get<string>('ollamaModel', DEFAULT_SETTINGS.ollamaModel);
        return raw.trim() || DEFAULT_SETTINGS.ollamaModel;
    }

    public getRequestTimeoutMs(): number {
        const value = this.getConfig().get<number>(
            'requestTimeoutMs',
            DEFAULT_SETTINGS.requestTimeoutMs
        );
        return typeof value === 'number' && value >= 5000
            ? value
            : DEFAULT_SETTINGS.requestTimeoutMs;
    }

    public getMaxTaskExecutionMs(): number {
        const value = this.getConfig().get<number>(
            'maxTaskExecutionMs',
            DEFAULT_SETTINGS.maxTaskExecutionMs
        );
        return typeof value === 'number' && value >= 10000
            ? value
            : DEFAULT_SETTINGS.maxTaskExecutionMs;
    }

    public getAutoApproveChanges(): boolean {
        return Boolean(
            this.getConfig().get<boolean>(
                'autoApproveChanges',
                DEFAULT_SETTINGS.autoApproveChanges
            )
        );
    }

    public getLogLevel(): LogLevel {
        const raw = this.getConfig().get<string>('logLevel', DEFAULT_SETTINGS.logLevel);
        if (raw === 'debug' || raw === 'info' || raw === 'warn' || raw === 'error') {
            return raw;
        }
        return DEFAULT_SETTINGS.logLevel;
    }

    public getAllSettings(): OrchestrixSettings {
        return {
            backendUrl: this.getBackendUrl(),
            ollamaModel: this.getOllamaModel(),
            requestTimeoutMs: this.getRequestTimeoutMs(),
            maxTaskExecutionMs: this.getMaxTaskExecutionMs(),
            autoApproveChanges: this.getAutoApproveChanges(),
            logLevel: this.getLogLevel()
        };
    }

    public async updateSetting<K extends keyof OrchestrixSettings>(
        key: K,
        value: OrchestrixSettings[K],
        target: vscode.ConfigurationTarget = vscode.ConfigurationTarget.Global
    ): Promise<void> {
        await this.getConfig().update(key, value, target);
    }

    public dispose(): void {
        this.configDisposable.dispose();
        this.listeners.clear();
    }
}
