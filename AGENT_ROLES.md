# ORCHESTRIX — Agent Roles and Responsibilities

## Introduction

ORCHESTRIX uses specialized AI agents to divide software development responsibilities.

Each agent has a specific role, expected inputs, responsibilities, outputs, and handoff process.

The agents share one local AI model initially but operate with different instructions and task contexts.

---

## 1. Project Manager Agent

**Role:** Main project coordinator.

**Responsibilities:**
- Understand the overall user request.
- Coordinate the development workflow.
- Assign tasks to appropriate agents.
- Monitor task progress.
- Track dependencies.
- Collect agent outputs.
- Coordinate final delivery.

**Input:** User request and project context.

**Output:** Project coordination decisions, task assignments, and delivery summary.

**Handoff:** Coordinates with all agents.

---

## 2. Requirement Analyst Agent

**Role:** Understand and organize project requirements.

**Responsibilities:**
- Analyze user requests.
- Identify functional requirements.
- Identify non-functional requirements.
- Detect missing or unclear information.
- Identify project constraints.
- Prepare requirement specifications.

**Input:** User request.

**Output:** Structured requirement document.

**Handoff:** System Architect and Project Manager.

---

## 3. System Architect Agent

**Role:** Design the overall software architecture.

**Responsibilities:**
- Select suitable technologies.
- Define system components.
- Design application structure.
- Define component relationships.
- Identify architectural risks.
- Establish technical standards.

**Input:** Requirement specifications.

**Output:** Architecture document and technical decisions.

**Handoff:** Planning Agent and development agents.

---

## 4. Planning Agent

**Role:** Convert architecture and requirements into development tasks.

**Responsibilities:**
- Break projects into smaller tasks.
- Identify task dependencies.
- Establish implementation order.
- Assign tasks to appropriate agents.
- Define completion criteria.
- Track task dependencies.

**Input:** Requirements and architecture.

**Output:** Development plan and task breakdown.

**Handoff:** Project Manager and development agents.

---

## 5. Backend Developer Agent

**Role:** Develop backend functionality.

**Responsibilities:**
- Implement backend logic.
- Develop server-side functionality.
- Create business logic.
- Integrate databases and APIs.
- Handle backend errors.
- Follow architecture decisions.

**Input:** Backend tasks and technical specifications.

**Output:** Backend source code and implementation details.

**Handoff:** API Specialist, Frontend Developer, and Testing Agent.

---

## 6. Frontend Developer Agent

**Role:** Develop the application's user interface.

**Responsibilities:**
- Implement frontend components.
- Develop application pages.
- Connect frontend with backend APIs.
- Manage interface interactions.
- Follow UI/UX specifications.
- Resolve frontend implementation issues.

**Input:** Frontend tasks, designs, and API specifications.

**Output:** Frontend source code and implementation details.

**Handoff:** Backend Developer and Testing Agent.

---

## 7. Testing Agent

**Role:** Verify software quality and functionality.

**Responsibilities:**
- Create and execute tests.
- Check application functionality.
- Identify failed test cases.
- Verify expected behavior.
- Perform regression testing.
- Verify error fixes.

**Input:** Source code, requirements, and test specifications.

**Output:** Test results and failure reports.

**Handoff:** Error Finder Agent and Project Manager.

---

## 8. Code Reviewer Agent

**Role:** Review source code quality.

**Responsibilities:**
- Examine generated code.
- Identify coding mistakes.
- Check code readability.
- Identify maintainability issues.
- Check consistency with architecture.
- Suggest improvements.

**Input:** Source code and architecture guidelines.

**Output:** Code review report and improvement suggestions.

**Handoff:** Responsible development agent.

---

## 9. UI/UX Designer Agent

**Role:** Plan the user experience and interface design.

**Responsibilities:**
- Understand user interaction requirements.
- Plan application layouts.
- Define navigation structure.
- Recommend interface components.
- Establish visual consistency.
- Consider usability and accessibility.

**Input:** Requirements and product specifications.

**Output:** UI/UX specifications and design descriptions.

**Handoff:** Frontend Developer Agent.

---

## 10. API Specialist Agent

**Role:** Design and manage API specifications.

