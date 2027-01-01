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

        assert.strictEqual(await service.deleteConversation(conv.id), true);
        assert.strictEqual(service.getConversation(conv.id), null);
    });

    test('restores multiple conversations with IDs, message order, and timestamps after service restart', async () => {
        const { service, storage } = createService();
        const first = service.createConversation('First project chat');
        await service.sendMessage('First question', first.id);
        const second = service.createConversation('Second project chat');
        await service.sendMessage('Second question', second.id);

        const restarted = new ConversationService(new ChatService({
            sendMessage: async (): Promise<ChatResponse> => ({
                success: true,
                execution_id: 'exec-2',
                parent_task_id: 'task-2',
                status: 'completed',
                selected_agents: [],
                final_output: 'Restored test',
                agent_results: [],
                parsed_outputs: [],
                workflow_report: null,
                error: null
            })
        } as unknown as BackendClient), storage);

        assert.strictEqual(restarted.getActiveConversation().id, second.id);
        assert.deepStrictEqual(restarted.getMessages(first.id).map((item) => item.content), [
            'First question', 'Hello back'
        ]);
        assert.deepStrictEqual(restarted.getMessages(second.id).map((item) => item.content), [
            'Second question', 'Hello back'
        ]);
        assert.deepStrictEqual(restarted.getMessages(first.id).map((item) => item.role), ['user', 'assistant']);
        assert.ok(restarted.getMessages(first.id).every((item) => Number.isFinite(Date.parse(item.timestamp))));
    });

    test('persists the six latest workflow summaries and restores stage states after restart', async () => {
        const { service, storage } = createService();
        for (let index = 0; index < 8; index += 1) {
            await service.recordWorkflow({
                workflow_id: `workflow-${index}`,
                request: 'not stored in workflow history',
                status: index === 7 ? 'failed' : 'completed',
                cancelled: false,
                completed_stages: index === 7 ? [] : [`agent-${index}`],
                failed_stages: index === 7 ? ['agent-7'] : [],
                skipped_stages: [],
                cancelled_stages: [],
                started_at: '2027-01-01T00:00:00.000Z',
                completed_at: '2027-01-01T00:00:02.500Z',
                stages: [{
                    stage_id: `stage-${index}`,
                    agent_id: `agent-${index}`,
                    task_description: 'private prompt is excluded',
                    depends_on: [],
                    critical: true,
                    max_retries: 1,
                    attempts: 1,
                    status: index === 7 ? 'failed' : 'completed',
                    output: 'private agent output is excluded',
                    error: index === 7 ? 'stage error' : null,
                    started_at: '2027-01-01T00:00:00.000Z',
                    completed_at: '2027-01-01T00:00:02.500Z'
                }]
            });
        }

        const restarted = new ConversationService(new ChatService({ sendMessage: async () => {
            throw new Error('not called');
        } } as unknown as BackendClient), storage);
        const history = restarted.getWorkflowHistory();

        assert.strictEqual(history.length, 6);
        assert.strictEqual(history[0].id, 'workflow-7');
        assert.strictEqual(history[0].stages[0].agentId, 'agent-7');
        assert.strictEqual(history[0].stages[0].status, 'failed');
        assert.strictEqual(history[0].stages[0].error, 'stage error');
        assert.strictEqual(history[0].startedAt, '2027-01-01T00:00:00.000Z');
        assert.strictEqual(history[0].durationMs, 2500);
        assert.strictEqual(history[0].stages[0].durationMs, 2500);
        assert.strictEqual('request' in history[0], false);
        assert.strictEqual('output' in history[0].stages[0], false);

        await restarted.recordWorkflow({
            workflow_id: 'workflow-cancelled', request: '', status: 'cancelled', cancelled: true,
            completed_stages: [], failed_stages: [], skipped_stages: [], cancelled_stages: ['agent-x'],
            stages: [], started_at: '2027-01-01T00:00:00.000Z', completed_at: '2027-01-01T00:00:01.000Z'
        });
        assert.strictEqual(restarted.getWorkflowHistory()[0].status, 'cancelled');
    });
});
