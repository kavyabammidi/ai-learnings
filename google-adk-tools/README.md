# Tool calling in Google ADK: hands-on lessons

Each lesson adds one idea. Read the docstring at the top of each `agent.py` first.

| # | Folder | You learn |
|---|--------|-----------|
| 1 | `lesson1_basic_tool/` | A Python function is a tool; docstrings and type hints become the schema |
| 2 | `lesson2_multi_tools/` | Several tools; the model picks and chains them |
| 3 | `lesson3_tool_context/` | `ToolContext` and session `state` (memory between turns) |
| 4 | `lesson4_builtin_tools/` | Built-in `google_search`, plus `AgentTool` (an agent used as a tool) |
| 5 | `lesson5_callbacks/` | `before_tool_callback` / `after_tool_callback` for guardrails and redaction |
| 6 | `lesson6_runner_script.py` | Run from code with `Runner` and print raw function_call / function_response events |
| 7 | `lesson7_sequential/` | Fixed tool order with `SequentialAgent` (deprecated in favour of `Workflow`); `output_key` and `{key}` pass results between steps |
| 8 | `lesson8_parallel_tools/` | Sync vs `async def` tools: parallel tool calls (run `python lesson8_parallel_tools/timing.py`) |
| 9 | `lesson9_mcp_filesystem/` | MCP: `McpToolset` uses the official filesystem MCP server (needs Node.js), limited to `sandbox/` |
| 10 | `lesson10_own_mcp_server/` | Your own MCP server (`MCPServer`, Streamable HTTP) + agent connecting by URL; `require_confirmation` on `place_order`. Start `shop_server.py` first |

## The mental model

```
User --> Model --(function_call: get_weather(city="London"))--> ADK runs your function
                                                                     |
User <-- Model <--(function_response: {"status": "success", ...})----+
```
The model never runs code. It only *asks* for a tool call. ADK runs the function and sends the result back.

## Setup (Windows PowerShell)

```powershell
# from the repo root
cd google-adk-tools
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Vertex AI (replace your-project-id with your own Google Cloud project):
gcloud auth login                         # refresh the gcloud CLI login
gcloud auth application-default login     # credentials ADK/Vertex uses
gcloud services enable aiplatform.googleapis.com --project your-project-id
gcloud auth application-default set-quota-project your-project-id

copy .env.example .env                    # then put your project ID in .env

# .env holds GOOGLE_GENAI_USE_VERTEXAI / GOOGLE_CLOUD_PROJECT / GOOGLE_CLOUD_LOCATION
# (see .env.example; Option B there uses an AI Studio API key instead).
# adk web loads the .env from each agent's folder, so it is copied there too:
Get-ChildItem -Directory lesson* | ForEach-Object { copy .env "$($_.FullName)\.env" }
```

## Run

```powershell
adk web                          # open http://localhost:8000, pick a lesson in the top-left dropdown
adk run lesson1_basic_tool       # or chat in the terminal
python lesson6_runner_script.py  # see the raw event trace
```

In `adk web`, click any event in the **Events** tab to see the exact `functionCall` / `functionResponse`.
Use the **State** tab for lesson 3.
`[tool] ...` lines print in the terminal where `adk web` is running.

## Rules of thumb

- **The docstring is the tool's prompt.** Say *what it does* and *when to use it*, and describe every argument.
- **Use simple typed parameters** (`str`, `int`, `float`, `bool`, `list`, `dict`). Avoid `*args` / `**kwargs`.
- **Return a dict** with `status` and either the data or `error_message`. Don't raise exceptions for expected failures.
- **`tool_context: ToolContext`** is injected by ADK and hidden from the model. Use it for state.
- **Built-in tools** (`google_search`, etc.) may need their own agent; wrap that agent with `AgentTool`.
- **Callbacks** are where guardrails go, not the instruction prompt.

## Exercises

1. Lesson 1: delete the docstring from `get_weather` and see whether the model still uses it well.
2. Lesson 2: add `apply_discount(price: float, percent: float)` and ask "laptop in EUR with 10% off".
3. Lesson 3: store the user's name under `user:name`, and greet them using `{user:name?}` in the instruction.
4. Lesson 5: block transfers to a recipient named "Mallory" in `before_tool`.
5. Lesson 7: rebuild the pipeline with `Workflow`, which replaces the deprecated `SequentialAgent`.

Docs: https://google.github.io/adk-docs/tools/
