# ORCHESTRIX — Project Overview

## 1. Introduction

ORCHESTRIX is a local-first multi-agent AI software development platform designed to automate and coordinate different stages of software development.

The platform uses multiple specialized AI agents. Each agent is responsible for a particular development activity, and all agents collaborate through a central orchestrator.

The main objective is to simulate a coordinated software development team powered by AI.

## 2. Problem Statement

Traditional AI coding assistants generally handle multiple software development responsibilities through a single assistant.

However, software development involves different responsibilities, including:

- Understanding requirements.
- Designing system architecture.
- Planning development tasks.
- Writing frontend and backend code.
- Managing databases and APIs.
- Testing applications.
- Identifying and fixing errors.
- Reviewing code.
- Managing deployment.
- Creating documentation.

Handling all these responsibilities through one general-purpose assistant can make complex workflows difficult to organize.

ORCHESTRIX addresses this problem by dividing responsibilities among specialized AI agents.

## 3. Project Objectives

The primary objectives are:

1. Build a collaborative multi-agent development environment.
2. Give every agent a clearly defined responsibility.
3. Coordinate agents through a central orchestrator.
4. Enable agents to exchange information and task results.
5. Maintain shared project context and development history.
6. Automate testing, error detection, and error resolution.
7. Run AI models locally using Ollama.
8. Build a modular architecture that can grow over time.

## 4. Core Architecture

ORCHESTRIX will initially use a modular sequential architecture.

The main components are:

### 4.1 User Interface

The interface allows users to:

- Submit software development requests.
- View project information.
- Monitor agent activities.
- Track task progress.
- Review generated results.
- Approve important operations.

### 4.2 Central Orchestrator

The orchestrator is the central control system.

Its responsibilities include:

- Receiving user requests.
- Understanding the requested workflow.
- Selecting the appropriate agent.
- Assigning tasks.
- Passing project context.
- Collecting agent outputs.
- Managing task dependencies.
- Handling failures and retries.
- Tracking workflow completion.

### 4.3 Agent System

The agent system contains specialized AI roles.

Each agent has:

- A defined responsibility.
- Instructions and behavior rules.
- Task-specific input.
- Access to relevant project context.
- Expected output.
- Defined handoff responsibilities.

### 4.4 AI Model Layer

The AI model layer connects ORCHESTRIX to local AI models through Ollama.

Initially, the platform will use one shared local model.

Planned initial model:

**Qwen2.5-Coder 3B**

All agents will share the same model while using different role instructions and task contexts.

This avoids loading multiple large models simultaneously.

### 4.5 Shared Memory and Project Context

The memory system stores relevant project information, including:

- Project requirements.
- Architecture decisions.
- Development plans.
- Agent outputs.
- Task status.
- Important implementation details.
- Testing results.
- Error reports.

Agents should receive the context relevant to their current tasks rather than repeatedly receiving the entire project history.

### 4.6 Workspace

The workspace is where project files and development outputs are managed.

It will support:

- Source code.
- Configuration files.
- Documentation.
- Test files.
- Agent-generated outputs.
- Project artifacts.

## 5. Agent Collaboration Workflow

The initial workflow will be sequential.

1. The user submits a software development request.
2. The Project Manager receives and coordinates the request.
3. The Requirement Analyst identifies requirements.
4. The System Architect designs the technical structure.
5. The Planning Agent divides the work into tasks.
6. The UI/UX Designer prepares interface designs when needed.
7. The Database Engineer plans the database when needed.
8. The API Specialist defines API requirements when needed.
9. The Backend Developer develops backend functionality.
10. The Frontend Developer develops the user interface.
11. The Code Reviewer reviews the generated code.
12. The Testing Agent tests the application.
13. The Error Finder identifies and reports problems.
14. The Error Resolver coordinates and applies approved fixes.
15. The Testing Agent tests the fixes again.
16. The Security Engineer checks security concerns.
17. The DevOps Engineer handles deployment-related tasks when required.
18. The Documentation Specialist prepares documentation.
19. The Project Manager collects the results and coordinates final delivery.

Not every request needs every agent. The orchestrator should select agents according to the project requirements.

## 6. Error Detection and Resolution Loop

A dedicated error-handling workflow will be used.

**Testing Agent → Error Finder → Error Resolver → Testing Agent**

### Testing Agent
Runs tests and reports failures.

### Error Finder Agent
Examines errors, logs, and stack traces to identify likely causes and affected components.

### Error Resolver Agent
Uses the error report to coordinate a fix with the responsible development agent or implement an authorized correction.

### Testing Agent
Runs tests again to verify whether the problem has been resolved and whether regressions were introduced.

The process repeats when necessary, with limits on retries to prevent endless loops.

## 7. Execution Strategy

### Initial Phase: Sequential Execution

Agents execute one after another and share one local AI model.

Benefits:

- Lower hardware requirements.
- Easier debugging.
- Simpler coordination.
- Reduced model memory usage.

### Future Phase: Parallel Execution

The architecture may later support multiple independent agents working simultaneously when hardware and task dependencies allow it.

## 8. Local-First Strategy

ORCHESTRIX will prioritize local execution.

The initial AI integration will use Ollama, allowing the system to communicate with locally running models.

Potential future integrations include cloud-based AI providers as optional services.

## 9. Reliability and Safety

The platform should include:

- Task execution limits.
- Error and retry handling.
- Agent output validation.
- File access boundaries.
- Permission checks.
- Human approval for sensitive operations.
- Testing before delivery.
- Clear tracking of completed and failed tasks.

Agents must not silently overwrite important project files or perform risky operations without appropriate authorization.

## 10. Future Enhancements

Potential future improvements include:

- Parallel multi-agent execution.
- Advanced project memory.
- Multiple model support.
- Cloud model integration.
- Interactive task dashboard.
- Automated deployment workflows.
- Agent performance monitoring.
- Custom agent creation.
- Multi-project management.

## 11. Development Philosophy

ORCHESTRIX will be developed as a modular system.

Each major component should have a clear responsibility and communicate through defined interfaces.

The project will be built incrementally, beginning with a reliable orchestrator and gradually introducing specialized agents.

**The goal is not simply to create multiple AI assistants. The goal is to create one coordinated AI software development team.**
## Current implementation status

The backend currently has 16 registered specialist agents, one shared Ollama service, a sequential workflow engine with retries, FastAPI routes, workspace validation, approval-gated file proposals, and persistent project memory under `.orchestrix/` in the selected workspace. Proposal status and approval/application history also survive backend restarts.

The repair endpoint (`POST /errors/resolve`) runs the Testing Agent, Error Finder, and Error Resolver in order. Set `run_tests` to `true` to execute the detected suite first and pass its real output to the agents. `GET /tests/framework` reports detection and `POST /tests/run` explicitly runs recognized test files using an argument list, without a shell, with a timeout and workspace path checks. After an approved proposal is applied, `POST /changes/{change_id}/retest` runs tests again. Failed reruns can generate a follow-up proposal; every proposal still needs approval. Repair proposals cannot change detected test files.

The standard chat flow and VS Code extension are covered by automated tests. Live Ollama checks have verified the configured model, all 16 agents, a multi-agent workflow, and the test/repair cycle locally. The cached VS Code test host does not replace a check in the user's installed VS Code profile.

### Local verification

From the repository root in PowerShell:

```powershell
.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider
.venv\Scripts\python.exe -m compileall -q backend
```

From `orchestrix/`:

```powershell
npm.cmd run compile
npm.cmd run lint
npm.cmd test
npm.cmd run package
```

### Publishing readiness

The extension package uses the placeholder publisher ID `orchestrix-local`. Replace it with a publisher account you control before Marketplace publication, then package and validate the resulting VSIX under that publisher. A personal access token with the required publishing scope is also needed for `vsce publish`. Do not publish using the placeholder identity.

### Latest security and reliability work

All backend API routes now accept requests only from loopback clients. Project memory redacts common credentials, proposal/memory storage rejects symlink escapes, and file paths reject traversal and Windows-specific alternate-stream/device forms. Resolver proposals cannot target test files; all file writes still require approval.

Test execution is shell-free, restricted to detected test files, output-bounded, cancellable, and time-limited. Model output defaults to 2,048 tokens, with at most eight queued calls. Workflows admit up to four active requests. Aggregate latency counters are available at `GET /metrics`; they contain no prompt or response content.

### Local API authentication and configuration

The backend creates a random API bearer token on first startup outside the repository. On Windows the default file is `%LOCALAPPDATA%\ORCHESTRIX\auth.token`; on POSIX it is `$XDG_CONFIG_HOME/orchestrix/auth.token`. Set `ORCHESTRIX_AUTH_TOKEN_FILE` to choose a different path. The VS Code extension reads this token file automatically. If you change the backend token path, set the same path in VS Code's `orchestrix.authTokenFile` setting.

All API routes, including health checks, require the bearer token and a loopback connection. Keep the token file private: another process running as the same OS user may be able to read it.

Backend settings are centralized in `backend/config.py`. Copy `.env.example` to `.env` for development and set production values through the production environment. `.env` is ignored by Git; do not store the bearer token in it.

The extension sidebar shows per-agent workflow state, a completion meter, and recent run summaries. Proposal cards include a text preview and status history; applying an approved proposal still asks for confirmation.

Conversations and the six most recent completed workflow summaries are stored in VS Code workspace state and restored when the sidebar opens. Saved conversations can be selected or deleted. Stored workflow summaries include stage status, attempts, duration, and bounded error text; they omit prompts and agent output.
