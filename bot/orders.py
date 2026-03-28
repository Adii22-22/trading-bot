"""
orders.py
~~~~~~~~~
Order placement logic for Binance Futures Testnet.
Provides clean functions for MARKET, LIMIT, and STOP-LIMIT orders.
All functions return a normalised OrderResult dict.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from bot.client import BinanceClient, BinanceClientError
from bot.logging_config import setup_logger

logger = setup_logger()

FUTURES_ORDER_ENDPOINT = "/fapi/v1/order"


@dataclass
class OrderResult:
    """Normalised representation of a Binance order response."""

    success: bool
    order_id: int | None = None
    client_order_id: str | None = None
    symbol: str | None = None
    side: str | None = None
    order_type: str | None = None
    status: str | None = None
    quantity: float | None = None
    executed_qty: float | None = None
    avg_price: float | None = None
    price: float | None = None
    stop_price: float | None = None
    time_in_force: str | None = None
    raw: dict = field(default_factory=dict)
    error: str | None = None

    @classmethod
    def from_response(cls, data: dict) -> "OrderResult":
        def _f(key: str) -> float | None:
            v = data.get(key)
            try:
                return float(v) if v not in (None, "", "0", 0) else None
            except (TypeError, ValueError):
                return None

        return cls(
            success=True,
            order_id=data.get("orderId") or data.get("algoId"),
            client_order_id=data.get("clientOrderId") or data.get("clientAlgoId"),
            symbol=data.get("symbol"),
            side=data.get("side"),
            order_type=data.get("type") or data.get("orderType") or data.get("origType"),
            status=data.get("status") or ("PENDING" if data.get("algoId") else None),
            quantity=_f("origQty") or _f("quantity"),
            executed_qty=_f("executedQty"),
            avg_price=_f("avgPrice"),
            price=_f("price"),
            stop_price=_f("stopPrice") or _f("triggerPrice"),
            time_in_force=data.get("timeInForce"),
            raw=data,
        )

    @classmethod
    def from_error(cls, error: str) -> "OrderResult":
        return cls(success=False, error=error)


# ── Internal helper ────────────────────────────────────────────────────────

def _place_order(client: BinanceClient, params: dict) -> OrderResult:
    """Send a POST to the order endpoint and return a normalised OrderResult."""
    log_params = {k: v for k, v in params.items() if k not in ("timestamp", "signature")}
    logger.info("Placing order | %s", log_params)

    try:
        response = client.post(FUTURES_ORDER_ENDPOINT, params=params)
        result = OrderResult.from_response(response)
        logger.info(
            "Order placed successfully | orderId=%s | status=%s | executedQty=%s",
            result.order_id,
            result.status,
            result.executed_qty,
        )
        return result

    except BinanceClientError as exc:
        logger.error("Order failed | %s", exc)
        return OrderResult.from_error(str(exc))

    except Exception as exc:
        logger.exception("Unexpected error placing order: %s", exc)
        return OrderResult.from_error(f"Unexpected error: {exc}")


# ── Public API ─────────────────────────────────────────────────────────────

def place_market_order(
    client: BinanceClient,
    symbol: str,
    side: str,
    quantity: float,
) -> OrderResult:
    """Place a MARKET order on Binance Futures Testnet."""
    params = {
        "symbol": symbol,
        "side": side,
        "type": "MARKET",
        "quantity": quantity,
    }
    return _place_order(client, params)


def place_stop_limit_order(
    client: BinanceClient,
    symbol: str,
    side: str,
    quantity: float,
    price: float,
    stop_price: float,
    time_in_force: str = "GTC",
) -> OrderResult:
    params = {
        "symbol": symbol,
        "side": side,
        "type": "STOP",
        "orderType": "STOP",
        "algoType": "CONDITIONAL",
        "quantity": quantity,
        "price": price,
        "triggerPrice": stop_price,
        "timeInForce": time_in_force,
    }
    log_params = {k: v for k, v in params.items()}
    logger.info("Placing order | %s", log_params)

    try:
        response = client.post("/fapi/v1/algoOrder", params=params)
        result = OrderResult.from_response(response)
        logger.info(
            "Order placed successfully | orderId=%s | status=%s | executedQty=%s",
            result.order_id,
            result.status,
            result.executed_qty,
        )
        return result
    except BinanceClientError as exc:
        logger.error("Order failed | %s", exc)
        return OrderResult.from_error(str(exc))
    except Exception as exc:
        logger.exception("Unexpected error placing order: %s", exc)
        return OrderResult.from_error(f"Unexpected error: {exc}")

def dispatch_order(
    client: BinanceClient,
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: float | None = None,
    stop_price: float | None = None,
) -> OrderResult:
    """
    Single entry point — routes to the correct order function
    based on order_type.
    """
    if order_type == "MARKET":
        return place_market_order(client, symbol, side, quantity)
    elif order_type == "LIMIT":
        return place_stop_limit_order(client, symbol, side, quantity, price)
    elif order_type == "STOP_LIMIT":
        return place_stop_limit_order(client, symbol, side, quantity, price, stop_price)
    else:
        return OrderResult.from_error(f"Unknown order type: {order_type}")
