import asyncio
import base64
import json
import logging
import os
import time
import uuid
import websockets.exceptions
import tui
from datetime import datetime, timezone
from pathlib import Path

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from websockets.asyncio.client import connect

WS_URL = "wss://external-api-ws.kalshi.com/trade-api/ws/v2"

logging.basicConfig(
    filename="recorder_errors.log",
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)


def auth_headers(private_key):
    timestamp = str(time.time_ns() // 1_000_000)
    message = (timestamp + "GET" + "/trade-api/ws/v2").encode()

    if isinstance(private_key, Ed25519PrivateKey):
        signature = private_key.sign(message)
    elif isinstance(private_key, rsa.RSAPrivateKey):
        signature = private_key.sign(
            message,
            padding.PSS(
                mgf=padding.MGF1(hashes.SHA256()),
                salt_length=padding.PSS.DIGEST_LENGTH,
            ),
            hashes.SHA256(),
        )
    else:
        raise TypeError("Unsupported private key type")

    return {
        "KALSHI-ACCESS-KEY": os.environ["KALSHI_API_KEY_ID"],
        "KALSHI-ACCESS-TIMESTAMP": timestamp,
        "KALSHI-ACCESS-SIGNATURE": base64.b64encode(signature).decode(),
    }

async def record_with_reconnect(ticker):
    delay = 1

    while True:
        started = time.monotonic()

        try:
            await record_stream(ticker)
            logging.warning("WebSocket closed normally")
        except (OSError, TimeoutError, websockets.exceptions.WebSocketException):
            logging.exception("WebSocket connection failed")

        # A connection that lasted a minute counts as stable.
        if time.monotonic() - started >= 60:
            delay = 1

        tui.connection(f"Disconnected; retrying in {delay}s")
        await asyncio.sleep(delay)
        delay = min(delay * 2, 30)

async def record_stream(ticker):
    tui.connection("Connecting")
    private_key = serialization.load_pem_private_key(
        Path(os.environ["KALSHI_PRIVATE_KEY_PATH"]).read_bytes(),
        password=None,
    )

    Path("data").mkdir(exist_ok=True)
    output = Path("data") / f"{ticker}_websocket.jsonl"

    # A new connection ID distinguishes separate recording sessions.
    connection_id = str(uuid.uuid4())

    async with connect(
        WS_URL,
        additional_headers=auth_headers(private_key),
    ) as websocket:
        await websocket.send(json.dumps({
            "id": 1,
            "cmd": "subscribe",
            "params": {
                "channels": ["trade", "orderbook_delta"],
                "market_tickers": [ticker],
            },
        }))

        logging.info("Connected; requested trades and order book for %s", ticker)
        with output.open("a", encoding="utf-8") as file:
            async for raw_message in websocket:
                received_at = datetime.now(timezone.utc).isoformat()
                message = json.loads(raw_message)

                record = {
                    "received_at": received_at,
                    "connection_id": connection_id,
                    "message": message,
                }
                file.write(json.dumps(record) + "\n")
                file.flush()

                tui.record(message)

                message_type = message.get("type")

                if message_type == "subscribed":
                    logging.info("Subscription confirmed: %s", message)
                elif message_type == "orderbook_snapshot":
                    logging.info("Initial order book snapshot saved")
                elif message_type == "error":
                    raise RuntimeError(f"Kalshi subscription error: {message}")

    
    logging.info("WebSocket connection closed")
