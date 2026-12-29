# **ORCHESTRIX — End-to-End Development Guide**

This guide starts from the development stage you have reached. It does **not** repeat the agents, Ollama service, task manager, workspace manager, context manager, or other components you have already developed.

The goal now is to connect your existing components into one working application, test the connections, and make ORCHESTRIX usable from VS Code.

I'll explain **which file to create first, what to put inside it, what it should do, and what to build next**. No code for now.

## **Phase 1 — Make the existing Python project work correctly**

### **Step 1. Complete Python package initialization**

**First, check these files:**

- `backend/__init__.py`
- `backend/agents/__init__.py`
- `backend/core/__init__.py`
- `backend/models/__init__.py`
- `backend/workspace/__init__.py`
- `tests/__init__.py`

Create any that are missing. They can initially be empty.

**What this accomplishes:**

- Helps Python recognize your project directories as packages.
- Supports imports between different backend modules.
- Helps prevent the import error you encountered when running your Ollama test.

**What to do next:** From the ORCHESTRIX root directory, run the Ollama test as a Python module:

`python -m tests.test_ollama_service`

Do not proceed until the import works and the Ollama connection test succeeds.

## **Phase 2 — Connect all your agents**

### **Step 2. Create&#x20;**`backend/core/agent_factory.py`

First major new integration file

This file will be responsible for creating and configuring your agents.

**What to implement inside it:**

1. Import all 16 agent classes.
2. Accept the shared Ollama service as a dependency.
3. Create each agent with its correct ID, name, role, description, and system instructions.
4. Give every agent the same shared Ollama service.
5. Register each created agent with the Agent Registry.
6. Prevent duplicate agent registration.
7. Return the completed registry.

**Expected result:**

Instead of manually creating and registering 16 agents in different places, one factory will handle their initialization consistently.

### **Step 3. Review&#x20;**`backend/core/orchestrator.py`

You already have an Orchestrator. Now make sure it works with the factory-created agents.

**What to check and improve:**

1. Confirm that it can retrieve agents from the registry.
2. Confirm that inactive agents cannot receive tasks.
3. Confirm that it can assign and execute tasks.
4. Confirm that task status changes correctly.
5. Confirm that failures are reported without crashing the application.
6. Confirm that the shared context is passed correctly.
7. Prevent agent instructions from being duplicated in the final prompt.
8. Make sure the Orchestrator does not directly write workspace files.

**Important:** The Orchestrator should coordinate work, not perform every specialist's job itself.

### **Step 4. Add agent selection logic**

Create `backend/core/agent_selector.py`.

This file will determine which agents are appropriate for a user's request.

**What to implement:**

- Identify the type of work requested.
- Match the request with relevant agent roles.
- Select only the necessary agents.
- Support requests requiring multiple agents.
- Return agents in a sensible execution order.
- Avoid activating all 16 agents for every request.
- Provide a fallback when the request is unclear.

For example:

A request to create a Python API might involve:

1. Requirement Analyst
2. System Architect
3. Planning Agent
4. Backend Developer
5. API Specialist
6. Testing Agent
7. Code Reviewer

The selection process should be flexible rather than hard-coded to one particular request.

### **Step 5. Improve multi-agent execution**

Update `backend/core/orchestrator.py` to support a sequence of agents.

**What to implement:**

- Accept a user's original request.
- Receive the selected agents.
- Give each agent a clearly defined task.
- Pass relevant previous results to the next agent.
- Store each agent's result.
- Stop execution when a critical step fails.
- Track which agents have completed their work.
- Produce one final combined result.

The Orchestrator should execute agents sequentially because your computer has limited resources and uses one shared local model.

## **Phase 3 — Make agents produce useful development output**

### **Step 6. Create&#x20;**`backend/core/output_parser.py`

The model will usually return text, but ORCHESTRIX needs to understand structured development instructions.

**What to implement:**

