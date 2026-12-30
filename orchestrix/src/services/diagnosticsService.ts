
import * as vscode from 'vscode';

import { BackendClient } from './backendClient';
import { SettingsService } from './settingsService';

export type DiagnosticStatus = 'healthy' | 'warning' | 'failed' | 'not_checked';

export interface DiagnosticCheckResult {
    id: string;
    label: string;
    status: DiagnosticStatus;
    message: string;
}

export interface DiagnosticsReport {
    overall: DiagnosticStatus;
    checkedAt: string;
    checks: DiagnosticCheckResult[];
}

export class DiagnosticsService {
    constructor(
        private readonly backendClient: BackendClient,
        private readonly settingsService: SettingsService
    ) {}

    public async runAllChecks(): Promise<DiagnosticsReport> {
        const checks: DiagnosticCheckResult[] = [];

        // 1. Workspace check
        const hasWorkspace = Boolean(
            vscode.workspace.workspaceFolders && vscode.workspace.workspaceFolders.length > 0
        );
        checks.push({
            id: 'workspace',
            label: 'VS Code Workspace',
            status: hasWorkspace ? 'healthy' : 'warning',
            message: hasWorkspace
                ? 'Workspace folder is open.'
                : 'No workspace folder is currently open.'
        });

        // 2. Configuration check
        const backendUrl = this.settingsService.getBackendUrl();
        const model = this.settingsService.getOllamaModel();
        let configValid = true;
        try {
            new URL(backendUrl);
        } catch {
            configValid = false;
        }
        checks.push({
            id: 'configuration',
            label: 'Extension Configuration',
            status: configValid ? 'healthy' : 'failed',
            message: configValid
                ? `Backend URL: ${backendUrl} | Model: ${model}`
                : `Invalid backend URL configured: ${backendUrl}`
        });

        // 3. Backend + Ollama + Model checks
        try {
            const health = await this.backendClient.checkHealth();
            checks.push({
                id: 'backend',
                label: 'Python Backend',
                status: 'healthy',
                message: `Reachable (${health.registered_agents} agents registered).`
            });

            checks.push({
                id: 'ollama',
                label: 'Ollama Service',
                status: health.ollama_connected ? 'healthy' : 'failed',
                message: health.ollama_connected
                    ? 'Ollama is reachable through the backend.'
                    : 'Ollama is not reachable through the backend.'
            });

            checks.push({
                id: 'model',
                label: 'Configured Model',
                status:
                    health.ollama_model && health.ollama_model !== 'unknown'
                        ? 'healthy'
                        : 'warning',
                message:
                    health.ollama_model && health.ollama_model !== 'unknown'
                        ? `Active model: ${health.ollama_model}`
                        : `Configured model '${model}', backend reported '${health.ollama_model || 'unknown'}'.`
            });
        } catch (error) {
            const msg = error instanceof Error ? error.message : 'Backend is unreachable.';
            checks.push({
                id: 'backend',
                label: 'Python Backend',
                status: 'failed',
                message: msg
            });
            checks.push({
                id: 'ollama',
                label: 'Ollama Service',
                status: 'not_checked',
                message: 'Skipped because the backend is unreachable.'
            });
            checks.push({
                id: 'model',
                label: 'Configured Model',
                status: 'not_checked',
                message: 'Skipped because the backend is unreachable.'
            });
        }

        // 4. Agents endpoint check
        try {
            const agents = await this.backendClient.getAgents();
            checks.push({
                id: 'agents_endpoint',
                label: 'Agents API Endpoint',
                status: Array.isArray(agents) && agents.length > 0 ? 'healthy' : 'warning',
                message: Array.isArray(agents)
                    ? `/agents returned ${agents.length} agents.`
                    : '/agents returned an unexpected response.'
            });
        } catch (error) {
            checks.push({
                id: 'agents_endpoint',
                label: 'Agents API Endpoint',
                status: 'failed',
                message: error instanceof Error ? error.message : '/agents check failed.'
            });
        }

        const overall: DiagnosticStatus = checks.some((c) => c.status === 'failed')
            ? 'failed'
            : checks.some((c) => c.status === 'warning')
                ? 'warning'
                : 'healthy';

        return {
            overall,
            checkedAt: new Date().toISOString(),
            checks
        };
    }
}
