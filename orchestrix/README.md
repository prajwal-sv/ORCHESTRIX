# ORCHESTRIX VS Code Extension

ORCHESTRIX adds a local-first multi-agent development assistant to VS Code. It sends requests to the configured FastAPI backend and shows agent results, workflow progress, and proposed file changes.

## Features

- Submit requests and keep up to 50 conversations in VS Code workspace storage (up to 200 messages per conversation).
- View backend and Ollama health, agent availability, and live workflow stage updates.
- Cancel active workflows, retry the last request, and inspect task results.
- Review proposed changes in VS Code diff, approve or reject them, then explicitly confirm before applying.
- Browse workspace files and send the current selection or file contents for analysis after a confirmation prompt.

## Requirements and first run

1. Start Ollama and ensure the model configured by the backend is installed (default: `qwen2.5-coder:3b`).
2. From the repository root, start the API with `python -m uvicorn backend.main:app --reload`.
3. Open the ORCHESTRIX Activity Bar view. The default backend URL is `http://127.0.0.1:8000`.
4. If needed, run **ORCHESTRIX: Open Settings** and set `orchestrix.backendUrl` and `orchestrix.requestTimeoutMs`.

The extension does not start Ollama or the backend automatically. The status indicator distinguishes an unreachable backend from a reachable backend whose Ollama service is offline.

Conversation messages are saved in VS Code workspace storage so they can be reopened in the same workspace. Requests and confirmed file context are sent to the backend URL configured in settings; keep that URL pointed at a backend you trust.

## Workspace context and file changes

Use **ORCHESTRIX: Analyze Selected File** from the workspace tree context menu or Command Palette. The extension asks before sending file content to the configured backend. If more than 12,000 characters are selected, it warns that only the first 12,000 characters will be sent.

Proposed changes are shown under **Changes**. Review the diff, approve or reject the proposal, and use **Apply** only after approval. Apply asks for a final confirmation; the backend checks for conflicts and workspace path restrictions.

## Development

From this directory:

```sh
npm install
npm run compile
npm run lint
npm test
```

Create an installable VSIX with `npm run package`. Replace the local placeholder publisher in `package.json` with the Marketplace publisher you own before publishing.