- Read the model's response.
- Identify explanations, file paths, code sections, and proposed changes.
- Extract file paths and proposed file contents.
- Detect incomplete or malformed output.
- Validate that required information is present.
- Return a structured result to the next component.

For example, the parser should distinguish between:

- An explanation of how a file works.
- A request to create a new file.
- A proposed replacement for an existing file.
- A request to modify only part of a file.

Do not allow the parser to execute arbitrary model-generated commands.

### **Step 7. Connect the parser to the Workspace Manager**

Update the relevant integration in `backend/core/orchestrator.py`.

**What should happen:**

1. An agent generates a proposed change.
2. The parser identifies the target file and proposed content.
3. The Orchestrator sends the proposal to the Workspace Manager.
4. The Workspace Manager validates the path and content.
5. A pending change is created.
6. The user receives a reviewable proposal.

At this stage, model output should become a proposed change, not an automatically applied change.

## **Phase 4 — Build the backend API**

### **Step 8. Create&#x20;**`backend/api/schemas.py`

This file defines the structure of information exchanged between the VS Code extension and Python backend.

**What to implement:**

Define request and response structures for:

- Sending a user message.
- Starting a development task.
- Receiving agent updates.
- Receiving final results.
- Getting agent information.
- Getting task status.
- Listing proposed file changes.
- Approving or rejecting changes.
- Checking backend health.

Make sure required fields are validated and error responses have a consistent structure.

### **Step 9. Create&#x20;**`backend/api/routes.py`

This file handles incoming application requests.

**What to implement:**

Create API routes for:

| Route purpose | Responsibility                   |
| ------------- | -------------------------------- |
| Health        | Check whether backend is running |
| Chat          | Receive user messages            |
| Agents        | Return available agents          |
| Tasks         | Start and inspect tasks          |
| Changes       | List proposed file changes       |
| Approve       | Approve a proposed change        |
| Reject        | Reject a proposed change         |
| Apply         | Apply an approved change         |

The routes should call the Orchestrator or the appropriate manager. They should not contain agent execution logic themselves.

### **Step 10. Create&#x20;**`backend/main.py`

This becomes the backend's main entry point.

**What to implement:**

1. Load application configuration.
2. Initialize the shared Ollama service.
3. Check Ollama connectivity.
4. Create the Agent Registry.
5. Initialize the agent factory.
6. Create the task and workspace managers.
7. Initialize the Orchestrator.
8. Initialize the API application.
9. Register API routes.
10. Close the Ollama HTTP client during application shutdown.

The backend should have one controlled initialization process, rather than creating separate Ollama clients for different agents.

## **Phase 5 — Connect the VS Code extension**

Your extension already opens in the Extension Development Host. The next objective is to connect its interface to the backend.

### **Step 11. Create&#x20;**`orchestrix/src/services/backendClient.ts`

This file will manage communication between TypeScript and Python.

**What to implement:**

- Store the backend address.
- Send requests to the Python API.
- Send user messages.
- Retrieve agent information.
- Retrieve task status.
- Retrieve proposed file changes.
- Send approval and rejection requests.
- Handle connection failures.
- Handle invalid responses.
- Display useful error messages to the extension.

The frontend should communicate with the backend through this client instead of making HTTP requests throughout multiple UI files.

### **Step 12. Update&#x20;**`orchestrix/src/extension.ts`

This file controls the extension's activation and registration.

**What to implement:**

- Register the ORCHESTRIX Activity Bar view.
- Register the sidebar webview provider.
- Initialize the backend client.
- Register extension commands.
- Handle extension activation and deactivation.
- Connect the sidebar to the backend communication layer.

Keep this file focused on extension lifecycle and registration.

### **Step 13. Update the sidebar interface**

Work on the existing sidebar files rather than creating duplicate UI components.

Your sidebar should eventually contain:

- A message input.
- A send button.
- A conversation area.
- Agent activity information.
- Task progress.
- A result display.
- File change notifications.
- Approve and reject controls.
- A backend connection indicator.

**Expected behaviour:**

When a user sends a message, the extension sends it to the backend and displays the response returned by ORCHESTRIX.

## **Phase 6 — Implement live progress and approvals**

### **Step 14. Add agent progress reporting**

Create `backend/core/event_manager.py`.

This component will manage application events.

**What to implement:**

- Task started.
- Agent selected.
- Agent started.
- Agent completed.
- Agent failed.
- File proposal created.
- Approval requested.
- File applied.
- Task completed.

Each event should contain enough information for the extension to display a useful progress update.

### **Step 15. Connect progress reporting to the frontend**

Update the backend API and extension communication layer to deliver events.

For the first version, you can use polling to retrieve task status periodically.

Later, you can introduce WebSockets for real-time updates.

The interface should show which agent is currently working and whether the task is waiting for approval.

### **Step 16. Build the file approval experience**

Connect the existing Workspace Manager functionality to the sidebar.

**What to implement:**

- Display the proposed file path.
- Show the change description.
- Display the original and proposed content.
- Show a readable difference between the two versions.
- Provide Approve and Reject actions.
- Apply only approved changes.
- Display whether application succeeded or failed.
- Display conflicts when the original file has changed.

Do not allow the frontend to bypass backend validation.

## **Phase 7 — Add project continuity**

### **Step 17. Add persistent project memory**

Your current context management is not the same as persistent project memory.

Create `backend/memory/project_memory.py`.

**What to implement:**

- Store the project's basic information.
- Store the project's technology choices.
- Store important architecture decisions.
- Store completed development tasks.
- Store relevant coding conventions.
- Retrieve only information relevant to the current request.
- Update memory when significant project information changes.

Use a local storage format initially. Keep the memory separate from raw conversation history.

### **Step 18. Add task history**

Create `backend/memory/task_history.py`.

**What to implement:**

- Store completed tasks.
- Store failed tasks.
- Store the agents involved.
- Store task results.
- Store timestamps.
- Retrieve previous task information.
- Allow the user to inspect previous work.

This will help ORCHESTRIX understand what has already been completed instead of repeating work.

## **Phase 8 — Add the automatic error-resolution workflow**

### **Step 19. Connect Testing, Error Finder, and Error Resolver**

Update the Orchestrator's execution logic.

The workflow should be:

**Testing Agent**

Runs tests and reports failures

**Error Finder Agent**

Identifies the cause of the error

**Error Resolver Agent**

Proposes a correction

**Workspace approval and application**

User reviews the proposed fix

**Testing Agent**

Runs tests again to verify the fix

**Important implementation requirements:**

- Set a maximum number of repair attempts.
- Never apply an unapproved repair.
- Record each failed attempt.
- Do not let the Resolver modify unrelated files.
- Stop when tests pass or the retry limit is reached.
- Return a clear report of unresolved problems.

## **Phase 9 — Add safety and reliability**

### **Step 20. Add command execution controls**

If ORCHESTRIX will eventually run terminal commands, create `backend/workspace/command_executor.py`.

**What to implement:**

- Accept only validated commands.
- Display commands before execution.
- Require approval for potentially destructive operations.
- Set execution timeouts.
- Capture standard output and error output.
- Record exit codes.
- Prevent execution outside the permitted workspace.
- Block dangerous commands and command injection.

Do not allow the model to execute arbitrary shell commands directly.

### **Step 21. Improve application error handling**

Review the backend and extension for:

- Ollama not running.
- Model unavailable.
- Backend disconnected.
- Invalid model output.
- Missing workspace files.
- Invalid file paths.
- Permission errors.
- API failures.
- Agent timeouts.
- Interrupted tasks.
- Conflicting file changes.

Every failure should produce a meaningful message and leave the application in a recoverable state.

## **Phase 10 — Test the complete application**

