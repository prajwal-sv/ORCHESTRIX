import * as assert from 'assert';
import { BackendClient } from '../../services/backendClient';
import { sendJson, startMockServer } from '../helpers/testUtilities';

suite('BackendClient Unit Tests', () => {
    test('normalizes trailing slashes in base URL', () => {
        const client = new BackendClient('http://127.0.0.1:8000///', 5000);
        assert.strictEqual(client.getBaseUrl(), 'http://127.0.0.1:8000');
    });

    test('performs GET /health and POST /chat against mock server', async () => {
        const seenAuthorization: Array<string | undefined> = [];
        const server = await startMockServer((req, res) => {
            seenAuthorization.push(req.headers.authorization);
            if (req.url === '/health') {
                sendJson(res, 200, {
                    application: 'ORCHESTRIX API',
                    status: 'running',
                    ollama_connected: true,
                    ollama_model: 'qwen2.5-coder:3b',
                    ollama_url: 'http://localhost:11434',
                    registered_agents: 16
                });
                return;
            }
            if (req.url === '/chat') {
                sendJson(res, 200, {
                    success: true,
                    execution_id: 'exec-1',
                    parent_task_id: 'task-1',
                    status: 'completed',
                    selected_agents: ['project_manager'],
                    final_output: 'Hello',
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
            const client = new BackendClient(server.url, 5000, () => 'test-token-value');
            const health = await client.checkHealth();
            assert.strictEqual(health.status, 'running');
            assert.strictEqual(health.registered_agents, 16);

            const chat = await client.sendMessage('Hi');
            assert.strictEqual(chat.execution_id, 'exec-1');
            assert.strictEqual(chat.final_output, 'Hello');
            assert.deepStrictEqual(seenAuthorization, [
                'Bearer test-token-value',
                'Bearer test-token-value'
            ]);
        } finally {
            await server.close();
        }
    });

    test('surfaces HTTP error details and invalid URL errors', async () => {
        const invalidClient = new BackendClient('not-a-valid-url', 1000);
        await assert.rejects(() => invalidClient.checkHealth(), /Invalid backend URL/);

        const server = await startMockServer((_req, res) => {
            sendJson(res, 500, { detail: 'Internal failure' });
        });

        try {
            const client = new BackendClient(server.url, 5000);
            await assert.rejects(() => client.checkHealth(), /Internal failure/);
        } finally {
            await server.close();
        }
    });

    test('handles aborted signal before request starts', async () => {
        const client = new BackendClient('http://127.0.0.1:8000', 1000);
        const controller = new AbortController();
        controller.abort();
        await assert.rejects(
            () => client.sendMessage('hello', '', controller.signal),
            /cancelled/i
        );
    });
});
