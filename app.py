"""
Record Kalshi markets
"""

import recorder
import threading 
def record_trades(ticker, stop):
    while not stop.is_set():
        recorder.pull_trades(ticker)
        stop.wait(5)

if __name__ == "__main__":

    ticker = "KXNFLGAME-26NOV29LVCLE-CLE"
    # ticker = input("Enter ticker: ").strip().upper()
    stop = threading.Event()

    trade_thread = threading.Thread(
        target=record_trades,
        args=(ticker, stop),
    )
    trade_thread.start()

    try:
        while not stop.is_set():
            recorder.take_snapshot(ticker)
            stop.wait(5)
    except KeyboardInterrupt:
        print("Stopping recorder...")
    finally:
        stop.set()
        trade_thread.join()



    


    




