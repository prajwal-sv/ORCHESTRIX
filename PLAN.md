# **ORCHESTRIX — Complete End-to-End Project Blueprint**

This is the master development plan for ORCHESTRIX. It defines the complete architecture, every planned file, what each file should contain, how the files communicate, and the order in which we will build and test everything.

The goal is to create a working, scalable, local-first, multi-agent AI development platform inside VS Code.

**Important:** We will build the project in stages. I will not ask you to create hundreds of empty files at once. We will create each file with its actual code when we reach its development stage.

# **1. Project vision**

**Project name:** ORCHESTRIX

**Tagline:** One platform. Multiple AI minds. Smarter software development.

ORCHESTRIX will be a VS Code extension connected to a Python backend. The backend will use Ollama to run a local AI model.

The user will be able to enter a software development request, such as:

- Build a full-stack website.
- Create a Python REST API.
- Find and fix errors in an existing project.
- Review code for security problems.
- Create database models.
- Write unit tests.
- Improve an existing application.
- Generate technical documentation.

ORCHESTRIX will understand the request, select the appropriate agents, assign tasks, coordinate their work, and present the results inside VS Code.

The agents will share one local AI model rather than loading 16 different models.

# **2. Technology stack**

| Component          | Technology                     | Purpose                              |
| ------------------ | ------------------------------ | ------------------------------------ |
| IDE integration    | VS Code Extension API          | Provides the ORCHESTRIX interface    |
| Extension language | TypeScript                     | Controls the extension               |
| Extension UI       | HTML, CSS, JavaScript          | Displays chat and agent activity     |
| Backend            | Python                         | Runs the multi-agent system          |
| API framework      | FastAPI                        | Connects VS Code and Python          |
| AI runtime         | Ollama                         | Runs the local AI model              |
| AI model           | Qwen 2.5 Coder 3B              | Generates code and reasoning         |
| HTTP communication | HTTPX                          | Communicates with Ollama             |
| Data validation    | Pydantic                       | Validates API requests and responses |
| Testing            | Pytest                         | Tests the backend                    |
| Extension testing  | Mocha / VS Code test framework | Tests the extension                  |
| Version control    | Git                            | Tracks project changes               |

**Hardware strategy**

Your computer has 8 GB RAM and 4 GB GPU VRAM. Therefore:

- Use one shared Ollama model.
- Execute agent tasks sequentially.
- Do not load a separate model for every agent.
- Only activate agents needed for a particular request.
- Limit the amount of project information sent to the model.
- Use bounded retries when fixing errors.

Sixteen agents will be sixteen specialized roles, not sixteen separate AI models.

# **3. Complete project folder architecture**

This is the target architecture. It includes the backend, agents, orchestration, workspace management, memory, extension, tests, documentation, and configuration.

