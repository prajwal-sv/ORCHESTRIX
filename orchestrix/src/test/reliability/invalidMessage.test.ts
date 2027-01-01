import * as assert from 'assert';

import { isValidIncomingMessage } from '../../providers/sidebarProvider';

suite('Invalid webview messages', () => {
    test('rejects untrusted payloads and accepts a valid task request', () => {
        assert.strictEqual(isValidIncomingMessage({ type: 'userMessage', text: { value: 'x' } }), false);
        assert.strictEqual(isValidIncomingMessage({ type: 'openTask', taskId: '../outside' }), false);
        assert.strictEqual(isValidIncomingMessage({ type: 'openTask', taskId: 'task-1' }), true);
        assert.strictEqual(isValidIncomingMessage({ type: 'copyCode', text: 'print(1)' }), true);
        assert.strictEqual(isValidIncomingMessage({ type: 'deleteConversation', conversationId: 'chat-1' }), true);
        assert.strictEqual(isValidIncomingMessage({ type: 'deleteConversation', conversationId: { id: 'chat-1' } }), false);
        assert.strictEqual(isValidIncomingMessage({ type: 'copyCode', text: 'x'.repeat(100001) }), false);
        assert.strictEqual(isValidIncomingMessage({ type: 'executeCommand', command: 'x' }), false);
    });
});
