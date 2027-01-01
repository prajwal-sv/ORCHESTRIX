import * as assert from 'assert';
import { BackendClient } from '../../services/backendClient';
import { sendJson, startMockServer } from '../helpers/testUtilities';

suite('File Change Workflow Integration Tests', () => {
    test('lists, approves, and rejects proposed changes against backend', async () => {
        const server = await startMockServer((req, res) => {
            if (req.url === '/changes' && req.method === 'GET') {
                sendJson(res, 200, [
                    {
                        change_id: 'chg-1',
                        file_path: 'src/app.py',
                        description: 'Add helper',
                        status: 'pending_approval',
                        proposed_content: 'def helper(): return 1'
                    }
                ]);
                return;
            }
            if (req.url === '/changes/chg-1/approve' && req.method === 'POST') {
                sendJson(res, 200, {
                    success: true,
                    change_id: 'chg-1',
                    status: 'approved',
                    message: 'File change approved.'
                });
                return;
            }
            if (req.url === '/changes/chg-1/reject' && req.method === 'POST') {
                sendJson(res, 200, {
                    success: true,
                    change_id: 'chg-1',
                    status: 'rejected',
                    message: 'File change rejected.'
                });
                return;
            }
            sendJson(res, 404, { detail: 'Not found' });
        });

        try {
            const client = new BackendClient(server.url, 5000);
            const changes = await client.getChanges();
            assert.strictEqual(changes.length, 1);
            assert.strictEqual(changes[0].status, 'pending_approval');

            const approved = await client.approveChange('chg-1');
            assert.strictEqual(approved.status, 'approved');

            const rejected = await client.rejectChange('chg-1');
            assert.strictEqual(rejected.status, 'rejected');
        } finally {
            await server.close();
        }
    });
});
