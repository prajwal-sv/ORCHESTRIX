
import * as vscode from 'vscode';

export interface StoredRecord<T> {
    version: number;
    updatedAt: string;
    data: T;
}

export interface StoredConversationSummary {
    id: string;
    title: string;
    updatedAt: string;
    messageCount: number;
}

export interface StoredConversation extends StoredConversationSummary {
    createdAt: string;
    messages: Array<{
        id: string;
        role: 'user' | 'assistant' | 'error';
        content: string;
        timestamp: string;
        taskId?: string | null;
        selectedAgents?: string[];
    }>;
}

export interface StoredWorkflowStage {
    agentId: string;
    status: string;
    attempts: number;
    startedAt: string | null;
    completedAt: string | null;
    durationMs: number | null;
    error: string | null;
}

export interface StoredWorkflowRun {
    id: string;
    startedAt: string | null;
    completedAt: string | null;
    durationMs: number | null;
    status: string;
    stages: StoredWorkflowStage[];
}

export interface UiPreferences {
    compactMode: boolean;
    showAgentIds: boolean;
}

const STORAGE_VERSION = 1;

const KEYS = {
    recentConversations: 'orchestrix.recentConversations',
    conversations: 'orchestrix.conversations',
    activeConversation: 'orchestrix.activeConversation',
    workflowHistory: 'orchestrix.workflowHistory',
    lastSelectedAgent: 'orchestrix.lastSelectedAgent',
    recentTaskIds: 'orchestrix.recentTaskIds',
    uiPreferences: 'orchestrix.uiPreferences',
    lastOpenedPanel: 'orchestrix.lastOpenedPanel'
} as const;

export class StorageService {
    constructor(
        private readonly context: Pick<vscode.ExtensionContext, 'workspaceState' | 'globalState'>
    ) {}

    private readRecord<T>(
        memento: vscode.Memento,
        key: string,
        fallback: T
    ): T {
        let raw: StoredRecord<T> | undefined;
        try {
            raw = memento.get<StoredRecord<T> | undefined>(key);
        } catch {
            return fallback;
        }
        if (!raw || typeof raw !== 'object' || raw.version !== STORAGE_VERSION) {
            return fallback;
        }
        if (raw.data === undefined) {
            return fallback;
        }
        return raw.data;
    }

    private async writeRecord<T>(
        memento: vscode.Memento,
        key: string,
        data: T
    ): Promise<void> {
        const record: StoredRecord<T> = {
            version: STORAGE_VERSION,
            updatedAt: new Date().toISOString(),
            data
        };
        await memento.update(key, record);
    }

    public getRecentConversations(): StoredConversationSummary[] {
        const list = this.readRecord<StoredConversationSummary[]>(
            this.context.workspaceState,
            KEYS.recentConversations,
            []
        );
        return Array.isArray(list) ? list.filter(isStoredConversationSummary).slice(0, 50) : [];
    }

    public async saveRecentConversations(
        conversations: StoredConversationSummary[]
    ): Promise<void> {
        await this.writeRecord(
            this.context.workspaceState,
            KEYS.recentConversations,
            conversations.slice(0, 50)
        );
    }

    public async clearConversationHistory(): Promise<void> {
        await this.context.workspaceState.update(KEYS.recentConversations, undefined);
        await this.context.workspaceState.update(KEYS.conversations, undefined);
        await this.context.workspaceState.update(KEYS.activeConversation, undefined);
    }

    public getConversations(): StoredConversation[] {
        const items = this.readRecord<StoredConversation[]>(this.context.workspaceState, KEYS.conversations, []);
        if (Array.isArray(items)) {
            const valid = items.filter(isStoredConversation).slice(0, 50);
            if (valid.length > 0) {
                return valid;
            }
        }
        return this.getRecentConversations().map((summary) => ({
            ...summary,
            createdAt: summary.updatedAt,
            messages: []
        }));
    }

    public async saveConversations(items: StoredConversation[], activeId: string | null): Promise<void> {
        const limited = items.slice(0, 50).map((item) => ({
            ...item,
            messages: item.messages.slice(-200)
        }));
        await this.writeRecord(this.context.workspaceState, KEYS.conversations, limited);
        await this.writeRecord(this.context.workspaceState, KEYS.activeConversation, activeId);
        await this.saveRecentConversations(limited.map(({ id, title, updatedAt, messages }) => ({
            id, title, updatedAt, messageCount: messages.length
        })));
    }

    public getWorkflowHistory(): StoredWorkflowRun[] {
        const items = this.readRecord<StoredWorkflowRun[]>(this.context.workspaceState, KEYS.workflowHistory, []);
        return Array.isArray(items) ? items.filter(isStoredWorkflowRun).slice(0, 6) : [];
    }

    public async saveWorkflowRun(run: StoredWorkflowRun): Promise<void> {
        const history = this.getWorkflowHistory().filter((item) => item.id !== run.id);
        history.unshift(run);
        await this.writeRecord(this.context.workspaceState, KEYS.workflowHistory, history.slice(0, 6));
    }

    public getActiveConversationId(): string | null {
        const id = this.readRecord<string | null>(this.context.workspaceState, KEYS.activeConversation, null);
        return typeof id === 'string' && id.trim().length > 0 && id.length <= 200 ? id : null;
    }

    public getLastSelectedAgent(): string | null {
        const value = this.readRecord<string | null>(
            this.context.workspaceState,
            KEYS.lastSelectedAgent,
            null
        );
        return typeof value === 'string' ? value : null;
    }

