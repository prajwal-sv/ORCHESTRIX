import * as assert from 'assert';
import * as vscode from 'vscode';
import { BackendClient } from '../../services/backendClient';
import { ChatService } from '../../services/chatService';
import { ConversationService } from '../../services/conversationService';
import { StorageService } from '../../services/storageService';
import { readJsonBody, sendJson, startMockServer, TestMemento } from '../helpers/testUtilities';

suite('Conversation Workflow Integration Tests', () => {
    test('creates conversation, sends message to backend, and persists task ID', async () => {
        const server = await startMockServer(async (req, res) => {
            if (req.url === '/chat' && req.method === 'POST') {
                const body = (await readJsonBody(req)) as { message: string };
                sendJson(res, 200, {
                    success: true,
                    execution_id: 'exec-42',
                    parent_task_id: 'task-42',
                    status: 'completed',
                    selected_agents: ['project_manager'],
                    final_output: `Planned: ${body.message}`,
                    agent_results: [],
                    parsed_outputs: [],
                    workflow_report: null,
                    error: null
                });
                return;
            }
            sendJson(res, 404, { detail: 'Not found' });
        });

        try {
            const ctx = {
                globalState: new TestMemento(),
                workspaceState: new TestMemento()
            } as unknown as vscode.ExtensionContext;

            const client = new BackendClient(server.url, 5000);
            const storage = new StorageService(ctx);
            const convService = new ConversationService(new ChatService(client), storage);

            const conv = convService.createConversation('Sprint Plan');
            const res = await convService.sendMessage('Plan project', conv.id);

            assert.strictEqual(res.final_output, 'Planned: Plan project');
            assert.strictEqual(convService.getMessages(conv.id).length, 2);
            assert.ok(storage.getRecentTaskIds().includes('task-42'));
            assert.strictEqual(storage.getRecentConversations().length, 1);
        } finally {
            await server.close();
        }
    });
});
