"""
LESSON 10 (part 1) - YOUR OWN MCP server
========================================

This is a standalone MCP server. It is NOT an ADK agent: it has no model and
knows nothing about ADK. It just offers tools over the MCP protocol, so ANY
MCP client can use them (the ADK agent in agent.py, Claude, an IDE...).

This is where the "integration" code lives. In a real company this file would
talk to the orders database or the payments API, and hold those credentials.
The agent never sees that code or those secrets: it only sees tool names,
descriptions and arguments.

Run it in its own terminal (from the google-adk-tools folder) and leave it running:
    .\\.venv\\Scripts\\python.exe lesson10_own_mcp_server\\shop_server.py

It serves MCP over Streamable HTTP at:  http://127.0.0.1:8001/mcp

Note: mcp 2.x renamed FastMCP to MCPServer (from mcp.server.mcpserver import MCPServer).
Older tutorials that use `from mcp.server.fastmcp import FastMCP` are for mcp 1.x.
"""

import asyncio
import itertools
import os

from mcp.server.mcpserver import MCPServer

HOST = os.getenv("SHOP_MCP_HOST", "127.0.0.1")
PORT = int(os.getenv("SHOP_MCP_PORT", "8001"))

server = MCPServer("shop")

# Pretend database. A real server would use asyncpg / an API client here.
_PRICES_USD = {"laptop": 1200.0, "headphones": 150.0, "keyboard": 80.0}
_STOCK = {"laptop": 5, "headphones": 20, "keyboard": 0}
_ORDERS: list[dict] = []
_order_ids = itertools.count(1001)


def _log(msg: str) -> None:
    # These lines print in the SERVER's terminal, not the agent's.
    print(f"[shop-server] {msg}", flush=True)


@server.tool()
async def list_products() -> dict:
    """List all products in the store with their USD price and stock level."""
    _log("list_products")
    await asyncio.sleep(0.1)  # stands in for a database query
    return {
        "products": [
            {"name": name, "price_usd": price, "in_stock": _STOCK[name]}
            for name, price in _PRICES_USD.items()
        ]
    }


@server.tool()
async def get_product_price(product: str) -> dict:
    """Get the price and stock level of one product.

    Args:
        product: The product name, for example "laptop".
    """
    _log(f"get_product_price product={product!r}")
    key = product.strip().lower()
    if key not in _PRICES_USD:
        return {"status": "error", "error_message": f"Unknown product '{product}'."}
    return {"status": "success", "product": key, "price_usd": _PRICES_USD[key], "in_stock": _STOCK[key]}


@server.tool()
async def place_order(product: str, quantity: int) -> dict:
    """Place an order for a product. This charges the customer.

    Args:
        product: The product name, for example "laptop".
        quantity: How many to order (1 or more).
    """
    _log(f"place_order product={product!r} quantity={quantity}")
    key = product.strip().lower()
    if key not in _PRICES_USD:
        return {"status": "error", "error_message": f"Unknown product '{product}'."}
    if quantity < 1:
        return {"status": "error", "error_message": "Quantity must be at least 1."}
    if _STOCK[key] < quantity:
        return {"status": "error", "error_message": f"Only {_STOCK[key]} {key}(s) in stock."}

    _STOCK[key] -= quantity
    order = {
        "order_id": next(_order_ids),
        "product": key,
        "quantity": quantity,
        "total_usd": _PRICES_USD[key] * quantity,
    }
    _ORDERS.append(order)
    _log(f"ORDER PLACED {order}")
    return {"status": "success", **order}


@server.tool()
async def list_orders() -> dict:
    """List all orders placed so far."""
    _log("list_orders")
    return {"orders": _ORDERS}


if __name__ == "__main__":
    _log(f"starting on http://{HOST}:{PORT}/mcp")
    server.run(transport="streamable-http", host=HOST, port=PORT)
