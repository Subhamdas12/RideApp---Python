"""RideApp backend (FastAPI). Run with:  uvicorn app.main:app --port 8080"""

import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api_response import CatchAllMiddleware, register_exception_handlers
from app.config import settings
from app.database import init_db
from app.routers import auth, driver, rider, wallet
from app.websocket import routes as websocket_routes
from app.websocket.broker import broker

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


@asynccontextmanager
async def lifespan(app: FastAPI):
    await asyncio.to_thread(init_db)
    broker.bind_loop(asyncio.get_running_loop())
    yield


app = FastAPI(title="RideApp API", lifespan=lifespan)

# Order matters: CORS must wrap the catch-all, so error responses still carry CORS headers
app.add_middleware(CatchAllMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)
register_exception_handlers(app)

app.include_router(auth.router)
app.include_router(rider.router)
app.include_router(driver.router)
app.include_router(wallet.router)
app.include_router(websocket_routes.router)
