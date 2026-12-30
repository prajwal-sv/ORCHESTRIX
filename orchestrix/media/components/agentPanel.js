(function (global) {
    function createAgentPanel(container) {
        let agents = [];
        const states = new Map(); // agent_id -> { status, task, result }

        function setAgents(nextAgents) {
            agents = Array.isArray(nextAgents) ? nextAgents : [];
            render();
        }

        function setAgentState(agentId, status, task, result) {
            if (!agentId) {
                return;
            }
            states.set(agentId, { status: status || 'idle', task: task || '', result: result || '' });
            render();
        }

        function resetStates() {
            states.clear();
            render();
        }

        function render() {
            if (!container) {
                return;
            }
            container.textContent = '';

            if (agents.length === 0) {
                const empty = document.createElement('div');
                empty.className = 'panel-empty';
                empty.textContent = 'No agent data loaded.';
                container.appendChild(empty);
                return;
            }

            agents.forEach((agent) => {
                const state = states.get(agent.agent_id) || {
                    status: agent.is_active ? 'idle' : 'inactive',
                    task: '',
                    result: ''
                };

                const row = document.createElement('div');
                row.className = 'agent-row status-' + state.status;

                const header = document.createElement('div');
                header.className = 'agent-row-header';

                const name = document.createElement('span');
                name.className = 'agent-name';
                name.textContent = agent.agent_name || agent.agent_id;

                const badge = document.createElement('span');
                badge.className = 'agent-chip';
                badge.textContent = state.status;

                header.appendChild(name);
                header.appendChild(badge);
                row.appendChild(header);

                const role = document.createElement('div');
                role.className = 'agent-role';
                role.textContent = agent.role || agent.agent_id;
                row.appendChild(role);

                if (state.task) {
                    const taskEl = document.createElement('div');
                    taskEl.className = 'agent-task';
                    taskEl.textContent = state.task;
                    row.appendChild(taskEl);
                }

                container.appendChild(row);
            });
        }

        return { setAgents, setAgentState, resetStates, render };
    }

    global.OrchestrixAgentPanel = { createAgentPanel };
})(window);
