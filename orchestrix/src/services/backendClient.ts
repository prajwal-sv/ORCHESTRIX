
import * as http from 'http';
import * as https from 'https';
import * as fs from 'fs';
import * as os from 'os';
import * as path from 'path';

import {
    AgentExecutionResult,
    AgentInfo,
    ApprovalResponse,
    BackendHealth,
    ChatRequest,
    ChatResponse,
    ExecutionProgress,
    FileChangeInfo,
    TaskInfo
} from '../types/api';

export type {
    AgentInfo,
    ApprovalResponse,
    BackendHealth,
    ChatRequest,
    ChatResponse,
    ExecutionProgress,
    FileChangeInfo,
    TaskInfo
};

export class BackendClient {
    private readonly baseUrl: string;
    private readonly timeoutMs: number;
    private readonly tokenProvider?: () => string | undefined;

    constructor(
        baseUrl: string = 'http://127.0.0.1:8000',
        timeoutMs: number = 120000,
        tokenProvider?: () => string | undefined
    ) {
        this.baseUrl = baseUrl.replace(/\/+$/, '');
        this.timeoutMs = timeoutMs;
        this.tokenProvider = tokenProvider;
    }

    public getBaseUrl(): string {
        return this.baseUrl;
    }

    private request<T>(
        method: 'GET' | 'POST',
        path: string,
        body?: unknown,
        externalSignal?: AbortSignal
    ): Promise<T> {
        return new Promise<T>((resolve, reject) => {
            if (externalSignal?.aborted) {
                reject(new Error('Request cancelled by user.'));
                return;
            }

            let url: URL;
            try {
                url = new URL(`${this.baseUrl}${path}`);
            } catch {
                reject(new Error(`Invalid backend URL: ${this.baseUrl}${path}`));
                return;
            }

            const payload = body !== undefined ? JSON.stringify(body) : undefined;
            const transport = url.protocol === 'https:' ? https : http;

            const headers: Record<string, string | number> = {};
            const token = this.tokenProvider?.();
            if (token) {
                headers.Authorization = `Bearer ${token}`;
            }
            if (payload !== undefined) {
                headers['Content-Type'] = 'application/json';
                headers['Content-Length'] = Buffer.byteLength(payload);
            }

            const req = transport.request(
                {
                    hostname: url.hostname,
                    port: url.port || (url.protocol === 'https:' ? 443 : 80),
                    path: `${url.pathname}${url.search}`,
                    method,
                    headers,
                    timeout: this.timeoutMs
                },
                (res) => {
                    const chunks: Buffer[] = [];
                    res.on('data', (chunk: Buffer) => chunks.push(chunk));
                    res.on('end', () => {
                        const raw = Buffer.concat(chunks).toString('utf8');
                        const statusCode = res.statusCode ?? 0;

                        if (statusCode < 200 || statusCode >= 300) {
                            let detail = `Backend returned HTTP ${statusCode}.`;
                            try {
                                const errorData = JSON.parse(raw) as { detail?: string; error?: string };
                                if (typeof errorData.detail === 'string' && errorData.detail.trim()) {
                                    detail = errorData.detail;
                                } else if (typeof errorData.error === 'string' && errorData.error.trim()) {
                                    detail = errorData.error;
                                }
                            } catch {
                                // Keep default HTTP status message.
                            }
                            reject(new Error(detail));
                            return;
                        }

                        try {
                            const data = JSON.parse(raw) as T;
                            if (data === null || typeof data !== 'object') {
                                reject(new Error('Invalid JSON response received from backend.'));
                                return;
                            }
                            resolve(data);
                        } catch {
                            reject(new Error('Invalid JSON response received from backend.'));
                        }
                    });
                }
            );

            const onExternalAbort = () => {
                req.destroy(new Error('Request cancelled by user.'));
            };

            if (externalSignal) {
                externalSignal.addEventListener('abort', onExternalAbort, { once: true });
            }

            req.on('timeout', () => {
                req.destroy(
                    new Error(
                        `Request to ORCHESTRIX backend timed out after ${Math.round(this.timeoutMs / 1000)}s.`
                    )
                );
            });

            req.on('error', (error: NodeJS.ErrnoException) => {
                if (externalSignal) {
                    externalSignal.removeEventListener('abort', onExternalAbort);
                }

                if (externalSignal?.aborted) {
                    reject(new Error('Request cancelled by user.'));
                    return;
                }

                if (error.code === 'ECONNREFUSED') {
                    reject(
                        new Error(
                            `Cannot connect to ORCHESTRIX backend at ${this.baseUrl}. Make sure the FastAPI server is running.`
                        )
                    );
                    return;
                }

                reject(new Error(error.message || 'Unexpected backend communication error.'));
            });

            req.on('close', () => {
                if (externalSignal) {
                    externalSignal.removeEventListener('abort', onExternalAbort);
                }
            });

            if (payload !== undefined) {
                req.write(payload);
            }
            req.end();
        });
    }

