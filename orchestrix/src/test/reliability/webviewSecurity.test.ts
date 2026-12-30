import * as assert from 'assert';
import * as fs from 'fs';
import * as path from 'path';

suite('Webview security', () => {
    test('keeps scripts nonce-based and renders generated content as text', () => {
        const html = fs.readFileSync(path.resolve(__dirname, '../../../media/index.html'), 'utf8');
        const mainScript = fs.readFileSync(path.resolve(__dirname, '../../../media/main.js'), 'utf8');
        const detailsScript = fs.readFileSync(
            path.resolve(__dirname, '../../../media/components/agentDetailsPanel.js'),
            'utf8'
        );

        assert.ok(html.includes("default-src 'none'"));
        assert.ok(html.includes("script-src 'nonce-{{nonce}}'"));
        assert.ok(mainScript.includes('textContent'));
        assert.ok(detailsScript.includes('textContent'));
        assert.ok(!/\.innerHTML\s*=/.test(mainScript));
        assert.ok(!/\.innerHTML\s*=/.test(detailsScript));
    });
});
