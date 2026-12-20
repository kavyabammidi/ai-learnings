"""
LESSON 8 - Sync vs async tools (parallel tool execution)
========================================================

When the model asks for several tools in ONE response (e.g. weather for
3 cities), ADK tries to run those calls at the same time. That only works
if the tools are `async def` and never block while waiting.

This file defines the SAME tool twice. Both call Gemini (a real network
call, like any slow API) to write the weather report:
  - get_weather_sync   -> `def` + client.models.generate_content(...)
                          blocks while waiting: calls run one by one
  - get_weather_async  -> `async def` + await client.aio.models.generate_content(...)
                          yields while waiting: calls overlap

Same model, same prompt, same SDK. The only difference is sync vs async.

Run the timing comparison (from the google-adk-tools folder):
    python lesson8_parallel_tools/timing.py

Or try it in `adk web` (pick lesson8_parallel_tools; switch root_agent at the
bottom of this file between sync_agent and async_agent):
    "What's the weather in London, Tokyo and Paris?"
and watch the [start]/[end] timestamps in the adk web terminal.
"""

import time
from functools import lru_cache

from google import genai
from google.adk.agents import Agent

MODEL = "gemini-3.8-flash"            # the agent's model
TOOL_MODEL = "gemini-3.5-flash-lite"  # the model called INSIDE the tool

# Shared clock so the log lines show when each call starts and ends.
_t0 = time.perf_counter()


def reset_clock() -> None:
    global _t0
    _t0 = time.perf_counter()


def _log(event: str, city: str) -> None:
    print(f"  [{time.perf_counter() - _t0:5.2f}s] {event:<5} {city}")


@lru_cache(maxsize=1)
def _client() -> genai.Client:
    # Created on first use, after .env is loaded (reads the Vertex AI settings).
    return genai.Client()


def _prompt(city: str) -> str:
    return (
        f"Give a one-sentence typical weather report for {city} at this time of year, "
        "with condition and temperature in °C. The tool's model has no live data, so "
        "this is an estimate."
    )


# --- Version 1: synchronous (blocking) -------------------------------------
def get_weather_sync(city: str) -> dict:
    """Get the current weather for one city. Call once per city.

    Args:
        city: The name of the city, e.g. "London".
    """
    _log("start", city)
    # Sync client: this line BLOCKS the whole event loop until Gemini answers.
    response = _client().models.generate_content(model=TOOL_MODEL, contents=_prompt(city))
    _log("end", city)
    return {"status": "success", "city": city, "report": (response.text or "").strip()}


# --- Version 2: asynchronous (non-blocking) --------------------------------
async def get_weather_async(city: str) -> dict:
    """Get the current weather for one city. Call once per city; calls for
    different cities can run in parallel.

    Args:
        city: The name of the city, e.g. "London".
    """
    _log("start", city)
    # Async client (.aio): `await` hands control back so other calls run meanwhile.
    response = await _client().aio.models.generate_content(model=TOOL_MODEL, contents=_prompt(city))
    _log("end", city)
    return {"status": "success", "city": city, "report": (response.text or "").strip()}


# Same instruction for both, so the ONLY difference is the tool.
_INSTRUCTION = (
    "You are a weather assistant. When the user asks about several cities, "
    "call the weather tool for ALL of them in parallel in a single response "
    "(one call per city). Then summarise the results in one short sentence."
)

sync_agent = Agent(
    name="weather_sync",
    model=MODEL,
    instruction=_INSTRUCTION,
    tools=[get_weather_sync],
)

async_agent = Agent(
    name="weather_async",
    model=MODEL,
    instruction=_INSTRUCTION,
    tools=[get_weather_async],
)

# adk web shows this one. Switch to async_agent to compare.
root_agent = async_agent
