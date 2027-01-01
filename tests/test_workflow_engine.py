
import asyncio

from backend.core.agent_factory import AgentFactory
from backend.core.output_parser import OutputParser, OutputType
from backend.core.workflow_engine import StageStatus, WorkflowEngine, WorkflowStage


def test_workflow_engine() -> None:
    """Verify workflow creation, ordering, dependencies, retries, failures, and cancellation."""

    engine = WorkflowEngine()
    registry = AgentFactory().create_registry()
    agents = [
        registry.get_agent("requirement_analyst"),
        registry.get_agent("system_architect"),
        registry.get_agent("backend_developer"),
    ]
    assert all(agent is not None for agent in agents)

    # 1. A workflow is created successfully
    workflow = engine.create_workflow("Build a Python API", agents)  # type: ignore[arg-type]
    assert len(workflow.stages) == 3
    assert workflow.status == "pending"

    # 2, 3, 4, 8, 10. Order, dependencies, no repeats, completion report, sequential execution
    execution_order: list[str] = []
    running_count = 0
    max_concurrent = 0

    async def sequential_executor(
        stage: WorkflowStage,
        dependency_outputs: dict[str, str],
    ) -> str:
        nonlocal running_count, max_concurrent
        running_count += 1
        max_concurrent = max(max_concurrent, running_count)
        try:
            execution_order.append(stage.agent_id)
            if stage.depends_on:
                for dep_id in stage.depends_on:
                    assert dep_id in dependency_outputs
            await asyncio.sleep(0)
            return f"output from {stage.agent_id}"
        finally:
            running_count -= 1

    report = asyncio.run(engine.execute_workflow(workflow, sequential_executor))
    assert report["status"] == "completed"
    assert execution_order == [
        "requirement_analyst",
        "system_architect",
        "backend_developer",
    ]
    assert max_concurrent == 1, "Stages must execute sequentially."
    assert len(report["completed_stages"]) == 3
    assert report["duration_seconds"] is not None
    assert all(stage["duration_ms"] is not None for stage in report["stages"])
    # Running again must not repeat completed stages
    asyncio.run(engine.execute_workflow(workflow, sequential_executor))
    assert len(execution_order) == 3, "Completed stages must not be repeated."

    # 5 & 7. Failed stages are recorded & critical failures stop dependent stages
    fail_wf = engine.create_workflow("Build API", agents)  # type: ignore[arg-type]

    async def failing_executor(stage: WorkflowStage, _deps: dict[str, str]) -> str:
        if stage.agent_id == "system_architect":
            raise RuntimeError("Architecture failed")
        return "ok"

    fail_report = asyncio.run(engine.execute_workflow(fail_wf, failing_executor))
    assert fail_report["status"] == "failed"
    assert len(fail_report["completed_stages"]) == 1
    assert len(fail_report["failed_stages"]) == 1
    assert len(fail_report["skipped_stages"]) == 1

    # 6. Retry limits work correctly
    retry_wf = engine.create_workflow("Build API", agents[:1], max_retries=2)  # type: ignore[arg-type]
    attempts = 0

    async def flaky_executor(_stage: WorkflowStage, _deps: dict[str, str]) -> str:
        nonlocal attempts
        attempts += 1
        if attempts < 3:
            raise RuntimeError("Temporary failure")
        return "recovered"

    retry_report = asyncio.run(engine.execute_workflow(retry_wf, flaky_executor))
    assert retry_report["status"] == "completed"
    assert attempts == 3

    # 9. Cancellation works
    cancel_wf = engine.create_workflow("Build API", agents)  # type: ignore[arg-type]

    async def cancelling_executor(stage: WorkflowStage, _deps: dict[str, str]) -> str:
        engine.cancel_workflow(cancel_wf)
        return f"done {stage.agent_id}"

    cancel_report = asyncio.run(engine.execute_workflow(cancel_wf, cancelling_executor))
    assert cancel_report["cancelled"] is True
    assert cancel_report["status"] == "cancelled"
    assert len(cancel_report["cancelled_stages"]) == 2
    assert cancel_wf.stages[1].status == StageStatus.CANCELLED

    print("All WorkflowEngine checks passed!")


