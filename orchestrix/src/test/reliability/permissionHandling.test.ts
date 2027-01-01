import * as assert from 'assert';

import { TerminalService } from '../../services/terminalService';

suite('Command approval safeguards', () => {
    test('recognizes destructive commands that must require approval', () => {
        const terminal = new TerminalService();
        try {
            assert.strictEqual(terminal.isPotentiallyDestructive('git reset --hard'), true);
            assert.strictEqual(terminal.isPotentiallyDestructive('npm install'), true);
            assert.strictEqual(terminal.isPotentiallyDestructive('git status'), false);
            assert.strictEqual(terminal.isAllowedCommand('git status'), true);
            assert.strictEqual(terminal.isAllowedCommand('git status && del important.txt'), false);
            assert.strictEqual(terminal.isAllowedCommand('python -c "print(1)"'), false);
            assert.strictEqual(terminal.isAllowedCommand('python.exe -c "print(1)"'), false);
            assert.strictEqual(terminal.isAllowedCommand('cmd.exe /c del important.txt'), false);
            assert.strictEqual(terminal.isAllowedCommand('bash -lc "rm -rf ."'), false);
            assert.strictEqual(terminal.isAllowedCommand('git status\u2028del important.txt'), false);
            assert.strictEqual(terminal.isAllowedCommand('cd ..'), false);
            assert.strictEqual(terminal.isAllowedCommand('npm run test'), true);
            assert.strictEqual(terminal.isAllowedCommand('git status'), true);
            assert.strictEqual(terminal.isAllowedCommand('git status && del important.txt'), false);
            assert.strictEqual(terminal.isAllowedCommand('python -c "print(1)"'), false);
            assert.strictEqual(terminal.isAllowedCommand('npm run test'), true);
        } finally {
            terminal.dispose();
        }
    });
});
