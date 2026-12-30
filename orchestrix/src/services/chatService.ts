
import { randomUUID } from 'crypto';

import { ChatResponse } from '../types/api';
import { BackendClient } from './backendClient';

export interface ChatMessageEntry {
    id: string;
    role: 'user' | 'assistant' | 'error';
    content: string;
    timestamp: string;
    selectedAgents?: string[];
    taskId?: string | null;
}

export class ChatService {
    private conversationId: string = randomUUID();
    private messages: ChatMessageEntry[] = [];
    private isSending = false;
    private abortController: AbortController | null = null;
    private lastUserMessage: string | null = null;
    private activeExecutionId: string | null = null;

    constructor(private readonly backendClient: BackendClient) {}

    public getConversationId(): string {
        return this.conversationId;
    }

    public getMessages(): ChatMessageEntry[] {
        return [...this.messages];
    }

    public isBusy(): boolean {
        return this.isSending;
    }

    public getActiveExecutionId(): string | null {
        return this.activeExecutionId;
    }

    public async sendMessage(
        rawText: string,
        conversationId?: string,
        conversationContext: string = ''
    ): Promise<ChatResponse> {
        const text = rawText.trim();
        if (!text) {
            throw new Error('Message cannot be empty.');
        }

        if (this.isSending) {
            throw new Error('A message is already being processed. Please wait or cancel it.');
        }

        if (conversationId) {
            this.conversationId = conversationId;
        }
        this.isSending = true;
        this.lastUserMessage = text;
        this.abortController = new AbortController();
        this.activeExecutionId = randomUUID();

        this.messages.push({
            id: randomUUID(),
            role: 'user',
            content: text,
            timestamp: new Date().toISOString()
        });

        try {
            const response = await this.backendClient.sendMessage(
                text,
                conversationContext,
                this.abortController.signal,
                conversationId,
                this.activeExecutionId
            );

            this.messages.push({
                id: randomUUID(),
                role: 'assistant',
                content: response.final_output || (response.error ?? ''),
                timestamp: new Date().toISOString(),
                selectedAgents: response.selected_agents,
                taskId: response.parent_task_id ?? response.execution_id
            });

            return response;
        } catch (error) {
            const message =
                error instanceof Error ? error.message : 'Failed to communicate with backend.';

            this.messages.push({
                id: randomUUID(),
                role: 'error',
                content: message,
                timestamp: new Date().toISOString()
            });

            throw new Error(message);
        } finally {
            this.isSending = false;
            this.abortController = null;
            this.activeExecutionId = null;
        }
    }

    public async retryLastMessage(): Promise<ChatResponse> {
        if (!this.lastUserMessage) {
            throw new Error('No previous message to retry.');
        }
        return this.sendMessage(this.lastUserMessage);
    }

    public cancelActiveRequest(): boolean {
        if (!this.isSending || !this.abortController) {
            return false;
        }
        const executionId = this.activeExecutionId;
        if (executionId) {
            void this.backendClient.cancelExecution(executionId).catch(() => undefined);
        }
        this.abortController.abort();
        return true;
    }

    public clearConversation(): void {
        this.cancelActiveRequest();
        this.conversationId = randomUUID();
        this.messages = [];
        this.lastUserMessage = null;
    }
}
