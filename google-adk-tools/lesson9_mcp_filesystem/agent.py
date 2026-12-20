"""
LESSON 9 - MCP tools (ADK as an MCP client)
===========================================

MCP (Model Context Protocol) is a standard way to plug external systems into
an AI app. Someone writes an MCP *server* once (files, GitHub, Postgres...),
and any MCP *client* can use its tools. Here ADK is the client.

The server used here is the official filesystem server:
    npx -y @modelcontextprotocol/server-filesystem <allowed folder>
It can ONLY touch the folder we pass it: ./sandbox

How it works:
  1. McpToolset starts the server as a child process (stdio connection).
  2. It asks the server "what tools do you have?" (14 for this server).
  3. tool_filter keeps only the ones we want the model to see.
  4. Those tools then behave exactly like function tools: the model calls them,
     ADK forwards the call to the server, and the result comes back.

Note that you wrote NO code for reading or writing files. All of it comes from
the server. That's the point of MCP: reuse tools someone else built.

Requires Node.js (for npx) and the `mcp` Python package (in requirements.txt).
The first run downloads the server, so it can take a few seconds.

Try in `adk web` (pick lesson9_mcp_filesystem):
  - "What files are in the sandbox?"
  - "What's on my shopping list?"
  - "Add milk to my shopping list"        (uses write_file; check sandbox/shopping/list.md)
  - "Find any file that mentions MCP"
  - "Delete notes.txt"                    (no delete/move tool is exposed, so it can't)
Watch the [mcp] lines in the adk web terminal: they come from before_tool_callback,
which works on MCP tools just like on your own tools (lesson 5).
"""

import os
import shutil
from typing import Any, Optional

from google.adk.agents import Agent
from google.adk.tools import McpToolset, ToolContext
from google.adk.tools.base_tool import BaseTool
from google.adk.tools.mcp_tool import StdioConnectionParams
from mcp import StdioServerParameters

MODEL = "gemini-3.8-flash"

# The only folder the MCP server is allowed to access.
SANDBOX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sandbox")

# On Windows npx is "npx.cmd"; shutil.which finds the right one on any OS.
NPX = shutil.which("npx")
if NPX is None:
    raise RuntimeError("npx not found. Install Node.js from https://nodejs.org to run this lesson.")

filesystem_tools = McpToolset(
    connection_params=StdioConnectionParams(
        server_params=StdioServerParameters(
            command=NPX,
            args=["-y", "@modelcontextprotocol/server-filesystem", SANDBOX],
        ),
        timeout=60,  # seconds to wait for the server (first run downloads it)
    ),
    # The server offers 14 tools. Expose only these 5: no delete, move or edit.
    tool_filter=[
        "list_directory",
        "directory_tree",
        "read_text_file",
        "search_files",
        "write_file",
    ],
)


def log_mcp_call(tool: BaseTool, args: dict[str, Any], tool_context: ToolContext) -> Optional[dict]:
    print(f"[mcp] {tool.name}({args})")
    return None  # let the call go through


root_agent = Agent(
    name="files_agent",
    model=MODEL,
    instruction=(
        "You help the user with files in their sandbox folder using the filesystem tools. "
        f"The sandbox folder is: {SANDBOX}\n"
        "Always use full paths inside that folder. "
        "Before changing a file, read it first so you keep its existing content."
    ),
    tools=[filesystem_tools],
    before_tool_callback=log_mcp_call,
)
