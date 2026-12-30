
import { BackendClient } from './backendClient';

export type OrchestrixEventType =
    | 'task_started'
    | 'task_status_updated'
    | 'task_completed'
    | 'task_failed'
    | 'agent_started'
    | 'agent_completed'
    | 'agent_failed'
    | 'workflow_stage_updated'
    | 'file_change_updated'
    | 'connection_lost';

export interface OrchestrixEvent {
    id: string;
    type: OrchestrixEventType;
    timestamp: string;
    taskId?: string;
    agentId?: string;
    stageId?: string;
    status?: string;
    message?: string;
    data?: Record<string, unknown>;
}

export type EventListener = (event: OrchestrixEvent) => void;

export class EventService {
    private readonly listeners = new Set<EventListener>();
    private readonly processedIds = new Set<string>();
    private readonly eventHistory: OrchestrixEvent[] = [];
    private pollTimer: ReturnType<typeof setInterval> | null = null;
    private activeTaskId: string | null = null;
    private lastTaskStatus: string | null = null;
    private isPolling = false;

    constructor(private readonly backendClient: BackendClient) {}

    public subscribe(listener: EventListener): () => void {
        this.listeners.add(listener);
        return () => {
            this.listeners.delete(listener);
        };
    }

    public getHistory(): OrchestrixEvent[] {
        return [...this.eventHistory];
    }

    public emit(event: OrchestrixEvent): boolean {
        if (this.processedIds.has(event.id)) {
            return false;
        }

        this.processedIds.add(event.id);
        this.eventHistory.push(event);

        for (const listener of this.listeners) {
            try {
                listener(event);
            } catch {
                // Keep distributing to other listeners even if one fails.
            }
        }
        return true;
    }

    public startPolling(taskId: string, intervalMs: number = 2000): void {
        this.stopPolling();
        this.activeTaskId = taskId;
        this.lastTaskStatus = null;

        this.pollTimer = setInterval(() => {
            void this.pollOnce();
        }, Math.max(500, intervalMs));

        void this.pollOnce();
    }

    public stopPolling(): void {
        if (this.pollTimer !== null) {
            clearInterval(this.pollTimer);
            this.pollTimer = null;
        }
        this.activeTaskId = null;
        this.lastTaskStatus = null;
    }

    public clear(): void {
        this.stopPolling();
        this.processedIds.clear();
        this.eventHistory.length = 0;
    }

    private async pollOnce(): Promise<void> {
        if (this.isPolling || !this.activeTaskId) {
            return;
        }

        this.isPolling = true;
        const taskId = this.activeTaskId;

        try {
            const task = await this.backendClient.getTaskStatus(taskId);
            const statusKey = `${task.task_id}:${task.status}:${task.updated_at}`;

            if (statusKey !== this.lastTaskStatus) {
                this.lastTaskStatus = statusKey;

                let eventType: OrchestrixEventType = 'task_status_updated';
                if (task.status === 'completed') {
                    eventType = 'task_completed';
                } else if (task.status === 'failed') {
                    eventType = 'task_failed';
                }

                this.emit({
                    id: statusKey,
                    type: eventType,
                    timestamp: task.updated_at || new Date().toISOString(),
                    taskId: task.task_id,
                    agentId: task.assigned_agent_id ?? undefined,
                    status: task.status,
                    message: task.error ?? task.description
                });

                if (
                    task.status === 'completed' ||
                    task.status === 'failed' ||
                    task.status === 'cancelled'
                ) {
                    this.stopPolling();
                }
            }
        } catch (error) {
            const message =
                error instanceof Error ? error.message : 'Lost connection to backend.';
            this.emit({
                id: `connection_lost:${taskId}:${Date.now()}`,
                type: 'connection_lost',
                timestamp: new Date().toISOString(),
                taskId,
                message
            });
        } finally {
            this.isPolling = false;
        }
    }

    public dispose(): void {
        this.stopPolling();
        this.listeners.clear();
        this.processedIds.clear();
        this.eventHistory.length = 0;
    }
}
