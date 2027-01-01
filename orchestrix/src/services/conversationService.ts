
import { randomUUID } from 'crypto';

import { ChatResponse, WorkflowInfo } from '../types/api';
import { ChatService } from './chatService';
import { StorageService, StoredConversation, StoredConversationSummary, StoredWorkflowRun } from './storageService';

export interface ConversationMessage {
    id: string;
    role: 'user' | 'assistant' | 'error';
    content: string;
    timestamp: string;
    taskId?: string | null;
    selectedAgents?: string[];
}

function getDurationMs(startedAt?: string | null, completedAt?: string | null): number | null {
    if (!startedAt || !completedAt) {
        return null;
    }
    const started = Date.parse(startedAt);
    const completed = Date.parse(completedAt);
    return Number.isFinite(started) && Number.isFinite(completed) && completed >= started
        ? completed - started
        : null;
}

export interface Conversation {
    id: string;
    title: string;
    createdAt: string;
    updatedAt: string;
    messages: ConversationMessage[];
}

export class ConversationService {
    private readonly conversations = new Map<string, Conversation>();
    private activeConversationId: string | null = null;

    constructor(
        private readonly chatService: ChatService,
        private readonly storageService: StorageService
    ) {
        for (const saved of storageService.getConversations()) {
            this.conversations.set(saved.id, {
                id: saved.id,
                title: saved.title,
                createdAt: saved.createdAt,
                updatedAt: saved.updatedAt,
                messages: saved.messages
            });
        }
        this.activeConversationId = storageService.getActiveConversationId();
        if (!this.activeConversationId || !this.conversations.has(this.activeConversationId)) {
            this.activeConversationId = this.getRecentConversations()[0]?.id ?? null;
        }
    }

    public createConversation(title: string = 'New Conversation'): Conversation {
        const now = new Date().toISOString();
        const conversation: Conversation = {
            id: randomUUID(),
            title: title.trim() || 'New Conversation',
            createdAt: now,
            updatedAt: now,
            messages: []
        };

        this.conversations.set(conversation.id, conversation);
        this.activeConversationId = conversation.id;
        void this.persistConversations();
        return conversation;
    }

    public getActiveConversation(): Conversation {
        if (this.activeConversationId) {
            const existing = this.conversations.get(this.activeConversationId);
            if (existing) {
                return existing;
            }
        }
        return this.createConversation();
    }

    public getConversation(conversationId: string): Conversation | null {
        return this.conversations.get(conversationId) ?? null;
    }

    public selectConversation(conversationId: string): Conversation | null {
        const conversation = this.conversations.get(conversationId);
        if (!conversation) {
            return null;
        }
        this.activeConversationId = conversationId;
        void this.persistConversations();
        return conversation;
    }

    public getMessages(conversationId: string): ConversationMessage[] {
        const conversation = this.conversations.get(conversationId);
        return conversation ? [...conversation.messages] : [];
    }

    public getRecentConversations(): StoredConversationSummary[] {
        if (this.conversations.size === 0) {
            return this.storageService.getRecentConversations();
        }
        return Array.from(this.conversations.values())
            .sort((a, b) => b.updatedAt.localeCompare(a.updatedAt))
            .map((conv) => ({
                id: conv.id,
                title: conv.title,
                updatedAt: conv.updatedAt,
                messageCount: conv.messages.length
            }));
    }

    public getWorkflowHistory(): StoredWorkflowRun[] {
        return this.storageService.getWorkflowHistory();
    }

