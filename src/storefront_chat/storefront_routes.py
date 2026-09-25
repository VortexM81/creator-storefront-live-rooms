from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse

from .creator_room_service import AssetDelivery, CreatorRoomService, ProcessingUpdate, RoomSetup, SubscriberSession
from .infrai_realtime import InfraiError, InfraiTransportError, RealtimeClient


realtime = RealtimeClient()
rooms = CreatorRoomService(realtime)


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    yield
    await realtime.close()


app = FastAPI(title="Creator Storefront Live Rooms", lifespan=lifespan)


@app.exception_handler(InfraiError)
async def handle_infrai_error(_, exc: InfraiError) -> JSONResponse:
    status = exc.status_code if 400 <= exc.status_code < 500 else 502
    return JSONResponse(status_code=status, content={"error": {"code": exc.code, "message": str(exc)}})


@app.exception_handler(InfraiTransportError)
async def handle_transport_error(_, exc: InfraiTransportError) -> JSONResponse:
    return JSONResponse(status_code=502, content={"error": {"code": "UPSTREAM_TRANSPORT", "message": str(exc)}})


@app.post("/creators/rooms")
async def open_room(command: RoomSetup) -> dict:
    return await rooms.open_room(command)


@app.post("/subscribers/session")
async def subscriber_session(command: SubscriberSession) -> dict:
    return await rooms.subscriber_session(command)


@app.post("/orders/deliver")
async def deliver_asset(command: AssetDelivery) -> dict:
    result = await rooms.deliver_asset(command)
    if not result["published"]:
        raise HTTPException(status_code=409, detail=result)
    return result


@app.post("/assets/processing")
async def processing_update(command: ProcessingUpdate) -> dict:
    return await rooms.report_processing(command)


@app.get("/creators/{creator_id}/presence")
async def presence(creator_id: str) -> dict:
    return await rooms.room_presence(creator_id)
