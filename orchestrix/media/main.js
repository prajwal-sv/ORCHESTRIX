(function () {
    const vscode = acquireVsCodeApi();

    const form = document.getElementById('chatForm');
    const input = document.getElementById('userInput');
    const messagesEl = document.getElementById('messages');
    const sendBtn = document.getElementById('sendBtn');
    const cancelBtn = document.getElementById('cancelBtn');
    const refreshBtn = document.getElementById('refreshBtn');
    const agentsBtn = document.getElementById('agentsBtn');
    const clearBtn = document.getElementById('clearBtn');
    const connBadge = document.getElementById('connBadge');
    const statusBar = document.getElementById('statusBar');
    const progressText = document.getElementById('progressText');
    const loadingSpinner = document.getElementById('loadingSpinner');
    const errorBanner = document.getElementById('errorBanner');
    const agentActivity = document.getElementById('agentActivity');
    const agentChips = document.getElementById('agentChips');
    const agentDetails = document.getElementById('agentDetails');

    let isRunning = false;
    let currentRequestText = '';
    let selectedAgentIds = [];
    const agentCatalog = new Map();
    const agentRuns = new Map();

    const detailsPanel = window.OrchestrixAgentDetailsPanel.createAgentDetailsPanel(
        agentDetails,
        {
            onBack: () => {
                detailsPanel.hide();
                agentActivity.classList.remove('hidden');
            },
            onOpenTask: (taskId) => vscode.postMessage({ type: 'openTask', taskId })
        }
    );

    function showError(text) {
        if (!text) {
            errorBanner.textContent = '';
            errorBanner.classList.add('hidden');
            return;
        }
        errorBanner.textContent = text;
        errorBanner.classList.remove('hidden');
    }

    function setRunning(running, statusText) {
        isRunning = running;
        sendBtn.disabled = running;
        cancelBtn.disabled = !running;
        loadingSpinner.classList.toggle('hidden', !running);
        if (typeof statusText === 'string') {
            progressText.textContent = statusText;
        }
    }

    function renderAgentChips(agentIds) {
        agentChips.textContent = '';
        if (!Array.isArray(agentIds) || agentIds.length === 0) {
            agentActivity.classList.add('hidden');
            return;
        }

        agentIds.forEach((entry) => {
            const id = typeof entry === 'string' ? entry : entry.agent_id;
            const agent = agentCatalog.get(id) || (typeof entry === 'object' ? entry : null);
            if (!id) {
                return;
            }
            const chip = document.createElement('button');
            chip.type = 'button';
            chip.className = 'agent-chip';
            chip.textContent = agent ? (agent.agent_name || id) : String(id);
            chip.setAttribute('aria-label', `View details for ${chip.textContent}`);
            chip.addEventListener('click', () => showAgentDetails(id));
            agentChips.appendChild(chip);
        });
        agentActivity.classList.remove('hidden');
    }

    function showAgentDetails(agentId) {
        const agent = agentCatalog.get(agentId);
        if (!agent) {
            return;
        }
        const run = agentRuns.get(agentId);
        const execution = run || (
            isRunning && selectedAgentIds.includes(agentId)
                ? { status: 'Waiting for workflow result', task: currentRequestText }
                : null
        );
        agentActivity.classList.add('hidden');
        detailsPanel.show(agent, execution);
    }

    // Safely render plain text and fenced code blocks without innerHTML.
    function appendSafeBody(container, text) {
        const str = String(text || '');
        const fenceRegex = /```([a-zA-Z0-9_+-]*)\r?\n([\s\S]*?)```/g;
        let lastIndex = 0;
        let match;

        while ((match = fenceRegex.exec(str)) !== null) {
            if (match.index > lastIndex) {
                const textPart = document.createElement('div');
                textPart.className = 'message-body';
                textPart.textContent = str.slice(lastIndex, match.index);
                container.appendChild(textPart);
            }

            const pre = document.createElement('pre');
            pre.className = 'code-block';
            const code = document.createElement('code');
            code.textContent = match[2];
            pre.appendChild(code);
            container.appendChild(pre);

            lastIndex = fenceRegex.lastIndex;
        }

        if (lastIndex < str.length) {
            const tail = document.createElement('div');
            tail.className = 'message-body';
            tail.textContent = str.slice(lastIndex);
            container.appendChild(tail);
        }
    }

    function addMessage(sender, text, kind, meta) {
        const article = document.createElement('article');
        article.className = 'message ' + kind;

        const label = document.createElement('div');
        label.className = 'message-label';
        label.textContent = sender;
        article.appendChild(label);

        if (kind === 'assistant') {
            appendSafeBody(article, text);
        } else {
            const body = document.createElement('div');
            body.className = 'message-body';
            body.textContent = String(text || '');
            article.appendChild(body);
        }

        if (meta) {
            const metaEl = document.createElement('div');
            metaEl.className = 'message-meta';
            metaEl.textContent = meta;
            article.appendChild(metaEl);
        }

        messagesEl.appendChild(article);
        messagesEl.scrollTop = messagesEl.scrollHeight;
    }

    function clearMessages() {
        messagesEl.textContent = '';
        renderAgentChips([]);
        showError('');
        addMessage('ORCHESTRIX', 'Conversation cleared. How can I help?', 'assistant');
    }

    form.addEventListener('submit', (event) => {
        event.preventDefault();
        if (isRunning) {
            return;
        }

        const text = input.value.trim();
        if (!text) {
            showError('Please enter a message before sending.');
            return;
        }

        showError('');
        addMessage('You', text, 'user');
        vscode.postMessage({ type: 'userMessage', text });
        input.value = '';
    });

    input.addEventListener('keydown', (event) => {
        if (event.key === 'Enter' && (event.ctrlKey || event.metaKey)) {
            event.preventDefault();
            form.requestSubmit();
        }
    });

    cancelBtn.addEventListener('click', () => {
        vscode.postMessage({ type: 'cancelTask' });
    });

    refreshBtn.addEventListener('click', () => {
        vscode.postMessage({ type: 'checkHealth' });
    });

    agentsBtn.addEventListener('click', () => {
        vscode.postMessage({ type: 'refreshAgents' });
    });

    clearBtn.addEventListener('click', () => {
        vscode.postMessage({ type: 'clearConversation' });
    });

    window.addEventListener('message', (event) => {
        const message = event.data;
        if (!message || typeof message.type !== 'string') {
            return;
        }

        switch (message.type) {
            case 'health':
                connBadge.textContent = message.connected ? 'Online' : 'Offline';
                connBadge.className = message.connected ? 'conn-badge' : 'conn-badge offline';
                statusBar.textContent = message.statusText || '';
                if (message.connected) {
                    showError('');
                }
                break;

            case 'taskState':
                setRunning(message.state === 'running', message.statusText || '');
                if (typeof message.requestText === 'string') {
                    currentRequestText = message.requestText;
                }
                if (Array.isArray(message.selectedAgents)) {
                    selectedAgentIds = message.selectedAgents;
                    renderAgentChips(message.selectedAgents);
                }
                break;

            case 'response': {
                if (Array.isArray(message.agentResults)) {
                    message.agentResults.forEach((result) => {
                        if (result && typeof result.agent_id === 'string') {
                            agentRuns.set(result.agent_id, {
                                status: result.status,
                                task_id: result.task_id,
                                task: currentRequestText,
                                result: result.result,
                                error: result.error
                            });
                        }
                    });
                }
                const agents =
                    Array.isArray(message.selectedAgents) && message.selectedAgents.length > 0
                        ? 'Agents: ' + message.selectedAgents.join(' → ')
                        : '';
                const taskInfo = message.taskId
                    ? (agents ? ' | ' : '') + 'Task: ' + String(message.taskId).slice(0, 8)
                    : '';
                addMessage('ORCHESTRIX', message.text, 'assistant', agents + taskInfo);
                break;
            }

            case 'agents':
                if (Array.isArray(message.agents)) {
                    agentCatalog.clear();
                    message.agents.forEach((agent) => {
                        if (agent && typeof agent.agent_id === 'string') {
                            agentCatalog.set(agent.agent_id, agent);
                        }
                    });
                    const names = message.agents
                        .filter((agent) => agent && agent.is_active)
                        .map((agent) => agent.agent_id);
                    renderAgentChips(names);
                    statusBar.textContent = `Loaded ${message.agents.length} agents (${names.length} active)`;
                }
                break;

            case 'taskDetails':
                if (message.task && typeof message.task === 'object') {
                    detailsPanel.updateTask(message.task);
                }
                break;

            case 'error':
                showError(message.text || 'An unexpected error occurred.');
                addMessage('Error', message.text || 'An unexpected error occurred.', 'error');
                break;

            case 'clear':
                clearMessages();
                break;
        }
    });

    vscode.postMessage({ type: 'ready' });
})();
