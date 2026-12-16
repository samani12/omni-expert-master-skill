import asyncio

import pytest

from omni_expert.tool_registry import (
    ApprovalRequired, ToolRegistry, ToolSpec, ToolValidationError,
)
from omni_expert.workflow import PlanExecutor, PlanStep, TaskPlan


def registry_with_tools():
    registry = ToolRegistry()
    registry.register(ToolSpec(
        name="sum_values", description="Add two numbers.",
        parameters={
            "type": "object",
            "properties": {"a": {"type": "number"}, "b": {"type": "number"}},
            "required": ["a", "b"], "additionalProperties": False,
        },
        handler=lambda a, b: a + b,
    ))
    registry.register(ToolSpec(
        name="publish_draft", description="Publish a prepared draft.",
        parameters={
            "type": "object",
            "properties": {"draft_id": {"type": "string", "minLength": 1}},
            "required": ["draft_id"], "additionalProperties": False,
        },
        handler=lambda draft_id: {"published": draft_id},
        requires_approval=True, approval_scope="Publish draft to the public account",
    ))
    return registry


def test_registry_validates_and_executes_allowlisted_tool():
    registry = registry_with_tools()
    result = asyncio.run(registry.execute("sum_values", {"a": 2, "b": 3}))
    assert result == 5
    assert registry.audit_log[-1]["status"] == "success"
    assert "a" in registry.audit_log[-1]["argument_keys"]


def test_registry_rejects_unknown_and_extra_arguments():
    registry = registry_with_tools()
    with pytest.raises(Exception, match="not registered"):
        asyncio.run(registry.execute("shell", {"command": "whoami"}))
    with pytest.raises(ToolValidationError, match="Unexpected arguments"):
        asyncio.run(registry.execute("sum_values", {"a": 1, "b": 2, "c": 3}))


def test_high_impact_tool_requires_explicit_approval():
    registry = registry_with_tools()
    with pytest.raises(ApprovalRequired):
        asyncio.run(registry.execute("publish_draft", {"draft_id": "d-1"}))
    assert registry.audit_log[-1]["status"] == "blocked_approval_required"
    assert asyncio.run(registry.execute(
        "publish_draft", {"draft_id": "d-1"}, approved=True
    )) == {"published": "d-1"}


def test_plan_pauses_at_approval_and_resumes_exact_step():
    registry = registry_with_tools()
    executor = PlanExecutor(registry)
    plan = TaskPlan("p-1", "Calculate and publish", (
        PlanStep("s1", "sum_values", {"a": 10, "b": 5}, "Calculate total"),
        PlanStep("s2", "publish_draft", {"draft_id": "draft-15"}, "Publish result"),
    ))
    first = asyncio.run(executor.run(plan))
    assert first.status == "awaiting_approval"
    assert [s["step_id"] for s in first.completed_steps] == ["s1"]
    assert first.pending_approval["step_id"] == "s2"

    resumed = asyncio.run(executor.run(
        plan, approved_step_ids={"s2"},
        completed_step_results=first.completed_steps,
    ))
    assert resumed.status == "completed"
    assert [s["step_id"] for s in resumed.completed_steps] == ["s1", "s2"]


def test_plan_step_limit_and_unique_ids():
    registry = registry_with_tools()
    executor = PlanExecutor(registry, max_steps=1)
    plan = TaskPlan("p-2", "Too many", (
        PlanStep("s1", "sum_values", {"a": 1, "b": 1}, "first"),
        PlanStep("s2", "sum_values", {"a": 2, "b": 2}, "second"),
    ))
    with pytest.raises(ValueError, match="step limit"):
        asyncio.run(executor.run(plan))