    public async get<T>(path: string, signal?: AbortSignal): Promise<T> {
        return this.request<T>('GET', path, undefined, signal);
    }

    public async post<T>(path: string, body?: unknown, signal?: AbortSignal): Promise<T> {
        return this.request<T>('POST', path, body, signal);
    }

    public async checkHealth(): Promise<BackendHealth> {
        const data = await this.get<BackendHealth>('/health');
        if (typeof data.status !== 'string' || typeof data.registered_agents !== 'number') {
            throw new Error('Invalid health response format from backend.');
        }
        return data;
    }

    public async sendMessage(
        message: string,
        projectMemory: string = '',
        signal?: AbortSignal,
        conversationId?: string,
        executionId?: string
    ): Promise<ChatResponse> {
        const payload: ChatRequest = {
            message,
            project_memory: projectMemory,
            conversation_id: conversationId,
            execution_id: executionId
        };
        const data = await this.post<ChatResponse>('/chat', payload, signal);
        if (typeof data.execution_id !== 'string' || typeof data.status !== 'string') {
            throw new Error('Invalid chat response format from backend.');
        }
        return data;
    }

    public async getAgents(): Promise<AgentInfo[]> {
        return this.get<AgentInfo[]>('/agents');
    }

    public async startTask(
        description: string,
        agentId: string,
        projectMemory: string = '',
        taskMemory: string = ''
    ): Promise<AgentExecutionResult> {
        return this.post<AgentExecutionResult>('/tasks', {
            description,
            agent_id: agentId,
            project_memory: projectMemory,
            task_memory: taskMemory
        });
    }

    public async getTaskStatus(taskId: string): Promise<TaskInfo> {
        return this.get<TaskInfo>(`/tasks/${encodeURIComponent(taskId)}`);
    }

    public async getWorkflowProgress(taskId: string): Promise<TaskInfo> {
        return this.getTaskStatus(taskId);
    }

    public async getExecutionProgress(executionId: string): Promise<ExecutionProgress> {
        return this.get<ExecutionProgress>(`/executions/${encodeURIComponent(executionId)}/progress`);
    }

    public async cancelExecution(executionId: string): Promise<void> {
        await this.post(`/executions/${encodeURIComponent(executionId)}/cancel`);
    }

    public async getChanges(): Promise<FileChangeInfo[]> {
        return this.get<FileChangeInfo[]>('/changes');
    }

    public async approveChange(changeId: string): Promise<ApprovalResponse> {
        return this.post<ApprovalResponse>(
            `/changes/${encodeURIComponent(changeId)}/approve`
        );
    }

    public async rejectChange(changeId: string): Promise<ApprovalResponse> {
        return this.post<ApprovalResponse>(
            `/changes/${encodeURIComponent(changeId)}/reject`
        );
    }

    public async applyChange(changeId: string): Promise<ApprovalResponse> {
        return this.post<ApprovalResponse>(`/changes/${encodeURIComponent(changeId)}/apply`);
    }
}
