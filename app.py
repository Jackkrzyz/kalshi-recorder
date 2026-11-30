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

def record_trades(ticker, stop):
    while not stop.is_set():
        try:
            recorder.pull_trades(ticker)
        except requests.RequestException:
            logging.exception("REST trade pull failed")
            logging.warning("Trade pull failed; retrying in 5 seconds...")

        stop.wait(5)

async def run(ticker):
    display_task = asyncio.create_task(tui.display(ticker))
    try:
        await stream.record_with_reconnect(ticker)
    finally:
        display_task.cancel()
        try:
            await display_task
        except asyncio.CancelledError:
            pass

if __name__ == "__main__":
    load_dotenv()

    ticker = "KXBTC15M-26NOV300000-00"
    # ticker = input("Enter ticker: ").strip().upper()
    stop = threading.Event()
    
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
        stop.set()
        trade_thread.join()



    


    




