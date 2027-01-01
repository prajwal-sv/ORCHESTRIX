import * as assert from 'assert';
import { NavigationService } from '../../services/navigationService';

suite('Diff / Change Review Navigation Tests', () => {
    test('navigates to changes section and rejects invalid sections', async () => {
        const nav = new NavigationService();
        try {
            assert.strictEqual(await nav.navigateTo('changes'), true);
            assert.strictEqual(nav.getActiveSection(), 'changes');
            assert.strictEqual(await nav.navigateTo('non_existent_section'), false);
            assert.strictEqual(nav.getActiveSection(), 'changes');
        } finally {
            nav.dispose();
        }
    });
});
