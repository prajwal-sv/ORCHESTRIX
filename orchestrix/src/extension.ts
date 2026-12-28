
import * as vscode from 'vscode';

class OrchestrixChatProvider implements vscode.WebviewViewProvider {
    public static readonly viewType = 'orchestrix.chatView';

    constructor(private readonly extensionUri: vscode.Uri) {}

    resolveWebviewView(
        webviewView: vscode.WebviewView
    ): void {
        webviewView.webview.options = {
            enableScripts: true
        };

        webviewView.webview.html = this.getHtmlForWebview(
            webviewView.webview
        );

        webviewView.webview.onDidReceiveMessage(async (message) => {
            if (message.type === 'userMessage') {
                await webviewView.webview.postMessage({
                    type: 'response',
                    text: 'Your message was received. The AI backend is not connected yet. We will connect Ollama in a later stage.'
                });
            }
        });
    }

    private getHtmlForWebview(webview: vscode.Webview): string {
        const nonce = getNonce();

        return /* html */ `
            <!DOCTYPE html>
            <html lang="en">
            <head>
                <meta charset="UTF-8">

                <meta
                    http-equiv="Content-Security-Policy"
                    content="default-src 'none';
                    style-src 'unsafe-inline';
                    script-src 'nonce-${nonce}';"
                >

                <meta name="viewport"
                    content="width=device-width, initial-scale=1.0">

                <title>ORCHESTRIX</title>

                <style>
                    body {
                        padding: 16px;
                        color: var(--vscode-foreground);
                        background: var(--vscode-sideBar-background);
                        font-family: var(--vscode-font-family);
                    }

                    .header {
                        font-size: 20px;
                        font-weight: bold;
                        margin-bottom: 6px;
                    }

                    .subtitle {
                        color: var(--vscode-descriptionForeground);
                        font-size: 12px;
                        margin-bottom: 20px;
                    }

                    #messages {
                        display: flex;
                        flex-direction: column;
                        gap: 12px;
                        margin-bottom: 16px;
                    }

                    .message {
                        padding: 10px;
                        border-radius: 6px;
                        background: var(--vscode-editor-inactiveSelectionBackground);
                        overflow-wrap: anywhere;
                    }

                    .user {
                        border-left: 3px solid var(--vscode-button-background);
                    }

                    .assistant {
                        border-left: 3px solid var(--vscode-textLink-foreground);
                    }

                    .label {
                        font-size: 11px;
                        font-weight: bold;
                        margin-bottom: 5px;
                    }

                    textarea {
                        width: 100%;
                        box-sizing: border-box;
                        resize: vertical;
                        min-height: 75px;
                        padding: 10px;
                        color: var(--vscode-input-foreground);
                        background: var(--vscode-input-background);
                        border: 1px solid var(--vscode-input-border);
                        border-radius: 5px;
                        font-family: inherit;
                    }

                    button {
                        width: 100%;
                        margin-top: 8px;
                        padding: 9px;
                        border: none;
                        border-radius: 5px;
                        color: var(--vscode-button-foreground);
                        background: var(--vscode-button-background);
                        cursor: pointer;
                    }

                    button:hover {
                        background: var(--vscode-button-hoverBackground);
                    }

                    .status {
                        margin-top: 16px;
                        font-size: 11px;
                        color: var(--vscode-descriptionForeground);
                    }
                </style>
            </head>

            <body>
                <div class="header">ORCHESTRIX</div>

                <div class="subtitle">
                    Your multi-agent AI development assistant
                </div>

                <div id="messages">
                    <div class="message assistant">
                        <div class="label">ORCHESTRIX</div>
                        Hello! I'm ready to help you build software.
                    </div>
                </div>

                <form id="chatForm">
                    <textarea
                        id="userInput"
                        placeholder="Tell ORCHESTRIX what you want to build..."
                        required
                    ></textarea>

                    <button type="submit">Send Message</button>
                </form>

                <div class="status">
                    Backend: Not connected yet
                </div>

                <script nonce="${nonce}">
                    const vscode = acquireVsCodeApi();

                    const form = document.getElementById('chatForm');
                    const input = document.getElementById('userInput');
                    const messages = document.getElementById('messages');

                    function addMessage(sender, text, type) {
                        const container = document.createElement('div');
                        container.className = 'message ' + type;

                        const label = document.createElement('div');
                        label.className = 'label';
                        label.textContent = sender;

                        const content = document.createElement('div');
                        content.textContent = text;

                        container.appendChild(label);
                        container.appendChild(content);

                        messages.appendChild(container);
                    }

                    form.addEventListener('submit', (event) => {
                        event.preventDefault();

                        const text = input.value.trim();

                        if (!text) {
                            return;
                        }

                        addMessage('You', text, 'user');

                        vscode.postMessage({
                            type: 'userMessage',
                            text: text
                        });

                        input.value = '';
                    });

                    window.addEventListener('message', (event) => {
                        const message = event.data;

                        if (message.type === 'response') {
                            addMessage(
                                'ORCHESTRIX',
                                message.text,
                                'assistant'
                            );
                        }
                    });
                </script>
            </body>
            </html>
        `;
    }
}

function getNonce(): string {
    const possible =
        'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789';

    let nonce = '';

    for (let i = 0; i < 32; i++) {
        nonce += possible.charAt(
            Math.floor(Math.random() * possible.length)
        );
    }

    return nonce;
}

export function activate(context: vscode.ExtensionContext) {
    console.log('ORCHESTRIX extension is now active.');

    const provider = new OrchestrixChatProvider(context.extensionUri);

    context.subscriptions.push(
        vscode.window.registerWebviewViewProvider(
            OrchestrixChatProvider.viewType,
            provider
        )
    );
}

export function deactivate() {}
