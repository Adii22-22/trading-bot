# Binance Futures Trading Bot 🤖

A clean Python CLI application that places **Market**, **Limit**, and **Stop-Limit** orders on Binance Futures (USDT-M) using the Demo Trading environment.

Built with `requests` (direct REST, HMAC-SHA256 signed), `Click` (CLI), and structured logging to file.

---

## Features

| Feature | Detail |
|---|---|
| Order types | MARKET, LIMIT, STOP-LIMIT (bonus) |
| Sides | BUY / SELL |
| CLI modes | Direct flags _or_ interactive guided menu (bonus) |
| Validation | Symbol, side, type, quantity, price — all validated before any API call |
| Logging | Every request, response, and error logged to `logs/trading_bot_YYYYMMDD.log` |
| Error handling | API errors, network failures, invalid inputs — all caught and displayed cleanly |

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py          # Binance REST client (HMAC signing, HTTP handling)
│   ├── orders.py          # Order placement logic (market / limit / stop-limit)
│   ├── validators.py      # Input validation (raises ValueError on bad input)
│   └── logging_config.py  # Logger setup (file + console, different verbosity)
├── logs/
│   └── trading_bot_YYYYMMDD.log   # Sample log files from real test orders
├── cli.py                 # Click CLI entry point
├── .env.example           # Credential template (copy to .env and fill in keys)
├── .gitignore
├── requirements.txt
└── README.md
```

---

## Setup

### 1 — Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/trading_bot.git
cd trading_bot
```

### 2 — Create virtual environment

```bash
python -m venv venv

# macOS / Linux
source venv/bin/activate

# Windows
venv\Scripts\activate
```

### 3 — Install dependencies

```bash
pip install -r requirements.txt
```

### 4 — Get API credentials

This bot uses **Binance Demo Trading** (fake money, no real risk):

1. Log into [binance.com](https://binance.com)
2. Go to **Derivatives** → **USDⓈ-M Futures**
3. Switch to **Demo Trading** mode (top right toggle)
4. Go to **Profile** → **API Management** → **Create API**
5. Choose **System Generated**, enable **Enable Futures**
6. Copy your **API Key** and **Secret Key** (secret shown once only!)

### 5 — Configure credentials

```bash
cp .env.example .env
```

Edit `.env`:
```
BINANCE_API_KEY=your_key_here
BINANCE_API_SECRET=your_secret_here
```

> ⚠️ `.env` is in `.gitignore` — your keys will never be committed to Git.

---

## How to Run

### Interactive mode (recommended)

```bash
python cli.py --interactive
```

Walks you through every field with validation at each step:

```
╔══════════════════════════════════════════════╗
║    Binance Futures Testnet — Trading Bot     ║
║           Interactive Mode  🤖               ║
╚══════════════════════════════════════════════╝
  Enter symbol [BTCUSDT]:
  Side (BUY, SELL) [BUY]:
  Order Types:
    1) MARKET
    2) LIMIT
    3) STOP_LIMIT
  Choose order type [1]:
  Quantity:
```

---

### Direct flag mode

**Market order — BUY 0.002 BTC immediately:**
```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --qty 0.002
```

**Limit order — SELL 0.002 BTC at 99,999 USDT:**
```bash
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --qty 0.002 --price 99999
```

**Stop-Limit order — BUY 0.002 BTC, trigger at 85,000, limit at 84,000:**
```bash
python cli.py --symbol BTCUSDT --side BUY --type STOP_LIMIT --qty 0.002 --price 84000 --stop-price 85000
```

**Short flags:**
```bash
python cli.py -s BTCUSDT -d BUY -t MARKET -q 0.002
```

**Help:**
```bash
python cli.py --help
```

---

## Example Output

```
──────────────────────────────────────────────────
  Order Summary
──────────────────────────────────────────────────
  Symbol:              BTCUSDT
  Side:                BUY
  Type:                MARKET
  Quantity:            0.002

  Confirm and place this order? [y/N]: y

──────────────────────────────────────────────────
  Order Response
──────────────────────────────────────────────────
  Order ID:            13002018159
  Client Order ID:     MhhpTtLgLTvcoljDOwYdmV
  Status:              NEW
  Executed Qty:        —
  Time in Force:       GTC

  ✅  Order placed successfully!
```

---

## Logging

Logs are written to `logs/trading_bot_YYYYMMDD.log`.

- **File log** (DEBUG): every API request URL, full params, full response body, errors
- **Console log** (INFO): clean human-readable messages only

Sample log entries:
```
2026-03-28 17:29:51 | DEBUG    | client:136 | POST https://demo-fapi.binance.com/fapi/v1/order | params={symbol: BTCUSDT, side: BUY, type: MARKET, quantity: 0.002}
2026-03-28 17:29:53 | DEBUG    | client:89  | Response | status=200 | body={"orderId":13002018159,"status":"NEW",...}
2026-03-28 17:29:53 | INFO     | orders:83  | Order placed successfully | orderId=13002018159 | status=NEW | executedQty=0.0
```

---

## Error Handling

| Error | Handling |
|---|---|
| Missing API credentials | Clear error before any request is made |
| Invalid symbol / side / type | Caught at validation, no API call made |
| Missing price for LIMIT order | Caught at validation stage |
| Binance API error (e.g. -1121) | Parsed and shown with code + message |
| Network timeout / connection error | Caught, logged, displayed cleanly |
| Non-JSON response | Caught and reported |

---

## Assumptions

- Binance Demo Trading environment used (`https://demo-fapi.binance.com`) — no real money
- USDT-M Futures only (not COIN-M)
- `timeInForce` defaults to `GTC` (Good Till Cancelled) for LIMIT and STOP-LIMIT orders
- Stop-Limit orders use Binance's Algo Order API (`/fapi/v1/algoOrder`) as required by Binance's December 2025 update which moved conditional orders to the Algo Service
- Minimum order notional is 100 USDT (Binance requirement) — use at least 0.002 BTC

---

## Requirements

- Python 3.8+

```
requests>=2.31.0
python-dotenv>=1.0.0
click>=8.1.7
```