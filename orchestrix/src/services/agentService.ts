
import { AgentInfo } from '../types/api';
import { BackendClient } from './backendClient';

export class AgentService {
    private cachedAgents: AgentInfo[] = [];
    private hasLoaded = false;
    private currentAgentId: string | null = null;
    private inFlightLoad: Promise<AgentInfo[]> | null = null;

    constructor(private readonly backendClient: BackendClient) {}

    public async getAgents(forceRefresh: boolean = false): Promise<AgentInfo[]> {
        if (this.hasLoaded && !forceRefresh) {
            return [...this.cachedAgents];
        }

        if (this.inFlightLoad) {
            return this.inFlightLoad;
        }

        this.inFlightLoad = this.backendClient
            .getAgents()
            .then((agents) => {
                this.cachedAgents = [...agents];
                this.hasLoaded = true;
                return [...this.cachedAgents];
            })
            .finally(() => {
                this.inFlightLoad = null;
            });

        return this.inFlightLoad;
    }

    public async refreshAgents(): Promise<AgentInfo[]> {
        return this.getAgents(true);
    }

    public async getAgentById(agentId: string): Promise<AgentInfo | null> {
        const agents = await this.getAgents();
        return agents.find((agent) => agent.agent_id === agentId) ?? null;
    }

    public async getActiveAgents(): Promise<AgentInfo[]> {
        const agents = await this.getAgents();
        return agents.filter((agent) => agent.is_active);
    }

    public async getInactiveAgents(): Promise<AgentInfo[]> {
        const agents = await this.getAgents();
        return agents.filter((agent) => !agent.is_active);
    }

    public async isAgentActive(agentId: string): Promise<boolean> {
        const agent = await this.getAgentById(agentId);
        return agent !== null && agent.is_active;
    }

    public setCurrentAgent(agentId: string | null): void {
        this.currentAgentId = agentId;
    }

    public getCurrentAgentId(): string | null {
        return this.currentAgentId;
    }

    public getCachedAgentCount(): number {
        return this.cachedAgents.length;
    }

    public clearCache(): void {
        this.cachedAgents = [];
        this.hasLoaded = false;
        this.currentAgentId = null;
    }
}
