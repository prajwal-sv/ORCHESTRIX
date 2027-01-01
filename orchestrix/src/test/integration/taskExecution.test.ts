import * as assert from 'assert';
import { BackendClient } from '../../services/backendClient';
import { TaskService } from '../../services/taskService';
import { sendJson, startMockServer } from '../helpers/testUtilities';

suite('Task Execution Integration Tests', () => {
    test('submits task and retrieves task status from backend', async () => {
        const server = await startMockServer((req, res) => {
            if (req.url === '/chat' && req.method === 'POST') {
                sendJson(res, 200, {
                    success: true,
                    execution_id: 'exec-100',
                    parent_task_id: 'task-100',
                    status: 'completed',
                    selected_agents: ['requirement_analyst', 'backend_developer'],
                    final_output: 'Implemented API',
                    agent_results: [],
                    parsed_outputs: [],
                    workflow_report: null,
                    error: null
                });
                return;
            }
            if (req.url === '/tasks/task-100' && req.method === 'GET') {
                sendJson(res, 200, {
                    task_id: 'task-100',
                    description: 'Build API',
                    status: 'completed',
                    assigned_agent_id: 'backend_developer',
                    result: 'Implemented API',
                    error: null,
                    created_at: new Date().toISOString(),
                    updated_at: new Date().toISOString()
                });
                return;
            }
            sendJson(res, 404, { detail: 'Not found' });
        });

        try {
            const client = new BackendClient(server.url, 5000);
            const taskService = new TaskService(client);

            const result = await taskService.submitTask('Build API');
            assert.strictEqual(result.parent_task_id, 'task-100');

            const status = await taskService.getTaskProgress();
            assert.strictEqual(status?.task_id, 'task-100');
            assert.strictEqual(status?.status, 'completed');
        } finally {
            await server.close();
        }
    });
});