```
ORCHESTRIX/
│
├── .gitignore
├── .env.example
├── .python-version
├── pyproject.toml
├── requirements.txt
├── requirements-dev.txt
├── README.md
├── LICENSE
├── PROJECT_OVERVIEW.md
├── AGENT_ROLES.md
├── CONTRIBUTING.md
│
├── backend/
│   ├── __init__.py
│   ├── main.py
│   ├── config.py
│   ├── dependencies.py
│   │
│   ├── api/
│   │   ├── __init__.py
│   │   ├── router.py
│   │   ├── health.py
│   │   ├── chat.py
│   │   ├── agents.py
│   │   ├── tasks.py
│   │   ├── workspace.py
│   │   └── approvals.py
│   │
│   ├── agents/
│   │   ├── __init__.py
│   │   ├── base_agent.py
│   │   ├── project_manager_agent.py
│   │   ├── requirement_analyst_agent.py
│   │   ├── system_architect_agent.py
│   │   ├── planning_agent.py
│   │   ├── backend_developer_agent.py
│   │   ├── frontend_developer_agent.py
│   │   ├── testing_agent.py
│   │   ├── code_reviewer_agent.py
│   │   ├── ui_ux_designer_agent.py
│   │   ├── api_specialist_agent.py
│   │   ├── database_engineer_agent.py
│   │   ├── security_engineer_agent.py
│   │   ├── devops_engineer_agent.py
│   │   ├── documentation_specialist_agent.py
│   │   ├── error_finder_agent.py
│   │   └── error_resolver_agent.py
│   │
│   ├── core/
│   │   ├── __init__.py
│   │   ├── orchestrator.py
│   │   ├── agent_registry.py
│   │   ├── agent_factory.py
│   │   ├── agent_selector.py
│   │   ├── task_manager.py
│   │   ├── workflow_engine.py
│   │   ├── context_manager.py
│   │   ├── execution_manager.py
│   │   ├── event_manager.py
│   │   └── error_handler.py
│   │
│   ├── models/
│   │   ├── __init__.py
│   │   ├── ollama_service.py
│   │   ├── model_manager.py
│   │   └── model_health.py
│   │
│   ├── workspace/
│   │   ├── __init__.py
│   │   ├── workspace_manager.py
│   │   ├── file_state.py
│   │   ├── change_validator.py
│   │   ├── file_reader.py
│   │   ├── file_writer.py
│   │   ├── diff_manager.py
│   │   ├── approval_manager.py
│   │   ├── backup_manager.py
│   │   └── workspace_scanner.py
│   │
│   ├── memory/
│   │   ├── __init__.py
│   │   ├── memory_manager.py
│   │   ├── project_memory.py
│   │   ├── task_memory.py
│   │   ├── conversation_memory.py
│   │   └── memory_storage.py
│   │
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── chat_schema.py
│   │   ├── agent_schema.py
│   │   ├── task_schema.py
│   │   ├── workspace_schema.py
│   │   └── response_schema.py
│   │
│   ├── security/
│   │   ├── __init__.py
│   │   ├── permission_manager.py
│   │   ├── command_validator.py
│   │   ├── secret_filter.py
│   │   └── path_security.py
│   │
│   └── utils/
│       ├── __init__.py
│       ├── logger.py
│       ├── id_generator.py
│       ├── file_utils.py
│       └── time_utils.py
│
├── orchestrix/
│   ├── package.json
│   ├── tsconfig.json
│   ├── esbuild.js
│   ├── README.md
│   │
│   ├── .vscode/
│   │   ├── launch.json
│   │   └── tasks.json
│   │
│   ├── src/
│   │   ├── extension.ts
│   │   ├── constants.ts
│   │   ├── config.ts
│   │   ├── backend_client.ts
│   │   ├── command_manager.ts
│   │   ├── message_handler.ts
│   │   ├── agent_manager.ts
│   │   ├── task_manager.ts
│   │   ├── workspace_bridge.ts
│   │   ├── approval_handler.ts
│   │   ├── status_manager.ts
│   │   │
│   │   ├── providers/
│   │   │   ├── orchestrix_view_provider.ts
│   │   │   └── orchestrix_command_provider.ts
│   │   │
│   │   ├── webview/
│   │   │   ├── html_provider.ts
│   │   │   ├── message_protocol.ts
│   │   │   ├── scripts/
│   │   │   │   └── app.js
│   │   │   └── styles/
│   │   │       ├── main.css
│   │   │       ├── chat.css
│   │   │       ├── agents.css
│   │   │       └── approval.css
│   │   │
│   │   └── test/
│   │       ├── extension.test.ts
│   │       ├── backend_client.test.ts
│   │       └── message_protocol.test.ts
│   │
│   ├── media/
│   │   └── orchestrix-icon.svg
│   │
│   └── out/
│
├── tests/
│   ├── __init__.py
│   ├── conftest.py
│   ├── test_ollama_service.py
│   ├── test_agent_registry.py
│   ├── test_agent_factory.py
│   ├── test_agent_selector.py
│   ├── test_task_manager.py
│   ├── test_context_manager.py
│   ├── test_orchestrator.py
│   ├── test_workspace_manager.py
│   ├── test_file_security.py
│   ├── test_memory_manager.py
│   ├── test_api.py
│   ├── test_workflow_engine.py
│   └── test_orchestrix_core.py
│
├── docs/
│   ├── ARCHITECTURE.md
│   ├── INSTALLATION.md
│   ├── USER_GUIDE.md
│   ├── API_REFERENCE.md
│   ├── AGENT_SYSTEM.md
│   ├── WORKSPACE_SAFETY.md
│   ├── DEVELOPMENT_ROADMAP.md
│   └── TROUBLESHOOTING.md
│
├── projects/
│   └── .gitkeep
│
├── data/
│   └── .gitkeep
│
└── logs/
    └── .gitkeep
```

`orchestrix/out/` will contain generated extension build files. It should not be manually maintained. `data/` will contain application-managed data, while `projects/` is available for development projects and test workspaces.

# **4. Root-level files**

These files control the overall project.

| File                   | What it should contain                                                                         |
| ---------------------- | ---------------------------------------------------------------------------------------------- |
| `.gitignore`           | Files Git should ignore, such as virtual environments, caches, secrets, build output and logs. |
| `.env.example`         | Example configuration variables without real secrets.                                          |
| `.python-version`      | The intended Python version for the backend.                                                   |
| `pyproject.toml`       | Python project metadata, tool configuration and formatting/linting settings.                   |
| `requirements.txt`     | Runtime Python dependencies.                                                                   |
| `requirements-dev.txt` | Development and testing dependencies.                                                          |
| `README.md`            | Main introduction, installation instructions, features and usage.                              |
| `LICENSE`              | Project license terms.                                                                         |
| `PROJECT_OVERVIEW.md`  | Product goals, architecture principles and project scope.                                      |
| `AGENT_ROLES.md`       | Responsibilities and boundaries of all 16 agents.                                              |
| `CONTRIBUTING.md`      | Guidelines for future contributors.                                                            |

