
import { StorageService } from './storageService';

export type NavigationSection =
    | 'chat'
    | 'agents'
    | 'workflow'
    | 'tasks'
    | 'changes'
    | 'workspace'
    | 'diagnostics'
    | 'settings';

const VALID_SECTIONS: ReadonlySet<string> = new Set<NavigationSection>([
    'chat',
    'agents',
    'workflow',
    'tasks',
    'changes',
    'workspace',
    'diagnostics',
    'settings'
]);

export type NavigationListener = (section: NavigationSection) => void;

export class NavigationService {
    private activeSection: NavigationSection = 'chat';
    private readonly listeners = new Set<NavigationListener>();

    constructor(private readonly storageService?: StorageService) {
        if (storageService) {
            const saved = storageService.getLastOpenedPanel();
            if (this.isValidSection(saved)) {
                this.activeSection = saved;
            }
        }
    }

    public isValidSection(value: string): value is NavigationSection {
        return VALID_SECTIONS.has(value);
    }

    public getActiveSection(): NavigationSection {
        return this.activeSection;
    }

    public async navigateTo(section: string): Promise<boolean> {
        if (!this.isValidSection(section)) {
            return false;
        }

        if (this.activeSection === section) {
            return true;
        }

        this.activeSection = section;
        if (this.storageService) {
            await this.storageService.setLastOpenedPanel(section);
        }

        for (const listener of this.listeners) {
            listener(section);
        }
        return true;
    }

    public onDidNavigate(listener: NavigationListener): () => void {
        this.listeners.add(listener);
        return () => {
            this.listeners.delete(listener);
        };
    }

    public dispose(): void {
        this.listeners.clear();
    }
}
