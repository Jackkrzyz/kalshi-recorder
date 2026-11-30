"""
Record Kalshi markets
"""

import recorder
import threading 
import asyncio
import logging
import stream
import requests
import tui

from dotenv import load_dotenv

# Check for new trades until the program is stopped.
def record_trades(ticker, stop):
    while not stop.is_set():
        try:
            recorder.pull_trades(ticker)
        except requests.RequestException:
            logging.exception("REST trade pull failed")
            logging.warning("Trade pull failed; retrying in 5 seconds...")

        # Wait five seconds, or wake up early when asked to stop.
        stop.wait(5)

# Keep the screen updating while live messages are being saved.
async def run(ticker):
    display_task = asyncio.create_task(tui.display(ticker))
    try:
        await stream.record_with_reconnect(ticker)
    finally:
        # Stop drawing the screen when recording ends.
        display_task.cancel()
        try:
            await display_task
        except asyncio.CancelledError:
            pass

if __name__ == "__main__":
    # Read the key ID and private key path from .env.
    load_dotenv()

    # Choose the market to record here.
    ticker = "KXBTC15M-26NOV300000-00"
    # ticker = input("Enter ticker: ").strip().upper()
    # This flag tells the trade worker when to stop.
    stop = threading.Event()
    
    # Download trade history separately so it does not hold up live recording.
    trade_thread = threading.Thread(
        target=record_trades,
        args=(ticker, stop),
    )
    trade_thread.start()

    try:
        asyncio.run(run(ticker))
    except KeyboardInterrupt:
        print("Recording stopped")
    except Exception:
        logging.exception("WebSocket recorder failed")
        raise
    finally:
        # Ask the trade worker to stop, then wait for it to finish.
        stop.set()
        trade_thread.join()



    


    




