"""
LESSON 1 - Your first tool
==========================

Key idea: in ADK a tool is just a plain Python function.

ADK inspects the function and builds a "function declaration" (a JSON schema)
that is sent to the model along with your prompt:
  - function NAME        -> the tool name the model calls
  - TYPE HINTS           -> parameter types (str, int, float, bool, list, dict)
  - DOCSTRING            -> the description the model reads to decide WHEN to call it
  - "Args:" section      -> per-parameter descriptions

The tool-calling loop:
  1. User: "What's the weather in London?"
  2. Model replies with a function_call: get_weather(city="London")
  3. ADK runs your Python function
  4. ADK sends the returned dict back to the model as a function_response
  5. Model writes the final answer using that data

This tool is `async def` and calls Gemini itself (a second, separate LLM
call) to write the weather report. That's real network I/O, the same as
calling a weather API. Because the tool is async and awaits the call, ADK
can run several get_weather calls at the same time (see lesson 8).

Note: the tool's LLM has no live weather data, so the report is a typical
estimate for that city and season, not a real forecast.

Try in `adk web`:
  - "What's the weather in London?"
  - "How about Tokyo and Paris?"        (two tool calls, run in parallel)
  - "What's the weather in Visakhapatnam?"
  - "What's the weather on Mars?"       (watch it handle the error status)
  - "Tell me a joke"                    (no tool call - the model decides)
"""

import time
from functools import lru_cache

from google import genai
from google.adk.agents import Agent

# Model used INSIDE the tool. A small, fast one is enough for a short report.
TOOL_MODEL = "gemini-3.5-flash-lite"


@lru_cache(maxsize=1)
def _client() -> genai.Client:
    # Created on first use, after ADK has loaded .env. It reads
    # GOOGLE_GENAI_USE_VERTEXAI / GOOGLE_CLOUD_PROJECT / GOOGLE_CLOUD_LOCATION.
    return genai.Client()


async def get_weather(city: str) -> dict:
    """Get the current weather report for a city.

    Args:
        city: The name of the city, for example "London" or "Tokyo".

    Returns:
        A dict with a "status" key. On success it also has "report";
        on failure it has "error_message".
    """
    # Printing here lets you see in the terminal exactly when the model calls the tool.
    print(f"[tool] get_weather start city={city!r}")
    started = time.perf_counter()

    prompt = (
        f"Give a one-sentence typical weather report for {city} at this time of year, "
        "with condition and temperature in °C. If it is not a real place on Earth, "
        "reply with exactly: UNKNOWN"
    )
    try:
        # client.aio = the async client. `await` lets other tools run while we wait.
        response = await _client().aio.models.generate_content(model=TOOL_MODEL, contents=prompt)
    except Exception as e:
        # Returning an error (instead of raising) lets the model explain the problem
        # to the user gracefully.
        return {"status": "error", "error_message": f"Weather service failed: {e}"}

    text = (response.text or "").strip()
    print(f"[tool] get_weather end   city={city!r} ({time.perf_counter() - started:.2f}s)")
    if not text or text.upper().startswith("UNKNOWN"):
        return {"status": "error", "error_message": f"No weather data for '{city}'."}
    return {"status": "success", "report": text, "note": "typical estimate, not live data"}


# adk web / adk run look for a variable named `root_agent`.
root_agent = Agent(
    name="weather_agent",
    model="gemini-3.8-flash",
    description="Answers questions about the weather in a city.",
    instruction=(
        "You are a helpful weather assistant. "
        "When the user asks about the weather, use the get_weather tool. "
        "If the tool returns an error, tell the user politely."
    ),
    tools=[get_weather],  # <-- just pass the function. ADK wraps it in a FunctionTool.
)
