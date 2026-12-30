
import { randomUUID } from 'crypto';

import { ChatResponse } from '../types/api';
import { ChatService } from './chatService';
import { StorageService, StoredConversationSummary } from './storageService';

export interface ConversationMessage {
    id: string;
    role: 'user' | 'assistant' | 'error';
    content: string;
    timestamp: string;
    taskId?: string | null;
    selectedAgents?: string[];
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
    ) {}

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
        void this.persistSummaries();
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
        conversation.updatedAt = now;

        try {
            const response = await this.chatService.sendMessage(trimmed);
            const taskId = response.parent_task_id ?? response.execution_id;

            conversation.messages.push({
                id: randomUUID(),
                role: 'assistant',
                content: response.final_output || (response.error ?? ''),
                timestamp: new Date().toISOString(),
                taskId,
                selectedAgents: response.selected_agents
            });
            conversation.updatedAt = new Date().toISOString();

            if (taskId) {
                await this.storageService.addRecentTaskId(taskId);
            }
            await this.persistSummaries();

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
            await this.persistSummaries();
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
        void this.persistSummaries();
        return true;
    }

    public deleteConversation(conversationId: string): boolean {
        const deleted = this.conversations.delete(conversationId);
        if (deleted) {
            if (this.activeConversationId === conversationId) {
                this.activeConversationId = null;
            }
            void this.persistSummaries();
        }
        return deleted;
    }

    private async persistSummaries(): Promise<void> {
        const summaries = Array.from(this.conversations.values())
            .sort((a, b) => b.updatedAt.localeCompare(a.updatedAt))
            .map((conv) => ({
                id: conv.id,
                title: conv.title,
                updatedAt: conv.updatedAt,
                messageCount: conv.messages.length
            }));
        await this.storageService.saveRecentConversations(summaries);
    }
}
