"""
Times the sync agent and the async agent on the same question.

Run from the google-adk-tools folder:
    python lesson8_parallel_tools/timing.py

What to look for:
  - Both agents should make 3 tool calls in ONE model response.
  - Sync:  each [start] waits for the previous [end]  -> tools take ~6 s total.
  - Async: all three [start]s happen together         -> tools take ~2 s total.
The "tool time" measures only the window from the first tool call starting to
the last one finishing, so the model's own thinking time is left out.
"""

import asyncio
import os
import sys
import time

# Make the lesson packages importable and load .env when run from anywhere.
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(ROOT, ".env"))

from google.adk.runners import Runner  # noqa: E402
from google.adk.sessions import InMemorySessionService  # noqa: E402
from google.genai import types  # noqa: E402

from lesson8_parallel_tools import agent as lesson  # noqa: E402

QUESTION = "What's the weather in London, Tokyo and Paris?"


async def run_once(agent) -> None:
    print(f"\n=== {agent.name}  ({agent.tools[0].__name__})")
    service = InMemorySessionService()
    runner = Runner(agent=agent, app_name="lesson8", session_service=service)
    session = await service.create_session(app_name="lesson8", user_id="u")
    message = types.Content(role="user", parts=[types.Part(text=QUESTION)])

    lesson.reset_clock()
    total_start = time.perf_counter()
    first_call = last_result = None
    calls_per_response = []

    async for event in runner.run_async(user_id="u", session_id=session.id, new_message=message):
        calls = event.get_function_calls()
        if calls:
            calls_per_response.append(len(calls))
            first_call = first_call or time.perf_counter()
        if event.get_function_responses():
            last_result = time.perf_counter()
        if event.is_final_response() and event.content and event.content.parts:
            print("  answer:", "".join(p.text or "" for p in event.content.parts).strip())

    total = time.perf_counter() - total_start
    tool_time = (last_result - first_call) if first_call and last_result else 0.0
    print(f"  tool calls per model response: {calls_per_response}")
    print(f"  tool time: {tool_time:.2f}s   total time (incl. model): {total:.2f}s")


async def main() -> None:
    await run_once(lesson.sync_agent)
    await run_once(lesson.async_agent)


if __name__ == "__main__":
    asyncio.run(main())
