import * as assert from 'assert';

import { TerminalService } from '../../services/terminalService';

suite('Command approval safeguards', () => {
    test('recognizes destructive commands that must require approval', () => {
        const terminal = new TerminalService();
        try {
            assert.strictEqual(terminal.isPotentiallyDestructive('git reset --hard'), true);
            assert.strictEqual(terminal.isPotentiallyDestructive('npm install'), true);
            assert.strictEqual(terminal.isPotentiallyDestructive('git status'), false);
        } finally {
            terminal.dispose();
        }
    });
});
