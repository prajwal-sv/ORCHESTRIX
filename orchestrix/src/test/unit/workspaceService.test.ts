import * as assert from 'assert';
import * as fs from 'fs';
import * as os from 'os';
import * as path from 'path';
import { BackendClient } from '../../services/backendClient';
import { resolveWorkspaceFile, WorkspaceService } from '../../services/workspaceService';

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

    test('resolves only regular, unprotected files within the workspace', () => {
        const root = fs.mkdtempSync(path.join(os.tmpdir(), 'orchestrix-workspace-'));
        try {
            fs.writeFileSync(path.join(root, 'main.py'), 'print(1)', 'utf8');
            const details = resolveWorkspaceFile(root, 'main.py');
            assert.strictEqual(details.relativePath, 'main.py');
            assert.strictEqual(details.extension, '.py');
            assert.throws(() => resolveWorkspaceFile(root, '../outside.py'), /outside the current workspace/i);
            assert.throws(() => resolveWorkspaceFile(root, '.ENV.production'), /does not exist|protected/i);
        } finally {
            fs.rmSync(root, { recursive: true, force: true });
        }
    });
});
