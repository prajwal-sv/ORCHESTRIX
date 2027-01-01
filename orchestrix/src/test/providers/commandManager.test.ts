import * as assert from 'assert';
import { CommandManager } from '../../commands/commandManager';
import { AgentService } from '../../services/agentService';
import { BackendClient } from '../../services/backendClient';
import { TaskService } from '../../services/taskService';

suite('CommandManager Provider Tests', () => {
    test('constructs and disposes cleanly', () => {
        const manager = new CommandManager({
            backendClient: {} as BackendClient,
            taskService: {} as TaskService,
            agentService: {} as AgentService,
            checkHealth: async () => true,
            submitMessage: async () => undefined,
            clearConversation: async () => undefined,
            openChatView: async () => undefined
        });

        manager.dispose();
        assert.ok(true);
    });
});
