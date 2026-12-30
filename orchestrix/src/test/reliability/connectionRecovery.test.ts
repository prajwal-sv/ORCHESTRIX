import * as assert from 'assert';

import { BackendClient } from '../../services/backendClient';
import { sendJson, startMockServer } from '../helpers/testUtilities';

suite('Connection recovery', () => {
    test('recovers after a temporary backend failure', async () => {
        let available = false;
        const server = await startMockServer((_request, response) => {
            if (!available) {
                sendJson(response, 503, { detail: 'Backend is restarting.' });
                return;
            }
            sendJson(response, 200, {
                application: 'ORCHESTRIX API',
                status: 'running',
                ollama_connected: true,
                ollama_model: 'test-model',
                ollama_url: 'http://localhost:11434',
                registered_agents: 1
            });
        });

        try {
            const client = new BackendClient(server.url);
            await assert.rejects(client.checkHealth(), /Backend is restarting/);
            available = true;
            assert.strictEqual((await client.checkHealth()).status, 'running');
        } finally {
            await server.close();
        }
    });
});
