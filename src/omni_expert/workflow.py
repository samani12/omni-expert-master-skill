"""Bounded sequential plan executor over the explicit ToolRegistry allowlist."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .tool_registry import ApprovalRequired, ToolError, ToolRegistry


@dataclass(frozen=True)
class PlanStep:
    step_id: str
    tool_name: str
    arguments: dict[str, Any]
    purpose: str


@dataclass(frozen=True)
class TaskPlan:
    plan_id: str
    goal: str
    steps: tuple[PlanStep, ...]


@dataclass
class PlanResult:
    plan_id: str
    status: str
    completed_steps: list[dict[str, Any]] = field(default_factory=list)
    pending_approval: dict[str, str] | None = None
    error: str | None = None


class PlanExecutor:
    """Executes only registered tools, sequentially, with a hard step limit."""

    def __init__(self, registry: ToolRegistry, max_steps: int = 8):
        if max_steps < 1:
            raise ValueError("max_steps must be at least 1")
        self.registry = registry
        self.max_steps = max_steps

    async def run(self, plan: TaskPlan, *,
                  approved_step_ids: set[str] | None = None) -> PlanResult:
        approved = approved_step_ids or set()
        if not plan.plan_id or not plan.goal.strip():
            raise ValueError("Plan requires a plan_id and a non-empty goal.")
        if len(plan.steps) > self.max_steps:
            raise ValueError(f"Plan exceeds the {self.max_steps}-step limit.")
        step_ids = [step.step_id for step in plan.steps]
        if any(not value for value in step_ids) or len(set(step_ids)) != len(step_ids):
            raise ValueError("Plan step IDs must be non-empty and unique.")

        result = PlanResult(plan_id=plan.plan_id, status="running")
        for step in plan.steps:
            try:
                output = await self.registry.execute(
                    step.tool_name, step.arguments,
                    approved=step.step_id in approved,
                )
            except ApprovalRequired as exc:
                result.status = "awaiting_approval"
                result.pending_approval = {
                    "step_id": step.step_id, "tool_name": step.tool_name,
                    "scope": exc.approval_scope, "purpose": step.purpose,
                }
                return result
            except ToolError as exc:
                result.status = "failed"
                result.error = str(exc)
                return result
            result.completed_steps.append({
                "step_id": step.step_id, "tool_name": step.tool_name,
                "purpose": step.purpose, "output": output,
            })
        result.status = "completed"
        return result
