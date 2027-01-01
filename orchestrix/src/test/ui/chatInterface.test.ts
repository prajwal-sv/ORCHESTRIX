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

    test('renders common Markdown and adds a copy action to fenced code', () => {
        const mainPath = path.resolve(__dirname, '../../../media/main.js');
        const stylesPath = path.resolve(__dirname, '../../../media/styles.css');
        const code = fs.readFileSync(mainPath, 'utf8');
        const styles = fs.readFileSync(stylesPath, 'utf8');

        assert.ok(code.includes('appendInlineMarkdown'));
        assert.ok(code.includes("document.createElement('strong')"));
        assert.ok(code.includes('const headingMatch = line.match'));
        assert.ok(code.includes("type: 'copyCode'"));
        assert.ok(styles.includes('.code-copy-button'));
        assert.ok(!/\.innerHTML\s*=/.test(code));
    });

    test('shows workflow progress and recent run history with file proposal previews', () => {
        const htmlPath = path.resolve(__dirname, '../../../media/index.html');
        const mainPath = path.resolve(__dirname, '../../../media/main.js');
        const stylesPath = path.resolve(__dirname, '../../../media/styles.css');
        const html = fs.readFileSync(htmlPath, 'utf8');
        const code = fs.readFileSync(mainPath, 'utf8');
        const styles = fs.readFileSync(stylesPath, 'utf8');

        assert.ok(html.includes('id="workflowHistory"'));
        assert.ok(code.includes('completed_stages'));
        assert.ok(code.includes('recentWorkflows.splice(6)'));
        assert.ok(code.includes('Preview proposed content'));
        assert.ok(code.includes('Approve proposal'));
        assert.ok(styles.includes('.workflow-history-item'));
    });
});
