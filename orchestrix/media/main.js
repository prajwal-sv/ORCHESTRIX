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
    const changesBtn = document.getElementById('changesBtn');
    const conversationSelect = document.getElementById('conversationSelect');
    const deleteConversationBtn = document.getElementById('deleteConversationBtn');
    const workflowPanel = document.getElementById('workflowPanel');
    const workflowHistory = document.getElementById('workflowHistory');
    const workflowHistoryItems = document.getElementById('workflowHistoryItems');
    const changesPanel = document.getElementById('changesPanel');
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
    const recentWorkflows = [];

    function restoreWorkflowHistory(items) {
        recentWorkflows.length = 0;
        if (Array.isArray(items)) {
            items.slice(0, 6).forEach((item) => {
                if (item && typeof item === 'object' && Array.isArray(item.stages)) {
                    recentWorkflows.push(item);
                }
            });
        }
        workflowHistoryItems.textContent = '';
        recentWorkflows.forEach((item) => {
            const entry = document.createElement('button');
            entry.type = 'button';
            entry.className = 'workflow-history-item';
            const count = item.stages.length;
            const done = Array.isArray(item.completed_stages) ? item.completed_stages.length : 0;
            const date = new Date(item.completed_at || item.started_at || Date.now());
            const elapsed = typeof item.duration_ms === 'number' ? ` · ${Math.round(item.duration_ms / 1000)}s` : '';
            entry.textContent = `${item.status} · ${done}/${count} agents${elapsed} · ${Number.isNaN(date.getTime()) ? '' : date.toLocaleTimeString()}`;
            entry.addEventListener('click', () => renderWorkflow(item, false));
            workflowHistoryItems.appendChild(entry);
        });
        workflowHistory.classList.toggle('hidden', recentWorkflows.length === 0);
    }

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

    function appendInlineMarkdown(container, text) {
        const tokenPattern = /(\*\*([^*]+)\*\*|__([^_]+)__|`([^`]+)`)/g;
        let lastIndex = 0;
        let match;

        while ((match = tokenPattern.exec(text)) !== null) {
            if (match.index > lastIndex) {
                container.appendChild(document.createTextNode(text.slice(lastIndex, match.index)));
            }
            if (match[2] || match[3]) {
                const bold = document.createElement('strong');
                bold.textContent = match[2] || match[3];
                container.appendChild(bold);
            } else {
                const inlineCode = document.createElement('code');
                inlineCode.className = 'inline-code';
                inlineCode.textContent = match[4];
                container.appendChild(inlineCode);
            }
            lastIndex = tokenPattern.lastIndex;
        }

        if (lastIndex < text.length) {
            container.appendChild(document.createTextNode(text.slice(lastIndex)));
        }
    }

    function appendMarkdownBlocks(container, text) {
        const lines = text.replace(/\r\n/g, '\n').split('\n');
        let paragraph = [];
        let list = null;
        let listType = '';

        function flushParagraph() {
            if (!paragraph.length) return;
            const block = document.createElement('p');
            block.className = 'message-paragraph';
            appendInlineMarkdown(block, paragraph.join(' '));
            container.appendChild(block);
            paragraph = [];
        }

        function closeList() {
            list = null;
            listType = '';
        }

        lines.forEach((line) => {
            const headingMatch = line.match(/^\s{0,3}(#{1,3})\s+(.+?)\s*#*\s*$/);
            const listMatch = line.match(/^\s*(?:([-*+])|(\d+)[.)])\s+(.+)$/);

            if (!line.trim()) {
                flushParagraph();
                closeList();
                return;
            }

            if (headingMatch) {
                flushParagraph();
                closeList();
                const heading = document.createElement(`h${headingMatch[1].length + 1}`);
                heading.className = 'message-heading';
                appendInlineMarkdown(heading, headingMatch[2]);
                container.appendChild(heading);
                return;
            }

            if (listMatch) {
                flushParagraph();
                const nextType = listMatch[2] ? 'ol' : 'ul';
                if (!list || listType !== nextType) {
                    closeList();
                    list = document.createElement(nextType);
                    list.className = 'message-list';
                    listType = nextType;
                    container.appendChild(list);
                }
                const item = document.createElement('li');
                appendInlineMarkdown(item, listMatch[3]);
                list.appendChild(item);
                return;
            }

            closeList();
            paragraph.push(line.trim());
        });

        flushParagraph();
    }

    // Render common Markdown with DOM nodes so model output is never interpreted as HTML.
    function appendSafeBody(container, text) {
        const str = String(text || '');
        const fenceRegex = /```([a-zA-Z0-9_+-]*)\r?\n([\s\S]*?)```/g;
        let lastIndex = 0;
        let match;

        while ((match = fenceRegex.exec(str)) !== null) {
            if (match.index > lastIndex) {
                appendMarkdownBlocks(container, str.slice(lastIndex, match.index));
            }

            const card = document.createElement('div');
            card.className = 'code-block-card';
            const toolbar = document.createElement('div');
            toolbar.className = 'code-block-toolbar';
            const language = document.createElement('span');
            language.className = 'code-language';
            language.textContent = match[1] || 'Code';
            const copy = document.createElement('button');
            const codeText = match[2];
            copy.type = 'button';
            copy.className = 'code-copy-button';
            copy.textContent = 'Copy code';
            copy.setAttribute('aria-label', 'Copy code block');
            copy.addEventListener('click', () => {
                vscode.postMessage({ type: 'copyCode', text: codeText });
                copy.textContent = 'Copied';
                setTimeout(() => { copy.textContent = 'Copy code'; }, 1400);
            });
            toolbar.append(language, copy);

            const pre = document.createElement('pre');
            pre.className = 'code-block';
            const code = document.createElement('code');
            code.textContent = match[2];
            pre.appendChild(code);
            card.append(toolbar, pre);
            container.appendChild(card);

            lastIndex = fenceRegex.lastIndex;
        }

        if (lastIndex < str.length) {
            appendMarkdownBlocks(container, str.slice(lastIndex));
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

    function renderConversation(conversation, conversations) {
        messagesEl.textContent = '';
        renderWorkflow(null);
        if (Array.isArray(conversations)) {
            conversationSelect.textContent = '';
            conversations.forEach((item) => {
                const option = document.createElement('option');
                option.value = item.id;
                option.textContent = item.title || 'Conversation';
                option.selected = conversation && item.id === conversation.id;
                conversationSelect.appendChild(option);
            });
        }
        if (conversation && Array.isArray(conversation.messages)) {
            conversation.messages.forEach((item) => {
                addMessage(item.role === 'user' ? 'You' : item.role === 'error' ? 'Error' : 'ORCHESTRIX', item.content, item.role === 'user' ? 'user' : item.role);
            });
        }
        if (!messagesEl.childElementCount) {
            addMessage('ORCHESTRIX', 'Hello! Send a request and I will coordinate the right specialist agents.', 'assistant');
        }
    }

    function renderWorkflow(workflow, record = true) {
        workflowPanel.textContent = '';
        if (!workflow || !Array.isArray(workflow.stages)) {
            workflowPanel.classList.add('hidden');
            return;
        }
        if (record && ['completed', 'failed', 'cancelled'].includes(workflow.status)) {
            const key = workflow.workflow_id || `${workflow.started_at || ''}:${workflow.status}`;
            if (!recentWorkflows.some((item) => (item.workflow_id || `${item.started_at || ''}:${item.status}`) === key)) {
                recentWorkflows.unshift(workflow);
                recentWorkflows.splice(6);
                workflowHistoryItems.textContent = '';
                recentWorkflows.forEach((item) => {
                    const entry = document.createElement('button');
                    entry.type = 'button';
                    entry.className = 'workflow-history-item';
                    const count = Array.isArray(item.stages) ? item.stages.length : 0;
                    const done = Array.isArray(item.completed_stages) ? item.completed_stages.length : 0;
                    const elapsed = typeof item.duration_ms === 'number' ? ` · ${Math.round(item.duration_ms / 1000)}s` : '';
                    entry.textContent = `${item.status} · ${done}/${count} agents${elapsed} · ${new Date(item.completed_at || item.started_at || Date.now()).toLocaleTimeString()}`;
                    entry.addEventListener('click', () => renderWorkflow(item, false));
                    workflowHistoryItems.appendChild(entry);
                });
                workflowHistory.classList.remove('hidden');
            }
        }
        workflowPanel.classList.remove('hidden');
        const heading = document.createElement('strong');
        heading.textContent = `Workflow · ${workflow.status}`;
        workflowPanel.appendChild(heading);
        const progress = document.createElement('progress');
        progress.max = Math.max(workflow.stages.length, 1);
        progress.value = Array.isArray(workflow.completed_stages) ? workflow.completed_stages.length : 0;
        progress.setAttribute('aria-label', `${progress.value} of ${workflow.stages.length} agents completed`);
        workflowPanel.appendChild(progress);
        const progressSummary = document.createElement('span');
        progressSummary.className = 'workflow-progress-summary';
        progressSummary.textContent = `${progress.value} of ${workflow.stages.length} agents completed`;
        workflowPanel.appendChild(progressSummary);
        workflow.stages.forEach((stage) => {
            const row = document.createElement('div');
            const stageStatus = String(stage.status || 'pending').replace(/[^a-z_]/gi, '').toLowerCase() || 'pending';
            row.className = `workflow-stage status-${stageStatus}`;
            row.setAttribute('aria-label', `${stage.agent_id || stage.stage_id}: ${stageStatus}`);
            row.textContent = `${stage.agent_id}: ${stage.status}${stage.error ? ` — ${stage.error}` : ''}`;
            workflowPanel.appendChild(row);
        });
    }

    function renderChanges(changes) {
        changesPanel.textContent = '';
        changesPanel.classList.remove('hidden');
        const heading = document.createElement('strong');
        heading.textContent = 'Proposed file changes';
        changesPanel.appendChild(heading);
        if (!Array.isArray(changes) || changes.length === 0) {
            const empty = document.createElement('div');
            empty.textContent = 'No proposed changes.';
            changesPanel.appendChild(empty);
            return;
        }
        changes.forEach((change) => {
            const card = document.createElement('div');
            card.className = 'change-card';
            if (typeof change.proposed_content === 'string') {
                const preview = document.createElement('details');
                preview.className = 'change-preview';
                const summary = document.createElement('summary');
                summary.textContent = 'Preview proposed content';
                const pre = document.createElement('pre');
                pre.textContent = change.proposed_content;
                preview.append(summary, pre);
                card.appendChild(preview);
            }
            if (Array.isArray(change.history) && change.history.length > 0) {
                const history = document.createElement('details');
                history.className = 'change-history';
                const summary = document.createElement('summary');
                summary.textContent = `Review history (${change.history.length})`;
                history.appendChild(summary);
                change.history.slice(-5).forEach((item) => {
                    const line = document.createElement('div');
                    line.textContent = [item.status, item.at, item.error].filter(Boolean).join(' · ');
                    history.appendChild(line);
                });
                card.appendChild(history);
            }
            const label = document.createElement('div');
            label.textContent = `${change.file_path} · ${change.status}`;
            card.appendChild(label);
            card.insertBefore(label, card.firstChild);
            if (change.description) {
                const description = document.createElement('div');
                description.textContent = change.description;
                card.appendChild(description);
            }
            const addAction = (title, type) => {
                const button = document.createElement('button');
                button.type = 'button';
                button.className = 'tool-btn';
                button.textContent = title;
                button.addEventListener('click', () => vscode.postMessage({ type, changeId: change.change_id }));
                card.appendChild(button);
            };
            addAction('Review diff', 'reviewChange');
            if (change.status === 'pending_approval') {
                addAction('Approve proposal', 'approveChange');
                addAction('Reject', 'rejectChange');
            }
            if (change.status === 'approved') addAction('Apply approved change', 'applyChange');
            changesPanel.appendChild(card);
        });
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
        vscode.postMessage({ type: 'newConversation' });
    });

    conversationSelect.addEventListener('change', () => {
        if (conversationSelect.value) vscode.postMessage({ type: 'selectConversation', conversationId: conversationSelect.value });
    });

    deleteConversationBtn.addEventListener('click', () => {
        if (conversationSelect.value) {
            vscode.postMessage({ type: 'deleteConversation', conversationId: conversationSelect.value });
        } else {
            showError('Choose a saved conversation before deleting it.');
        }
    });

    changesBtn.addEventListener('click', () => vscode.postMessage({ type: 'showChanges' }));

    window.addEventListener('message', (event) => {
        const message = event.data;
        if (!message || typeof message.type !== 'string') {
            return;
        }

        switch (message.type) {
            case 'health':
                connBadge.textContent = !message.connected ? 'Offline' : message.ollamaConnected ? 'Online' : 'Model offline';
                connBadge.className = message.connected && message.ollamaConnected ? 'conn-badge' : 'conn-badge offline';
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
                if (Array.isArray(message.workflowHistory)) {
                    restoreWorkflowHistory(message.workflowHistory);
                }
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
                if (message.conversation) renderConversation(message.conversation, message.conversations);
                else addMessage('ORCHESTRIX', message.text, 'assistant', agents + taskInfo);
                if (message.workflow) renderWorkflow(message.workflow);
                break;
            }

            case 'conversation':
                renderConversation(message.conversation, message.conversations);
                break;

            case 'workflow':
                renderWorkflow(message.workflow);
                break;

            case 'workflowHistory':
                restoreWorkflowHistory(message.workflows);
                break;

            case 'changes':
                renderChanges(message.changes);
                break;

            case 'notice':
                showError('');
                statusBar.textContent = message.text || 'Done.';
                break;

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

            case 'error': {
                showError(message.text || 'An unexpected error occurred.');
                const errorArticle = document.createElement('article');
                errorArticle.className = 'message error';
                const errorText = document.createElement('div');
                errorText.textContent = message.text || 'An unexpected error occurred.';
                errorArticle.appendChild(errorText);
                const retry = document.createElement('button');
                retry.type = 'button';
                retry.className = 'tool-btn';
                retry.textContent = 'Retry last request';
                retry.addEventListener('click', () => vscode.postMessage({ type: 'retryLastMessage' }));
                errorArticle.appendChild(retry);
                messagesEl.appendChild(errorArticle);
                break;
            }

            case 'clear':
                clearMessages();
                break;
        }
    });

    vscode.postMessage({ type: 'ready' });
})();
