
import { ChatResponse, TaskInfo } from '../types/api';
import { BackendClient } from './backendClient';

export type TaskState = 'idle' | 'running' | 'completed' | 'failed' | 'cancelled';

export interface ActiveTaskInfo {
    taskId: string | null;
    executionId: string | null;
    message: string;
    status: TaskState;
    selectedAgents: string[];
    finalOutput: string | null;
    error: string | null;
}

export class TaskService {
    private activeTask: ActiveTaskInfo | null = null;
    private abortController: AbortController | null = null;

    constructor(private readonly backendClient: BackendClient) {}

    public isRunning(): boolean {
        return this.activeTask?.status === 'running';
    }

    public getActiveTask(): ActiveTaskInfo | null {
        return this.activeTask ? { ...this.activeTask } : null;
    }

    public async submitTask(message: string): Promise<ChatResponse> {
        const trimmed = message.trim();
        if (!trimmed) {
            throw new Error('Task message cannot be empty.');
        }

        if (this.isRunning()) {
            throw new Error('A task is already running. Cancel it or wait for it to finish.');
        }

        this.abortController = new AbortController();
        this.activeTask = {
            taskId: null,
            executionId: null,
            message: trimmed,
            status: 'running',
            selectedAgents: [],
            finalOutput: null,
            error: null
        };

        try {
            const response = await this.backendClient.sendMessage(
                trimmed,
                '',
                this.abortController.signal
            );

            this.activeTask = {
                taskId: response.parent_task_id ?? null,
                executionId: response.execution_id,
                message: trimmed,
                status: response.success ? 'completed' : 'failed',
                selectedAgents: response.selected_agents ?? [],
                finalOutput: response.final_output ?? '',
                error: response.error ?? null
            };

            return response;
        } catch (error) {
            const errorMessage =
                error instanceof Error ? error.message : 'Task execution failed.';

            if (this.abortController?.signal.aborted) {
                this.activeTask = {
                    ...this.activeTask,
                    status: 'cancelled',
                    error: 'Task cancelled by user.'
                };
            } else {
                this.activeTask = {
                    ...this.activeTask,
                    status: 'failed',
                    error: errorMessage
                };
            }

            throw new Error(errorMessage);
        } finally {
            this.abortController = null;
        }
    }

    public async getTaskProgress(taskId?: string): Promise<TaskInfo | null> {
        const targetId = taskId ?? this.activeTask?.taskId;
        if (!targetId) {
            return null;
        }
        return this.backendClient.getTaskStatus(targetId);
    }

    public cancelActiveTask(): boolean {
        if (!this.isRunning() || !this.abortController) {
            return false;
        }
        this.abortController.abort();
        return true;
    }

    public clearCompletedTask(): void {
        if (this.activeTask && this.activeTask.status !== 'running') {
            this.activeTask = null;
        }
    }
}
