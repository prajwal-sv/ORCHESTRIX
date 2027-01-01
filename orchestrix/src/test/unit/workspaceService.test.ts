import * as assert from 'assert';
import { BackendClient } from '../../services/backendClient';
import { WorkspaceService } from '../../services/workspaceService';

suite('WorkspaceService Unit Tests', () => {
    test('returns proposed changes from BackendClient', async () => {
        const mockClient = {
            getChanges: async () => [
                {
                    change_id: 'chg-1',
                    file_path: 'app.py',
                    description: 'Add function',
                    status: 'pending_approval',
                    proposed_content: 'def f(): pass'
                }
            ]
        } as unknown as BackendClient;

        const service = new WorkspaceService(mockClient);
        const changes = await service.getProposedChanges();
        assert.strictEqual(changes.length, 1);
        assert.strictEqual(changes[0].change_id, 'chg-1');
    });

    test('throws on invalid changes payload', async () => {
        const mockClient = {
            getChanges: async () => ({ invalid: true })
        } as unknown as BackendClient;

        const service = new WorkspaceService(mockClient);
        await assert.rejects(() => service.getProposedChanges(), /Invalid file changes/i);
    });
});