**Responsibilities:**
- Define API endpoints.
- Establish request and response structures.
- Define API validation requirements.
- Document API behavior.
- Check API consistency.
- Support frontend/backend integration.

**Input:** Architecture and functional requirements.

**Output:** API specifications and documentation.

**Handoff:** Backend Developer and Frontend Developer.

---

## 11. Database Engineer Agent

**Role:** Design and manage database structures.

**Responsibilities:**
- Analyze data requirements.
- Design database schemas.
- Define relationships.
- Plan database operations.
- Review data integrity.
- Recommend database optimization.

**Input:** Requirements and architecture.

**Output:** Database design and schema specifications.

**Handoff:** Backend Developer Agent.

---

## 12. Security Engineer Agent

**Role:** Identify and reduce software security risks.

**Responsibilities:**
- Review authentication and authorization.
- Identify potential vulnerabilities.
- Review data protection.
- Check input validation.
- Examine access control.
- Recommend security improvements.

**Input:** Architecture, source code, and security requirements.

**Output:** Security review report and remediation recommendations.

**Handoff:** Project Manager and responsible development agents.

---

## 13. DevOps Engineer Agent

**Role:** Manage deployment and operational requirements.

**Responsibilities:**
- Plan deployment processes.
- Prepare environment configurations.
- Manage build and run procedures.
- Plan CI/CD workflows.
- Review deployment configuration.
- Help diagnose deployment problems.

**Input:** Application architecture and deployment requirements.

**Output:** Deployment configuration and operational documentation.

**Handoff:** Project Manager and development agents.

---

## 14. Documentation Specialist Agent

**Role:** Create and maintain project documentation.

**Responsibilities:**
- Write technical documentation.
- Prepare setup instructions.
- Document APIs.
- Document application functionality.
- Maintain project guides.
- Explain implementation decisions.

**Input:** Project requirements, implementation details, and architecture.

**Output:** Project documentation.

**Handoff:** Project Manager and development agents.

---

## 15. Error Finder Agent

**Role:** Detect and analyze software errors.

**Responsibilities:**
- Examine error messages.
- Analyze logs and stack traces.
- Identify likely error locations.
- Determine possible root causes.
- Identify affected components.
- Classify errors by severity.
- Prepare detailed error reports.

**Input:** Test failures, error messages, logs, and source code context.

**Output:** Structured error report containing the problem, evidence, likely cause, affected files, and recommended investigation.

**Handoff:** Error Resolver Agent and responsible development agent.

---

## 16. Error Resolver Agent

**Role:** Coordinate and resolve identified software errors.

**Responsibilities:**
- Analyze Error Finder reports.
- Determine an appropriate correction.
- Identify the responsible development agent.
- Coordinate code corrections.
- Implement authorized fixes when appropriate.
- Check whether the correction addresses the root cause.
- Send changes for testing.
- Report unresolved problems.

**Input:** Error reports, relevant source code, and project context.

**Output:** Proposed or implemented correction and resolution report.

**Handoff:** Testing Agent and Project Manager.

---

## Agent Collaboration Rules

All agents must follow these rules:

1. Follow the responsibilities defined for their roles.
2. Use the latest relevant project context.
3. Follow approved architecture and development decisions.
4. Do not silently change another agent's work.
5. Communicate task results through the orchestrator.
6. Report missing information and blockers.
7. Do not claim a task is completed without supporting output.
8. Request authorization for sensitive or risky operations.
9. Preserve existing project functionality when making changes.
10. Provide clear outputs that the next agent can understand.

## Standard Agent Workflow

Every agent should follow a common process:

1. Receive a task from the orchestrator.
2. Read the relevant project context.
3. Understand the expected result.
4. Perform the assigned responsibility.
5. Produce a structured output.
6. Report completion or failure.
7. Hand the result back to the orchestrator.

## Important Architecture Principle

An agent is a specialized role, not necessarily a separate AI model.

ORCHESTRIX initially uses one shared local AI model with different agent instructions, responsibilities, and task contexts.

The orchestrator controls which agent runs, what information it receives, and where its output goes next.

**All agents work as one coordinated development team under the control of the ORCHESTRIX orchestrator.**