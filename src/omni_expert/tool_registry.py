"""Allowlisted tool registry with JSON-schema subset validation and approval gates.

Tools are inert until explicitly registered by the host application. No arbitrary
Python, shell, browser, or network execution is exposed by this module.
"""
from __future__ import annotations

import asyncio
import inspect
import time
from dataclasses import dataclass, field
from typing import Any, Awaitable, Callable


class ToolError(RuntimeError):
    """Base class for tool registry errors."""


class ToolValidationError(ToolError):
    pass


class ApprovalRequired(ToolError):
    def __init__(self, tool_name: str, approval_scope: str):
        self.tool_name = tool_name
        self.approval_scope = approval_scope
        super().__init__(f"Explicit approval required for '{tool_name}': {approval_scope}")


@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    parameters: dict[str, Any]
    handler: Callable[..., Any]
    requires_approval: bool = False
    approval_scope: str = ""
    timeout_seconds: float = 20.0
    tags: tuple[str, ...] = ()


@dataclass
class ToolRegistry:
    """Registry is host-owned: only registered handlers can ever be called."""
    tools: dict[str, ToolSpec] = field(default_factory=dict)
    audit_log: list[dict[str, Any]] = field(default_factory=list)

    def register(self, spec: ToolSpec) -> None:
        if not spec.name or not spec.name.replace("_", "").isalnum():
            raise ValueError("Tool name must contain only letters, digits, and underscores.")
        if spec.name in self.tools:
            raise ValueError(f"Tool already registered: {spec.name}")
        if spec.timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be positive.")
        self._validate_schema_definition(spec.parameters)
        self.tools[spec.name] = spec

    def describe(self) -> list[dict[str, Any]]:
        return [
            {"name": s.name, "description": s.description,
             "parameters": s.parameters, "requires_approval": s.requires_approval,
             "approval_scope": s.approval_scope, "tags": list(s.tags)}
            for s in self.tools.values()
        ]

    async def execute(self, name: str, arguments: dict[str, Any], *,
                      approved: bool = False) -> Any:
        spec = self.tools.get(name)
        if spec is None:
            raise ToolError(f"Tool is not registered: {name}")
        self._validate_arguments(spec.parameters, arguments)
        if spec.requires_approval and not approved:
            self._audit(name, "blocked_approval_required", arguments)
            raise ApprovalRequired(name, spec.approval_scope or spec.description)

        started = time.monotonic()
        try:
            if inspect.iscoroutinefunction(spec.handler):
                result = await asyncio.wait_for(
                    spec.handler(**arguments), timeout=spec.timeout_seconds
                )
            else:
                result = await asyncio.wait_for(
                    asyncio.to_thread(spec.handler, **arguments),
                    timeout=spec.timeout_seconds,
                )
                if inspect.isawaitable(result):
                    result = await asyncio.wait_for(result, timeout=spec.timeout_seconds)
            self._audit(name, "success", arguments, time.monotonic() - started)
            return result
        except asyncio.TimeoutError as exc:
            self._audit(name, "timeout", arguments, time.monotonic() - started)
            raise ToolError(f"Tool '{name}' exceeded {spec.timeout_seconds}s timeout.") from exc
        except Exception as exc:
            self._audit(name, "error", arguments, time.monotonic() - started)
            raise

    def _audit(self, name: str, status: str, arguments: dict[str, Any],
               elapsed: float | None = None) -> None:
        # Do not persist argument values: they may contain personal or sensitive data.
        self.audit_log.append({"tool": name, "status": status,
                               "argument_keys": sorted(arguments.keys()),
                               "elapsed_seconds": round(elapsed, 4) if elapsed is not None else None})

    @classmethod
    def _validate_schema_definition(cls, schema: dict[str, Any]) -> None:
        if schema.get("type") != "object":
            raise ValueError("Tool parameters schema must have type=object.")
        properties = schema.get("properties", {})
        if not isinstance(properties, dict):
            raise ValueError("Schema properties must be an object.")
        required = schema.get("required", [])
        if not isinstance(required, list) or any(k not in properties for k in required):
            raise ValueError("Schema required fields must exist in properties.")
        for name, rule in properties.items():
            if not isinstance(rule, dict) or rule.get("type") not in {
                "string", "integer", "number", "boolean", "array", "object"
            }:
                raise ValueError(f"Unsupported or missing schema type for '{name}'.")

    @classmethod
    def _validate_arguments(cls, schema: dict[str, Any], arguments: dict[str, Any]) -> None:
        if not isinstance(arguments, dict):
            raise ToolValidationError("Tool arguments must be an object.")
        properties = schema.get("properties", {})
        required = schema.get("required", [])
        missing = [key for key in required if key not in arguments]
        if missing:
            raise ToolValidationError(f"Missing required arguments: {', '.join(missing)}")
        if schema.get("additionalProperties", False) is False:
            extra = set(arguments) - set(properties)
            if extra:
                raise ToolValidationError(f"Unexpected arguments: {', '.join(sorted(extra))}")
        for key, value in arguments.items():
            if key not in properties:
                continue
            rule = properties[key]
            kind = rule["type"]
            valid = {
                "string": lambda v: isinstance(v, str),
                "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
                "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
                "boolean": lambda v: isinstance(v, bool),
                "array": lambda v: isinstance(v, list),
                "object": lambda v: isinstance(v, dict),
            }[kind](value)
            if not valid:
                raise ToolValidationError(f"Argument '{key}' must be {kind}.")
            if kind == "string":
                if "minLength" in rule and len(value) < rule["minLength"]:
                    raise ToolValidationError(f"Argument '{key}' is too short.")
                if "maxLength" in rule and len(value) > rule["maxLength"]:
                    raise ToolValidationError(f"Argument '{key}' is too long.")
                if "enum" in rule and value not in rule["enum"]:
                    raise ToolValidationError(f"Argument '{key}' is not an allowed value.")
            if kind in {"integer", "number"}:
                if "minimum" in rule and value < rule["minimum"]:
                    raise ToolValidationError(f"Argument '{key}' is below minimum.")
                if "maximum" in rule and value > rule["maximum"]:
                    raise ToolValidationError(f"Argument '{key}' exceeds maximum.")
