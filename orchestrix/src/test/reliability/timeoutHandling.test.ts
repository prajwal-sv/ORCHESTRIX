import * as assert from 'assert';

import { BackendClient } from '../../services/backendClient';
import { sendJson, startMockServer } from '../helpers/testUtilities';

suite('Timeout handling', () => {
    test('rejects a response that exceeds the configured timeout', async () => {
        const server = await startMockServer((_request, response) => {
            setTimeout(() => {
                sendJson(response, 200, { status: 'running', registered_agents: 1 });
            }, 150);
        });

        try {
            await assert.rejects(
                new BackendClient(server.url, 30).get('/slow'),
                /timed out/
            );
        } finally {
            await server.close();
        }
    });
});
