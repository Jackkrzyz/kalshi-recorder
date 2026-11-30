import asyncio
from decimal import Decimal

book = {"yes": {}, "no": {}}
status = "Connecting"
sequence = None

trades = 0
updates = 0
contracts = Decimal("0")
history_count = None


def history_saved(count):
    global history_count
    history_count = count

def connection (text):
    global status, sequence
    status = text
    sequence = None
    book["yes"].clear()
    book["no"].clear()

def record(message):
    global status, sequence, trades, updates, contracts

    kind = message["type"]
    data = message.get("msg", {})

    if kind == "trade":
        trades += 1
        contracts += Decimal(data["count_fp"])

    elif kind == "orderbook_snapshot":
        for side in ("yes", "no"):
            book[side] = {
                Decimal(price): Decimal(quantity)
                for price, quantity in data.get(f"{side}_dollars_fp", [])
            }
        sequence = message["seq"]
        status = "Live" if any(book.values()) else "Empty book"
    elif kind == "orderbook_delta":
        updates += 1

        if sequence is None:
            return

        if message["seq"] != sequence + 1:
            connection("Sequence gap - restart to resync")
            return

        sequence = message["seq"]
        levels = book[data["side"]]
        price = Decimal(data["price_dollars"])
        quantity = levels.get(price, Decimal("0")) + Decimal(data["delta_fp"])

        if quantity <= 0:
            levels.pop(price, None)
        else:
            levels[price] = quantity

async def display(ticker):
    print("\033[2J", end="")

    while True:
        lines = [
            ticker,
            f"Status: {status}",
            f"History saved: {history_count:,} unique trades" if history_count is not None else "History saved: loading...",
            f"Recorded this run: {trades:,} trades | {updates:,} book deltas",
            f"Trade volume this run: {contracts:,.2f} contracts",
            "",
        ]

        for side in ("yes", "no"):
            levels = sorted(book[side].items(), reverse=True)[:6]
            largest = max((q for _, q in levels), default=Decimal("1"))

            lines.append(f"{side.upper()} BIDS")
            lines.append("Price  |    Contracts | Depth")

            for price, quantity in levels:
                width = max(1, int(quantity / largest * 24))
                lines.append(
                    f"${price:.2f}  | {quantity:12,.2f} | {'#' * width}"
                )

            lines.extend([""] * (6 - len(levels)))
            lines.append("")

        lines.append("Ctrl+C to stop")

        # Move home and erase each line before redrawing.
        frame = "\033[H" + "\n".join(
            "\033[2K" + line for line in lines
        )
        print(frame, end="", flush=True)
        await asyncio.sleep(0.5)

