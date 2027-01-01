import * as assert from 'assert';
import { SettingsService } from '../../services/settingsService';

suite('SettingsService Unit Tests', () => {
    test('returns valid default configuration values', () => {
        const service = new SettingsService();
        try {
            const all = service.getAllSettings();
            assert.ok(all.backendUrl.startsWith('http'));
            assert.ok(all.ollamaModel.length > 0);
            assert.ok(all.requestTimeoutMs >= 5000);
            assert.ok(all.maxTaskExecutionMs >= 10000);
            assert.strictEqual(typeof all.autoApproveChanges, 'boolean');
            assert.ok(['debug', 'info', 'warn', 'error'].includes(all.logLevel));
        } finally {
            service.dispose();
        }
    });
});