The root folder should also eventually contain the GitHub workflow configuration if we add automated builds and testing.

# **5. Backend architecture**

The backend is the brain of ORCHESTRIX.

It receives messages from the VS Code extension, selects agents, manages tasks, calls Ollama, manages project files, and returns results.

## **5.1 Backend entry and configuration**

### `backend/__init__.py`

Marks the backend directory as a Python package.

### `backend/main.py`

The main FastAPI application.

It should:

- Create the FastAPI application.
- Register all API routers.
- Initialize shared services.
- Initialize the agent registry and orchestrator.
- Connect to Ollama during startup or through controlled health checks.
- Close HTTP clients during shutdown.
- Provide application health information.

### `backend/config.py`

Stores application settings.

Examples:

- Ollama URL.
- Model name.
- API host and port.
- Request timeout.
- Maximum context size.
- Workspace root.
- Maximum agent retries.
- Logging level.

Settings should be configurable rather than hardcoded throughout the application.

### `backend/dependencies.py`

Provides shared application objects to API routes.

For example:

- Orchestrator.
- Workspace manager.
- Ollama service.
- Agent registry.
- Memory manager.

This prevents every API route from constructing its own copy of the services.

# **6. API layer**

The API layer receives requests from VS Code and communicates with the backend services.

| File                       | Responsibility                                           |
| -------------------------- | -------------------------------------------------------- |
| `backend/api/__init__.py`  | API package initialization.                              |
| `backend/api/router.py`    | Registers all API route groups.                          |
| `backend/api/health.py`    | Checks backend and Ollama availability.                  |
| `backend/api/chat.py`      | Receives user messages and starts agent workflows.       |
| `backend/api/agents.py`    | Returns registered agents and their statuses.            |
| `backend/api/tasks.py`     | Creates tasks and retrieves task progress and results.   |
| `backend/api/workspace.py` | Reads workspace information and manages file operations. |
| `backend/api/approvals.py` | Approves or rejects proposed file changes.               |

### **Example API design**

These are the planned endpoints:

| Method | Endpoint                               | Purpose                  |
| ------ | -------------------------------------- | ------------------------ |
| GET    | `/`                                    | Backend information      |
| GET    | `/health`                              | Backend health           |
| GET    | `/health/ollama`                       | Ollama connection status |
| POST   | `/chat`                                | Submit a user request    |
| GET    | `/agents`                              | List all agents          |
| GET    | `/agents/{agent_id}`                   | Get agent information    |
| GET    | `/tasks/{task_id}`                     | Get task status          |
| GET    | `/tasks`                               | List tasks               |
| POST   | `/workspace/read`                      | Read a workspace file    |
| GET    | `/workspace/changes`                   | List proposed changes    |
| POST   | `/approvals/{change_id}/approve`       | Approve a change         |
| POST   | `/approvals/{change_id}/reject`        | Reject a change          |
| POST   | `/workspace/changes/{change_id}/apply` | Apply an approved change |

The API design will evolve as we implement real-time progress reporting and workflow control.

# **7. The 16 specialized agents**

Every agent will have its own Python file.

All agents inherit from `BaseAgent`. They share the same Ollama service and follow a common execution interface.

## **Agent 1 — Project Manager**

**File:** `backend/agents/project_manager_agent.py`

Responsibilities:

- Understand the user's overall objective.
- Coordinate the workflow.
- Identify required specialists.
- Track completion.
- Produce the final summary.

It should not directly modify project files.

## **Agent 2 — Requirement Analyst**

**File:** `backend/agents/requirement_analyst_agent.py`

Responsibilities:

- Analyze user requirements.
- Identify missing requirements.
- Identify constraints.
- Separate functional and non-functional requirements.
- Produce a structured requirement document.

## **Agent 3 — System Architect**

**File:** `backend/agents/system_architect_agent.py`

Responsibilities:

- Design application architecture.
- Select appropriate components.
- Define module relationships.
- Plan folder structures.
- Identify technical risks.

## **Agent 4 — Planning Agent**

**File:** `backend/agents/planning_agent.py`

Responsibilities:

- Convert requirements into development tasks.
- Establish task dependencies.
- Determine task execution order.
- Assign work to appropriate agents.

## **Agent 5 — Backend Developer**

**File:** `backend/agents/backend_developer_agent.py`

Responsibilities:

- Create backend code.
- Develop API endpoints.
- Implement business logic.
- Connect databases and services.
- Propose backend file changes.

## **Agent 6 — Frontend Developer**

**File:** `backend/agents/frontend_developer_agent.py`

Responsibilities:

- Develop frontend interfaces.
- Implement components.
- Connect frontend to backend APIs.
- Manage frontend state.
- Propose frontend file changes.

## **Agent 7 — Testing Agent**

**File:** `backend/agents/testing_agent.py`

Responsibilities:

- Analyze code.
- Create test cases.
- Run approved tests through the execution system.
- Identify failed tests.
- Report test results.

## **Agent 8 — Code Reviewer**

**File:** `backend/agents/code_reviewer_agent.py`

Responsibilities:

- Review code quality.
- Identify inefficient code.
- Check maintainability.
- Identify possible bugs.
- Suggest improvements.

## **Agent 9 — UI/UX Designer**

**File:** `backend/agents/ui_ux_designer_agent.py`

Responsibilities:

- Design interface structure.
- Define layout and visual hierarchy.
- Suggest colors, spacing and typography.
- Improve usability and accessibility.

## **Agent 10 — API Specialist**

**File:** `backend/agents/api_specialist_agent.py`

Responsibilities:

- Design API contracts.
- Define request and response formats.
- Review endpoint consistency.
- Identify API integration problems.

## **Agent 11 — Database Engineer**

**File:** `backend/agents/database_engineer_agent.py`

Responsibilities:

- Design database schemas.
- Define relationships.
- Create database models.
- Plan migrations.
- Review database performance.

## **Agent 12 — Security Engineer**

**File:** `backend/agents/security_engineer_agent.py`

Responsibilities:

- Review application security.
- Identify insecure code.
- Detect exposed secrets.
- Check input validation.
- Review access permissions.

## **Agent 13 — DevOps Engineer**

**File:** `backend/agents/devops_engineer_agent.py`

Responsibilities:

- Create deployment configurations.
- Prepare Docker files when needed.
- Configure development environments.
- Assist with CI/CD.
- Review build and deployment processes.

## **Agent 14 — Documentation Specialist**

**File:** `backend/agents/documentation_specialist_agent.py`

Responsibilities:

- Generate README files.
- Create API documentation.
- Explain code.
- Prepare installation instructions.
- Maintain technical documentation.

## **Agent 15 — Error Finder**

**File:** `backend/agents/error_finder_agent.py`

Responsibilities:

- Analyze error messages.
- Identify the source of failures.
- Inspect relevant code.
- Explain root causes.
- Provide structured error reports.

## **Agent 16 — Error Resolver**

**File:** `backend/agents/error_resolver_agent.py`

Responsibilities:

- Analyze Error Finder reports.
- Propose corrections.
- Generate corrected file content.
- Explain proposed modifications.
- Return changes to the workspace approval system.

The Error Resolver must not bypass file validation or approval.

# **8. Core orchestration system**

The `backend/core/` directory controls how agents work together.

This is one of the most important parts of ORCHESTRIX.

| File                   | Responsibility                                               |
| ---------------------- | ------------------------------------------------------------ |
| `__init__.py`          | Core package initialization.                                 |
| `orchestrator.py`      | Main coordinator that manages agent execution and workflows. |
| `agent_registry.py`    | Stores registered agents and retrieves them.                 |
| `agent_factory.py`     | Creates agent objects using shared dependencies.             |
| `agent_selector.py`    | Selects agents based on the user's request.                  |
| `task_manager.py`      | Creates, assigns, updates and tracks tasks.                  |
| `workflow_engine.py`   | Executes multi-step agent workflows.                         |
| `context_manager.py`   | Controls the information sent to each agent.                 |
| `execution_manager.py` | Controls execution of approved commands and tests.           |
| `event_manager.py`     | Publishes progress and status events.                        |
| `error_handler.py`     | Handles failures, retries and recovery.                      |

### **How the core files work together**

Example: A user asks ORCHESTRIX to build a website.

1. `orchestrator.py` receives the request.
2. `agent_selector.py` identifies the required agents.
3. `task_manager.py` creates tasks.
4. `workflow_engine.py` determines their execution order.
5. `agent_registry.py` retrieves the required agents.
6. `agent_factory.py` ensures agents use the shared Ollama service.
7. `context_manager.py` prepares relevant information.
8. Agents perform their assigned tasks.
9. `event_manager.py` reports progress.
10. `error_handler.py` handles failures.
11. `orchestrator.py` collects the results.

All model requests pass through the same shared Ollama service and are executed sequentially.

# **9. AI model integration**

The `backend/models/` directory manages the local AI runtime.

