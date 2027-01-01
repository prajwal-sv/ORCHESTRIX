import * as assert from 'assert';
import { AgentService } from '../../services/agentService';
import { BackendClient } from '../../services/backendClient';
import { sendJson, startMockServer } from '../helpers/testUtilities';

suite('Agent Communication Integration Tests', () => {
    test('discovers agents from backend, filters active ones, and tracks current agent', async () => {
        const server = await startMockServer((req, res) => {
            if (req.url === '/agents') {
                sendJson(res, 200, [
                    {
                        agent_id: 'testing_agent',
                        agent_name: 'Testing Agent',
                        role: 'testing',
                        description: 'Writes and runs tests',
                        is_active: true
                    },
                    {
                        agent_id: 'devops_engineer',
                        agent_name: 'DevOps Engineer Agent',
                        role: 'devops_engineer',
                        description: 'Configures CI/CD',
                        is_active: false
                    }
                ]);
                return;
            }
            sendJson(res, 404, { detail: 'Not found' });
        });

        try {
            const client = new BackendClient(server.url, 5000);
            const agentService = new AgentService(client);

            const all = await agentService.getAgents();
            assert.strictEqual(all.length, 2);

            const active = await agentService.getActiveAgents();
            assert.strictEqual(active.length, 1);
            assert.strictEqual(active[0].agent_id, 'testing_agent');

            const testing = await agentService.getAgentById('testing_agent');
            assert.strictEqual(testing?.agent_name, 'Testing Agent');

            agentService.setCurrentAgent('testing_agent');
            assert.strictEqual(agentService.getCurrentAgentId(), 'testing_agent');
        } finally {
            await server.close();
        }
    });
});
