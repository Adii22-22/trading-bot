"""
cli.py
~~~~~~
CLI entry point for the Binance Futures Testnet Trading Bot.
Supports two modes:
  1. Direct flags:     python cli.py --symbol BTCUSDT --side BUY --type MARKET --qty 0.01
  2. Interactive menu: python cli.py --interactive
"""

from __future__ import annotations

import sys

import click

from bot.client import BinanceClient, BinanceClientError
from bot.logging_config import setup_logger
from bot.orders import OrderResult, dispatch_order
from bot.validators import validate_order_inputs

logger = setup_logger()

# ── Colour helpers (Click's echo with styles) ──────────────────────────────

def _header(text: str) -> None:
    click.echo(click.style(f"\n{'─' * 50}", fg="bright_blue"))
    click.echo(click.style(f"  {text}", fg="bright_blue", bold=True))
    click.echo(click.style(f"{'─' * 50}", fg="bright_blue"))


def _success(text: str) -> None:
    click.echo(click.style(f"\n  ✅  {text}", fg="bright_green", bold=True))


def _error(text: str) -> None:
    click.echo(click.style(f"\n  ❌  {text}", fg="bright_red", bold=True))


def _warn(text: str) -> None:
    click.echo(click.style(f"  ⚠️   {text}", fg="yellow"))


def _info(key: str, value: str) -> None:
    click.echo(f"  {click.style(key + ':', fg='cyan'):<22}{value}")


# ── Order summary printer ──────────────────────────────────────────────────

def _print_order_summary(
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: float | None,
    stop_price: float | None,
) -> None:
    _header("Order Summary")
    _info("Symbol", symbol)
    _info("Side", side)
    _info("Type", order_type)
    _info("Quantity", str(quantity))
    if price:
        _info("Limit Price", f"{price:,.4f} USDT")
    if stop_price:
        _info("Stop Price", f"{stop_price:,.4f} USDT")


def _print_order_result(result: OrderResult) -> None:
    if not result.success:
        _error(f"Order failed: {result.error}")
        return

    _header("Order Response")
    _info("Order ID", str(result.order_id))
    _info("Client Order ID", result.client_order_id or "—")
    _info("Status", result.status or "—")
    _info("Executed Qty", str(result.executed_qty or "—"))
    if result.avg_price:
        _info("Avg Fill Price", f"{result.avg_price:,.4f} USDT")
    if result.price:
        _info("Limit Price", f"{result.price:,.4f} USDT")
    if result.stop_price:
        _info("Stop Price", f"{result.stop_price:,.4f} USDT")
    _info("Time in Force", result.time_in_force or "—")

    status = result.status or ""
    if status in ("FILLED", "NEW", "PARTIALLY_FILLED"):
        _success("Order placed successfully!")
    else:
        _warn(f"Order submitted with status: {status}")


# ── Shared place-order logic ───────────────────────────────────────────────

def _run_order(
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: float | None,
    stop_price: float | None,
) -> None:
    """Validate inputs, print summary, confirm, place order, print result."""
    # Validate
    try:
        clean = validate_order_inputs(symbol, side, order_type, quantity, price, stop_price)
    except ValueError as exc:
        _error(str(exc))
        logger.warning("Validation failed: %s", exc)
        sys.exit(1)

    _print_order_summary(
        clean["symbol"], clean["side"], clean["order_type"],
        clean["quantity"], clean["price"], clean["stop_price"],
    )

    # Confirm
    click.echo()
    if not click.confirm(click.style("  Confirm and place this order?", fg="yellow"), default=False):
        click.echo(click.style("\n  Order cancelled.\n", fg="yellow"))
        logger.info("Order cancelled by user.")
        return

    # Place
    try:
        client = BinanceClient()
    except BinanceClientError as exc:
        _error(str(exc))
        logger.error("Client init failed: %s", exc)
        sys.exit(1)

    result = dispatch_order(
        client,
        clean["symbol"],
        clean["side"],
        clean["order_type"],
        clean["quantity"],
        clean["price"],
        clean["stop_price"],
    )
    _print_order_result(result)
    click.echo()


# ── Interactive menu ───────────────────────────────────────────────────────

