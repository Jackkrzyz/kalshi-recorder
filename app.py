"""
Record Kalshi markets
"""

import recorder
import threading 
import asyncio
import logging
import stream
import requests

from dotenv import load_dotenv

def record_trades(ticker, stop):
    while not stop.is_set():
        try:
            recorder.pull_trades(ticker)
        except requests.RequestException:
            logging.exception("REST trade pull failed")
            print("Trade pull failed; retrying in 5 seconds...")

        stop.wait(5)

if __name__ == "__main__":
    load_dotenv()

    ticker = "KXNFLGAME-26NOV29LVCLE-CLE"
    # ticker = input("Enter ticker: ").strip().upper()
    stop = threading.Event()
    
    trade_thread = threading.Thread(
        target=record_trades,
        args=(ticker, stop),
    )
    trade_thread.start()

    try:
        asyncio.run(stream.record_with_reconnect(ticker))
    except KeyboardInterrupt:
        print("Recording stopped")
    except Exception:
        logging.exception("WebSocket recorder failed")
        raise
    finally:
        stop.set()
        trade_thread.join()



    


    