    public async recordWorkflow(workflow: WorkflowInfo | null): Promise<void> {
        if (!workflow || !workflow.workflow_id || !['completed', 'failed', 'cancelled'].includes(workflow.status)) {
            return;
        }
        const run: StoredWorkflowRun = {
            id: workflow.workflow_id,
            startedAt: workflow.started_at ?? null,
            completedAt: workflow.completed_at ?? null,
            durationMs: getDurationMs(workflow.started_at, workflow.completed_at),
            status: workflow.status,
            stages: (workflow.stages ?? []).map((stage) => ({
                agentId: stage.agent_id,
                status: stage.status,
                attempts: stage.attempts,
                startedAt: stage.started_at,
                completedAt: stage.completed_at,
                durationMs: getDurationMs(stage.started_at, stage.completed_at),
                error: stage.error ? stage.error.slice(0, 1000) : null
            }))
        };
        try {
            await this.storageService.saveWorkflowRun(run);
        } catch {
            console.warn('ORCHESTRIX could not persist workflow history.');
        }
    }

    public async sendMessage(
        text: string,
        conversationId?: string
    ): Promise<ChatResponse> {
        const trimmed = text.trim();
        if (!trimmed) {
            throw new Error('Message cannot be empty.');
        }

        const conversation = conversationId
            ? this.conversations.get(conversationId) ?? this.createConversation()
            : this.getActiveConversation();

        const now = new Date().toISOString();
        conversation.messages.push({
            id: randomUUID(),
            role: 'user',
            content: trimmed,
            timestamp: now
        });
        if (conversation.title === 'New Conversation') {
            conversation.title = trimmed.replace(/\s+/g, ' ').slice(0, 48) || 'New Conversation';
        }
        conversation.updatedAt = now;

        try {
            const context = conversation.messages.slice(0, -1).slice(-12).map((item) =>
                `${item.role.toUpperCase()}: ${item.content}`
            ).join('\n\n').slice(-8000);
            const responsePromise = this.chatService.sendMessage(trimmed, conversation.id, context);
            await this.persistConversations();
            const response = await responsePromise;
            const taskId = response.parent_task_id ?? response.execution_id;

            conversation.messages.push({
                id: randomUUID(),
                role: response.success ? 'assistant' : 'error',
                content: response.final_output || (response.error ?? ''),
                timestamp: new Date().toISOString(),
                taskId,
                selectedAgents: response.selected_agents
            });
            conversation.updatedAt = new Date().toISOString();

            if (taskId) {
                try {
                    await this.storageService.addRecentTaskId(taskId);
                } catch {
                    console.warn('ORCHESTRIX could not persist recent task history.');
                }
            }
            await this.persistConversations();

            return response;
        } catch (error) {
            const message =
                error instanceof Error ? error.message : 'Failed to send message.';
            conversation.messages.push({
                id: randomUUID(),
                role: 'error',
                content: message,
                timestamp: new Date().toISOString()
            });
            conversation.updatedAt = new Date().toISOString();
            await this.persistConversations();
            throw new Error(message);
        }
    }

    public renameConversation(conversationId: string, newTitle: string): boolean {
        const conversation = this.conversations.get(conversationId);
        if (!conversation || !newTitle.trim()) {
            return false;
        }
        conversation.title = newTitle.trim();
        conversation.updatedAt = new Date().toISOString();
        void this.persistConversations();
        return true;
    }

    public async deleteConversation(conversationId: string): Promise<boolean> {
        const deleted = this.conversations.delete(conversationId);
        if (deleted) {
            if (this.activeConversationId === conversationId) {
                this.activeConversationId = null;
            }
            await this.persistConversations();
        }
        return deleted;
    }

    private async persistConversations(): Promise<void> {
        const items: StoredConversation[] = Array.from(this.conversations.values())
            .sort((a, b) => b.updatedAt.localeCompare(a.updatedAt))
            .map((conv) => ({
                id: conv.id,
                title: conv.title,
                updatedAt: conv.updatedAt,
                createdAt: conv.createdAt,
                messageCount: conv.messages.length,
                messages: conv.messages
            }));
        try {
            await this.storageService.saveConversations(items, this.activeConversationId);
        } catch {
            console.warn('ORCHESTRIX could not persist conversation history.');
        }
    }
}
