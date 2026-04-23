"""Tool definitions, schemas, and handlers for the inventory agent."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable


JsonDict = dict[str, Any]
ToolHandler = Callable[[JsonDict, "ToolContext"], JsonDict]


@dataclass
class ToolContext:
    """Shared context for tool handlers.

    This keeps tool logic decoupled from the database client implementation.
    Replace the default in-memory stores with DB-backed callables in production.
    """

    inventory_store: dict[str, int] = field(default_factory=dict)
    trend_signal_store: dict[str, list[dict[str, Any]]] = field(default_factory=dict)
    adjustment_log_store: list[dict[str, Any]] = field(default_factory=list)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _require_string(args: JsonDict, key: str) -> str:
    value = args.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"'{key}' must be a non-empty string.")
    return value


def _require_number(args: JsonDict, key: str) -> float:
    value = args.get(key)
    if not isinstance(value, (int, float)):
        raise ValueError(f"'{key}' must be a number.")
    return float(value)


def _get_inventory(args: JsonDict, ctx: ToolContext) -> JsonDict:
    sku = args.get("sku")
    if sku is None:
        return {"inventory": dict(ctx.inventory_store)}
    if not isinstance(sku, str) or not sku.strip():
        raise ValueError("'sku' must be a non-empty string when provided.")
    stock = ctx.inventory_store.get(sku)
    return {"sku": sku, "stock_level": stock, "found": stock is not None}


def _get_trend_signals(args: JsonDict, ctx: ToolContext) -> JsonDict:
    sku = _require_string(args, "sku")
    limit = args.get("limit", 20)
    if not isinstance(limit, int) or limit <= 0:
        raise ValueError("'limit' must be a positive integer.")
    signals = ctx.trend_signal_store.get(sku, [])
    return {"sku": sku, "signals": signals[:limit], "count": min(len(signals), limit)}


def _adjust_inventory(args: JsonDict, ctx: ToolContext) -> JsonDict:
    sku = _require_string(args, "sku")
    delta = _require_number(args, "delta")
    reason = _require_string(args, "reason")
    current = ctx.inventory_store.get(sku, 0)
    new_value = int(current + delta)
    ctx.inventory_store[sku] = new_value
    return {
        "sku": sku,
        "previous_stock": current,
        "delta": delta,
        "new_stock": new_value,
        "reason": reason,
        "updated_at": _utc_now_iso(),
    }


def _log_adjustment(args: JsonDict, ctx: ToolContext) -> JsonDict:
    sku = _require_string(args, "sku")
    decision = _require_string(args, "decision")
    reasoning = _require_string(args, "reasoning")
    entry = {
        "sku": sku,
        "decision": decision,
        "reasoning": reasoning,
        "timestamp": _utc_now_iso(),
    }
    ctx.adjustment_log_store.append(entry)
    return {"logged": True, "entry": entry}


TOOLS: list[JsonDict] = [
    {
        "name": "get_inventory",
        "description": "Fetch current stock levels for one or all SKUs",
        "input_schema": {
            "type": "object",
            "properties": {
                "sku": {
                    "type": "string",
                    "description": "SKU identifier. Omit to fetch all inventory.",
                }
            },
            "required": [],
            "additionalProperties": False,
        },
    },
    {
        "name": "get_trend_signals",
        "description": "Retrieve recent trend data for a SKU from trend_signals table",
        "input_schema": {
            "type": "object",
            "properties": {
                "sku": {"type": "string", "description": "SKU identifier to inspect."},
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Maximum number of recent signals to return.",
                    "default": 20,
                },
            },
            "required": ["sku"],
            "additionalProperties": False,
        },
    },
    {
        "name": "adjust_inventory",
        "description": "Write an inventory adjustment decision to the database",
        "input_schema": {
            "type": "object",
            "properties": {
                "sku": {"type": "string", "description": "SKU identifier to adjust."},
                "delta": {
                    "type": "number",
                    "description": "Adjustment amount (positive for increase, negative for decrease).",
                },
                "reason": {"type": "string", "description": "Reason for the adjustment."},
            },
            "required": ["sku", "delta", "reason"],
            "additionalProperties": False,
        },
    },
    {
        "name": "log_adjustment",
        "description": "Append a record to adjustment_log with agent reasoning",
        "input_schema": {
            "type": "object",
            "properties": {
                "sku": {"type": "string", "description": "SKU identifier."},
                "decision": {
                    "type": "string",
                    "description": "Decision made by the agent (e.g. increase_stock).",
                },
                "reasoning": {
                    "type": "string",
                    "description": "Natural language explanation behind the decision.",
                },
            },
            "required": ["sku", "decision", "reasoning"],
            "additionalProperties": False,
        },
    },
]


TOOL_HANDLERS: dict[str, ToolHandler] = {
    "get_inventory": _get_inventory,
    "get_trend_signals": _get_trend_signals,
    "adjust_inventory": _adjust_inventory,
    "log_adjustment": _log_adjustment,
}


def register_tools() -> list[JsonDict]:
    """Return tool definitions for model/tool registration."""
    return TOOLS


def dispatch_tool_call(name: str, arguments: JsonDict, ctx: ToolContext) -> JsonDict:
    """Execute a named tool safely and return structured output."""
    handler = TOOL_HANDLERS.get(name)
    if handler is None:
        raise ValueError(f"Unknown tool '{name}'.")
    return handler(arguments, ctx)
