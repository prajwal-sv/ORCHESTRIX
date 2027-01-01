# ORCHESTRIX Handoff

Updated: 2027-01-01

## Project overview

ORCHESTRIX is a local-first multi-agent coding assistant. A FastAPI backend runs 16 specialist agents through one shared Ollama model. The VS Code extension provides chat, workspace browsing, progress, and file proposal review.

## Current verified state

### Backend and workspace

- `backend/models/ollama_service.py` is the canonical shared Ollama client.
- Project memory is stored per workspace at `.orchestrix/project_memory.json` and passed into agent context.
- Workspace path and content validation rejects traversal, protected directories, and secret-like files.
- Agent changes are stored as proposals. Approval is required before application, and proposal status/history persist across backend restarts in `.orchestrix/workspace_proposals.json`.
- The sequential workflow engine passes dependency output, supports retries, and skips stages blocked by failed dependencies.

### Test execution and repair

`backend/services/test_runner.py` detects pytest, unittest, and Node's built-in test runner. Execution uses a fixed argument list with `shell=False`, validates that selected paths are detected tests inside the workspace, applies a timeout, and returns stdout, stderr, and the exit code.

- `GET /tests/framework` detects the workspace test framework.
- `POST /tests/run` explicitly runs tests. Request fields: optional `test_paths` and `timeout_seconds` (1–600; default 180).
- `POST /errors/resolve` runs Testing Agent, Error Finder, and Error Resolver. Set `run_tests: true` to execute the baseline tests first; `test_paths` can narrow the run. Generated source proposals remain pending approval. The repair workflow rejects proposals that target test files.
- Approve and apply a proposal through the existing `/changes/{change_id}/approve` and `/changes/{change_id}/apply` endpoints.
- `POST /changes/{change_id}/retest` reruns tests only after the proposal is applied. It reports whether tests passed; if they fail, it may create another pending proposal. Every proposal still requires approval.

The Error Resolver uses Ollama JSON mode for repair output. The parser also accepts valid JSON inside a fenced Markdown block. Agent output remains untrusted and passes workspace validation before it becomes a proposal.

### Live integration verification

- Ollama API reachable at `http://127.0.0.1:11434`; configured `qwen2.5-coder:3b` was listed.
- All 16 agents returned real model responses using the shared service.
- A four-agent request workflow completed with the real model.
- Live timeout, connection recovery, and missing-model errors were observed.
- In a disposable temporary project, a failing pytest test produced a source proposal. After explicit approval/application, the test rerun passed. The repository itself was not modified by that repair check.

### VS Code extension

- Extension version is `0.0.2`.
- TypeScript compilation and ESLint pass.
- Cached VS Code test host reports 43 passing tests.
- The local VSIX was packaged at `orchestrix/orchestrix-0.0.2.vsix`.

## Verification commands

From the repository root in PowerShell:

```powershell
.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider
.venv\Scripts\python.exe -m compileall -q backend tests
```

From `orchestrix/`:

```powershell
npm.cmd run compile
npm.cmd run lint
npm.cmd test
npm.cmd run package
```

Latest result (Steps 65–67): Python **91 passed, 4 skipped**; Python compilation passed; extension compile and lint passed; VS Code test suite **48 passing**. Four skips cover platform-dependent checks unavailable in the current Windows environment.

## Publishing status

Do not publish yet. `orchestrix/package.json` still has the placeholder publisher ID `orchestrix-local`, and publishing credentials are not configured. The VSIX is a local artifact only.

## Workspace notes

The current implementation and earlier workspace changes are uncommitted. Preserve them; do not reset, clean, or overwrite unrelated edits. `.env` is local configuration and must not be copied into notes or committed.

## Steps 58–60 update (2027-01-01)

### Security audit

- All API router endpoints require a loopback client; non-loopback calls receive HTTP 403. This keeps the local-first backend from being used as a remote workspace-write or test-execution service.
- Workspace paths normalize both separator styles, stay inside the selected root, reject symlink escapes, NTFS alternate data streams, Windows reserved device names, protected directories, and secret-like paths.
- Proposal APIs reject apply-before-approve with HTTP 409. Unknown IDs return not found; only approved proposals can be applied. Remote clients cannot reach approval/apply routes.
- Resolver-proposed changes cannot target tests or assertions. Project memory treats project text as untrusted context and redacts common credential formats before persistence. On POSIX, memory/proposal storage uses directory mode 0700 and file mode 0600. On Windows, storage inherits the workspace ACL.
- Added regression tests for traversal, symlinked storage, malicious proposal paths, prompt-injection framing, sensitive-memory redaction, remote API access, and proposal approval gates.

### Performance and resource bounds

- Model generations are serialized and allow at most eight waiting requests. Default output is capped at 2,048 tokens. `GET /metrics` returns request/failure counts and average/max model latency without storing prompt or response text.
- Measured 16 live `qwen2.5-coder:3b` agent responses: median about **945 ms**, maximum about **8.75 s** (first request/model warm-up); all 16 succeeded.
- Workflow admission is capped at four active workflows; per-agent timeout is capped at 600 seconds and retries at three. Proposal history is capped at 100 records and 24 MB of proposed content.
- Test execution uses a shell-free child process, caps captured output, limits runtime to 600 seconds, runs only detected test files, and kills the process on timeout or cancellation. Only one test run per workspace is admitted at a time.
- Memory context copies only the bounded sections needed for the prompt. A 250-file snapshot test verifies structure and context limits.

