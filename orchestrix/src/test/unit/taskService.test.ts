import * as assert from 'assert';
import { BackendClient } from '../../services/backendClient';
import { TaskService } from '../../services/taskService';
import { ChatResponse } from '../../types/api';

suite('TaskService Unit Tests', () => {
    test('submits a task, records completed state, and clears it', async () => {
        const mockClient = {
            sendMessage: async (): Promise<ChatResponse> => ({
                success: true,
                execution_id: 'exec-1',
                parent_task_id: 'task-1',
                status: 'completed',
                selected_agents: ['backend_developer'],
                final_output: 'Done',
                agent_results: [],
                parsed_outputs: [],
                workflow_report: null,
                error: null
            })
        } as unknown as BackendClient;

        const service = new TaskService(mockClient);
        const res = await service.submitTask('Build API');
        assert.strictEqual(res.execution_id, 'exec-1');
        assert.strictEqual(service.getActiveTask()?.status, 'completed');
        assert.strictEqual(service.getActiveTask()?.taskId, 'task-1');

        service.clearCompletedTask();
        assert.strictEqual(service.getActiveTask(), null);
    });

    test('rejects empty task message and records backend failures', async () => {
        const failingClient = {
            sendMessage: async (): Promise<ChatResponse> => {
                throw new Error('Backend down');
            }
        } as unknown as BackendClient;

        const service = new TaskService(failingClient);
        await assert.rejects(() => service.submitTask('   '), /cannot be empty/i);
        await assert.rejects(() => service.submitTask('Build API'), /Backend down/);
        assert.strictEqual(service.getActiveTask()?.status, 'failed');
    });
});
