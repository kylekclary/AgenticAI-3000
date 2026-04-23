"""Main agentic loop entrypoint."""

from __future__ import annotations

from typing import Any

from agent.tools import ToolContext, dispatch_tool_call, register_tools


def run_agent(tool_call: dict[str, Any] | None = None) -> dict[str, Any]:
    """Run one agent step and optionally execute a tool call.

    If ``tool_call`` is not provided, this returns the tool definitions so the
    caller (LLM loop or orchestrator) can register them with the model.
    """
    if tool_call is None:
        return {"tools": register_tools()}

    name = tool_call.get("name")
    args = tool_call.get("arguments", {})
    if not isinstance(name, str):
        raise ValueError("tool_call.name must be a string.")
    if not isinstance(args, dict):
        raise ValueError("tool_call.arguments must be an object.")

    context = ToolContext()
    result = dispatch_tool_call(name=name, arguments=args, ctx=context)
    return {"tool_name": name, "result": result}
