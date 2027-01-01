import * as assert from 'assert';
import { AgentService } from '../../services/agentService';
import { BackendClient } from '../../services/backendClient';
import { AgentInfo } from '../../types/api';

suite('AgentService Unit Tests', () => {
    const sampleAgents: AgentInfo[] = [
        {
            agent_id: 'backend_developer',
            agent_name: 'Backend Developer Agent',
            role: 'backend_developer',
            description: 'Builds backend services and APIs',
            is_active: true
        },
        {
            agent_id: 'devops_engineer',
            agent_name: 'DevOps Engineer Agent',
            role: 'devops_engineer',
            description: 'Manages deployments',
            is_active: false
        }
    ];

    test('retrieves agents, caches results, and deduplicates in-flight loads', async () => {
        let calls = 0;
        const mockClient = {
            getAgents: async (): Promise<AgentInfo[]> => {
                calls += 1;
                return sampleAgents;
            }
        } as unknown as BackendClient;

        const service = new AgentService(mockClient);
        const [first, second] = await Promise.all([
            service.getAgents(),
            service.getAgents()
        ]);
        assert.strictEqual(calls, 1);
        assert.strictEqual(first.length, 2);
        assert.strictEqual(second.length, 2);

        const cached = await service.getAgents();
        assert.strictEqual(calls, 1);
        assert.strictEqual(cached.length, 2);
        assert.strictEqual(service.getCachedAgentCount(), 2);

        await service.refreshAgents();
        assert.strictEqual(calls, 2);
    });

    test('filters active/inactive agents and looks up by ID', async () => {
        const mockClient = {
            getAgents: async (): Promise<AgentInfo[]> => sampleAgents
        } as unknown as BackendClient;

        const service = new AgentService(mockClient);
        assert.strictEqual((await service.getActiveAgents()).length, 1);
        assert.strictEqual((await service.getInactiveAgents()).length, 1);
        assert.strictEqual(await service.isAgentActive('backend_developer'), true);
        assert.strictEqual(await service.isAgentActive('devops_engineer'), false);
        assert.strictEqual(await service.isAgentActive('missing'), false);
        assert.strictEqual((await service.getAgentById('backend_developer'))?.agent_name, 'Backend Developer Agent');
        assert.strictEqual(await service.getAgentById('missing'), null);
    });

    test('tracks current agent and clears cache', () => {
        const service = new AgentService({} as BackendClient);
        service.setCurrentAgent('backend_developer');
        assert.strictEqual(service.getCurrentAgentId(), 'backend_developer');

        service.clearCache();
        assert.strictEqual(service.getCurrentAgentId(), null);
        assert.strictEqual(service.getCachedAgentCount(), 0);
    });

    test('propagates backend errors', async () => {
        const mockClient = {
            getAgents: async (): Promise<AgentInfo[]> => {
                throw new Error('Backend unavailable');
            }
        } as unknown as BackendClient;

        const service = new AgentService(mockClient);
        await assert.rejects(() => service.getAgents(), /Backend unavailable/);
    });
});
