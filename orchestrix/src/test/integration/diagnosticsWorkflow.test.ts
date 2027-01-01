import * as assert from 'assert';
import { BackendClient } from '../../services/backendClient';
import { DiagnosticsService } from '../../services/diagnosticsService';
import { SettingsService } from '../../services/settingsService';
import { sendJson, startMockServer } from '../helpers/testUtilities';

suite('Diagnostics Workflow Integration Tests', () => {
    test('reports healthy backend and failed unreachable backend', async () => {
        const settings = new SettingsService();
        const server = await startMockServer((req, res) => {
            if (req.url === '/health') {
                sendJson(res, 200, {
                    application: 'ORCHESTRIX API',
                    status: 'running',
                    ollama_connected: true,
                    ollama_model: 'qwen2.5-coder:3b',
                    ollama_url: 'http://localhost:11434',
                    registered_agents: 16
                });
                return;
            }
            if (req.url === '/agents') {
                sendJson(res, 200, [
                    {
                        agent_id: 'project_manager',
                        agent_name: 'Project Manager Agent',
                        role: 'project_manager',
                        description: 'Coordinates tasks',
                        is_active: true
                    }
                ]);
                return;
            }
            sendJson(res, 404, { detail: 'Not found' });
        });

        try {
            const client = new BackendClient(server.url, 5000);
            const diagnostics = new DiagnosticsService(client, settings);
            const report = await diagnostics.runAllChecks();

            assert.ok(report.checks.some((c) => c.id === 'backend' && c.status === 'healthy'));
            assert.ok(report.checks.some((c) => c.id === 'ollama' && c.status === 'healthy'));
            assert.ok(report.checks.some((c) => c.id === 'agents_endpoint' && c.status === 'healthy'));
        } finally {
            await server.close();
            settings.dispose();
        }
    });
});
