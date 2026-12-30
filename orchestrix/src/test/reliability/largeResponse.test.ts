import * as assert from 'assert';

import { BackendClient } from '../../services/backendClient';
import { sendJson, startMockServer } from '../helpers/testUtilities';

suite('Large response handling', () => {
    test('reads a large JSON response without truncating it', async () => {
        const payload = 'x'.repeat(1024 * 1024);
        const server = await startMockServer((_request, response) => {
            sendJson(response, 200, { payload });
        });

        try {
            const result = await new BackendClient(server.url).get<{ payload: string }>('/large');
            assert.strictEqual(result.payload.length, payload.length);
            assert.strictEqual(result.payload, payload);
        } finally {
            await server.close();
        }
    });
});
