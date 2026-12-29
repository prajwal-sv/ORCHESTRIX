# ORCHESTRIX Agent Handoff

Updated: 2026-12-29

## Purpose

Use this note when switching agents. It records the workspace state observed during the handoff review. No implementation changes were made as part of this review except creating this file.

## Project

ORCHESTRIX is planned as a local first multi-agent software development assistant. The design docs describe a sequential workflow, specialized agents, Ollama as the initial model provider, shared context, and approval-controlled workspace changes.

## Repository state

- Branch: `main`, one commit ahead of `origin/main` (`80d96a7`, `feat: add FastAPI backend and Ollama service`).
- The latest commit adds `backend/main.py` and `backend/services/ollama_service.py`.
- Current Git working tree also contains untracked root `.vscode/`, `backend/` modules (apart from the two committed files), and `tests/`. These are present in the workspace but are not committed. Do not assume they belong to the latest commit.
- `PROJECT_OVERVIEW.md` currently has zero bytes.
- Root `README.md` and `AGENT_ROLES.md` describe intended product architecture and roles. `orchestrix/README.md` is still the generated VS Code extension starter README.
- `orchestrix/` is a VS Code extension project now connected to the FastAPI backend via `src/services/backendClient.ts` (using Node's built-in `http`/`https` module to avoid Electron `fetch` issues), `src/services/taskService.ts`, and the upgraded sidebar in `src/extension.ts`. Commands `orchestrix.checkHealth` and `orchestrix.startTask` are registered in `orchestrix/package.json`.
- `.env` exists locally and is ignored by Git. Never copy its contents into handoff notes or logs.

## Implemented in the current workspace

- `backend/main.py`: FastAPI app with full lifespan startup/shutdown (loads `.env`, initializes logging, shared `OllamaService`, `AgentFactory` with all 16 agents, `TaskManager`, `WorkspaceManager`, `ContextManager`, `AgentSelector`, `WorkflowEngine`, `OutputParser`, `Orchestrator`, and registers `AppServices` and `backend/api/routes.py`).
- `backend/api/`: `schemas.py` (Pydantic request/response models), `dependencies.py` (`AppServices` and FastAPI dependency getters), and `routes.py` (`GET /health`, `POST /chat`, `GET /agents`, `POST /tasks`, `GET /tasks/{task_id}`, `GET /changes`, `POST /changes/{change_id}/approve`, `POST /changes/{change_id}/reject`).
- `backend/services/ollama_service.py`: separate async Ollama HTTP client/service implementation.
- `backend/models/ollama_service.py`: another Ollama service implementation with serialized generation requests, connection check, model listing, and close support.
- `backend/agents/`: `base_agent.py` plus all 16 specialized agent classes from `PLAN.md`:
  - Previously present (8): project manager, requirement analyst, system architect, planning, backend developer, frontend developer, testing, and code reviewer agents.
  - Added in latest session (8): `ui_ux_designer_agent.py` (`UIUXDesignerAgent`), `api_specialist_agent.py` (`APISpecialistAgent`), `database_engineer_agent.py` (`DatabaseEngineerAgent`), `security_engineer_agent.py` (`SecurityEngineerAgent`), `devops_engineer_agent.py` (`DevOpsEngineerAgent`), `documentation_specialist_agent.py` (`DocumentationSpecialistAgent`), `error_finder_agent.py` (`ErrorFinderAgent`), and `error_resolver_agent.py` (`ErrorResolverAgent`).
  - All 8 new agents match the existing `BaseAgent` subclass pattern (`__init__(self, ollama_service=None)` + `async def execute(self, task: str)` checking `ollama_service`, calling `build_prompt(task)`, and returning `await self.ollama_service.generate_response(prompt)`).
- `backend/core/`: `agent_registry.py`, `agent_factory.py`, `agent_selector.py`, `workflow_engine.py`, `output_parser.py`, `task_manager.py`, `context_manager.py`, and `orchestrator.py`.
  - `agent_factory.py` (`AgentFactory`) instantiates all 16 agents from `AGENT_CLASSES` with a shared `ollama_service` (`Any = None`) and registers them via `AgentRegistry.register_agent()`.
  - `agent_selector.py` (`AgentSelector`) selects the minimum set of active agents for a request using `ROLE_KEYWORDS` and returns them in `AGENT_EXECUTION_ORDER` (fallback: `project_manager`).
  - `workflow_engine.py` (`WorkflowEngine`) executes sequential dependency-ordered stages with retry limits, critical failure skipping, cancellation, and execution reports.
  - `output_parser.py` (`OutputParser`) safely parses fenced code blocks, file headers (including extensionless `File:` paths), and JSON structures while rejecting unsafe paths (`..`, absolute paths, null bytes).
  - `orchestrator.py` (`Orchestrator`) integrates `AgentSelector`, `WorkflowEngine`, and `OutputParser` in `execute_request()`, adding execution IDs, parent task tracking, timeouts, cancellation, duplicate-execution protection, and parsed output collection. Existing `execute_task()` and workspace methods remain compatible.
- `backend/workspace/`: workspace file reads and proposed changes with approval/rejection, path/content checks, and conflict detection before apply.
- `tests/`: test files for core/workspace behavior and Ollama service. Their presence does not mean they have been run in this review.

## Current gaps and decisions for the next agent

1. Decide which Ollama service is canonical (`backend/services/ollama_service.py` or `backend/models/ollama_service.py`) and remove or consolidate duplicate behavior as appropriate.
2. The FastAPI `/chat` route currently calls Ollama directly; it does not route work through the agent registry or orchestrator.
3. The VS Code extension has no backend request integration yet. Connect it to a defined API contract and surface connectivity/errors in the UI.
4. There is no root Python dependency/launch manifest visible in the repository file list. Define the supported install and run commands and dependencies.
5. Fill in `PROJECT_OVERVIEW.md` or update the root README with the actual implemented status and setup instructions.
6. Review Git status before editing or committing: most of the Python core, workspace, agent, and test files are currently untracked.

## Verification status

- `python -m tests.test_workflow_engine` passed (exit code `0`): `All WorkflowEngine checks passed!` and `All OutputParser checks passed!`.
- `uvicorn backend.main:app --reload` verified end-to-end: `GET /health` returned `running` with `ollama_connected: True` and `registered_agents: 16`; `GET /agents` returned all 16 active agents; `POST /chat` completed via `AgentSelector` + `WorkflowEngine` + `OutputParser`.
- `npm --prefix orchestrix run compile` passed (exit code `0`), and the VS Code Extension Development Host successfully connected to the backend and executed requests after switching `backendClient.ts` to Node's built-in `http`/`https` module.
- Minor known issue: `GET /health` reports `ollama_model: unknown` because `routes.py` checks `getattr(ollama_service, "model", "unknown")` instead of `OllamaService`'s actual model attribute name.
- Next phase: live progress reporting (`backend/core/event_manager.py`), file approval/diff UI in the sidebar, persistent memory (`backend/memory/`), and error-resolution workflow.

## Suggested starting point

Read this file, `README.md`, `AGENT_ROLES.md`, `backend/main.py`, and the untracked backend modules. Then check `git status --short` before making changes. Continue from the user's latest task; this handoff is project context, not a new feature request.
