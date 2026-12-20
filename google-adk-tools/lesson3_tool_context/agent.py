"""
LESSON 3 - ToolContext and session state
========================================

Key ideas:
  - Add a parameter named `tool_context` of type ToolContext to a tool.
    ADK injects it automatically, and does NOT show it to the model
    (it is left out of the schema).
  - `tool_context.state` is a dict-like store that belongs to the SESSION.
    Whatever a tool writes there is still there on the next turn, so tools
    can "remember" things between messages.
  - State key prefixes control scope:
        "cart"        -> this session only
        "user:name"   -> shared across all sessions of the same user
        "app:x"       -> shared across all users of the app
        "temp:x"      -> this turn only (not persisted)
  - You can also read state in the instruction with {key} templating.
    Below, {cart?} injects the current cart (the "?" means "empty if missing").

Try in `adk web`:
  - "Add 2 apples to my cart"
  - "Also add a banana"
  - "What's in my cart?"
  - "Remove the apples"
  Then open the "State" tab in the web UI to watch `cart` change.
"""

from google.adk.agents import Agent  # pyright: ignore[reportMissingImports]
from google.adk.tools import ToolContext  # pyright: ignore[reportMissingImports]


def add_to_cart(item: str, quantity: int, tool_context: ToolContext) -> dict:
    """Add an item to the user's shopping cart.

    Args:
        item: The item to add, e.g. "apple".
        quantity: How many to add.
    """
    print(f"[tool] add_to_cart {item=} {quantity=}")
    # Read the current state (default to an empty dict)...
    cart = dict(tool_context.state.get("cart", {}))
    cart[item] = cart.get(item, 0) + quantity
    # ...and assign it back. Assigning (not mutating in place) makes ADK
    # record the change as a state_delta in the event, so it gets saved.
    tool_context.state["cart"] = cart
    return {"status": "success", "cart": cart}


def remove_from_cart(item: str, tool_context: ToolContext) -> dict:
    """Remove an item completely from the user's shopping cart.

    Args:
        item: The item to remove.
    """
    print(f"[tool] remove_from_cart {item=}")
    cart = dict(tool_context.state.get("cart", {}))
    if item not in cart:
        return {"status": "error", "error_message": f"'{item}' is not in the cart."}
    del cart[item]
    tool_context.state["cart"] = cart
    return {"status": "success", "cart": cart}


def view_cart(tool_context: ToolContext) -> dict:
    """Show everything currently in the user's shopping cart."""
    print("[tool] view_cart")
    return {"status": "success", "cart": tool_context.state.get("cart", {})}


root_agent = Agent(
    name="cart_agent",
    model="gemini-3.8-flash",
    description="Manages a shopping cart.",
    instruction=(
        "You manage the user's shopping cart using the tools. "
        "Use singular lowercase item names (e.g. 'apple', not 'Apples'). "
        "Current cart for reference: {cart?}"
    ),
    tools=[add_to_cart, remove_from_cart, view_cart],
)