### Reliability verification

- Added a degraded-startup/clean-shutdown lifecycle test, cancellation cleanup for test subprocesses, backend restart proposal recovery checks, and API tests for runner, loopback access, metrics, and approval state.
- Latest Python suite: **78 passed, 4 skipped**. Skips cover symlink/POSIX permission checks unavailable on Windows. Python compilation passed.
- VS Code extension: compile and lint passed; cached VS Code suite **43 passing**. Command tests include shell wrappers, interpreter eval, separators, and Unicode line separators.
- The test-runner service independently executed the full Python suite successfully: **78 passed, 4 skipped**.

Publishing remains out of scope and must not be started until the placeholder publisher identity and credentials are replaced by the project owner.

## Steps 61–63 update (2027-01-01)

### Local API authentication

- Backend startup creates or loads a random bearer token in the per-user config directory: `%LOCALAPPDATA%\ORCHESTRIX\auth.token` on Windows or `$XDG_CONFIG_HOME/orchestrix/auth.token` on POSIX. Set `ORCHESTRIX_AUTH_TOKEN_FILE` to choose another location outside the repository.
- Every root and API route requires both a loopback client and `Authorization: Bearer <token>`. Missing and invalid tokens receive HTTP 401. Token values are not included in API errors or application logs.
- The extension reads the token file when sending each request. `orchestrix.authTokenFile` can point to a non-default file and must match `ORCHESTRIX_AUTH_TOKEN_FILE` when configured.
- `.gitignore` and `.vscodeignore` exclude token, secret, environment, PEM, and credential files. The local VSIX scan found none of these files.
- The token is protected as a per-user secret. A process running as the same OS user can still read it; bearer authentication does not isolate same-account malware.

### Configuration and verification

- `backend/config.py` centralizes workspace, Ollama URL/model/timeout/output limit, context limit, log level, environment, and token-file validation. `ORCHESTRIX_ENV` supports `development` and `production`; environment variables and an ignored `.env` file provide separate deployment values. `.env.example` documents non-secret defaults.
- Invalid URLs, embedded URL credentials, invalid model names, out-of-range limits, unknown log levels/environments, and token locations inside the repository are rejected during startup configuration loading.
- Python suite: **90 passed, 4 skipped**; Python compilation passed.
- VS Code compile and lint passed; suite: **43 passing**. A client test verifies the Authorization header is sent.
- VSIX packaging passed. Archive inspection confirmed no environment, token, secret, PEM, or credential files are included and the token-file setting is present.
- No commit or Marketplace publication was performed. The generated `orchestrix/orchestrix-0.0.2.vsix` is an ignored local artifact.

## Step 64 update (2027-01-01)

- Workflow UI now shows overall stage completion and each selected agent's current state, including distinct visual treatment for running, completed, and failed stages.
- The webview keeps the last six completed, failed, or cancelled workflow summaries for the current UI session. Selecting one restores its stage report. Step 65 now persists these summaries across extension restarts.
- File proposal cards expose a safe text preview and recent approval/application status history. Review diff remains available, approval remains separate from applying, and apply still requires the existing confirmation prompt.
- Cancel is labelled as a workflow action and reports that cancellation was requested. Backend disconnect and recovery transitions now produce a one-time warning/recovery notification; routine polling still retries.
- Verification: TypeScript compile, ESLint, and VS Code test suite passed (**44 passing**).

## Steps 65–67 update (2027-01-01)

**Status:** Step 65 is complete. Steps 66–67 have passed automated and installation checks, but live Ollama-backed acceptance remains blocked because Ollama is unavailable in this environment.

### Persistent conversations and workflows

- Conversations remain stored through VS Code `workspaceState`, which persists per VS Code workspace. Startup restores conversation IDs, ordered messages, timestamps, active conversation, and multiple saved conversations.
- Stored data is schema-checked before loading. Invalid or unavailable reads fall back safely; persistence failures are caught and logged without printing conversation contents.
- The sidebar has a confirmed Delete Chat action. The existing conversation selector continues to switch between saved conversations.
- The last six terminal workflow records persist in workspace state and restore when the sidebar opens. Records include completion status, start/end timestamps, total and per-stage duration, agent statuses, attempts, and bounded errors. Prompts and agent output are excluded.
- Tests cover restart restoration, ordering/timestamps/IDs, workflow metadata and retention, malformed data, and isolation between separate workspace-state stores.
- Extension compile, lint, and full tests passed: **48 passing**.

### Acceptance checks

- Packaged the latest VSIX and installed it successfully into a newly created isolated VS Code profile. The normal user extension profile was not changed.
- Started the backend with a fresh temporary workspace and token path: unauthenticated `/health` returned **401**; the generated token authenticated successfully; health reported **16 registered agents** and degraded Ollama status.
- Full Python tests: **91 passed, 4 skipped**; Python compilation passed.
- Ollama was unavailable during this acceptance run: the CLI was not on PATH and `127.0.0.1:11434` refused connections. Real model detection, all-agent generation through the installed extension, and live coding/repair workflows remain unverified until Ollama is running with the configured model.
- The package installation check verified VSIX installability. A full interactive smoke test of the installed extension was not performed.
