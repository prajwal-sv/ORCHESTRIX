import * as assert from 'assert';
import { BackendClient } from '../../services/backendClient';
import { ChatService } from '../../services/chatService';
import { ChatResponse } from '../../types/api';

suite('ChatService Unit Tests', () => {
    test('tracks ordered messages, retries last message, and clears conversation', async () => {
        const mockClient = {
            sendMessage: async (msg: string): Promise<ChatResponse> => ({
                success: true,
                execution_id: 'exec-1',
                parent_task_id: 'task-1',
                status: 'completed',
                selected_agents: ['project_manager'],
                final_output: `Reply to: ${msg}`,
                agent_results: [],
                parsed_outputs: [],
                workflow_report: null,
                error: null
            })
        } as unknown as BackendClient;

        const service = new ChatService(mockClient);
        const initialId = service.getConversationId();

        await service.sendMessage('Hello');
        const history = service.getMessages();
        assert.strictEqual(history.length, 2);
        assert.strictEqual(history[0].role, 'user');
        assert.strictEqual(history[1].role, 'assistant');
        assert.strictEqual(history[1].content, 'Reply to: Hello');

        await service.retryLastMessage();
        assert.strictEqual(service.getMessages().length, 4);

        service.clearConversation();
        assert.strictEqual(service.getMessages().length, 0);
        assert.notStrictEqual(service.getConversationId(), initialId);
    });

    test('rejects empty messages and records backend errors', async () => {
        const failingClient = {
            sendMessage: async (): Promise<ChatResponse> => {
                throw new Error('Backend offline');
            }
        } as unknown as BackendClient;

        const service = new ChatService(failingClient);
        await assert.rejects(() => service.sendMessage('   '), /cannot be empty/i);
        await assert.rejects(() => service.retryLastMessage(), /No previous message/i);

        await assert.rejects(() => service.sendMessage('Hi'), /Backend offline/);
        const messages = service.getMessages();
        assert.strictEqual(messages.length, 2);
        assert.strictEqual(messages[1].role, 'error');
    });
});
