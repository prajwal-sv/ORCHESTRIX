import * as assert from 'assert';
import * as fs from 'fs';
import * as path from 'path';

suite('Workflow Panel UI Tests', () => {
    test('workflowPanel.js and progressPanel.js render safely without innerHTML', () => {
        const workflowPath = path.resolve(__dirname, '../../../media/components/workflowPanel.js');
        const progressPath = path.resolve(__dirname, '../../../media/components/progressPanel.js');

        const workflowCode = fs.readFileSync(workflowPath, 'utf8');
        const progressCode = fs.readFileSync(progressPath, 'utf8');

        assert.ok(!workflowCode.includes('innerHTML'));
        assert.ok(!progressCode.includes('innerHTML'));
        assert.ok(workflowCode.includes('workflow.stages'));
        assert.ok(progressCode.includes('Cancel Task'));
    });
});
