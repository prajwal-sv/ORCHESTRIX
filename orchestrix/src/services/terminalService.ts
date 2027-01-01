
import * as fs from 'fs';
import * as path from 'path';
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

const BLOCKED_COMMAND_SYNTAX = /(?:&&|\|\||[|;&<>`\r\n\u0085\u2028\u2029]|\$\()/;
const BLOCKED_SHELL_EVALUATION = /^\s*(?:powershell(?:\.exe)?|pwsh(?:\.exe)?|cmd(?:\.exe)?|bash|sh|zsh|fish)\b/i;
const BLOCKED_INTERPRETER_EVALUATION = /^\s*(?:python(?:\d+(?:\.\d+)?)?(?:\.exe)?|pythonw(?:\.exe)?|node(?:\.exe)?|ruby|perl)\s+(?:-c|-e)\b/i;
const BLOCKED_DIRECTORY_CHANGE = /^\s*(?:cd|chdir|pushd|popd|set-location)\b/i;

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
        const workspaceFolders = vscode.workspace.workspaceFolders;
        if (!workspaceFolders?.length) {
            throw new Error('Open a workspace folder before running a command.');
        }
        const requestedCwd = path.resolve(cwd ?? workspaceFolders[0].uri.fsPath);
        const requestedRealPath = fs.realpathSync(requestedCwd);
        const contained = workspaceFolders.some((folder) => {
            const root = fs.realpathSync(folder.uri.fsPath);
            const relative = path.relative(root, requestedRealPath);
            return relative === '' ||
                (!relative.startsWith(`..${path.sep}`) && relative !== '..' && !path.isAbsolute(relative));
        });
        if (!contained || !fs.statSync(requestedRealPath).isDirectory()) {
            throw new Error('Commands must run inside an open workspace folder.');
        }

        if (this.isAvailable() && this.terminal) {
            return this.terminal;
        }

        this.terminal = vscode.window.createTerminal({
            name: TERMINAL_NAME,
            cwd: requestedRealPath
        });
        return this.terminal;
    }

    public show(preserveFocus: boolean = true): void {
        this.getOrCreateTerminal().show(preserveFocus);
    }

    public isPotentiallyDestructive(command: string): boolean {
        return DESTRUCTIVE_PATTERNS.some((pattern) => pattern.test(command));
    }

    public isAllowedCommand(command: string): boolean {
        const trimmed = command.trim();
        return Boolean(trimmed) &&
            !BLOCKED_COMMAND_SYNTAX.test(trimmed) &&
            !BLOCKED_SHELL_EVALUATION.test(trimmed) &&
            !BLOCKED_INTERPRETER_EVALUATION.test(trimmed) &&
            !BLOCKED_DIRECTORY_CHANGE.test(trimmed);
    }

    public async sendCommand(
        command: string,
        options?: { cwd?: string; requireApproval?: boolean }
    ): Promise<boolean> {
        const trimmed = command.trim();
        if (!trimmed) {
            return false;
        }

        if (!this.isAllowedCommand(trimmed)) {
            void vscode.window.showErrorMessage(
                'ORCHESTRIX blocked shell chaining, redirection, or inline script execution.'
            );
            return false;
        }

        const choice = await vscode.window.showWarningMessage(
            `ORCHESTRIX wants to run this command:\n${trimmed}`,
            { modal: true },
            'Run Command'
        );
        if (choice !== 'Run Command') {
            return false;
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
