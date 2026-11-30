import requests
import time
import json
from pathlib import Path
from datetime import datetime, timezone

data_dir = Path("data")
data_dir.mkdir(exist_ok=True)

BASE_URL = "https://external-api.kalshi.com/trade-api/v2"


url = BASE_URL + "/markets"

# market = input("Enter Kalshi Market: ").strip().upper()
# Use constant market for dev
market = "KXNCAALAX-27-NCT"

# Pull Orderbook Snapshot
orderbook = requests.get(url + "/" + market + "/orderbook")

# Pull all Trades
all_trades = []
params={
    "ticker": market,
    "limit": 1000,
}
with requests.Session() as session:
    retries = 0
    while True:
        response = session.get(
            BASE_URL + "/markets/trades",
            params=params,
            timeout=10,
        )

        # Handle Rate Limits
        if response.status_code == 429 and retries < 6:
            delay = 2 ** retries
            print(f"Rate limited. Retrying this page in {delay} seconds...")
            time.sleep(delay)
            retries += 1
            continue

        response.raise_for_status()
        retries = 0
        data = response.json()
        trades = data["trades"]

        trades_file = data_dir / f"{market}_trades.jsonl"
        seen_trade_ids = set()
        if trades_file.exists():
            with trades_file.open("r", encoding="utf-8") as file:
                for line in file:
                    if line.strip():
                        record = json.loads(line)
                        seen_trade_ids.add(record["trade"]["trade_id"])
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

        print(f"Pulled {len(trades)} trades. Total: {len(all_trades)}")

        # Handle multiple pages of trades
        cursor = data.get("cursor")
        if not cursor:
            break
        params["cursor"] = cursor
        time.sleep(1)

orderbook.raise_for_status()
snapshot = {
    "ticker": market,
    "recieved_at": datetime.now(timezone.utc).isoformat(),
    "orderbook": orderbook.json(),
}

with (data_dir / f"{market}_orderbooks.jsonl").open("a") as file:
    file.write(json.dumps(snapshot) + "\n")

OBdata = orderbook.json()


print(OBdata)
    
