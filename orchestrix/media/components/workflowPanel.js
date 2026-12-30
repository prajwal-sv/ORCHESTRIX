(function (global) {
    function createWorkflowPanel(container) {
        let workflow = null;

        function setWorkflow(nextWorkflow) {
            workflow = nextWorkflow || null;
            render();
        }

        function clear() {
            workflow = null;
            render();
        }

        function render() {
            if (!container) {
                return;
            }
            container.textContent = '';

            if (!workflow || !Array.isArray(workflow.stages) || workflow.stages.length === 0) {
                const empty = document.createElement('div');
                empty.className = 'panel-empty';
                empty.textContent = 'No active workflow.';
                container.appendChild(empty);
                return;
            }

            const title = document.createElement('div');
            title.className = 'workflow-title';
            title.textContent = 'Workflow (' + (workflow.status || 'pending') + ')';
            container.appendChild(title);

            workflow.stages.forEach((stage, index) => {
                const row = document.createElement('div');
                row.className = 'workflow-stage status-' + (stage.status || 'pending');

                const label = document.createElement('div');
                label.className = 'stage-label';
                label.textContent =
                    String(index + 1) + '. ' + (stage.agent_id || stage.stage_id) + ' [' + (stage.status || 'pending') + ']';
                row.appendChild(label);

                if (Array.isArray(stage.depends_on) && stage.depends_on.length > 0) {
                    const deps = document.createElement('div');
                    deps.className = 'stage-meta';
                    deps.textContent = 'Depends on: ' + stage.depends_on.join(', ');
                    row.appendChild(deps);
                }

                if (typeof stage.attempts === 'number' && stage.attempts > 1) {
                    const retries = document.createElement('div');
                    retries.className = 'stage-meta';
                    retries.textContent = 'Attempts: ' + stage.attempts;
                    row.appendChild(retries);
                }

                if (stage.error) {
                    const err = document.createElement('div');
                    err.className = 'stage-error';
                    err.textContent = stage.error;
                    row.appendChild(err);
                }

                container.appendChild(row);
            });
        }

        return { setWorkflow, clear, render };
    }

    global.OrchestrixWorkflowPanel = { createWorkflowPanel };
})(window);
