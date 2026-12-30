
import * as vscode from 'vscode';

const TERMINAL_NAME = 'ORCHESTRIX';

const DESTRUCTIVE_PATTERNS = [
    /\brm\s+-/i,
    /\bdel\b/i,
    /\bremove-item\b/i,
    /\brmdir\b/i,
    /\bformat\b/i,
    /\bnpm\s+install\b/i,
    /\bpip\s+install\b/i,
    /\bgit\s+push\s+--force\b/i,
    /\bgit\s+reset\s+--hard\b/i
];

export class TerminalService implements vscode.Disposable {
    private terminal: vscode.Terminal | undefined;
    private readonly closeListener: vscode.Disposable;

    constructor() {
        this.closeListener = vscode.window.onDidCloseTerminal((closed) => {
            if (closed === this.terminal) {
                this.terminal = undefined;
            }
        });
    }

    public isAvailable(): boolean {
        return this.terminal !== undefined && vscode.window.terminals.includes(this.terminal);
    }

    public getOrCreateTerminal(cwd?: string): vscode.Terminal {
        if (this.isAvailable() && this.terminal) {
            return this.terminal;
        }

        const workspaceCwd =
            cwd ?? vscode.workspace.workspaceFolders?.[0]?.uri.fsPath;

        this.terminal = vscode.window.createTerminal({
            name: TERMINAL_NAME,
            cwd: workspaceCwd
        });
        return this.terminal;
    }

    public show(preserveFocus: boolean = true): void {
        this.getOrCreateTerminal().show(preserveFocus);
    }

    public isPotentiallyDestructive(command: string): boolean {
        return DESTRUCTIVE_PATTERNS.some((pattern) => pattern.test(command));
    }

    public async sendCommand(
        command: string,
        options?: { cwd?: string; requireApproval?: boolean }
    ): Promise<boolean> {
        const trimmed = command.trim();
        if (!trimmed) {
            return false;
        }

        const needsApproval =
            options?.requireApproval !== false || this.isPotentiallyDestructive(trimmed);

        if (needsApproval) {
            const choice = await vscode.window.showWarningMessage(
                `ORCHESTRIX wants to run this command:\n${trimmed}`,
                { modal: true },
                'Run Command'
            );
            if (choice !== 'Run Command') {
                return false;
            }
        }

        const term = this.getOrCreateTerminal(options?.cwd);
        term.show(true);
        term.sendText(trimmed, true);
        return true;
    }

    public close(): void {
        if (this.terminal) {
            this.terminal.dispose();
            this.terminal = undefined;
        }
    }

    public dispose(): void {
        this.closeListener.dispose();
        this.close();
    }
}
