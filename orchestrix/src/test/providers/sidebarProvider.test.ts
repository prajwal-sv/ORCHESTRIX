import * as assert from 'assert';
import * as vscode from 'vscode';
import { SidebarProvider } from '../../providers/sidebarProvider';
import { AgentService } from '../../services/agentService';
import { BackendClient } from '../../services/backendClient';
import { ChatService } from '../../services/chatService';
import { ConversationService } from '../../services/conversationService';
import { TaskService } from '../../services/taskService';

suite('SidebarProvider Tests', () => {
    test('exposes expected viewType and disposes cleanly', () => {
        assert.strictEqual(SidebarProvider.viewType, 'orchestrix.chatView');

        const provider = new SidebarProvider(
            vscode.Uri.file(process.cwd()),
            {} as BackendClient,
            {} as TaskService,
            {} as AgentService,
            {} as ChatService,
            {} as ConversationService
        );
        provider.dispose();
        assert.ok(true);
    });
});
