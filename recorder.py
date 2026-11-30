""" 
Pull and save a Kalshi market's trade history and orderbook
"""

import requests
import time
import logging
import json
from pathlib import Path
from datetime import datetime, timezone
import asyncio
import tui

#
#
# Pull & save an orderbook snapshot
#
def take_snapshot(ticker):
    data_dir = Path("data")
    data_dir.mkdir(exist_ok=True)

    BASE_URL = "https://external-api.kalshi.com/trade-api/v2"
    url = BASE_URL + "/markets"

    market = ticker
    orderbook = requests.get(url + "/" + market + "/orderbook")
    orderbook.raise_for_status()
    if len(orderbook.json()["orderbook_fp"]["no_dollars"]) == 0 and len(orderbook.json()["orderbook_fp"]["yes_dollars"]) == 0:
        return (False, orderbook.json())
    snapshot = {
        "ticker": market,
        "recieved_at": datetime.now(timezone.utc).isoformat(),
        "orderbook": orderbook.json(),
    }

    with (data_dir / f"{market}_orderbooks.jsonl").open("a") as file:
        file.write(json.dumps(snapshot) + "\n")
    return (True, orderbook.json())
#
# Update Market's trade data
#
def pull_trades(ticker):
    data_dir = Path("data")
    data_dir.mkdir(exist_ok=True)
    

    BASE_URL = "https://external-api.kalshi.com/trade-api/v2"
    url = BASE_URL + "/markets"

    market = ticker

    checkpoint_file = data_dir / f"{market}_checkpoint.json"
    latest_trade_ts = None

    if checkpoint_file.exists():
        checkpoint = json.loads(checkpoint_file.read_text())
        latest_trade_ts = checkpoint["latest_trade_ts"]

    # Pull all Trades
    params={
        "ticker": market,
        "limit": 1000,
    }
    if latest_trade_ts is not None:
        params["min_ts"] = max(0, latest_trade_ts - 60)
    
    total_saved = 0
    trades_file = data_dir / f"{market}_trades.jsonl"
    seen_trade_ids = set()
    if trades_file.exists():
        with trades_file.open("r", encoding="utf-8") as file:
            for line in file:
                if line.strip():
                    record = json.loads(line)
                    seen_trade_ids.add(record["trade"]["trade_id"])
    tui.history_saved(len(seen_trade_ids))

    with requests.Session() as session:
        while True:
            response = session.get(
                BASE_URL + "/markets/trades",
                params=params,
                timeout=10,
            )

            # Handle Rate Limits
            if response.status_code == 429:
                delay = 0.5
                logging.warning(f"Rate limited. Retrying this page in {delay} seconds...")
                time.sleep(delay)
                continue

            response.raise_for_status()
            data = response.json()
            trades = data["trades"]

            if trades:
                timestamps = [
                    datetime.fromisoformat(
                        trade["created_time"].replace("Z", "+00:00")
                    )
                    for trade in trades
                ]
                page_latest_ts = int(max(timestamps).timestamp())

                if latest_trade_ts is None:
                    latest_trade_ts = page_latest_ts
                else:
                    latest_trade_ts = max(latest_trade_ts, page_latest_ts)
                
                logging.info(
                    f"Fetched {len(trades)} trades | "
                    f"oldest: {min(timestamps).isoformat()} | "
                    f"newest: {max(timestamps).isoformat()} | "
                    f"more pages: {bool(data.get('cursor'))}"
                )
            else:
                logging.info("Fetched 0 trades")

            received_at = datetime.now(timezone.utc).isoformat()
            saved_count = 0
            

            with trades_file.open("a", encoding="utf-8") as file:
                for trade in trades:
                    trade_id = trade["trade_id"]

                    if trade_id in seen_trade_ids:
                        continue

                    record = {
                        "received_at": received_at,
                        "trade": trade,
                    }
                    file.write(json.dumps(record) + "\n")

                    seen_trade_ids.add(trade_id)
                    saved_count += 1

            total_saved += saved_count
            tui.history_saved(len(seen_trade_ids))

            # Handle multiple pages of trades
            cursor = data.get("cursor")
            if not cursor:
                logging.info("Backfill complete: no more pages")
                break
            params["cursor"] = cursor
            time.sleep(1)

    if latest_trade_ts is not None:
        checkpoint = {
            "latest_trade_ts": latest_trade_ts,
            "completed_at": datetime.now(timezone.utc).isoformat(),
        }

        temporary_file = checkpoint_file.with_suffix(".tmp")
        temporary_file.write_text(json.dumps(checkpoint, indent=2))
        temporary_file.replace(checkpoint_file)

    return total_saved

    


