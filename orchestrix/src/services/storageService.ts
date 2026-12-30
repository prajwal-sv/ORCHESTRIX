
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

export interface UiPreferences {
    compactMode: boolean;
    showAgentIds: boolean;
}

const STORAGE_VERSION = 1;

const KEYS = {
    recentConversations: 'orchestrix.recentConversations',
    conversations: 'orchestrix.conversations',
    activeConversation: 'orchestrix.activeConversation',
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
        const raw = memento.get<StoredRecord<T> | undefined>(key);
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
        return Array.isArray(list) ? list : [];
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
        if (Array.isArray(items) && items.length > 0) {
            return items;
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

    public getActiveConversationId(): string | null {
        const id = this.readRecord<string | null>(this.context.workspaceState, KEYS.activeConversation, null);
        return typeof id === 'string' ? id : null;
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