| File                | Responsibility                                             |
| ------------------- | ---------------------------------------------------------- |
| `__init__.py`       | Package initialization.                                    |
| `ollama_service.py` | Sends prompts to Ollama and retrieves responses.           |
| `model_manager.py`  | Manages model selection and configuration.                 |
| `model_health.py`   | Checks model availability and reports connection problems. |

### `ollama_service.py`

This is the only component that should directly communicate with the Ollama HTTP API.

It should:

- Connect to Ollama.
- Send chat requests.
- Receive model responses.
- Handle timeouts and connection errors.
- Serialize model calls.
- Reuse one HTTP client.
- Close the client safely.

The agents should never independently create Ollama connections.

# **10. Workspace and file management**

This system allows ORCHESTRIX to work with real project files safely.

The central rule is:

**Agents propose file changes. The Workspace Manager controls actual file modifications.**

| File                   | Responsibility                                  |
| ---------------------- | ----------------------------------------------- |
| `__init__.py`          | Package initialization.                         |
| `workspace_manager.py` | Central coordinator for workspace operations.   |
| `file_state.py`        | Tracks the status of each proposed file change. |
| `change_validator.py`  | Validates file paths and proposed content.      |
| `file_reader.py`       | Reads files and gathers file information.       |
| `file_writer.py`       | Writes approved file changes safely.            |
| `diff_manager.py`      | Compares original and proposed file content.    |
| `approval_manager.py`  | Controls approval and rejection of changes.     |
| `backup_manager.py`    | Preserves previous versions for rollback.       |
| `workspace_scanner.py` | Scans the project and builds a file inventory.  |

### **File change lifecycle**

Every proposed change should follow this process:

1. Agent requests a file change.
2. Workspace Manager validates the file path.
3. Original file content and hash are recorded.
4. Proposed content is stored.
5. A diff is generated.
6. The user reviews the proposed change.
7. User approves or rejects it.
8. Approved changes are checked for conflicts.
9. The file is safely updated.
10. The result is recorded.

The file states will be:

- `UNCHANGED`
- `PROPOSED`
- `PENDING_APPROVAL`
- `APPROVED`
- `APPLIED`
- `REJECTED`
- `CONFLICT`
- `FAILED`

This design prevents agents from silently overwriting files.

# **11. Memory system**

ORCHESTRIX needs memory so it does not repeatedly analyze the entire project.

The memory system will be divided into separate types.

| File                     | Responsibility                                   |
| ------------------------ | ------------------------------------------------ |
| `__init__.py`            | Package initialization.                          |
| `memory_manager.py`      | Controls memory creation, retrieval and updates. |
| `project_memory.py`      | Stores long-term project information.            |
| `task_memory.py`         | Stores information related to individual tasks.  |
| `conversation_memory.py` | Stores relevant conversation history.            |
| `memory_storage.py`      | Handles persistent memory storage.               |

### **Types of memory**

**Project memory**

Stores:

- Project name.
- Project purpose.
- Technology stack.
- Folder structure.
- Important architecture decisions.
- Development conventions.

**Task memory**

Stores:

- Current task.
- Assigned agents.
- Completed work.
- Pending work.
- Errors.
- Task results.

**Conversation memory**

Stores:

- Relevant previous user instructions.
- Important decisions.
- Context needed for ongoing conversations.

Memory should be selective. Do not send all stored information to every agent.

# **12. Data schemas**

The `backend/schemas/` directory defines the structure of information moving through the backend.

| File                  | Responsibility                                        |
| --------------------- | ----------------------------------------------------- |
| `__init__.py`         | Package initialization.                               |
| `chat_schema.py`      | Validates incoming chat requests.                     |
| `agent_schema.py`     | Defines agent information and status structures.      |
| `task_schema.py`      | Defines task creation and task response structures.   |
| `workspace_schema.py` | Defines file change and workspace request structures. |
| `response_schema.py`  | Defines consistent API response formats.              |

For example, a chat request should eventually contain:

- User message.
- Workspace identifier.
- Optional selected agents.
- Optional conversation identifier.

A chat response should contain:

- Task identifier.
- Execution status.
- Agent activity.
- Final response.
- Proposed file changes, if any.

Pydantic will validate the data.

# **13. Security system**

The `backend/security/` directory protects the user's workspace and computer.

| File                    | Responsibility                                         |
| ----------------------- | ------------------------------------------------------ |
| `__init__.py`           | Package initialization.                                |
| `permission_manager.py` | Determines which operations require user permission.   |
| `command_validator.py`  | Validates terminal commands before execution.          |
| `secret_filter.py`      | Prevents secrets from being exposed to agents or logs. |
| `path_security.py`      | Protects against unsafe workspace paths.               |

### **Important security rules**

ORCHESTRIX should not automatically:

