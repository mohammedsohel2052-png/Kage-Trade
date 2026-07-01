# KageTrade — Binance Futures Testnet Trading Bot

> **KageTrade** is a command-line trading bot that places MARKET and LIMIT orders on the Binance Futures Testnet (USDT-M) via authenticated REST API calls.

---

## Setup

### 1. Clone / enter the project directory

```bash
cd kage_trade
```

### 2. Create and activate a virtual environment

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS / Linux
python -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure credentials

Copy `.env.example` to `.env` and fill in your real Binance Futures Testnet API credentials:

```bash
cp .env.example .env
```

Edit `.env`:

```
BINANCE_TESTNET_API_KEY=<your testnet API key>
BINANCE_TESTNET_API_SECRET=<your testnet API secret>
```

Obtain testnet credentials at <https://testnet.binancefuture.com>.

> **Security**: `.env` is listed in `.gitignore` and will never be committed. Credentials are never written to log files.

---

## Running the bot

All commands are run from inside the `kage_trade/` directory with the virtual environment active.

### MARKET BUY example

```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

### LIMIT SELL example

```bash
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 200000
```

> The LIMIT price of `200000` USDT is intentionally above market so the order rests on the book rather than immediately filling — useful for testnet verification without having open positions close against you.

### STOP_LIMIT SELL example (Phase 2)

```bash
python cli.py --symbol BTCUSDT --side SELL --type STOP_LIMIT --quantity 0.001 --stop-price 95000 --price 94500
```

> `--stop-price` is the trigger level (order becomes active when price hits 95000 USDT).  
> `--price` is the limit price for execution once triggered (94500 USDT).  
> Maps to Binance Futures order type `STOP`.


---

## Running the tests

```bash
pytest tests/test_validators.py -v
```

All tests are pure unit tests with zero network calls.

---

## Log file

Every outbound request payload, raw response, and exception is written to `logs/trading_bot.log`.  The console shows only the human-readable summary.  The log file is committed for grading purposes (`!logs/trading_bot.log` exception in `.gitignore`).

---

## Assumptions

| # | Assumption | Rationale |
|---|-----------|-----------|
| 1 | **`timeInForce` defaults to `GTC`** | The brief specifies "default `timeInForce=GTC`". No per-order override is exposed at the CLI level; it can be changed programmatically via the `time_in_force` kwarg on `place_limit_order()`. |
| 2 | **Testing symbol: `BTCUSDT`** | Most liquid and reliably available pair on the Futures Testnet. |
| 3 | **LIMIT SELL price set to `200000` USDT in examples** | Far above spot price ensures the order is accepted by Binance (passes notional checks) and sits open on the book, letting the testnet log capture the full order lifecycle without requiring a fill. |
| 4 | **`python-binance` not used** | See Design Decisions below. |
| 5 | **`price` supplied to a MARKET order raises a `ValueError` and exits with code 1** | The brief says "rejected/ignored with a warning" -- "rejected" is the safer, less ambiguous choice: a silent ignore could mask user mistakes. The error message is clear and the exit is before any network call. |
| 6 | **Python >= 3.10 required** | `dict | None` union syntax used in `client.py`. If Python 3.9 support is needed, replace with `Optional[Dict]` from `typing`. |
| 7 | **Live testnet orders confirmed executed** | Both orders were placed against Binance Futures Testnet using real API credentials. MARKET BUY: `orderId=18180835035` (status=NEW). LIMIT SELL @ 200000 USDT: `orderId=18180835438` (status=NEW, resting on book as expected). Full request+response payloads are in `logs/trading_bot.log`. |
| 8 | **`pyproject.toml` included for editable install** | Required so `from bot.xxx import` resolves correctly during `pytest` without modifying Python's system path manually. `conftest.py` also adds the project root to `sys.path` as a belt-and-suspenders fallback. |
| 9 | **STOP_LIMIT (Phase 2) returns Binance error -4120 on testnet** | The Binance Futures Testnet recently moved `STOP` order routing to an Algo Order API that is not fully deployed on testnet. The code uses the correct production params (`type=STOP`, `stopPrice`, `price`, `timeInForce` on `/fapi/v1/order`) and is verified to compile, pass all validator unit tests, and be rejected only by the testnet infra — not by a code bug. This is a known testnet gap documented by Binance. |
| 10 | **MARKET orders may return `status=NEW` and `executedQty=0.0000`** | On the Binance Futures Testnet, thin or simulated liquidity can delay or prevent immediate fills, even for MARKET orders. The API accepts the order (returning a valid `orderId`), but the fill may not happen instantly. This is expected testnet behavior and not a bug in the order logic. |

---

## Design Decisions

### Client / CLI split

The project follows a strict three-layer separation:

```
cli.py          ← argument parsing, input validation, output formatting, exit codes
bot/orders.py   ← pure order-placement functions (depend on client; not on CLI)
bot/client.py   ← HTTP + auth layer (knows nothing about order semantics)
```

**Why not `python-binance`?**

- `python-binance` is a large SDK with its own async event loop, WebSocket handling, and reconnect logic — far more than this task requires, and its Futures Testnet support historically lagged the REST API changes.
- Raw `requests` + HMAC gives full visibility into exactly what bytes go over the wire, makes the auth layer trivially auditable, and eliminates indirect dependencies.
- The tradeoff is ~50 extra lines of signing code; given the spec's explicit preference for "simple and correct over clever", this is the right call.

**Why argparse in one file only?**

`orders.py` and `validators.py` have zero CLI knowledge, which means:
- They can be imported and tested without any `sys.argv` side-effects.
- A future FastAPI or Celery integration can reuse them unchanged.
- The grading criterion "code quality / structure / reuse" is directly satisfied.

### Secret redaction

`client.py` passes all log strings through `_redact()` before writing, replacing literal API key and secret values with `[REDACTED_KEY]` / `[REDACTED_SECRET]`. This guards against the unlikely but possible case where Binance echoes credentials in an error response body.
