import * as assert from 'assert';
import * as vscode from 'vscode';
import { BackendClient } from '../../services/backendClient';
import { ChatService } from '../../services/chatService';
import { ConversationService } from '../../services/conversationService';
import { StorageService } from '../../services/storageService';
import { ChatResponse } from '../../types/api';
import { TestMemento } from '../helpers/testUtilities';

suite('ConversationService Unit Tests', () => {
    function createService(): { service: ConversationService; storage: StorageService } {
        const mockContext = {
            globalState: new TestMemento(),
            workspaceState: new TestMemento()
        } as unknown as vscode.ExtensionContext;

        const mockClient = {
            sendMessage: async (): Promise<ChatResponse> => ({
                success: true,
                execution_id: 'exec-1',
                parent_task_id: 'task-1',
                status: 'completed',
                selected_agents: ['backend_developer'],
                final_output: 'Hello back',
                agent_results: [],
                parsed_outputs: [],
                workflow_report: null,
                error: null
            })
        } as unknown as BackendClient;

        const storage = new StorageService(mockContext);
        const chat = new ChatService(mockClient);
        return { service: new ConversationService(chat, storage), storage };
    }

    test('creates, renames, sends messages, and deletes conversations', async () => {
        const { service, storage } = createService();

        const conv = service.createConversation('API Design');
        assert.strictEqual(service.renameConversation(conv.id, 'FastAPI Design'), true);
        assert.strictEqual(service.getConversation(conv.id)?.title, 'FastAPI Design');

        await service.sendMessage('Create endpoints', conv.id);
        assert.strictEqual(service.getMessages(conv.id).length, 2);
        assert.ok(storage.getRecentTaskIds().includes('task-1'));
        assert.strictEqual(service.getRecentConversations().length, 1);

        assert.strictEqual(service.deleteConversation(conv.id), true);
        assert.strictEqual(service.getConversation(conv.id), null);
    });
});