Do not wait until the end to test everything. Test each component as you build it, then run these integration checks.

### **Step 22. Test the backend**

Verify:

1. Python packages import correctly.
2. Ollama connects.
3. The agent factory creates all agents.
4. The registry contains the expected agents.
5. The selector chooses relevant agents.
6. The Orchestrator executes a task.
7. Task statuses update correctly.
8. File proposals are created correctly.
9. Approval and rejection work.
10. Approved changes are applied safely.

### **Step 23. Test the API**

Verify:

- Backend health route works.
- Chat route receives messages.
- Agent route returns agent information.
- Task route returns task status.
- Change routes return pending proposals.
- Approval and rejection work.
- Invalid requests return useful errors.

### **Step 24. Test the VS Code extension**

Verify:

- The extension activates.
- The Activity Bar icon works.
- The sidebar opens.
- Messages reach the backend.
- Responses appear in the conversation.
- Agent progress appears.
- File proposals appear.
- Approval and rejection work.
- Backend disconnection is handled properly.

### **Step 25. Run a complete development task**

Give ORCHESTRIX a small task, such as:

"Create a simple Python calculator project with addition, subtraction, multiplication, and division. Include tests."

Check whether it can:

1. Understand the request.
2. Select suitable agents.
3. Produce a development plan.
4. Generate the proposed files.
5. Present the changes for approval.
6. Apply approved changes.
7. Run the tests.
8. Find and resolve errors when necessary.
9. Return a final development report.

## **Phase 11 — Prepare ORCHESTRIX for regular use**

### **Step 26. Add application settings**

Allow the user to configure:

- Ollama model name.
- Ollama server address.
- Backend address.
- Maximum agent execution time.
- Maximum repair attempts.
- Approval preferences.
- Context limits.

Keep configuration separate from application logic.

### **Step 27. Add logs and diagnostics**

Record:

- Backend startup and shutdown.
- Agent execution.
- Task progress.
- Ollama errors.
- API errors.
- File approval decisions.
- File application failures.

Avoid recording secrets, credentials, or sensitive file contents.

### **Step 28. Prepare the extension for installation**

Once the development version works:

- Check the extension manifest.
- Check production build output.
- Remove development-only configuration.
- Verify dependencies.
- Test installation in a clean VS Code environment.
- Package the extension as a VSIX.
- Document how to install and configure the Python backend.

## **Recommended development order**

This is the order I recommend following. Complete each step and test it before moving forward.

| Order | File or component             | Main objective                    |
| ----- | ----------------------------- | --------------------------------- |
| 1     | Python package initialization | Fix imports                       |
| 2     | `agent_factory.py`            | Initialize all agents             |
| 3     | `orchestrator.py`             | Integrate agents                  |
| 4     | `agent_selector.py`           | Choose relevant agents            |
| 5     | `output_parser.py`            | Understand model output           |
| 6     | API schemas                   | Standardize communication         |
| 7     | API routes                    | Expose backend functions          |
| 8     | `main.py`                     | Start the backend                 |
| 9     | `backendClient.ts`            | Connect extension to backend      |
| 10    | `extension.ts`                | Connect extension lifecycle       |
| 11    | Sidebar integration           | Make chat functional              |
| 12    | Event and progress reporting  | Show agent activity               |
| 13    | Approval interface            | Review proposed changes           |
| 14    | Project memory                | Preserve project context          |
| 15    | Task history                  | Preserve completed work           |
| 16    | Error-resolution workflow     | Automatically diagnose and repair |
| 17    | Command execution controls    | Safely run commands               |
| 18    | Integration testing           | Verify the complete system        |
| 19    | Packaging                     | Prepare installation              |

**My recommendation:** Do not start all these files at once. Start with Phase 1, confirm the Python imports and Ollama connection, and then move to `agent_factory.py`. That is the first major integration milestone for ORCHESTRIX.