def test_output_parser() -> None:
    """Verify OutputParser handles valid, empty, malformed, multiple, and unsafe outputs."""

    parser = OutputParser()

    # 1. Valid text response
    text_items = parser.parse("project_manager", "Everything looks on track for this sprint.")
    assert len(text_items) == 1
    assert text_items[0].output_type == OutputType.EXPLANATION
    assert text_items[0].validation_status == "valid"

    # 2. Valid code block without file path
    code_items = parser.parse(
        "backend_developer",
        "Example function:\n```python\ndef add(a, b):\n    return a + b\n```",
    )
    assert len(code_items) == 1
    assert code_items[0].output_type == OutputType.CODE
    assert code_items[0].language == "python"
    assert code_items[0].file_path is None

    # 3. File path extraction
    proposal_items = parser.parse(
        "backend_developer",
        "File: app/calculator.py\n```python\ndef add(a, b):\n    return a + b\n```",
    )
    assert len(proposal_items) == 1
    assert proposal_items[0].output_type == OutputType.FILE_PROPOSAL
    assert proposal_items[0].file_path == "app/calculator.py"
    assert proposal_items[0].validation_status == "valid"

    fenced_json = parser.parse(
        "error_resolver",
        '```json\n{"file_path":"app.py","content":"ready = True","summary":"fix"}\n```',
    )
    assert len(fenced_json) == 1
    assert fenced_json[0].output_type == OutputType.FILE_PROPOSAL
    assert fenced_json[0].file_path == "app.py"
    assert fenced_json[0].content == "ready = True"
    explained_json = parser.parse(
        "error_resolver",
        'Proposed fix:\n```json\n{"file_path":"app.py","content":"ready = True"}\n```\nUse this change.',
    )
    assert explained_json[0].output_type == OutputType.FILE_PROPOSAL

    # 4. Missing file path in structured JSON
    missing_path_items = parser.parse(
        "backend_developer",
        '{"file_path": "", "content": "x = 1"}',
    )
    assert missing_path_items[0].validation_status == "invalid"

    # 5. Empty code block
    empty_code_items = parser.parse("backend_developer", "```python\n\n```")
    assert empty_code_items[0].validation_status == "warning"

    # 6. Malformed structured JSON output
    malformed_items = parser.parse("backend_developer", '{"file_path": "a.py",')
    assert malformed_items[0].validation_status == "invalid"

    # 7. Multiple proposed files
    multi_items = parser.parse(
        "backend_developer",
        "File: src/a.py\n```python\nx = 1\n```\n\nFile: src/b.py\n```python\ny = 2\n```",
    )
    assert len(multi_items) == 2
    assert multi_items[0].file_path == "src/a.py"
    assert multi_items[1].file_path == "src/b.py"

    # 8. Unsupported output format (non-string / empty)
    empty_items = parser.parse("backend_developer", "")
    assert empty_items[0].validation_status == "invalid"
    assert empty_items[0].output_type == OutputType.UNKNOWN

    # 9. Unsafe path proposals
    unsafe_items = parser.parse(
        "backend_developer",
        "File: ../secrets/.env\n```text\nKEY=VAL\n```",
    )
    assert unsafe_items[0].validation_status == "invalid"
    assert unsafe_items[0].output_type != OutputType.FILE_PROPOSAL

    abs_items = parser.parse(
        "backend_developer",
        "File: /etc/passwd\n```text\nroot\n```",
    )
    assert abs_items[0].validation_status == "invalid"

    # 10. Incomplete agent response (unclosed code fence)
    incomplete_items = parser.parse("backend_developer", "File: app.py\n```python\nprint(1)")
    assert incomplete_items[0].warnings, "Expected warning for unclosed code fence."

    print("All OutputParser checks passed!")


def test_noncritical_failure_skips_dependent_stages_but_runs_independent_stage():
    engine = WorkflowEngine()
    workflow = engine.create_workflow("task", AgentFactory().create_agents()[:3])
    workflow.stages[1].critical = False
    workflow.stages[2].depends_on = [workflow.stages[1].stage_id]
    independent = WorkflowStage("independent", "project_manager", "summary")
    workflow.stages.append(independent)
    seen = []

    async def executor(stage, _deps):
        seen.append(stage.stage_id)
        if stage.stage_id == workflow.stages[1].stage_id:
            raise RuntimeError("optional stage failed")
        return "ok"

    report = asyncio.run(engine.execute_workflow(workflow, executor))
    assert report["status"] == "failed"
    assert workflow.stages[2].status == StageStatus.SKIPPED
    assert independent.status == StageStatus.COMPLETED
    assert workflow.stages[2].stage_id not in seen
    assert independent.stage_id in seen


if __name__ == "__main__":
    test_workflow_engine()
    test_output_parser()
