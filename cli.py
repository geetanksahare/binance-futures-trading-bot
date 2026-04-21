#!/usr/bin/env python3
"""
cli.py
======
Command-line entry point for the Binance Futures Testnet trading bot.

Usage
-----
    python cli.py --help
    python cli.py place-order --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
    python cli.py place-order --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 50000
    python cli.py place-order --symbol BTCUSDT --side BUY --type STOP_MARKET --quantity 0.001 --stop-price 40000

Environment variables (preferred over hard-coding keys)
-------------------------------------------------------
    BINANCE_API_KEY
    BINANCE_API_SECRET
"""

from __future__ import annotations

import argparse
import os
import sys

import requests

from bot.client import BinanceAPIError, BinanceClient
from bot.logging_config import setup_logger
from bot.orders import format_order_response, format_order_summary, place_order
from bot.validators import ValidationError, validate_all

logger = setup_logger()

# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────

def _get_credentials(args: argparse.Namespace) -> tuple[str, str]:
    """
    Resolve API key and secret from (in priority order):
      1. CLI flags --api-key / --api-secret
      2. Environment variables BINANCE_API_KEY / BINANCE_API_SECRET
    """
    api_key = args.api_key or os.environ.get("BINANCE_API_KEY", "")
    api_secret = args.api_secret or os.environ.get("BINANCE_API_SECRET", "")

    if not api_key or not api_secret:
        print(
            "\n[ERROR] API credentials not found.\n"
            "  Pass them via --api-key / --api-secret  OR  set environment variables:\n"
            "    export BINANCE_API_KEY=your_key\n"
            "    export BINANCE_API_SECRET=your_secret\n",
            file=sys.stderr,
        )
        sys.exit(1)

    return api_key, api_secret


def _print_ok(message: str) -> None:
    print(f"\n✅  {message}")


def _print_err(message: str) -> None:
    print(f"\n❌  {message}", file=sys.stderr)


# ─────────────────────────────────────────────────────────────────────────────
# Sub-command handlers
# ─────────────────────────────────────────────────────────────────────────────

def handle_place_order(args: argparse.Namespace) -> int:
    """Validate input, place an order, and print the result. Returns exit code."""

    # 1. Validate all user inputs
    try:
        validated = validate_all(
            symbol=args.symbol,
            side=args.side,
            order_type=args.type,
            quantity=args.quantity,
            price=args.price,
            stop_price=args.stop_price,
        )
    except ValidationError as exc:
        _print_err(f"Input validation failed: {exc}")
        logger.warning("Validation error: %s", exc)
        return 1

    # 2. Print what we're about to send
    display_params = {
        "symbol": validated["symbol"],
        "side": validated["side"],
        "type": validated["order_type"],
        "quantity": validated["quantity"],
        "price": validated.get("price"),
        "stop_price": validated.get("stop_price"),
    }
    print(format_order_summary(display_params))

    # 3. Ask for confirmation (skip if --yes flag)
    if not args.yes:
        try:
            confirm = input("  Confirm order? [y/N]: ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            print("\nAborted.")
            return 0
        if confirm not in ("y", "yes"):
            print("  Order cancelled.")
            return 0

    # 4. Build client and place order
    api_key, api_secret = _get_credentials(args)

    try:
        client = BinanceClient(api_key=api_key, api_secret=api_secret)
    except ValueError as exc:
        _print_err(str(exc))
        return 1

    try:
        response = place_order(
            client=client,
            symbol=validated["symbol"],
            side=validated["side"],
            order_type=validated["order_type"],
            quantity=validated["quantity"],
            price=validated.get("price"),
            stop_price=validated.get("stop_price"),
        )
    except BinanceAPIError as exc:
        _print_err(f"Binance API error [{exc.code}]: {exc.message}")
        return 1
    except requests.Timeout:
        _print_err("Request timed out. Check your network connection.")
        return 1
    except requests.ConnectionError:
        _print_err("Could not connect to Binance Testnet. Check your network.")
        return 1
    except Exception as exc:
        _print_err(f"Unexpected error: {exc}")
        logger.exception("Unhandled exception during order placement.")
        return 1

    # 5. Print response
    print(format_order_response(response))
    _print_ok("Order placed successfully!")
    return 0


def handle_server_time(args: argparse.Namespace) -> int:
    """Ping the testnet and print server time — useful for connection checks."""
    api_key, api_secret = _get_credentials(args)
    try:
        client = BinanceClient(api_key=api_key, api_secret=api_secret)
        server_time = client.get_server_time()
        print(f"\n  Testnet server time (ms): {server_time}")
        _print_ok("Connection to Binance Testnet is healthy.")
        return 0
    except Exception as exc:
        _print_err(f"Could not reach testnet: {exc}")
        return 1


# ─────────────────────────────────────────────────────────────────────────────
# Argument parser
# ─────────────────────────────────────────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Binance Futures Testnet – Simplified Trading Bot",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  Market buy:
    python cli.py place-order --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

  Limit sell:
    python cli.py place-order --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 50000

  Stop-market buy:
    python cli.py place-order --symbol BTCUSDT --side BUY --type STOP_MARKET --quantity 0.001 --stop-price 40000

  Connection check:
    python cli.py server-time
        """,
    )

    # Global flags (shared across sub-commands)
    parser.add_argument(
        "--api-key",
        metavar="KEY",
        default="",
        help="Binance Testnet API key (or set BINANCE_API_KEY env var)",
    )
    parser.add_argument(
        "--api-secret",
        metavar="SECRET",
        default="",
        help="Binance Testnet API secret (or set BINANCE_API_SECRET env var)",
    )

    subparsers = parser.add_subparsers(dest="command", metavar="COMMAND")
    subparsers.required = True

    # ── place-order ──────────────────────────────────────────────────────
    order_parser = subparsers.add_parser(
        "place-order",
        help="Place a market, limit, or stop-market order",
    )
    order_parser.add_argument(
        "--symbol", required=True, metavar="SYMBOL",
        help="Trading pair, e.g. BTCUSDT",
    )
    order_parser.add_argument(
        "--side", required=True, choices=["BUY", "SELL"],
        help="Order side: BUY or SELL",
    )
    order_parser.add_argument(
        "--type", required=True,
        choices=["MARKET", "LIMIT", "STOP_MARKET"],
        dest="type",
        help="Order type",
    )
    order_parser.add_argument(
        "--quantity", required=True, type=float, metavar="QTY",
        help="Order quantity (in base asset, e.g. BTC)",
    )
    order_parser.add_argument(
        "--price", type=float, default=None, metavar="PRICE",
        help="Limit price (required for LIMIT orders)",
    )
    order_parser.add_argument(
        "--stop-price", type=float, default=None, metavar="STOP",
        help="Stop price (required for STOP_MARKET orders)",
    )
    order_parser.add_argument(
        "-y", "--yes", action="store_true",
        help="Skip confirmation prompt",
    )
    order_parser.set_defaults(func=handle_place_order)

    # ── server-time ──────────────────────────────────────────────────────
    ping_parser = subparsers.add_parser(
        "server-time",
        help="Ping the testnet and display server time",
    )
    ping_parser.set_defaults(func=handle_server_time)

    return parser


# ─────────────────────────────────────────────────────────────────────────────
# Entry point
# ─────────────────────────────────────────────────────────────────────────────

def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    sys.exit(args.func(args))


if __name__ == "__main__":
    main()
