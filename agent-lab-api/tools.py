import base64
import io
from typing import Any
from pypdf import PdfReader

TOOLS: list[dict[str, Any]] = [
    {
        "name": "savings_calculator",
        "description": (
            "Calculate how long it takes to reach a savings goal or how much "
            "monthly savings is needed by a target month."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "goal_amount": {
                    "type": "number",
                    "description": "Target savings amount in ZAR (or chosen currency).",
                },
                "current_savings": {
                    "type": "number",
                    "description": "Amount already saved so far. Defaults to 0.",
                },
                "monthly_contribution": {
                    "type": "number",
                    "description": "Planned monthly deposit amount.",
                },
            },
            "required": ["goal_amount", "monthly_contribution"],
        },
    },
    {
        "name": "extract_pdf_text",
        "description": (
            "Extract readable text from a base64-encoded PDF file and return a "
            "clean preview with page count."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "pdf_base64": {
                    "type": "string",
                    "description": "Base64-encoded bytes of the PDF document.",
                },
                "max_chars": {
                    "type": "integer",
                    "description": "Maximum characters to return. Defaults to 4000.",
                },
            },
            "required": ["pdf_base64"],
        },
    },
    {
        "name": "list_available_tools",
        "description": "Return the list of available tool names and what each one does.",
        "input_schema": {
            "type": "object",
            "properties": {},
            "required": [],
        },
    },
]


def savings_calculator(
    goal_amount: float,
    monthly_contribution: float,
    current_savings: float = 0.0,
) -> dict[str, Any]:
    if goal_amount <= 0 or monthly_contribution <= 0:
        return {"error": "goal_amount and monthly_contribution must be greater than 0."}
    remaining = max(0.0, goal_amount - current_savings)
    months_needed = 0 if remaining == 0 else int(-(-remaining // monthly_contribution))
    return {
        "goal_amount": goal_amount,
        "current_savings": current_savings,
        "remaining_amount": remaining,
        "monthly_contribution": monthly_contribution,
        "months_to_goal": months_needed,
    }


def extract_pdf_text(pdf_base64: str, max_chars: int = 4000) -> dict[str, Any]:
    try:
        raw_bytes = base64.b64decode(pdf_base64, validate=True)
        reader = PdfReader(io.BytesIO(raw_bytes))
        pages_text = []
        for idx, page in enumerate(reader.pages, start=1):
            txt = (page.extract_text() or "").strip()
            if txt:
                pages_text.append(f"--- Page {idx} ---\n{txt}")
        combined = "\n\n".join(pages_text)
        return {
            "page_count": len(reader.pages),
            "text": combined[:max_chars],
            "truncated": len(combined) > max_chars,
        }
    except Exception as exc:
        return {"error": f"Failed to read PDF: {exc}"}


def list_available_tools() -> dict[str, Any]:
    return {
        "tools": [
            {"name": t["name"], "description": t["description"]} for t in TOOLS
        ]
    }


TOOL_REGISTRY = {
    "savings_calculator": savings_calculator,
    "extract_pdf_text": extract_pdf_text,
    "list_available_tools": list_available_tools,
}


def execute_tool(name: str, tool_input: dict[str, Any]) -> dict[str, Any]:
    handler = TOOL_REGISTRY.get(name)
    if not handler:
        return {"error": f"Unknown tool: {name}"}
    return handler(**tool_input)