"""STOMP over WebSocket at /ws, compatible with the frontend's sockjs-client + @stomp/stompjs.

Endpoints (SockJS's websocket transport, plus plain WebSocket):
  GET  /ws/info                               SockJS handshake info
  WS   /ws/{server_id}/{session_id}/websocket  STOMP frames inside SockJS framing
  WS   /ws/websocket                           plain STOMP over WebSocket (no SockJS)

Connecting requires a valid access_token cookie.
"""

import asyncio
import json
import logging
import secrets
from collections.abc import Callable

from fastapi import APIRouter, Request, WebSocket
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from starlette.concurrency import run_in_threadpool
from starlette.websockets import WebSocketDisconnect

from app.database import SessionLocal
from app.exceptions import AppException, AuthenticationException
from app.schemas import DriverLocationDTO
from app.security import ACCESS_TOKEN_COOKIE, get_user_id_from_token
from app.services import driver as driver_service
from app.websocket.broker import StompConnection, broker

logger = logging.getLogger(__name__)

router = APIRouter(include_in_schema=False)

SOCKJS_HEARTBEAT_SECONDS = 25
STOMP_SUBPROTOCOLS = ("v12.stomp", "v11.stomp", "v10.stomp")


# ---------------------------------------------------------------- message handlers

@broker.message_mapping("/driver/location")
async def receive_driver_location(connection: StompConnection, body: str) -> None:
    """The driver app's live position: {"userId": 1, "coordinates": [longitude, latitude]}."""
    try:
        location = DriverLocationDTO.model_validate_json(body)
    except ValidationError as exc:
        logger.warning("Ignoring invalid driver location %r: %s", body, exc)
        return
    try:
        await run_in_threadpool(_save_driver_location, location)
    except AppException as exc:
        logger.warning("Could not save driver location: %s", exc.message)


def _save_driver_location(location: DriverLocationDTO) -> None:
    with SessionLocal() as db:
        driver_service.set_driver_location(db, location.user_id, location.coordinates)


# ---------------------------------------------------------------- endpoints

def _authenticated_user_id(cookies: dict[str, str]) -> int:
    token = cookies.get(ACCESS_TOKEN_COOKIE)
    if not token:
        raise AuthenticationException("Full authentication is required to access this resource")
    return get_user_id_from_token(token)


@router.get("/ws/info")
def sockjs_info(request: Request):
    _authenticated_user_id(request.cookies)
    return JSONResponse(
        {
            "entropy": secrets.randbelow(2**32),
            "origins": ["*:*"],
            "cookie_needed": False,
            "websocket": True,
        },
        headers={"Cache-Control": "no-store, no-cache, no-transform, must-revalidate, max-age=0"},
    )


@router.websocket("/ws/{server_id}/{session_id}/websocket")
async def sockjs_websocket(websocket: WebSocket, server_id: str, session_id: str):
    user_id = await _accept(websocket)
    if user_id is None:
        return
    await websocket.send_text("o")  # SockJS "open" frame
    await _serve(
        websocket,
        StompConnection(broker, user_id),
        unwrap=_sockjs_messages,
        wrap=lambda frame: "a" + json.dumps([frame]),
        heartbeat=SOCKJS_HEARTBEAT_SECONDS,
    )


@router.websocket("/ws/websocket")
async def raw_websocket(websocket: WebSocket):
    requested = websocket.scope.get("subprotocols") or []
    subprotocol = next((p for p in STOMP_SUBPROTOCOLS if p in requested), None)
    user_id = await _accept(websocket, subprotocol)
    if user_id is None:
        return
    await _serve(websocket, StompConnection(broker, user_id), unwrap=lambda text: [text], wrap=lambda frame: frame)


async def _accept(websocket: WebSocket, subprotocol: str | None = None) -> int | None:
    try:
        user_id = _authenticated_user_id(websocket.cookies)
    except AuthenticationException as exc:
        logger.info("Rejected WebSocket connection: %s", exc.message)
        await websocket.close(code=1008)
        return None
    await websocket.accept(subprotocol=subprotocol)
    return user_id


def _sockjs_messages(text: str) -> list[str]:
    """A SockJS client sends a JSON array of strings (or, rarely, a single string)."""
    if not text:
        return []
    messages = json.loads(text)
    return [messages] if isinstance(messages, str) else [str(m) for m in messages]


async def _serve(
    websocket: WebSocket,
    connection: StompConnection,
    *,
    unwrap: Callable[[str], list[str]],
    wrap: Callable[[str], str],
    heartbeat: float | None = None,
) -> None:
    writer = asyncio.create_task(_write(websocket, connection, wrap, heartbeat))
    try:
        while not connection.closing:
            message = await websocket.receive()
            if message["type"] == "websocket.disconnect":
                break
            text = message.get("text")
            if text is None:
                text = (message.get("bytes") or b"").decode("utf-8")
            try:
                payloads = unwrap(text)
            except ValueError:
                logger.info("Closing WebSocket: malformed SockJS message")
                break
            for payload in payloads:
                await connection.receive(payload)
    except WebSocketDisconnect:
        pass
    finally:
        broker.unregister(connection)
        connection.close()
        try:
            await asyncio.wait_for(writer, timeout=5)  # let queued frames (RECEIPT, ERROR) go out
        except Exception:
            writer.cancel()
        try:
            await websocket.close()
        except Exception:
            pass  # already closed by the client


async def _write(
    websocket: WebSocket, connection: StompConnection, wrap: Callable[[str], str], heartbeat: float | None
) -> None:
    """Send queued frames until the connection closes; SockJS also gets a heart-beat every 25 s."""
    try:
        while True:
            try:
                frame = await asyncio.wait_for(connection.outbox.get(), timeout=heartbeat)
            except asyncio.TimeoutError:
                await websocket.send_text("h")
                continue
            if frame is None:
                return
            await websocket.send_text(wrap(frame))
    except Exception as exc:  # the client went away
        logger.debug("WebSocket writer stopped: %r", exc)