    public async setLastSelectedAgent(agentId: string | null): Promise<void> {
        await this.writeRecord(this.context.workspaceState, KEYS.lastSelectedAgent, agentId);
    }

    public getRecentTaskIds(): string[] {
        const ids = this.readRecord<string[]>(
            this.context.workspaceState,
            KEYS.recentTaskIds,
            []
        );
        return Array.isArray(ids) ? ids : [];
    }

    public async addRecentTaskId(taskId: string): Promise<void> {
        const current = this.getRecentTaskIds().filter((id) => id !== taskId);
        current.unshift(taskId);
        await this.writeRecord(
            this.context.workspaceState,
            KEYS.recentTaskIds,
            current.slice(0, 30)
        );
    }

    public getUiPreferences(): UiPreferences {
        return this.readRecord<UiPreferences>(
            this.context.globalState,
            KEYS.uiPreferences,
            { compactMode: false, showAgentIds: true }
        );
    }

    public async setUiPreferences(prefs: UiPreferences): Promise<void> {
        await this.writeRecord(this.context.globalState, KEYS.uiPreferences, prefs);
    }

    public getLastOpenedPanel(): string {
        const value = this.readRecord<string>(
            this.context.workspaceState,
            KEYS.lastOpenedPanel,
            'chat'
        );
        return typeof value === 'string' ? value : 'chat';
    }

    public async setLastOpenedPanel(panel: string): Promise<void> {
        await this.writeRecord(this.context.workspaceState, KEYS.lastOpenedPanel, panel);
    }

    public async deleteGlobalKey(key: string): Promise<void> {
        await this.context.globalState.update(key, undefined);
    }

    public async deleteWorkspaceKey(key: string): Promise<void> {
        await this.context.workspaceState.update(key, undefined);
    }
}

function isStoredConversationSummary(value: unknown): value is StoredConversationSummary {
    if (typeof value !== 'object' || value === null) {
        return false;
    }
    const item = value as Partial<StoredConversationSummary>;
    return typeof item.id === 'string' && item.id.length > 0 && item.id.length <= 200 &&
        typeof item.title === 'string' && item.title.length <= 500 &&
        typeof item.updatedAt === 'string' && Number.isFinite(Date.parse(item.updatedAt)) &&
        typeof item.messageCount === 'number' && Number.isInteger(item.messageCount) && item.messageCount >= 0;
}

function isStoredConversation(value: unknown): value is StoredConversation {
    if (!isStoredConversationSummary(value) || typeof value !== 'object' || value === null) {
        return false;
    }
    const item = value as Partial<StoredConversation>;
    if (typeof item.createdAt !== 'string' || !Number.isFinite(Date.parse(item.createdAt)) || !Array.isArray(item.messages)) {
        return false;
    }
    return item.messages.every((message) => {
        if (typeof message !== 'object' || message === null) {
            return false;
        }
        const entry = message as Partial<StoredConversation['messages'][number]>;
        return typeof entry.id === 'string' && entry.id.length > 0 && entry.id.length <= 200 &&
            (entry.role === 'user' || entry.role === 'assistant' || entry.role === 'error') &&
            typeof entry.content === 'string' && typeof entry.timestamp === 'string' &&
            Number.isFinite(Date.parse(entry.timestamp)) &&
            (entry.taskId === undefined || entry.taskId === null || typeof entry.taskId === 'string') &&
            (entry.selectedAgents === undefined || (Array.isArray(entry.selectedAgents) && entry.selectedAgents.every((agent) => typeof agent === 'string')));
    });
}

function isStoredWorkflowRun(value: unknown): value is StoredWorkflowRun {
    if (typeof value !== 'object' || value === null) {
        return false;
    }
    const run = value as Partial<StoredWorkflowRun>;
    if (typeof run.id !== 'string' || run.id.length === 0 || run.id.length > 200 ||
        typeof run.status !== 'string' || !['completed', 'failed', 'cancelled'].includes(run.status) ||
        (run.durationMs !== null && (typeof run.durationMs !== 'number' || !Number.isFinite(run.durationMs) || run.durationMs < 0)) ||
        (run.startedAt !== null && (typeof run.startedAt !== 'string' || !Number.isFinite(Date.parse(run.startedAt)))) ||
        (run.completedAt !== null && (typeof run.completedAt !== 'string' || !Number.isFinite(Date.parse(run.completedAt)))) ||
        !Array.isArray(run.stages)) {
        return false;
    }
    return run.stages.every((stage) => typeof stage === 'object' && stage !== null &&
        typeof stage.agentId === 'string' && stage.agentId.length > 0 && stage.agentId.length <= 200 &&
        typeof stage.status === 'string' &&
        typeof stage.attempts === 'number' && Number.isInteger(stage.attempts) &&
        (stage.durationMs === null || (typeof stage.durationMs === 'number' && Number.isFinite(stage.durationMs) && stage.durationMs >= 0)) &&
        (stage.startedAt === null || (typeof stage.startedAt === 'string' && Number.isFinite(Date.parse(stage.startedAt)))) &&
        (stage.completedAt === null || (typeof stage.completedAt === 'string' && Number.isFinite(Date.parse(stage.completedAt)))) &&
        (stage.error === null || (typeof stage.error === 'string' && stage.error.length <= 1000)));
}
