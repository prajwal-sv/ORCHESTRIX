import * as assert from 'assert';
import * as fs from 'fs';
import * as path from 'path';

suite('Chat Interface UI Tests', () => {
    test('index.html has semantic controls, accessibility labels, and strict CSP', () => {
        const htmlPath = path.resolve(__dirname, '../../../media/index.html');
        const html = fs.readFileSync(htmlPath, 'utf8');

        assert.ok(html.includes('Content-Security-Policy'));
        assert.ok(html.includes('id="chatForm"'));
        assert.ok(html.includes('id="userInput"'));
        assert.ok(html.includes('id="sendBtn"'));
        assert.ok(html.includes('id="cancelBtn"'));
        assert.ok(html.includes('aria-label='));
    });

    test('main.js handles userMessage, response, and clear safely', () => {
        const mainPath = path.resolve(__dirname, '../../../media/main.js');
        const code = fs.readFileSync(mainPath, 'utf8');

        assert.ok(!/\.innerHTML\s*=/.test(code));
        assert.ok(code.includes('userMessage'));
        assert.ok(code.includes("'clear'"));
        assert.ok(code.includes('textContent'));
    });
});
