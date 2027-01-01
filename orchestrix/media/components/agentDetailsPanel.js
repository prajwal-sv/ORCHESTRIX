(function (global) {
    function createAgentDetailsPanel(container, options) {
        const callbacks = options || {};
        const title = document.createElement('h3');
        const role = document.createElement('p');
        const description = document.createElement('p');
        const status = document.createElement('p');
        const task = document.createElement('p');
        const result = document.createElement('pre');
        const back = document.createElement('button');
        const openTask = document.createElement('button');

        back.type = 'button';
        back.textContent = 'Back to agents';
        back.addEventListener('click', () => {
            container.classList.add('hidden');
            if (typeof callbacks.onBack === 'function') callbacks.onBack();
        });
        openTask.type = 'button';
        openTask.textContent = 'Open task';
        openTask.classList.add('hidden');
        openTask.addEventListener('click', () => {
            if (openTask.dataset.taskId && typeof callbacks.onOpenTask === 'function') {
                callbacks.onOpenTask(openTask.dataset.taskId);
            }
        });

        container.append(title, role, description, status, task, result, openTask, back);

        function updateTask(execution) {
            const value = execution || {};
            status.textContent = `Status: ${value.status || 'idle'}`;
            task.textContent = value.task ? `Task: ${value.task}` : '';
            result.textContent = value.result || value.error || '';
            if (value.task_id) {
                openTask.dataset.taskId = String(value.task_id);
                openTask.classList.remove('hidden');
            } else {
                delete openTask.dataset.taskId;
                openTask.classList.add('hidden');
            }
        }

        return {
            show(agent, execution) {
                const value = agent || {};
                title.textContent = value.agent_name || value.agent_id || 'Agent details';
                role.textContent = value.role || '';
                description.textContent = value.description || value.purpose || '';
                updateTask(execution);
                container.classList.remove('hidden');
            },
            hide() {
                container.classList.add('hidden');
            },
            updateTask
        };
    }

    global.OrchestrixAgentDetailsPanel = { createAgentDetailsPanel };
})(window);