def _interactive_menu() -> None:
    """Full guided interactive mode with prompts and validation loops."""

    click.clear()
    click.echo(click.style("""
╔══════════════════════════════════════════════╗
║    Binance Futures Testnet — Trading Bot     ║
║           Interactive Mode  🤖               ║
╚══════════════════════════════════════════════╝
""", fg="bright_blue", bold=True))

    # ── Symbol ────────────────────────────────────────────────
    while True:
        symbol = click.prompt(
            click.style("  Enter symbol", fg="cyan"),
            default="BTCUSDT",
        ).strip().upper()
        try:
            from bot.validators import validate_symbol
            validate_symbol(symbol)
            break
        except ValueError as exc:
            _warn(str(exc))

    # ── Side ──────────────────────────────────────────────────
    side = click.prompt(
        click.style("  Side", fg="cyan"),
        type=click.Choice(["BUY", "SELL"], case_sensitive=False),
        default="BUY",
        show_choices=True,
    ).upper()

    # ── Order type ────────────────────────────────────────────
    click.echo(click.style("\n  Order Types:", fg="cyan"))
    click.echo("    1) MARKET     — execute immediately at market price")
    click.echo("    2) LIMIT      — execute at your specified price or better")
    click.echo("    3) STOP_LIMIT — trigger at stop price, then place limit order")
    type_choice = click.prompt(
        click.style("  Choose order type", fg="cyan"),
        type=click.Choice(["1", "2", "3", "MARKET", "LIMIT", "STOP_LIMIT"], case_sensitive=False),
        default="1",
        show_choices=False,
    )
    type_map = {"1": "MARKET", "2": "LIMIT", "3": "STOP_LIMIT"}
    order_type = type_map.get(type_choice.upper(), type_choice.upper())

    # ── Quantity ──────────────────────────────────────────────
    while True:
        qty_str = click.prompt(click.style("  Quantity", fg="cyan"))
        try:
            from bot.validators import validate_quantity
            quantity = validate_quantity(qty_str)
            break
        except ValueError as exc:
            _warn(str(exc))

    # ── Price (LIMIT / STOP_LIMIT) ────────────────────────────
    price: float | None = None
    stop_price: float | None = None

    if order_type in ("LIMIT", "STOP_LIMIT"):
        while True:
            price_str = click.prompt(click.style("  Limit price (USDT)", fg="cyan"))
            try:
                from bot.validators import validate_price
                price = validate_price(price_str, required=True)
                break
            except ValueError as exc:
                _warn(str(exc))

    if order_type == "STOP_LIMIT":
        while True:
            sp_str = click.prompt(click.style("  Stop trigger price (USDT)", fg="cyan"))
            try:
                from bot.validators import validate_price
                stop_price = validate_price(sp_str, required=True)
                if stop_price == price:
                    _warn("Stop price and limit price must differ.")
                    continue
                break
            except ValueError as exc:
                _warn(str(exc))

    # ── Place order ───────────────────────────────────────────
    _run_order(symbol, side, order_type, quantity, price, stop_price)


# ── Click command ──────────────────────────────────────────────────────────

@click.command(context_settings={"help_option_names": ["-h", "--help"]})
@click.option("--symbol",       "-s",  default=None, help="Trading pair, e.g. BTCUSDT")
@click.option("--side",         "-d",  default=None, type=click.Choice(["BUY", "SELL"], case_sensitive=False), help="BUY or SELL")
@click.option("--type",         "-t",  "order_type", default=None,
              type=click.Choice(["MARKET", "LIMIT", "STOP_LIMIT"], case_sensitive=False),
              help="Order type")
@click.option("--qty",          "-q",  default=None, type=float, help="Quantity to trade")
@click.option("--price",        "-p",  default=None, type=float, help="Limit price (required for LIMIT/STOP_LIMIT)")
@click.option("--stop-price",   "-sp", default=None, type=float, help="Stop trigger price (required for STOP_LIMIT)")
@click.option("--interactive",  "-i",  is_flag=True, default=False, help="Launch guided interactive menu")
@click.version_option("1.0.0", prog_name="trading-bot")
def main(
    symbol: str | None,
    side: str | None,
    order_type: str | None,
    qty: float | None,
    price: float | None,
    stop_price: float | None,
    interactive: bool,
) -> None:
    """
    \b
    Binance Futures Testnet — Trading Bot
    ──────────────────────────────────────
    Place MARKET, LIMIT, or STOP-LIMIT orders on Binance Futures Testnet.

    \b
    Examples:
      python cli.py --interactive
      python cli.py -s BTCUSDT -d BUY -t MARKET -q 0.01
      python cli.py -s BTCUSDT -d SELL -t LIMIT -q 0.01 -p 60000
      python cli.py -s BTCUSDT -d BUY -t STOP_LIMIT -q 0.01 -p 62000 -sp 61500
    """
    logger.info("CLI started | interactive=%s", interactive)

    if interactive:
        _interactive_menu()
        return

    # Direct flag mode — all required flags must be present
    missing = []
    if not symbol:      missing.append("--symbol")
    if not side:        missing.append("--side")
    if not order_type:  missing.append("--type")
    if qty is None:     missing.append("--qty")

    if missing:
        _error(f"Missing required options: {', '.join(missing)}")
        click.echo("\nRun  python cli.py --help  for usage.")
        click.echo("Or   python cli.py --interactive  for guided mode.\n")
        sys.exit(1)

    _run_order(symbol, side, order_type, qty, price, stop_price)


if __name__ == "__main__":
    main()
