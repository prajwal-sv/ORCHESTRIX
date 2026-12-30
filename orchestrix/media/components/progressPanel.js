(function (global) {
    function formatElapsed(startedAt, completedAt) {
        if (!startedAt) {
            return '';
        }
        const startMs = Date.parse(startedAt);
        const endMs = completedAt ? Date.parse(completedAt) : Date.now();
        if (Number.isNaN(startMs) || Number.isNaN(endMs) || endMs < startMs) {
            return '';
        }
        const seconds = Math.round((endMs - startMs) / 1000);
        return seconds + 's';
    }

    function createProgressPanel(container, onCancel) {
        let state = null;

        function update(nextState) {
            state = nextState || null;
            render();
        }

        function clear() {
            state = null;
            render();
        }

        function render() {
            if (!container) {
                return;
            }
            container.textContent = '';

            if (!state) {
                return;
            }

            const lines = [];
            if (state.taskId) {
                lines.push('Task: ' + String(state.taskId).slice(0, 8));
            }
            if (state.status) {
                lines.push('Status: ' + state.status);
            }
            if (state.currentAgent) {
                lines.push('Agent: ' + state.currentAgent);
            }
            if (typeof state.completedStages === 'number' && typeof state.totalStages === 'number') {
                lines.push('Stages: ' + state.completedStages + '/' + state.totalStages + ' completed');
            }
            const elapsed = formatElapsed(state.startedAt, state.completedAt);
            if (elapsed) {
                lines.push('Elapsed: ' + elapsed);
            }

            const summary = document.createElement('div');
            summary.className = 'progress-summary';
            summary.textContent = lines.join(' | ');
            container.appendChild(summary);

            if (state.status === 'running' && typeof onCancel === 'function') {
                const cancelBtn = document.createElement('button');
                cancelBtn.type = 'button';
                cancelBtn.className = 'btn-secondary';
                cancelBtn.textContent = 'Cancel Task';
                cancelBtn.addEventListener('click', onCancel);
                container.appendChild(cancelBtn);
            }
        }

        return { update, clear, render };
    }

    global.OrchestrixProgressPanel = { createProgressPanel };
})(window);