- Delete files without permission.
- Overwrite files without approval.
- Execute arbitrary terminal commands.
- Read `.env` files and expose their contents.
- Modify files outside the selected workspace.
- Run potentially destructive operations without explicit approval.

Terminal execution and file modifications should be separate permission-controlled operations.

# **14. Utility files**

These are shared helper modules.

| File              | Responsibility                         |
| ----------------- | -------------------------------------- |
| `__init__.py`     | Package initialization.                |
| `logger.py`       | Central logging configuration.         |
| `id_generator.py` | Generates task and change identifiers. |
| `file_utils.py`   | Common file operations.                |
| `time_utils.py`   | Timestamp and time-related helpers.    |

Utility functions should be reusable rather than duplicated across agents.

# **15. VS Code extension architecture**

The `orchestrix/` directory contains the actual VS Code extension.

It provides the interface through which the user interacts with ORCHESTRIX.

## **15.1 Extension configuration**

| File                  | Responsibility                                                                      |
| --------------------- | ----------------------------------------------------------------------------------- |
| `package.json`        | Extension metadata, activation events, commands, settings and sidebar registration. |
| `tsconfig.json`       | TypeScript compilation settings.                                                    |
| `esbuild.js`          | Builds and bundles the extension.                                                   |
| `README.md`           | Extension-specific documentation.                                                   |
| `.vscode/launch.json` | Configuration for launching the Extension Development Host.                         |
| `.vscode/tasks.json`  | Development build and task configurations.                                          |

## **15.2 Main extension files**

| File                      | Responsibility                                            |
| ------------------------- | --------------------------------------------------------- |
| `src/extension.ts`        | Main extension entry point and activation logic.          |
| `src/constants.ts`        | Shared identifiers, command names and configuration keys. |
| `src/config.ts`           | Reads VS Code extension settings.                         |
| `src/backend_client.ts`   | Communicates with the Python backend.                     |
| `src/command_manager.ts`  | Registers extension commands.                             |
| `src/message_handler.ts`  | Processes messages from the webview.                      |
| `src/agent_manager.ts`    | Displays and manages agent information.                   |
| `src/task_manager.ts`     | Tracks task progress in the extension.                    |
| `src/workspace_bridge.ts` | Connects VS Code workspace information to the backend.    |
| `src/approval_handler.ts` | Handles file change approval and rejection.               |
| `src/status_manager.ts`   | Updates extension status and connection information.      |

## **15.3 Providers**

| File                                       | Responsibility                                        |
| ------------------------------------------ | ----------------------------------------------------- |
| `providers/orchestrix_view_provider.ts`    | Registers and manages the ORCHESTRIX sidebar view.    |
| `providers/orchestrix_command_provider.ts` | Connects VS Code commands to extension functionality. |

## **15.4 Webview**

The webview is the interface displayed inside the VS Code sidebar.

| File                          | Responsibility                                                |
| ----------------------------- | ------------------------------------------------------------- |
| `webview/html_provider.ts`    | Generates the webview HTML.                                   |
| `webview/message_protocol.ts` | Defines the message format between the webview and extension. |
| `webview/scripts/app.js`      | Handles chat interactions and UI updates.                     |
| `webview/styles/main.css`     | Main visual styling.                                          |
| `webview/styles/chat.css`     | Chat message and input styling.                               |
| `webview/styles/agents.css`   | Agent status and activity styling.                            |
| `webview/styles/approval.css` | File change approval interface.                               |

## **15.5 Extension icon**

`media/orchestrix-icon.svg`

Contains the ORCHESTRIX Activity Bar icon.

We will improve its appearance after the core functionality works.

# **16. How the VS Code extension and backend communicate**

The extension and backend will communicate over HTTP.

The intended architecture is:

```
USER
 |
 v
VS CODE
 |
 v
ORCHESTRIX SIDEBAR
 |
 v
TYPESCRIPT EXTENSION
 |
 v
PYTHON BACKEND API
 |
 v
ORCHESTRATOR
 |
 v
AGENT SELECTOR
 |
 v
WORKFLOW ENGINE
 |
 v
SPECIALIZED AGENTS
 |
 v
SHARED OLLAMA SERVICE
 |
 v
QWEN 2.5 CODER 3B
 |
 v
AGENT RESULTS
 |
 v
WORKSPACE MANAGER
 |
 v
FILE CHANGE APPROVAL
 |
 v
PROJECT FILES
 |
 v
FINAL RESULT IN VS CODE
```

This is the central communication path.

The extension should not communicate directly with Ollama. All AI operations should pass through the Python backend.

# **17. The complete agent workflow**

Consider a user request:

"Build a full-stack task management application."

ORCHESTRIX should follow this workflow.

**Step 1 — Receive the request**

The VS Code extension sends the request to the backend.

