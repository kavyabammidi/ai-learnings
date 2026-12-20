"""
LESSON 4 - Built-in tools and agents used as tools
==================================================

Key ideas:
  - ADK ships built-in tools such as `google_search`. They run on Google's
    side, not in your Python process, and only work with Gemini models.
  - Some built-in tools can't be mixed with your own function tools in the
    same agent. The standard fix: put the built-in tool in its own small
    agent, then wrap that agent with AgentTool so another agent can call it
    like a normal function.
  - AgentTool(agent=...) turns ANY agent into a tool. The parent agent sends
    it a request, the sub-agent runs its own loop, and its final answer comes
    back as the tool result.

  (Code execution is configured differently: it goes in `code_executor=`
   on the agent, not in `tools=`.)

Try in `adk web`:
  - "Who won the most recent FIFA World Cup? Then count the letters in the winner's name."
        -> search_agent (google_search), then count_letters (your function)
  - "Count the letters in 'Agent Development Kit'"   (only the local tool)
"""

from google.adk.agents import Agent
from google.adk.tools import google_search
from google.adk.tools.agent_tool import AgentTool

# 1) A specialist agent whose ONLY tool is the built-in google_search.
search_agent = Agent(
    name="search_agent",
    model="gemini-3.8-flash",
    description="Searches the web with Google Search and returns a short factual answer.",
    instruction="Answer the request using Google Search. Be brief and factual.",
    tools=[google_search],
)


# 2) An ordinary function tool.
def count_letters(text: str) -> dict:
    """Count the letters (a-z, ignoring spaces and punctuation) in a piece of text.

    Args:
        text: The text to count letters in.
    """
    print(f"[tool] count_letters {text=}")
    return {"status": "success", "letters": sum(c.isalpha() for c in text)}


# 3) The root agent mixes both: the search agent is wrapped as a tool.
root_agent = Agent(
    name="research_assistant",
    model="gemini-3.8-flash",
    description="Answers questions using web search and local helper tools.",
    instruction=(
        "For questions about facts or current events, call search_agent. "
        "For counting letters, call count_letters. You can use both in one answer."
    ),
    tools=[AgentTool(agent=search_agent), count_letters],
)
