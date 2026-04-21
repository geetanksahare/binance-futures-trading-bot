# 🤖 Binance Futures Testnet Trading Bot

A clean, production-style Python CLI app that places **Market**, **Limit**, and **Stop-Market** orders on the [Binance Futures Testnet (USDT-M)](https://testnet.binancefuture.com).

---

## 📁 Project Structure

```text
trading_bot/
├── bot/
│   ├── __init__.py          # Package marker
│   ├── client.py            # Binance REST client (auth, signing, HTTP)
│   ├── orders.py            # Order building & formatting logic
│   ├── validators.py        # Pure input validation helpers
│   └── logging_config.py    # Structured file + console logger
├── tests/
│   ├── __init__.py
│   └── test_validators.py   # Pytest suite for core logic
├── logs/
│   └── trading_bot_YYYY-MM-DD.log   # Auto-created on first run
├── cli.py                   # CLI entry point (argparse)
├── requirements.txt
└── README.md
```

---

## ⚙️ Setup

### 1. Prerequisites

- Python **3.9+**
- A free [Binance Futures Testnet](https://testnet.binancefuture.com) account

### 2. Get Testnet API Credentials

1. Go to [https://testnet.binancefuture.com](https://testnet.binancefuture.com)
2. Log in (you can use Google or GitHub)
3. Navigate to **API Management** → Generate new credentials
4. Copy your **API Key** and **Secret Key**

### 3. Install Dependencies

```bash
# Clone the repo (or extract the zip)
cd trading_bot

# (Recommended) Create a virtual environment
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 4. Set API Credentials

**Option A – Environment variables (recommended)**

```bash
export BINANCE_API_KEY="your_api_key_here"
export BINANCE_API_SECRET="your_api_secret_here"
```

**Option B – CLI flags** (see examples below)

---

## 🚀 How to Run

### General syntax

```bash
python cli.py [--api-key KEY] [--api-secret SECRET] <COMMAND> [OPTIONS]
```

Run `python cli.py --help` or `python cli.py place-order --help` for full help text.

---

### ✅ Connection Check

Verify your credentials and network reach the testnet:

```bash
python cli.py server-time
```

Expected output:
```text
  Testnet server time (ms): 1745228532000
✅  Connection to Binance Testnet is healthy.
```

---

### 📈 Place a Market Order

```bash
# BUY 0.001 BTC at market price
python cli.py place-order \
  --symbol BTCUSDT \
  --side BUY \
  --type MARKET \
  --quantity 0.001
```

```bash
# SELL 0.001 BTC at market price (skip confirmation prompt with -y)
python cli.py place-order -y \
  --symbol BTCUSDT \
  --side SELL \
  --type MARKET \
  --quantity 0.001
```

Expected output:
```text
━━━━━━━━━━━━━  ORDER REQUEST  ━━━━━━━━━━━━━
  Symbol     : BTCUSDT
  Side       : BUY
  Type       : MARKET
  Quantity   : 0.001
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  Confirm order? [y/N]: y

━━━━━━━━━━━━━  ORDER RESPONSE  ━━━━━━━━━━━━━
  Order ID   : 3865891274
  Status     : FILLED
  Symbol     : BTCUSDT
  Side       : BUY
  Type       : MARKET
  Orig Qty   : 0.001
  Executed   : 0.001
  Avg Price  : 67842.30
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

✅  Order placed successfully!
```

---

### 📉 Place a Limit Order

```bash
# SELL 0.001 BTC with a limit price of 72,000 USDT
python cli.py place-order \
  --symbol BTCUSDT \
  --side SELL \
  --type LIMIT \
  --quantity 0.001 \
  --price 72000
```

> **Note:** Limit orders require `--price`. The bot automatically adds `timeInForce=GTC`.

---

### 🛑 Place a Stop-Market Order (Bonus)

```bash
# BUY 0.001 BTC when price rises above 70,000 (stop trigger)
python cli.py place-order \
  --symbol BTCUSDT \
  --side BUY \
  --type STOP_MARKET \
  --quantity 0.001 \
  --stop-price 70000
```

> **Engineering Note:** Binance recently migrated stop and conditional orders to a separate endpoint (`/fapi/v1/algoOrder`). This bot implements dynamic endpoint routing to handle both standard and algorithmic orders seamlessly, adhering to the latest 2026 Binance API specifications.

---

### 🔑 Passing credentials via CLI flags

```bash
python cli.py \
  --api-key YOUR_KEY \
  --api-secret YOUR_SECRET \
  place-order \
  --symbol ETHUSDT \
  --side BUY \
  --type MARKET \
  --quantity 0.01
```

---

## 📋 Validation & Error Handling

The bot catches and reports:

| Scenario | Behaviour |
| :--- | :--- |
| **Invalid side** (e.g. `BUUY`) | Clear error, exits with code 1 |
| **Missing price on LIMIT order** | Clear error, exits with code 1 |
| **Negative / zero quantity** | Clear error, exits with code 1 |
| **Binance API error** (e.g. -2019 insufficient margin) | Prints API error code + message |
| **Network timeout** | Human-readable message, logged |
| **Connection failure** | Human-readable message, logged |

---

## 📝 Logging

Logs are written to `logs/trading_bot_YYYY-MM-DD.log` automatically.

* **DEBUG** – Full request params and raw API responses (file only)
* **INFO** – Order summaries, responses (file only)
* **WARNING** – Validation failures (file + console)
* **ERROR** – API errors, network failures (file + console)

Example log entry:
```text
2025-04-21 10:02:12 | DEBUG    | client | REQUEST  POST [https://testnet.binancefuture.com/fapi/v1/order](https://testnet.binancefuture.com/fapi/v1/order)  params={...}
2025-04-21 10:02:13 | INFO     | orders | Order response: {'orderId': 3865891274, 'status': 'FILLED', ...}
```

---

## 🧪 Testing

This project includes a test suite to guarantee the reliability of the core validation logic, demonstrating a production-ready approach to input sanitization.

To run the tests:
```bash
pytest -v
```

---

## 🧩 Assumptions

1. **Testnet only** – The base URL is hardcoded to `https://testnet.binancefuture.com`. Do not use real API keys with this bot.
2. **USDT-M futures** – All orders target the USDT-margined perpetual futures market.
3. **Quantity precision** – You are responsible for entering quantities that meet Binance's `LOT_SIZE` filter for the chosen symbol (e.g. 0.001 for BTCUSDT).
4. **`timeInForce`** – Limit orders always use `GTC` (Good Till Cancelled). This is the standard default.
5. **No position management** – This bot only places orders; it does not track open positions, PnL, or account balance.
6. **Authentication** – Only HMAC-SHA256 signed endpoints are used (no WebSocket).

---

## 📦 Dependencies

| Package | Version | Purpose |
| :--- | :--- | :--- |
| `requests` | ≥ 2.31.0 | HTTP client for REST API calls |
| `pytest` | ≥ 8.0.0 | Unit testing framework |

No third-party Binance SDK is used — all API communication is done via raw `requests` calls, making the code fully transparent and auditable.

---

## 🔮 Future Architecture Roadmap

To scale this application from a manual CLI tool into a fully automated, AI-driven trading system, the following infrastructure evolution is planned:

* **Containerization & CI/CD:** Wrap the application in a Docker container and implement GitHub Actions to automatically run the `pytest` suite and `flake8` linters on every push.
* **Autonomous Agent Integration:** Deploy a lightweight, background exploration agent (e.g., using the OpenClaw framework) to continuously scan targeted crypto news feeds and social sentiment.
* **RAG-Powered Decision Engine:** Funnel the agent's unstructured data into a Retrieval-Augmented Generation (RAG) pipeline to structure the insights. If the sentiment crosses a defined confidence threshold, the agent will autonomously trigger this bot's `place-order` commands, essentially turning it into a sentiment-driven algorithmic trader.