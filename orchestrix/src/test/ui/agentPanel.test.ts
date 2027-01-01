import * as assert from 'assert';
import * as fs from 'fs';
import * as path from 'path';

suite('Agent Panel UI Tests', () => {
    test('agentPanel.js and agentDetailsPanel.js render safely without innerHTML', () => {
        const panelPath = path.resolve(__dirname, '../../../media/components/agentPanel.js');
        const detailsPath = path.resolve(__dirname, '../../../media/components/agentDetailsPanel.js');

        const panelCode = fs.readFileSync(panelPath, 'utf8');
        const detailsCode = fs.readFileSync(detailsPath, 'utf8');

        assert.ok(!panelCode.includes('innerHTML'));
        assert.ok(!detailsCode.includes('innerHTML'));
        assert.ok(panelCode.includes('OrchestrixAgentPanel'));
        assert.ok(detailsCode.includes('OrchestrixAgentDetailsPanel'));
        assert.ok(panelCode.includes('textContent'));
        assert.ok(detailsCode.includes('textContent'));
    });
});