**Step 2 — Analyze the request**

The Project Manager and Requirement Analyst identify what needs to be built.

**Step 3 — Design the architecture**

The System Architect defines the technical structure.

**Step 4 — Create the development plan**

The Planning Agent creates tasks and dependencies.

**Step 5 — Select specialists**

Only the necessary agents are selected.

For example:

- Backend Developer.
- Frontend Developer.
- Database Engineer.
- API Specialist.
- UI/UX Designer.
- Testing Agent.
- Documentation Specialist.

**Step 6 — Execute tasks**

The workflow engine runs agents sequentially.

The shared Ollama service handles each model request.

**Step 7 — Propose file changes**

Agents return proposed content. The Workspace Manager validates and stores the proposals.

**Step 8 — Review changes**

ORCHESTRIX displays the proposed changes and diffs inside VS Code.

**Step 9 — Get user approval**

The user approves or rejects each proposed change.

**Step 10 — Apply changes**

The Workspace Manager applies approved changes safely.

**Step 11 — Test the application**

The Testing Agent prepares tests. The execution system runs approved commands.

**Step 12 — Fix errors**

If tests fail:

1. Testing Agent reports the failure.
2. Error Finder analyzes the problem.
3. Error Resolver proposes a correction.
4. Workspace Manager validates the correction.
5. User approves the change.
6. Testing Agent runs the relevant tests again.

This loop has a configurable retry limit to prevent endless execution.

**Step 13 — Final report**

The Project Manager summarizes:

- What was created.
- Which files were modified.
- Which tests passed.
- Which tests failed.
- What remains incomplete.

# **18. Complete testing architecture**

Testing is necessary because ORCHESTRIX has several interconnected systems.

The `tests/` directory will contain:

| File                        | What it tests                                       |
| --------------------------- | --------------------------------------------------- |
| `__init__.py`               | Makes tests importable as a package.                |
| `conftest.py`               | Shared pytest fixtures and test configuration.      |
| `test_ollama_service.py`    | Ollama communication and model responses.           |
| `test_agent_registry.py`    | Agent registration and retrieval.                   |
| `test_agent_factory.py`     | Agent creation and shared dependencies.             |
| `test_agent_selector.py`    | Correct agent selection.                            |
| `test_task_manager.py`      | Task creation and state transitions.                |
| `test_context_manager.py`   | Context construction and size limits.               |
| `test_orchestrator.py`      | Coordination and task execution.                    |
| `test_workspace_manager.py` | Reading, proposing, approving and applying changes. |
| `test_file_security.py`     | Path validation and file security.                  |
| `test_memory_manager.py`    | Memory storage and retrieval.                       |
| `test_api.py`               | FastAPI endpoint behavior.                          |
| `test_workflow_engine.py`   | Multi-agent workflow execution.                     |
| `test_orchestrix_core.py`   | Combined core-system tests.                         |

We will also use mocked Ollama responses in automated tests. That means most tests will not require the actual model to be running.

# **19. Documentation architecture**

Documentation will make the project understandable and maintainable.

| File                          | Content                                 |
| ----------------------------- | --------------------------------------- |
| `docs/ARCHITECTURE.md`        | Complete system architecture.           |
| `docs/INSTALLATION.md`        | Installation and setup instructions.    |
| `docs/USER_GUIDE.md`          | How to use ORCHESTRIX.                  |
| `docs/API_REFERENCE.md`       | Backend API documentation.              |
| `docs/AGENT_SYSTEM.md`        | Agent responsibilities and workflows.   |
| `docs/WORKSPACE_SAFETY.md`    | File approval and security rules.       |
| `docs/DEVELOPMENT_ROADMAP.md` | Development stages and future features. |
| `docs/TROUBLESHOOTING.md`     | Common errors and solutions.            |

# **20. Development roadmap — build everything in the correct order**

We will not develop the entire project randomly. Each phase depends on the previous one.

1. **Phase 1 — Project foundation**

   Set up the folder structure, Python environment, dependencies, Git configuration and documentation.

   Completion condition: project structure is correct and Python imports work.
2. **Phase 2 — Ollama integration**

   Build and test `ollama_service.py`, `model_manager.py` and model health checks.

   Completion condition: Python can communicate with your local Qwen model.
3. **Phase 3 — Base agent architecture**

   Implement `base_agent.py`, all 16 agent classes, `agent_registry.py` and `agent_factory.py`.

   Completion condition: agents can be created, registered and executed using the shared model.
4. **Phase 4 — Task and context management**

   Implement task management, context management and agent selection.

   Completion condition: ORCHESTRIX can select an agent and execute a tracked task.
5. **Phase 5 — Orchestration**

   Implement the orchestrator, workflow engine, execution manager and event manager.

   Completion condition: multiple specialist agents can complete a workflow sequentially.
