"""LLM assistant with tool calling. The model picks tools; the backend runs them on real data."""

from __future__ import annotations

import json
from typing import Any

from openai import OpenAI

from .data import DataSet
from .settings import settings

SYSTEM = (
    "You are a data analyst assistant for a dashboard over one table. Answer only with facts "
    "obtained from the tools; never invent numbers. If the tools cannot answer, say so. Be brief "
    "and give the key figures. Call describe_columns first if you are unsure about column names."
)

_AGG = ["count", "sum", "mean", "median", "min", "max", "n_unique"]
_FILTERS = {
    "type": "object",
    "description": "exact-match filters {column: value}",
    "additionalProperties": {"type": ["string", "number"]},
}

TOOLS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "describe_columns",
            "description": "List columns with type, nulls and an example.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "aggregate",
            "description": "Group by a column and aggregate a metric.",
            "parameters": {
                "type": "object",
                "required": ["group_by"],
                "properties": {
                    "group_by": {"type": "string"},
                    "metric": {"type": "string"},
                    "agg": {"type": "string", "enum": _AGG},
                    "filters": _FILTERS,
                    "limit": {"type": "integer", "minimum": 1, "maximum": 100},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "timeseries",
            "description": "Aggregate a metric over time.",
            "parameters": {
                "type": "object",
                "required": ["date_column"],
                "properties": {
                    "date_column": {"type": "string"},
                    "metric": {"type": "string"},
                    "agg": {"type": "string", "enum": _AGG},
                    "freq": {"type": "string", "enum": ["1d", "1w", "1mo", "1q", "1y"]},
                    "filters": _FILTERS,
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "top_values",
            "description": "Most frequent values of a column.",
            "parameters": {
                "type": "object",
                "required": ["column"],
                "properties": {
                    "column": {"type": "string"},
                    "n": {"type": "integer", "minimum": 1, "maximum": 50},
                },
            },
        },
    },
]


def run_tool(ds: DataSet, name: str, args: dict) -> Any:
    fn = {
        "describe_columns": ds.describe_columns,
        "aggregate": ds.aggregate,
        "timeseries": ds.timeseries,
        "top_values": ds.top_values,
    }.get(name)
    if fn is None:
        return {"error": f"unknown tool {name}"}
    try:
        return fn(**args)
    except (ValueError, TypeError) as e:  # returned to the model so it can correct itself
        return {"error": str(e)}


def ask(
    ds: DataSet, question: str, history: list[dict] | None = None, client: OpenAI | None = None
) -> dict:
    client = client or OpenAI(
        base_url=settings.llm_base_url, api_key=settings.llm_api_key or "EMPTY"
    )
    messages = [
        {"role": "system", "content": SYSTEM},
        *(history or []),
        {"role": "user", "content": question},
    ]
    trace = []
    for _ in range(settings.llm_max_tool_rounds):
        msg = (
            client.chat.completions.create(
                model=settings.llm_model, messages=messages, tools=TOOLS, temperature=0
            )
            .choices[0]
            .message
        )
        if not msg.tool_calls:
            return {"answer": msg.content, "tool_calls": trace}
        messages.append(msg.model_dump(exclude_none=True))
        for call in msg.tool_calls:
            args = json.loads(call.function.arguments or "{}")
            result = run_tool(ds, call.function.name, args)
            trace.append({"tool": call.function.name, "args": args})
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": call.id,
                    "content": json.dumps(result, default=str)[:20_000],
                }
            )
    return {
        "answer": "I could not finish the analysis within the tool-call limit.",
        "tool_calls": trace,
    }
