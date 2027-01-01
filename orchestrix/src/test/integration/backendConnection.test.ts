import * as assert from 'assert';
import { BackendClient } from '../../services/backendClient';
import { sendJson, startMockServer } from '../helpers/testUtilities';

suite('Backend Connection Integration Tests', () => {
    test('checks health, handles temporary failure, and recovers', async () => {
        let healthy = false;
        const server = await startMockServer((req, res) => {
            if (req.url === '/health') {
                if (!healthy) {
                    sendJson(res, 503, { detail: 'Starting up' });
                    return;
                }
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
            sendJson(res, 404, { detail: 'Not found' });
        });

        try {
            const client = new BackendClient(server.url, 5000);
            await assert.rejects(() => client.checkHealth(), /Starting up/);

            healthy = true;
            const health = await client.checkHealth();
            assert.strictEqual(health.status, 'running');
            assert.strictEqual(health.ollama_connected, true);
            assert.strictEqual(health.registered_agents, 16);
        } finally {
            await server.close();
        }
    });
});
