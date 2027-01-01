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

    test('republishes the active conversation when the chat view becomes visible', async () => {
        let onVisibilityChanged: (() => void) | undefined;
        const posted: Array<Record<string, unknown>> = [];
        const conversation = {
            id: 'conversation-1',
            title: 'Saved chat',
            createdAt: '2027-01-01T00:00:00.000Z',
            updatedAt: '2027-01-01T00:00:00.000Z',
            messages: [{
                id: 'message-1',
                role: 'assistant' as const,
                content: 'Previously saved reply',
                timestamp: '2027-01-01T00:00:00.000Z'
            }]
        };
        const webview = {
            options: {},
            cspSource: 'test',
            asWebviewUri: (uri: vscode.Uri) => uri,
            onDidReceiveMessage: () => ({ dispose: () => undefined }),
            postMessage: async (message: Record<string, unknown>) => {
                posted.push(message);
                return true;
            }
        };
        const view = {
            webview,
            visible: false,
            onDidChangeVisibility: (listener: () => void) => {
                onVisibilityChanged = listener;
                return { dispose: () => undefined };
            },
            onDidDispose: () => ({ dispose: () => undefined })
        };
        const backend = {
            checkHealth: async () => ({
                ollama_connected: true,
                ollama_model: 'qwen2.5-coder:3b',
                registered_agents: 16
            })
        } as unknown as BackendClient;
        const conversations = {
            getActiveConversation: () => conversation,
            getRecentConversations: () => [{
                id: conversation.id,
                title: conversation.title,
                updatedAt: conversation.updatedAt,
                messageCount: conversation.messages.length
            }]
        } as unknown as ConversationService;
        const provider = new SidebarProvider(
            vscode.Uri.file('/extension'),
            backend,
            {} as TaskService,
            {} as AgentService,
            {} as ChatService,
            conversations
        );
        (provider as unknown as { getHtmlForWebview: () => string }).getHtmlForWebview = () => '';

        provider.resolveWebviewView(view as unknown as vscode.WebviewView);
        view.visible = true;
        onVisibilityChanged?.();
        await new Promise((resolve) => setTimeout(resolve, 10));
        provider.dispose();

        const restored = posted.find((message) => message.type === 'conversation');
        assert.ok(restored);
        assert.deepStrictEqual(restored.conversation, conversation);
    });
});
