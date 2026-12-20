"""
LESSON 7 - Fixed tool order with SequentialAgent
================================================

In lesson 2 the MODEL decided which tool to call and in what order.
Here YOUR CODE decides: a SequentialAgent runs its sub-agents one after
another, always in the order of `sub_agents`.

    user message
       -> step 1: price_agent    (only tool: get_product_price)  -> state["price_usd"]
       -> step 2: convert_agent  (only tool: convert_currency)   -> state["converted"]
       -> step 3: summary_agent  (no tools, reads both from state)

How data passes between steps:
  - `output_key="price_usd"` saves the agent's FINAL TEXT reply into state["price_usd"].
  - The next agent reads it with {price_usd} in its instruction.

Note what is static and what is not:
  - The ORDER of the steps is fixed: step 2 can never run before step 1.
  - Each step is still a model. It is the model inside price_agent that calls
    get_product_price, but because that is its only tool and its only job,
    it has no other choice to make.

Try in `adk web` (pick lesson7_sequential):
  - "How much is a laptop in EUR?"
  - "Headphones in INR"
Then open the Events tab: you will see the events always arrive in the order
price_agent -> convert_agent -> summary_agent, each with its tool call.
Compare with lesson2_multi_tools, where the model picks the order itself.
"""

from google.adk.agents import Agent, SequentialAgent  # pyright: ignore[reportMissingImports]

# Reuse the exact same tools as lesson 2.
from lesson2_multi_tools.agent import convert_currency, get_product_price

MODEL = "gemini-3.8-flash"

# Step 1: find the price. Its final reply is saved to state["price_usd"].
price_agent = Agent(
    name="price_agent",
    model=MODEL,
    instruction=(
        "Find the product the user asked about and call get_product_price. "
        "Reply with ONLY the product name and USD price, e.g. 'laptop: 1200 USD'. "
        "If the product is unknown, reply 'unknown product'."
    ),
    tools=[get_product_price],
    output_key="price_usd",
)

# Step 2: convert. Reads step 1's result from state via {price_usd}.
convert_agent = Agent(
    name="convert_agent",
    model=MODEL,
    instruction=(
        "The price from the previous step is: {price_usd}\n"
        "Work out which currency the user wants (default EUR) and call "
        "convert_currency to convert the USD price into it. "
        "Reply with ONLY the converted amount and currency, e.g. '1104.0 EUR'. "
        "If the price is 'unknown product', reply 'skipped'."
    ),
    tools=[convert_currency],
    output_key="converted",
)

# Step 3: no tools, just writes the final answer from what is in state.
summary_agent = Agent(
    name="summary_agent",
    model=MODEL,
    instruction=(
        "Write a one-sentence answer for the user.\n"
        "USD price: {price_usd}\n"
        "Converted price: {converted}"
    ),
)

root_agent = SequentialAgent(
    name="price_pipeline",
    description="Looks up a product price and converts it, always in the same order.",
    sub_agents=[price_agent, convert_agent, summary_agent],
)
