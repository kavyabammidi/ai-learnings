"""
LESSON 6 - Running an agent from code and seeing the raw tool-call events
==========================================================================

`adk web` hides the plumbing. Here you drive the agent yourself with a Runner
and print every event, so you can see the tool-calling loop directly:

    user message
      -> event: function_call      (the model asks to run a tool)
      -> event: function_response  (ADK ran your function, here's the result)
      -> ... (maybe more calls)
      -> event: final text response

Run from the google-adk-tools folder:
    python lesson6_runner_script.py
"""

import asyncio

from dotenv import load_dotenv

load_dotenv()  # reads .env in the current folder (google-adk-tools/)

from google.adk.runners import Runner  # noqa: E402
from google.adk.sessions import InMemorySessionService  # noqa: E402
from google.genai import types  # noqa: E402

from lesson2_multi_tools.agent import root_agent  # noqa: E402

APP_NAME = "tool_calling_demo"
USER_ID = "learner"


async def ask(runner: Runner, session_id: str, text: str) -> None:
    print(f"\n=== USER: {text}")
    message = types.Content(role="user", parts=[types.Part(text=text)])

    async for event in runner.run_async(
        user_id=USER_ID, session_id=session_id, new_message=message
    ):
        for call in event.get_function_calls():
            print(f"  -> function_call:     {call.name}({dict(call.args or {})})")
        for resp in event.get_function_responses():
            print(f"  <- function_response: {resp.name} => {resp.response}")
        if event.is_final_response() and event.content and event.content.parts:
            text_out = "".join(p.text or "" for p in event.content.parts)
            print(f"=== AGENT: {text_out}")


async def main() -> None:
    session_service = InMemorySessionService()
    runner = Runner(agent=root_agent, app_name=APP_NAME, session_service=session_service)
    session = await session_service.create_session(app_name=APP_NAME, user_id=USER_ID)

    await ask(runner, session.id, "What products do you sell?")
    await ask(runner, session.id, "How much is a laptop in euros?")
    await ask(runner, session.id, "And 2 keyboards in INR?")


if __name__ == "__main__":
    asyncio.run(main())
