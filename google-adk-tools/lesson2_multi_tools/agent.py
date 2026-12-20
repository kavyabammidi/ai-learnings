"""
LESSON 2 - Multiple tools and chaining
======================================

Key ideas:
  - Give the agent several tools. The model picks between them based on
    their names and docstrings, so clear docstrings really matter.
  - The model can CHAIN calls: use the output of one tool as the input
    of the next, all in a single user turn.
  - Parameters can have types other than str, and default values.

Try in `adk web`:
  - "How much is a laptop in euros?"
        -> get_product_price("laptop")  then  convert_currency(1200, "USD", "EUR")
  - "What products do you have?"
  - "How much would 3 headphones cost in INR?"
        -> may call get_product_price, then convert_currency with amount=3*price
"""

from google.adk.agents import Agent

_PRICES_USD = {"laptop": 1200.0, "headphones": 150.0, "keyboard": 80.0}
_RATES_FROM_USD = {"USD": 1.0, "EUR": 0.92, "GBP": 0.79, "INR": 83.0}


def list_products() -> dict:
    """List all products that are available in the store."""
    print("[tool] list_products called")
    return {"status": "success", "products": list(_PRICES_USD)}


def get_product_price(product: str) -> dict:
    """Get the price of a product in US dollars (USD).

    Args:
        product: The product name, for example "laptop".
    """
    print(f"[tool] get_product_price called with product={product!r}")
    price = _PRICES_USD.get(product.strip().lower())
    if price is None:
        return {"status": "error", "error_message": f"Unknown product '{product}'."}
    return {"status": "success", "product": product, "price": price, "currency": "USD"}


def convert_currency(amount: float, from_currency: str, to_currency: str = "USD") -> dict:
    """Convert an amount of money from one currency to another.

    Supported currencies: USD, EUR, GBP, INR.

    Args:
        amount: The amount of money to convert.
        from_currency: The 3-letter code of the currency to convert from, e.g. "USD".
        to_currency: The 3-letter code of the currency to convert to, e.g. "EUR".
    """
    print(f"[tool] convert_currency called with {amount=}, {from_currency=}, {to_currency=}")
    src, dst = from_currency.upper(), to_currency.upper()
    if src not in _RATES_FROM_USD or dst not in _RATES_FROM_USD:
        return {"status": "error", "error_message": f"Unsupported currency: {src} or {dst}."}
    usd = amount / _RATES_FROM_USD[src]
    result = round(usd * _RATES_FROM_USD[dst], 2)
    return {"status": "success", "amount": result, "currency": dst}


root_agent = Agent(
    name="shop_assistant",
    model="gemini-3.8-flash",
    description="Answers questions about product prices in different currencies.",
    instruction=(
        "You help customers with product prices. "
        "Prices are stored in USD. If the user wants another currency, first get the "
        "price, then use convert_currency. Never guess prices or exchange rates; "
        "always use the tools."
    ),
    tools=[list_products, get_product_price, convert_currency],
)
