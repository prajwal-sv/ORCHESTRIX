import * as assert from 'assert';
import * as fs from 'fs';
import * as path from 'path';

suite('File Change Panel UI Tests', () => {
    test('sidebarProvider.ts validates reviewChange, approveChange, rejectChange, and applyChange', () => {
        const providerPath = path.resolve(__dirname, '../../../src/providers/sidebarProvider.ts');
        const code = fs.readFileSync(providerPath, 'utf8');

        assert.ok(code.includes("'reviewChange'"));
        assert.ok(code.includes("'approveChange'"));
        assert.ok(code.includes("'rejectChange'"));
        assert.ok(code.includes("'applyChange'"));
    });

    test('main.js avoids raw innerHTML when rendering model output', () => {
        const mainPath = path.resolve(__dirname, '../../../media/main.js');
        const code = fs.readFileSync(mainPath, 'utf8');

        assert.ok(!/\.innerHTML\s*=/.test(code));
        assert.ok(code.includes('code-block'));
    });
});
