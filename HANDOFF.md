# ORCHESTRIX Handoff

Updated: 2027-01-01

## Project

ORCHESTRIX is a local-first, multi-agent development assistant. A Python FastAPI backend coordinates specialist agents through a shared Ollama model. A VS Code extension provides a chat sidebar and calls the backend over HTTP.

## Current repository state

- Branch `main` is at `d2bde58` (`feat(extension): complete workflow and workspace interactions`).
- Current uncommitted changes: `orchestrix/media/components/agentDetailsPanel.js` and 22 newly populated extension test files (`unit/`, `providers/`, `ui/`, `integration/`).
- The latest work is committed: backend services and API, VS Code backend integration and sidebar UI, tests, project handoff/docs, and extension packaging metadata/license.
- The extension package is configured as `orchestrix` version `0.0.1`, publisher `orchestrix-local`; this publisher is a local placeholder and must be changed to an owned Marketplace publisher before publishing.
- `PROJECT_OVERVIEW.md` is still empty. `.env` exists locally and is ignored; do not expose or commit its contents.

## Architecture and request flow

1. The extension sidebar submits a message through `ChatService` and `BackendClient`.
2. FastAPI routes in `backend/api/routes.py` handle `/chat`, `/health`, `/agents`, task status/create, workflow progress/cancel, and file-change list/approve/reject/apply requests.
3. The chat route calls `Orchestrator.execute_request()`.
4. `AgentSelector` uses keyword rules to choose active agents.
5. `WorkflowEngine` executes selected agents sequentially using the shared Ollama service.
6. `OutputParser` normalizes outputs; it does not write files or run commands.
7. The backend returns agent results and a workflow report to the extension.

Main areas:

- `backend/agents/`: 16 specialist agents based on `BaseAgent`.
- `backend/core/`: registry, factory, selector, workflow engine, task/context managers, output parser, orchestrator.
- `backend/api/`: FastAPI schemas, dependencies, and routes.
- `backend/workspace/`: path/content validation and proposal/approval/rejection/apply state handling.
- `orchestrix/src/`: extension entry point, providers, commands, API types, and backend-facing services.
- `orchestrix/media/`: chat sidebar and workflow/agent/progress UI.
- `tests/`: Python backend tests; `orchestrix/src/test/`: extension unit, integration, UI, and reliability tests.

## Recent repository progress

- `8c1def0 Prepare ORCHESTRIX extension packaging`: packaging ignore rules and extension license.
- `5071af7 Build ORCHESTRIX sidebar experience`: webview panels, sidebar provider, commands, and extension wiring.
- `c228e11 Add ORCHESTRIX backend and workspace services`: client and extension service layer.
- Earlier commits in the current history added FastAPI API schemas/routes/startup, end-to-end chat wiring, and extension tests.

## Current uncommitted extension improvements

- `ConversationService` is wired into the sidebar and stores conversation content in VS Code workspace state; chat context includes recent turns.
- Workflow progress has a backend snapshot endpoint and a polling UI. Cancellation now reaches the orchestrator, cancels the active agent task, and handles cancellation arriving just before workflow startup.
- File changes can be reviewed in a VS Code diff, approved/rejected, and applied after explicit confirmation. Backend conflict and workspace validation remains in force.
- Health details display backend versus Ollama availability and configured model; the extension refreshes health while the sidebar is visible.
- Workspace tree and context commands are registered. File analysis asks before sending context, caps it at 12,000 characters, and workspace file paths are checked.
- Setup and usage docs are updated in `orchestrix/README.md`.
- `npm.cmd run compile`, `npm.cmd run lint`, and Python `compileall` passed after these changes. Automated test suites were not run.

## Known gaps and recommended next work

1. Review the duplicate Ollama clients at `backend/models/ollama_service.py` and `backend/services/ollama_service.py`; choose one canonical implementation and remove duplication safely.
2. Agent selection is keyword-based. Workflow stages receive prior dependency output, but role-specific task briefs and durable artifacts between stages still need work.
3. File proposals can now be listed, diff-reviewed, approved/rejected, and applied after explicit confirmation. Proposal state remains in memory and is lost when the backend restarts.
4. Conversation history is persisted locally by the extension and sent as recent-turn context. Backend task history is still in memory; multi-window synchronization and conversation export/delete UI are not complete.
5. The full testing/error-finder/error-resolver repair loop and durable project memory remain incomplete.
6. Fill in `PROJECT_OVERVIEW.md` and keep root docs aligned with implemented behavior.
7. Before publishing, replace the placeholder VS Code publisher and review the previously reported npm audit advisories.

## Runtime and setup

From the repository root, the handoff notes the backend can be started with:

```powershell
python -m uvicorn backend.main:app --reload
```

The extension setting `orchestrix.backendUrl` defaults to `http://127.0.0.1:8000`. Ollama is expected at `http://localhost:11434` with `qwen2.5-coder:3b` available. Ollama and backend processes may need to be started again after a machine/session restart.

Extension checks/build/package scripts are in `orchestrix/package.json` (`compile`, `lint`, `test`, `build`, `package`).

## Verification record

Verified on 2027-01-01:
- `python -m pytest -q`: **17 passed** (`1.19s`).
- `python -m compileall -q backend`: **passed** (exit code `0`).
- `npm --prefix orchestrix test` (`tsc -p ./`, `eslint src`, `vscode-test`): **40 passing** (`421ms`) across all **29** extension test files (`extension`, `unit`, `providers`, `ui`, `reliability`, `integration`).
- `ollama list` & `GET http://localhost:11434/api/tags`: confirmed `qwen2.5-coder:3b` is installed.
- Live `uvicorn backend.main:app` probe: `GET /health` returned `200` (`registered_agents: 16`, `ollama_model: "qwen2.5-coder:3b"`) and `GET /agents` returned `200` (`16` agents).
- Next roadmap steps: Step 47 (consolidate duplicate Ollama services), Step 48 (persistent memory), Step 49 (backend security), and Step 50 (automated error-resolution loop).

## Next-agent instructions

Start with the user's latest task. Read this handoff and `git status --short` before editing. The extension improvements in this note are currently uncommitted. Do not discard or overwrite them. Keep `.env` contents out of notes, logs, and commits.
