
import * as vscode from 'vscode';

export interface NotificationAction {
    label: string;
    run: () => void | Thenable<void>;
}

export class NotificationService {
    private readonly recentErrors = new Map<string, number>();
    private readonly dedupeWindowMs = 5000;

    public info(message: string): Thenable<string | undefined> {
        return vscode.window.showInformationMessage(`ORCHESTRIX: ${message}`);
    }

    public success(message: string): Thenable<string | undefined> {
        return vscode.window.showInformationMessage(`ORCHESTRIX: ${message}`);
    }

    public warn(message: string): Thenable<string | undefined> {
        return vscode.window.showWarningMessage(`ORCHESTRIX: ${message}`);
    }

    public error(message: string): Thenable<string | undefined> {
        const now = Date.now();
        const lastShown = this.recentErrors.get(message);
        if (lastShown !== undefined && now - lastShown < this.dedupeWindowMs) {
            return Promise.resolve(undefined);
        }

        this.recentErrors.set(message, now);
        return vscode.window.showErrorMessage(`ORCHESTRIX: ${message}`);
    }

    public async withActions(
        message: string,
        actions: NotificationAction[],
        level: 'info' | 'warn' | 'error' = 'info'
    ): Promise<void> {
        const labels = actions.map((action) => action.label);
        let picked: string | undefined;

        if (level === 'error') {
            picked = await vscode.window.showErrorMessage(`ORCHESTRIX: ${message}`, ...labels);
        } else if (level === 'warn') {
            picked = await vscode.window.showWarningMessage(`ORCHESTRIX: ${message}`, ...labels);
        } else {
            picked = await vscode.window.showInformationMessage(`ORCHESTRIX: ${message}`, ...labels);
        }

        if (!picked) {
            return;
        }

        const matched = actions.find((action) => action.label === picked);
        if (matched) {
            await matched.run();
        }
    }

    public withProgress<T>(
        title: string,
        task: (
            progress: vscode.Progress<{ message?: string; increment?: number }>,
            token: vscode.CancellationToken
        ) => Thenable<T>
    ): Thenable<T> {
        return vscode.window.withProgress(
            {
                location: vscode.ProgressLocation.Notification,
                title: `ORCHESTRIX: ${title}`,
                cancellable: true
            },
            task
        );
    }

    public clearDedupeCache(): void {
        this.recentErrors.clear();
    }
}
