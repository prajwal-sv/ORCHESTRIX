import * as assert from 'assert';
import * as vscode from 'vscode';
import { StorageService } from '../../services/storageService';
import { TestMemento } from '../helpers/testUtilities';

suite('StorageService Unit Tests', () => {
    test('stores, retrieves, and clears versioned records', async () => {
        const mockContext = {
            globalState: new TestMemento(),
            workspaceState: new TestMemento()
        } as unknown as vscode.ExtensionContext;

        const service = new StorageService(mockContext);
        await service.saveRecentConversations([
            { id: 'c1', title: 'Test', updatedAt: new Date().toISOString(), messageCount: 2 }
        ]);
        assert.strictEqual(service.getRecentConversations().length, 1);

        await service.addRecentTaskId('t1');
        assert.deepStrictEqual(service.getRecentTaskIds(), ['t1']);

        await service.setLastSelectedAgent('backend_developer');
        assert.strictEqual(service.getLastSelectedAgent(), 'backend_developer');

        await service.setLastOpenedPanel('agents');
        assert.strictEqual(service.getLastOpenedPanel(), 'agents');

        await service.setUiPreferences({ compactMode: true, showAgentIds: false });
        assert.deepStrictEqual(service.getUiPreferences(), {
            compactMode: true,
            showAgentIds: false
        });

        await service.clearConversationHistory();
        assert.strictEqual(service.getRecentConversations().length, 0);
    });
});
