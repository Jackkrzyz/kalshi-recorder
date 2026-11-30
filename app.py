import requests
import time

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
        all_trades.extend(trades)
        print(f"Pulled {len(trades)} trades. Total: {len(all_trades)}")

        # Handle multiple pages of trades
        cursor = data.get("cursor")
        if not cursor:
            break
        params["cursor"] = cursor
        time.sleep(1)

orderbook.raise_for_status()

OBdata = orderbook.json()


print(OBdata)
    
