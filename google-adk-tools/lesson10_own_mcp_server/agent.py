"""
LESSON 10 (part 2) - ADK agent using YOUR MCP server over HTTP
==============================================================

Lesson 9: ADK STARTED a local server (stdio) and talked to it through pipes.
Lesson 10: the server is already running somewhere else as its own service,
and the agent connects to it by URL (Streamable HTTP). This is how MCP is
usually set up in production.

    adk web / Runner  --HTTP-->  shop_server.py (http://127.0.0.1:8001/mcp)
       (the agent)                (the integration code + "database")

Things to notice:
  1. This file contains NO shop logic. Prices, stock and orders all live in the
     server. The agent only knows the URL.
  2. TWO toolsets point at the SAME server:
       - shop_read_tools:  read-only tools, run freely
       - shop_order_tools: only place_order, with require_confirmation=True
     require_confirmation applies to every tool in a toolset, so splitting them
     lets reads run freely while only the risky write needs a human's approval.
  3. The URL comes from an environment variable, so dev/staging/prod can point
     at different servers without code changes.

Run:
  Terminal 1:  .\\.venv\\Scripts\\python.exe lesson10_own_mcp_server\\shop_server.py
  Terminal 2:  .\\.venv\\Scripts\\adk.exe web   (pick lesson10_own_mcp_server)

Try:
  - "What do you sell?"
  - "How much is a keyboard?"             (out of stock)
  - "Order 2 headphones"                  (adk web asks you to approve or reject)
  - "Show my orders"
  Then stop the server (Ctrl+C in terminal 1) and ask again: the agent loses its
  shop tools, but adk web itself keeps running.
"""

import os
from typing import Any, Optional

from google.adk.agents import Agent
from google.adk.tools import McpToolset, ToolContext
from google.adk.tools.base_tool import BaseTool
from google.adk.tools.mcp_tool import StreamableHTTPConnectionParams

MODEL = "gemini-3.8-flash"

# Where the MCP server lives. In production: an internal URL from config/env.
SHOP_MCP_URL = os.getenv("SHOP_MCP_URL", "http://127.0.0.1:8001/mcp")


def _connection() -> StreamableHTTPConnectionParams:
    # In production you would add auth here, e.g.
    #   headers={"Authorization": f"Bearer {token_from_secret_manager}"}
    return StreamableHTTPConnectionParams(url=SHOP_MCP_URL, timeout=10)


# Read-only tools: safe, no approval needed.
shop_read_tools = McpToolset(
    connection_params=_connection(),
    tool_filter=["list_products", "get_product_price", "list_orders"],
)

# The one risky tool: a human must approve every call.
shop_order_tools = McpToolset(
    connection_params=_connection(),
    tool_filter=["place_order"],
    require_confirmation=True,
)


def log_tool_call(tool: BaseTool, args: dict[str, Any], tool_context: ToolContext) -> Optional[dict]:
    print(f"[agent] -> {tool.name}({args})")
    return None


root_agent = Agent(
    name="shop_agent",
    model=MODEL,
    instruction=(
        "You are a shop assistant. Use the shop tools for prices, stock and orders; "
        "never guess. Before placing an order, check the price and stock and tell the "
        "user the total. If an order is rejected, say so and do not retry it."
    ),
    tools=[shop_read_tools, shop_order_tools],
    before_tool_callback=log_tool_call,
)
