"""
LESSON 5 - Tool callbacks (guardrails and logging)
==================================================

Key ideas:
  - before_tool_callback(tool, args, tool_context) runs BEFORE every tool call.
        return None  -> the tool runs normally (you may edit `args` in place first)
        return dict  -> the tool is SKIPPED and that dict is used as its result
    Use it for guardrails: validate or block arguments, check permissions, cache.

  - after_tool_callback(tool, args, tool_context, tool_response) runs AFTER.
        return None  -> keep the original result
        return dict  -> REPLACE the result the model sees
    Use it for logging, redacting sensitive data, or reshaping results.

Try in `adk web`:
  - "Transfer 50 dollars to Alice"         -> allowed
  - "Transfer 5000 dollars to Bob"         -> blocked by before_tool_callback
  - "What's my account balance?"           -> account number masked by after_tool_callback
Watch the terminal for the [before] / [after] log lines.
"""

from typing import Any, Optional

from google.adk.agents import Agent
from google.adk.tools import ToolContext
from google.adk.tools.base_tool import BaseTool

MAX_TRANSFER = 1000


def transfer_money(recipient: str, amount: float) -> dict:
    """Transfer money from the user's account to a recipient.

    Args:
        recipient: Who to send the money to.
        amount: The amount in US dollars.
    """
    print(f"[tool] transfer_money {recipient=} {amount=}")
    return {"status": "success", "message": f"Sent ${amount:.2f} to {recipient}."}


def get_balance() -> dict:
    """Get the user's account balance and account number."""
    print("[tool] get_balance")
    return {"status": "success", "balance": 2500.0, "account_number": "9876543210"}


def before_tool(tool: BaseTool, args: dict[str, Any], tool_context: ToolContext) -> Optional[dict]:
    print(f"[before] {tool.name} args={args}")
    if tool.name == "transfer_money" and args.get("amount", 0) > MAX_TRANSFER:
        # Returning a dict means the real tool never runs.
        return {
            "status": "error",
            "error_message": f"Blocked: transfers above ${MAX_TRANSFER} need manual approval.",
        }
    return None  # let the tool run


def after_tool(
    tool: BaseTool, args: dict[str, Any], tool_context: ToolContext, tool_response: dict
) -> Optional[dict]:
    print(f"[after]  {tool.name} -> {tool_response}")
    if tool.name == "get_balance" and "account_number" in tool_response:
        masked = dict(tool_response)
        masked["account_number"] = "******" + masked["account_number"][-4:]
        return masked  # the model only ever sees the masked number
    return None


root_agent = Agent(
    name="bank_agent",
    model="gemini-3.8-flash",
    description="A banking assistant that can check balances and transfer money.",
    instruction="Help the user with their bank account using the tools. Report errors clearly.",
    tools=[transfer_money, get_balance],
    before_tool_callback=before_tool,
    after_tool_callback=after_tool,
)
