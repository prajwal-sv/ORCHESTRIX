import * as http from 'http';
import * as vscode from 'vscode';

export interface MockServer {
    url: string;
    close: () => Promise<void>;
}

export async function startMockServer(
    handler: (
        request: http.IncomingMessage,
        response: http.ServerResponse
    ) => void | Promise<void>
): Promise<MockServer> {
    const server = http.createServer((request, response) => {
        void Promise.resolve(handler(request, response)).catch((error: unknown) => {
            response.statusCode = 500;
            response.end(error instanceof Error ? error.message : 'Mock server failed.');
        });
    });
    await new Promise<void>((resolve, reject) => {
        server.once('error', reject);
        server.listen(0, '127.0.0.1', resolve);
    });

    const address = server.address();
    if (!address || typeof address === 'string') {
        await new Promise<void>((resolve) => server.close(() => resolve()));
        throw new Error('Mock server did not bind to a TCP port.');
    }

    return {
        url: `http://127.0.0.1:${address.port}`,
        close: () =>
            new Promise<void>((resolve, reject) => {
                server.close((error) => (error ? reject(error) : resolve()));
            })
    };
}

export async function readJsonBody(request: http.IncomingMessage): Promise<unknown> {
    const chunks: Buffer[] = [];
    for await (const chunk of request) {
        chunks.push(Buffer.from(chunk));
    }
    return JSON.parse(Buffer.concat(chunks).toString('utf8'));
}

export function sendJson(
    response: http.ServerResponse,
    statusCode: number,
    data: unknown
): void {
    response.writeHead(statusCode, { 'Content-Type': 'application/json' });
    response.end(JSON.stringify(data));
}

export class TestMemento implements vscode.Memento {
    private readonly values = new Map<string, unknown>();

    public setKeysForSync(_keys: readonly string[]): void {}

    public keys(): readonly string[] {
        return [...this.values.keys()];
    }

    public get<T>(key: string, defaultValue?: T): T | undefined {
        return (this.values.has(key) ? this.values.get(key) : defaultValue) as T | undefined;
    }

    public update(key: string, value: unknown): Thenable<void> {
        if (value === undefined) {
            this.values.delete(key);
        } else {
            this.values.set(key, value);
        }
        return Promise.resolve();
    }
}
