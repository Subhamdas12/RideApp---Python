"""A small in-memory STOMP broker for /topic destinations.

Services call broker.publish(...) from request threads; delivery happens on the
event loop, where each connection has its own outgoing queue.
"""

import asyncio
import itertools
import json
import logging
import uuid
from collections.abc import Awaitable, Callable
from typing import Any

from pydantic import BaseModel

from app.websocket.stomp import Frame, FrameParser, StompProtocolError

logger = logging.getLogger(__name__)

TOPIC_PREFIX = "/topic/"
APP_PREFIX = "/app"
SUPPORTED_VERSIONS = ("1.2", "1.1", "1.0")

# Handles a SEND to an /app destination: (connection, body)
AppHandler = Callable[["StompConnection", str], Awaitable[None]]


def to_json(payload: Any) -> str:
    if isinstance(payload, str):
        return payload
    if isinstance(payload, BaseModel):
        return payload.model_dump_json()
    return json.dumps(payload, default=str, separators=(",", ":"))


class StompConnection:
    """One client connection, over SockJS or a plain WebSocket."""

    def __init__(self, broker: "StompBroker", user_id: int):
        self.broker = broker
        self.user_id = user_id
        self.session_id = uuid.uuid4().hex[:8]
        self.outbox: asyncio.Queue[str | None] = asyncio.Queue()
        self.subscriptions: dict[str, str] = {}  # subscription id -> destination
        self.connected = False
        self.closing = False
        self._parser = FrameParser()
        self._message_ids = itertools.count()

    def send_frame(self, frame: Frame) -> None:
        self.outbox.put_nowait(frame.serialize())

    def send_message(self, destination: str, subscription_id: str, body: str) -> None:
        self.send_frame(
            Frame(
                "MESSAGE",
                {
                    "destination": destination,
                    "content-type": "application/json",
                    "subscription": subscription_id,
                    "message-id": f"{self.session_id}-{next(self._message_ids)}",
                },
                body,
            )
        )

    def close(self) -> None:
        """Ask the writer to stop once everything queued has been sent."""
        self.closing = True
        self.outbox.put_nowait(None)

    async def receive(self, data: str) -> None:
        try:
            for frame in self._parser.feed(data):
                await self._handle(frame)
                if self.closing:
                    return
        except StompProtocolError as exc:
            self._error(str(exc))

    def _error(self, message: str) -> None:
        self.send_frame(Frame("ERROR", {"message": message}))
        self.closing = True

    async def _handle(self, frame: Frame) -> None:
        command, headers = frame.command, frame.headers

        if command in ("CONNECT", "STOMP"):
            requested = headers.get("accept-version", "1.0").split(",")
            version = next((v for v in SUPPORTED_VERSIONS if v in requested), None)
            if version is None:
                self._error(f"Supported protocol versions are {', '.join(SUPPORTED_VERSIONS)}")
                return
            self.connected = True
            self.broker.register(self)
            # No STOMP heart-beats; SockJS sends its own every 25 seconds
            self.send_frame(Frame("CONNECTED", {"version": version, "heart-beat": "0,0", "server": "RideApp"}))
            return

        if not self.connected:
            self._error("Not connected")
            return

        if command == "SUBSCRIBE":
            destination, sub_id = headers.get("destination"), headers.get("id")
            if not destination or sub_id is None:
                self._error("SUBSCRIBE needs 'destination' and 'id' headers")
                return
            if not destination.startswith(TOPIC_PREFIX):
                self._error(f"Can only subscribe to {TOPIC_PREFIX}... destinations")
                return
            self.subscriptions[sub_id] = destination
        elif command == "UNSUBSCRIBE":
            self.subscriptions.pop(headers.get("id", ""), None)
        elif command == "SEND":
            destination = headers.get("destination", "")
            if destination.startswith(APP_PREFIX + "/"):
                await self.broker.dispatch(self, destination[len(APP_PREFIX):], frame.body)
            else:
                logger.debug("Ignoring SEND to %s", destination)
        elif command == "DISCONNECT":
            self._receipt(headers)
            self.closing = True
            return
        elif command in ("ACK", "NACK", "BEGIN", "COMMIT", "ABORT"):
            pass  # nothing to do for a simple broker
        else:
            self._error(f"Unknown command {command}")
            return

        self._receipt(headers)

    def _receipt(self, headers: dict[str, str]) -> None:
        if "receipt" in headers:
            self.send_frame(Frame("RECEIPT", {"receipt-id": headers["receipt"]}))


class StompBroker:
    def __init__(self) -> None:
        self._connections: set[StompConnection] = set()
        self._handlers: dict[str, AppHandler] = {}
        self._loop: asyncio.AbstractEventLoop | None = None

    def bind_loop(self, loop: asyncio.AbstractEventLoop) -> None:
        self._loop = loop

    def message_mapping(self, destination: str):
        """Register a handler for SENDs to /app<destination>."""

        def decorator(handler: AppHandler) -> AppHandler:
            self._handlers[destination] = handler
            return handler

        return decorator

    async def dispatch(self, connection: StompConnection, destination: str, body: str) -> None:
        handler = self._handlers.get(destination)
        if handler is None:
            logger.debug("No handler for /app%s", destination)
            return
        try:
            await handler(connection, body)
        except Exception:
            logger.exception("Error handling message to /app%s", destination)

    def register(self, connection: StompConnection) -> None:
        self._connections.add(connection)

    def unregister(self, connection: StompConnection) -> None:
        self._connections.discard(connection)

    def publish(self, destination: str, payload: Any) -> None:
        """Send payload (a DTO, dict or JSON string) to everyone subscribed to destination.

        Safe to call from request threads or from the event loop.
        """
        body = to_json(payload)
        loop = self._loop
        if loop is None or loop.is_closed():
            logger.warning("Broker not running; dropped message to %s", destination)
            return
        try:
            running = asyncio.get_running_loop()
        except RuntimeError:
            running = None
        if running is loop:
            self._deliver(destination, body)
        else:
            loop.call_soon_threadsafe(self._deliver, destination, body)

    def _deliver(self, destination: str, body: str) -> None:
        for connection in list(self._connections):
            if connection.closing:
                continue
            for sub_id, subscribed in list(connection.subscriptions.items()):
                if subscribed == destination:
                    connection.send_message(destination, sub_id, body)


broker = StompBroker()
