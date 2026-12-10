import json
import os
from typing import Any
from anthropic import Anthropic
from tools import TOOLS, execute_tool

SYSTEM_PROMPT = (
    "You are a helpful engineering and finance assistant. "
    "Use your tools whenever calculations, PDF text extraction, or tool listings "
    "are needed, then give a clear, concise final answer."
)


def run_agent(user_message: str, model: str = "claude-sonnet-4-5") -> dict[str, Any]:
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise RuntimeError("ANTHROPIC_API_KEY environment variable is not set.")

    client = Anthropic(api_key=api_key)
    messages: list[dict[str, Any]] = [
        {"role": "user", "content": user_message}
    ]
    tool_trace: list[dict[str, Any]] = []

    while True:
        response = client.messages.create(
            model=model,
            max_tokens=1024,
            system=SYSTEM_PROMPT,
            tools=TOOLS,
            messages=messages,
        )

        # Append assistant response blocks to keep tool_use IDs paired
        messages.append({"role": "assistant", "content": response.content})

        tool_use_blocks = [
            block for block in response.content if block.type == "tool_use"
        ]

        # If no tool calls were requested, extract final text and exit loop
        if not tool_use_blocks or response.stop_reason != "tool_use":
            final_text = "\n".join(
                block.text for block in response.content if block.type == "text"
            ).strip()
            return {
                "reply": final_text,
                "tools_used": tool_trace,
                "stop_reason": response.stop_reason,
            }

        # Run each requested tool and return tool_result blocks in a user message
        tool_results: list[dict[str, Any]] = []
        for block in tool_use_blocks:
            result = execute_tool(block.name, block.input or {})
            tool_trace.append({
                "tool": block.name,
                "input": block.input,
                "output": result,
            })
            tool_results.append({
                "type": "tool_result",
                "tool_use_id": block.id,
                "content": json.dumps(result),
            })

        messages.append({"role": "user", "content": tool_results})