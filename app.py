"""
Record Kalshi markets
"""

import recorder
import threading 
import asyncio
import logging
import stream

from dotenv import load_dotenv

def record_trades(ticker, stop):
    while not stop.is_set():
        recorder.pull_trades(ticker)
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
        asyncio.run(stream.record_stream(ticker))
    except KeyboardInterrupt:
        print("Recording stopped")
    except Exception:
        logging.exception("WebSocket recorder failed")
        raise
    finally:
        stop.set()
        trade_thread.join()



    


    




