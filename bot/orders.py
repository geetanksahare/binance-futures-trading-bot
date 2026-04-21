"""
orders.py
=========
Business logic for constructing and placing orders.
Keeps CLI / client layers decoupled from order-building rules.
"""

from __future__ import annotations

from bot.client import BinanceClient
from bot.logging_config import setup_logger

logger = setup_logger()


def _build_order_params(
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: float | None = None,
    stop_price: float | None = None,
) -> dict:
    """
    Build the raw parameter dict expected by the Binance Futures API.
    """
    params: dict = {
        "symbol": symbol,
        "side": side,
        "type": order_type,
        "quantity": quantity,
    }

    if order_type == "LIMIT":
        if price is None:
            raise ValueError("Price is required for LIMIT orders.")
        params["price"] = price
        params["timeInForce"] = "GTC"  # Good Till Cancelled

    elif order_type == "STOP_MARKET":
        if stop_price is None:
            raise ValueError("Stop price is required for STOP_MARKET orders.")
        params["stopPrice"] = stop_price

    return params


def place_order(
    client: BinanceClient,
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: float | None = None,
    stop_price: float | None = None,
) -> dict:
    """
    High-level order placement.

    1. Builds the parameter payload.
    2. Sends it via the client.
    3. Returns the raw API response dict.

    Any exception from the client layer is re-raised after logging.
    """
    params = _build_order_params(
        symbol=symbol,
        side=side,
        order_type=order_type,
        quantity=quantity,
        price=price,
        stop_price=stop_price,
    )

    logger.info(
        "Order request | symbol=%s side=%s type=%s qty=%s price=%s stopPrice=%s",
        symbol, side, order_type, quantity, price, stop_price,
    )

    try:
        response = client.place_order(params)
    except Exception as exc:
        logger.error("Order placement failed: %s", exc)
        raise

    logger.info("Order response: %s", response)
    return response


def format_order_summary(params: dict) -> str:
    """Return a human-readable summary of what is about to be sent."""
    lines = [
        "",
        "━━━━━━━━━━━━━  ORDER REQUEST  ━━━━━━━━━━━━━",
        f"  Symbol     : {params.get('symbol')}",
        f"  Side       : {params.get('side')}",
        f"  Type       : {params.get('type') or params.get('order_type')}",
        f"  Quantity   : {params.get('quantity')}",
    ]
    if params.get("price"):
        lines.append(f"  Price      : {params['price']}")
    if params.get("stop_price") or params.get("stopPrice"):
        lines.append(f"  Stop Price : {params.get('stop_price') or params.get('stopPrice')}")
    lines.append("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    return "\n".join(lines)


def format_order_response(response: dict) -> str:
    """Return a human-readable summary of the API response."""
    lines = [
        "",
        "━━━━━━━━━━━━━  ORDER RESPONSE  ━━━━━━━━━━━━━",
        f"  Order ID   : {response.get('orderId', 'N/A')}",
        f"  Status     : {response.get('status', 'N/A')}",
        f"  Symbol     : {response.get('symbol', 'N/A')}",
        f"  Side       : {response.get('side', 'N/A')}",
        f"  Type       : {response.get('type', 'N/A')}",
        f"  Orig Qty   : {response.get('origQty', 'N/A')}",
        f"  Executed   : {response.get('executedQty', 'N/A')}",
        f"  Avg Price  : {response.get('avgPrice', 'N/A')}",
    ]
    if response.get("price") and response.get("price") != "0":
        lines.append(f"  Limit Price: {response.get('price')}")
    lines.append("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    return "\n".join(lines)
