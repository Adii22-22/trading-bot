"""
validators.py
~~~~~~~~~~~~~
All input-validation logic lives here so the CLI and order layers stay clean.
Each function raises ValueError with a human-friendly message on failure.
"""

from __future__ import annotations

VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_LIMIT"}


# ── Symbol ─────────────────────────────────────────────────────────────────

def validate_symbol(symbol: str) -> str:
    """Normalise and basic-validate a trading pair symbol."""
    symbol = symbol.strip().upper()
    if not symbol:
        raise ValueError("Symbol cannot be empty.")
    if not symbol.isalpha():
        raise ValueError(
            f"Invalid symbol '{symbol}'. Use only letters, e.g. BTCUSDT."
        )
    if len(symbol) < 5 or len(symbol) > 12:
        raise ValueError(
            f"Symbol '{symbol}' looks wrong (expected 5-12 chars, e.g. BTCUSDT)."
        )
    return symbol


# ── Side ───────────────────────────────────────────────────────────────────

def validate_side(side: str) -> str:
    side = side.strip().upper()
    if side not in VALID_SIDES:
        raise ValueError(
            f"Invalid side '{side}'. Must be one of: {', '.join(sorted(VALID_SIDES))}."
        )
    return side


# ── Order type ─────────────────────────────────────────────────────────────

def validate_order_type(order_type: str) -> str:
    order_type = order_type.strip().upper()
    if order_type not in VALID_ORDER_TYPES:
        raise ValueError(
            f"Invalid order type '{order_type}'. "
            f"Must be one of: {', '.join(sorted(VALID_ORDER_TYPES))}."
        )
    return order_type


# ── Quantity ───────────────────────────────────────────────────────────────

def validate_quantity(quantity: str | float) -> float:
    try:
        qty = float(quantity)
    except (TypeError, ValueError):
        raise ValueError(f"Quantity must be a number, got '{quantity}'.")
    if qty <= 0:
        raise ValueError(f"Quantity must be greater than 0, got {qty}.")
    return qty


# ── Price ──────────────────────────────────────────────────────────────────

def validate_price(price: str | float | None, *, required: bool = False) -> float | None:
    if price is None or price == "":
        if required:
            raise ValueError("Price is required for this order type.")
        return None
    try:
        p = float(price)
    except (TypeError, ValueError):
        raise ValueError(f"Price must be a number, got '{price}'.")
    if p <= 0:
        raise ValueError(f"Price must be greater than 0, got {p}.")
    return p


# ── Composite validator ────────────────────────────────────────────────────

def validate_order_inputs(
    symbol: str,
    side: str,
    order_type: str,
    quantity: str | float,
    price: str | float | None = None,
    stop_price: str | float | None = None,
) -> dict:
    """
    Validate all inputs for an order and return a clean dict ready for use.
    Raises ValueError with a descriptive message on any failure.
    """
    result = {
        "symbol": validate_symbol(symbol),
        "side": validate_side(side),
        "order_type": validate_order_type(order_type),
        "quantity": validate_quantity(quantity),
        "price": None,
        "stop_price": None,
    }

    ot = result["order_type"]

    if ot == "LIMIT":
        result["price"] = validate_price(price, required=True)

    elif ot == "STOP_LIMIT":
        result["price"] = validate_price(price, required=True)
        result["stop_price"] = validate_price(stop_price, required=True)
        if result["stop_price"] == result["price"]:
            raise ValueError("Stop price and limit price must be different.")

    # MARKET: price not needed
    return result
