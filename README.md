# Kalshi Recorder

A Python program that saves trades and live prices from one Kalshi market.
The saved data can be used later to test trading ideas. This program does not place trades.

## What it does

- Saves past trades and new trades.
- Saves changes to buy orders for Yes and No.
- Shows prices, contract amounts, and recording counts in the terminal.
- Tries to connect again if the connection drops.

## Setup

You need Python 3.13 and a Kalshi account with an API key.
An API key lets the program connect to Kalshi.

Run these commands from the project folder on Linux or macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Create an API key in your Kalshi account settings. Save the downloaded private key as `api.txt` in the project folder.

Create a file named `.env` in the same folder:

```dotenv
KALSHI_API_KEY_ID=your-key-id
KALSHI_PRIVATE_KEY_PATH=api.txt
```

Replace `your-key-id` with the ID Kalshi gives you. Keep `.env` and `api.txt` private. Do not upload them to GitHub.

## Run

Open `app.py` and change the `ticker` value to the market you want to record.
A ticker is the market's exact code. Use an active market.
Find the ticker through a market's url:
```
https://kalshi.com/markets/kxbtcd/bitcoin-price-abovebelow/kxbtcd-26nov3017?op_market_ticker=KXBTCD-26NOV3017-T58499.99
```
Ticker:
```
KXBTCD-26NOV3017-T58499.99
```

Start the program and enter your ticker:

```bash
python app.py
```


The terminal shows the six highest buy prices for each side. Longer bars mean more contracts at that price.

The history count includes trades saved in earlier runs. The live counts start at zero each time you run the program. These counts overlap, so do not add them together.

Press Ctrl+C to stop. If past trades are still downloading, stopping may take a while.

## Saved files

The program continuously records orderbook snapshots through a Kalshi API websocket.
Market trade history is indexed and recorded backwards in the background.

Data is saved in the `data` folder:

- `_trades.jsonl`: past trades and recent trades, without repeated trade IDs.
- `_websocket.jsonl`: live trades and changes to buy orders.
- `_checkpoint.json`: tells the program where to start checking for new trades.

Each data file starts with the market code. Each line in a `.jsonl` file is one saved record.

Connection messages and errors are saved in `recorder_errors.log`.

## Current limits

The program records one market at a time. It does not switch to the next 15-minute market automatically.

It can reconnect after losing internet, but changes to buy orders during the lost connection are missing.

Older trades stored separately by Kalshi are not downloaded yet. A finished download means the current trade request is done, not that every trade since the market opened has been saved.
