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

    test('keeps conversation storage isolated between workspace states', async () => {
        const firstContext = {
            globalState: new TestMemento(),
            workspaceState: new TestMemento()
        } as unknown as vscode.ExtensionContext;
        const secondContext = {
            globalState: new TestMemento(),
            workspaceState: new TestMemento()
        } as unknown as vscode.ExtensionContext;
        const first = new StorageService(firstContext);
        const second = new StorageService(secondContext);

        await first.saveConversations([{
            id: 'workspace-a-chat', title: 'Workspace A', updatedAt: '2027-01-01T00:00:00.000Z',
            messageCount: 1, createdAt: '2027-01-01T00:00:00.000Z',
            messages: [{ id: 'm1', role: 'user', content: 'private', timestamp: '2027-01-01T00:00:00.000Z' }]
        }], 'workspace-a-chat');
        await first.saveWorkflowRun({
            id: 'workspace-a-run',
            startedAt: '2027-01-01T00:00:00.000Z',
            completedAt: '2027-01-01T00:00:02.000Z',
            durationMs: 2000,
            status: 'completed',
            stages: [{
                agentId: 'backend_developer', status: 'completed', attempts: 1,
                startedAt: '2027-01-01T00:00:00.000Z', completedAt: '2027-01-01T00:00:02.000Z',
                durationMs: 2000, error: null
            }]
        });

        assert.strictEqual(first.getConversations().length, 1);
        assert.strictEqual(second.getConversations().length, 0);
        assert.strictEqual(second.getActiveConversationId(), null);
        assert.strictEqual(first.getWorkflowHistory().length, 1);
        assert.strictEqual(second.getWorkflowHistory().length, 0);
    });

    test('ignores malformed conversation records safely', async () => {
        const workspaceState = new TestMemento();
        const context = {
            globalState: new TestMemento(),
            workspaceState
        } as unknown as vscode.ExtensionContext;
        await workspaceState.update('orchestrix.conversations', {
            version: 1,
            updatedAt: '2027-01-01T00:00:00.000Z',
            data: [{ id: 'broken', title: 7, messages: { bad: true } }]
        });
        const service = new StorageService(context);

        assert.deepStrictEqual(service.getConversations(), []);
        assert.deepStrictEqual(service.getRecentConversations(), []);
        assert.strictEqual(service.getActiveConversationId(), null);
    });
});
