# ORCHESTRIX Handoff

Updated: 2026-12-29

## Project

ORCHESTRIX is a local-first, multi-agent development assistant. Its Python FastAPI backend coordinates specialist agents through a shared Ollama model. A VS Code extension provides the chat sidebar and calls the backend over HTTP.

## Architecture

- `backend/main.py` initializes the FastAPI application and shared services.
- `backend/api/` defines request/response schemas, dependency injection, and routes.
- `backend/agents/` contains 16 specialist agent implementations built on `BaseAgent`.
- `backend/core/` contains the registry/factory, keyword agent selector, sequential workflow engine, task/context managers, output parser, and orchestrator.
- `backend/models/ollama_service.py` is the Ollama service used by `backend/main.py`. A second implementation exists under `backend/services/ollama_service.py`; decide whether to consolidate them.
- `backend/workspace/` validates and tracks proposed file changes. Changes require approval before `apply_change`; the HTTP API currently has list/approve/reject routes but no apply route.
- `orchestrix/src/` contains the VS Code extension entry point, commands, providers, typed API models, and backend-facing services.
- `orchestrix/media/` contains the webview UI and plain JavaScript components. The webview uses a nonce-based CSP and renders backend/model text with `textContent`.
- `tests/` contains Python backend tests. `orchestrix/src/test/` contains the VS Code extension test suite.

## Request flow

1. The user submits a request in the extension sidebar.
2. `ChatService` sends it to `POST /chat` using `BackendClient`.
3. The FastAPI route calls `Orchestrator.execute_request()`.
4. `AgentSelector` selects active agents using keyword rules.
5. `WorkflowEngine` runs selected agents sequentially; each uses the shared Ollama service.
6. `OutputParser` normalizes agent output. It does not write files or execute commands.
7. The orchestrator returns agent results and a workflow report to the sidebar.

## Current extension status

- Sidebar chat, connection status, agent loading, cancellation, and commands are implemented.
- Agent chips use backend agent metadata. The agent details panel shows available metadata and the latest response/task details when returned by the backend.
- Unit tests cover backend client, task, agent, chat, conversation, settings, storage, and workspace services.
- Mocked integration and reliability tests cover connection, tasks, agents, proposals, diagnostics, timeout, large responses, and webview validation/security.
- The tree provider and terminal service exist, but broader workspace browsing and a full file-change review/apply UI are not complete.
- Test placeholder files for absent diff and file-change UI were removed.

## Runtime and setup

The configured model `qwen2.5-coder:3b` is installed locally. Ollama and FastAPI were started and health-checked during the 2026-12-29 session. The processes may not persist after the terminal/session closes.

From the repository root, start the backend:

```powershell
python -m uvicorn backend.main:app --reload
```

If `python` is unavailable in PowerShell on this machine:

```powershell
& 'C:\Users\praja\anaconda3\python.exe' -m uvicorn backend.main:app --reload
```

Ollama must be running at `http://localhost:11434`. On Windows it may already run as a background application; otherwise run `ollama serve` once. To test the model interactively, use `ollama run qwen2.5-coder:3b` and exit with `/bye`.

Configure the extension backend URL using `orchestrix.backendUrl` (default `http://127.0.0.1:8000`). The main API routes are `GET /health`, `GET /agents`, `POST /chat`, task status/create routes, and file-change list/approve/reject routes.

## Verification

Verified on 2026-12-29:

- Python suite: `python -m pytest -q` — 17 passed.
- Workflow/output parser standalone checks passed.
- Extension `compile` and `lint` passed.
- Extension VS Code test suite — 38 passed.
- FastAPI health returned `running`, Ollama connected, and 16 agents registered.
- `/agents` returned 16 agents; `/changes` returned an empty list.
- A live chat request failed as expected while Ollama was initially stopped; after Ollama was started, backend health confirmed the connection. A successful model-backed chat was not re-run after startup.
- The production build completed and the VSIX archive was checked for runtime files and exclusion of tests.
- `orchestrix-local.orchestrix@0.0.1` was installed and verified using the VS Code CLI.

## Known gaps and follow-up

1. `GET /health` reports `ollama_model: "unknown"` because the route reads `ollama_service.model`; the active service stores its model as `model_name`.
2. The two Ollama service implementations should be reviewed and consolidated.
3. Agent selection is keyword-based, and workflow stages currently pass the original request to each selected specialist.
4. Workspace changes cannot yet be applied through an API route or reviewed/applied through the extension UI.
5. Persistent project memory, task history, live per-agent progress, and the automated test/error-repair loop are not complete.
6. `PROJECT_OVERVIEW.md` is empty. The root overview/role documents describe intended behavior and may need alignment with implementation.
7. VSIX publisher is the local placeholder `orchestrix-local`. Replace it with the owned Marketplace publisher ID before publishing.
8. `npm install --save-dev @vscode/vsce` reported 7 moderate audit advisories; review them before release.

## Packaging

From the extension directory:

```sh
npm run compile
npm run lint
npm test
npm run build
npm run package
```

The verified package is `orchestrix/orchestrix-0.0.1.vsix`. Install locally with:

```sh
code --install-extension orchestrix-0.0.1.vsix
```

## Repository caution

The working tree contains existing modified and untracked backend/extension work, including files that predate the latest handoff updates. Inspect `git status --short` and review diffs before editing, staging, or committing. Do not discard unrelated work. `.env` is local and ignored; never include its contents in notes, output, or commits.
