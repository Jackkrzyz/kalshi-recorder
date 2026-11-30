import asyncio
from decimal import Decimal

# Store the total contracts at each price for Yes and No.
book = {"yes": {}, "no": {}}
status = "Connecting"
sequence = None

# Live counts start over each time the program starts.
trades = 0
updates = 0
contracts = Decimal("0")
history_count = None


# The trade worker sends us the number of saved trade IDs.
def history_saved(count):
    global history_count
    history_count = count

# Clear the old book when connecting again or when an update is missing.
def connection (text):
    global status, sequence
    status = text
    sequence = None
    book["yes"].clear()
    book["no"].clear()

# Update the display data after a live message has been saved.
def record(message):
    global status, sequence, trades, updates, contracts

    kind = message["type"]
    data = message.get("msg", {})

    if kind == "trade":
        trades += 1
        # Decimal keeps the contract amounts exact.
        contracts += Decimal(data["count_fp"])

    elif kind == "orderbook_snapshot":
        # A full snapshot replaces the previous book. A missing side is empty.
        for side in ("yes", "no"):
            book[side] = {
                Decimal(price): Decimal(quantity)
                for price, quantity in data.get(f"{side}_dollars_fp", [])
            }
        sequence = message["seq"]
        status = "Live" if any(book.values()) else "Empty book"
    elif kind == "orderbook_delta":
        updates += 1

        # Wait for a full snapshot before applying changes.
        if sequence is None:
            return

        # Each book message must follow the previous number.
        if message["seq"] != sequence + 1:
            connection("Sequence gap - restart to resync")
            return

        sequence = message["seq"]
        levels = book[data["side"]]
        price = Decimal(data["price_dollars"])
        # A change adds to or subtracts from the amount already at this price.
        quantity = levels.get(price, Decimal("0")) + Decimal(data["delta_fp"])

        # Remove price levels that have no contracts left.
        if quantity <= 0:
            levels.pop(price, None)
        else:
            levels[price] = quantity

# Draw the current data twice per second without stopping live recording.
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

        # A full snapshot replaces the previous book. A missing side is empty.
        for side in ("yes", "no"):
            # Show the six highest buy prices on each side.
            levels = sorted(book[side].items(), reverse=True)[:6]
            largest = max((q for _, q in levels), default=Decimal("1"))

            lines.append(f"{side.upper()} BIDS")
            lines.append("Price  |    Contracts | Depth")

            for price, quantity in levels:
                # The largest amount gets the longest bar.
                width = max(1, int(quantity / largest * 24))
                lines.append(
                    f"${price:.2f}  | {quantity:12,.2f} | {'#' * width}"
                )

            # Keep blank rows so old prices disappear when the book gets smaller.
            lines.extend([""] * (6 - len(levels)))
            lines.append("")

        lines.append("Ctrl+C to stop")

        # Move to the top of the terminal and clear each line before drawing it.
        frame = "\033[H" + "\n".join(
            "\033[2K" + line for line in lines
        )
        print(frame, end="", flush=True)
        await asyncio.sleep(0.5)