6. **Phase 6 — Workspace management**

   Implement file reading, scanning, validation, change proposals, diffs, approvals, backups and safe writing.

   Completion condition: ORCHESTRIX can propose and safely apply approved file modifications.
7. **Phase 7 — Memory**

   Implement project, task and conversation memory with persistent storage.

   Completion condition: relevant information can be saved and retrieved across backend restarts.
8. **Phase 8 — Security**

   Implement path security, secret filtering, permission management and command validation.

   Completion condition: dangerous operations are blocked or require user approval.
9. **Phase 9 — Backend API**

   Implement FastAPI endpoints and connect them to the orchestrator.

   Completion condition: external clients can submit requests and receive results.
10. **Phase 10 — VS Code integration**

    Connect the extension to the backend and implement real chat, status updates, agent activity and error handling.

    Completion condition: users can interact with the backend from the ORCHESTRIX sidebar.
11. **Phase 11 — File approval interface**

    Display proposed changes and diffs in VS Code and allow the user to approve or reject them.

    Completion condition: users can safely control modifications from the IDE.
12. **Phase 12 — Error detection and resolution**

    Implement the complete Testing → Error Finder → Error Resolver → Testing workflow.

    Completion condition: ORCHESTRIX can identify test failures and propose corrections.
13. **Phase 13 — Integration testing**

    Test the complete system using real local projects.

    Completion condition: a user request can travel from the sidebar through the agents to approved workspace changes.
14. **Phase 14 — Performance and release**

    Improve context limits, model responsiveness, logs, extension packaging and installation instructions.

    Completion condition: ORCHESTRIX is ready for practical use.

# **21. Important design rules we will follow**

These rules apply throughout development.

1. **One shared AI model:** All agents use the same Ollama service.
2. **Sequential execution:** Only one model-generation request runs at a time.
3. **Selective agents:** Do not activate all 16 agents for every request.
4. **Central orchestration:** Agents do not independently manage workflows.
5. **Central workspace control:** Agents never directly write to project files.
6. **User approval:** File modifications require approval by default.
7. **Bounded retries:** Error correction cannot continue indefinitely.
8. **Controlled context:** Agents receive only relevant project information.
9. **Persistent memory:** Important project and task information survives restarts.
10. **Secure execution:** Terminal commands and sensitive operations require validation and permission.
11. **Test each phase:** Do not build the next major system on top of a broken previous system.
12. **Maintain clear interfaces:** The extension communicates with the backend through defined API contracts.

# **22. What is already created versus what remains**

Based on our previous development conversations, these files have already been supplied as code or discussed. Their actual contents and test status still need verification.

Previously supplied

- `backend/agents/base_agent.py`
- `backend/core/agent_registry.py`
- `backend/core/task_manager.py`
- `backend/core/context_manager.py`
- `backend/core/orchestrator.py`
- `backend/workspace/file_state.py`
- `backend/workspace/change_validator.py`
- `backend/workspace/workspace_manager.py`
- `backend/models/ollama_service.py`
- `tests/test_ollama_service.py`
- `tests/test_orchestrix_core.py`

We have also discussed and supplied code for several specialist agents.

Needs verification or implementation

- The Python package initialization files.
- The Ollama service import issue.
- The remaining specialist agent implementations.
- Agent factory and selection system.
- Workflow engine.
- Complete workspace file management.
- Persistent memory.
- Security controls.
- FastAPI integration.
- VS Code-to-backend communication.
- Real-time agent progress.
- File approval interface.
- Full integration tests.

**Current blocker:** Your last reported error was `ModuleNotFoundError: No module named 'backend'` while running the Ollama test. We should resolve this and verify Ollama communication before moving forward.

# **23. How we will work together**

We will follow a strict development process:

1. I provide the exact file path.
2. I explain the purpose of that file.
3. I provide the complete code for that file.
4. You create or replace the file in VS Code.
5. I give you the exact terminal command to test it.
6. You share the result.
7. We fix any errors before proceeding.
8. Once the phase is complete, we move to the next phase.

I will maintain consistency between files, imports, class names, method names and API contracts. If the architecture changes, I will identify which existing files need updating rather than silently introducing incompatible code.

**We will not skip files in the target architecture.** Some files will be created later when their dependencies are ready, but every file listed above has an assigned responsibility.

## **Our immediate next action**

Before creating more files, let's fix the current Python import issue.

From the ORCHESTRIX root directory, run:

```
python -m tests.test_ollama_service
```

Make sure the following empty files exist:

```
backend/__init__.py
backend/models/__init__.py
tests/__init__.py
```

If the command works, we will officially begin Phase 2 verification and then continue building the architecture in order.