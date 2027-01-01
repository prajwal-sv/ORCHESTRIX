import * as assert from 'assert';
import { WorkspaceTreeViewProvider } from '../../providers/treeViewProvider';

suite('WorkspaceTreeViewProvider Tests', () => {
    test('fires onDidChangeTreeData on refresh and disposes cleanly', () => {
        const provider = new WorkspaceTreeViewProvider();
        let fired = false;
        const sub = provider.onDidChangeTreeData(() => {
            fired = true;
        });

        try {
            provider.refresh();
            assert.strictEqual(fired, true);
        } finally {
            sub.dispose();
            provider.dispose();
        }
    });
});
