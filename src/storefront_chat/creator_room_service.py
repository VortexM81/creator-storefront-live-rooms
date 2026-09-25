from __future__ import annotations

from typing import Any, Literal, Protocol

from pydantic import BaseModel, Field


class RealtimePort(Protocol):
    async def create_channel(self, channel: str, request_id: str) -> dict[str, Any]:
        raise NotImplementedError

    async def issue_token(self, client_id: str, channel: str) -> dict[str, Any]:
        raise NotImplementedError

    async def publish(
        self,
        channel: str,
        event: str,
        data: dict[str, Any],
        account_id: str,
        request_id: str,
    ) -> dict[str, Any]:
        raise NotImplementedError

    async def presence(self, channel: str) -> dict[str, Any]:
        raise NotImplementedError


class RoomSetup(BaseModel):
    creator_id: str = Field(min_length=1)
    request_id: str = Field(min_length=1)


class SubscriberSession(BaseModel):
    creator_id: str = Field(min_length=1)
    subscriber_id: str = Field(min_length=1)


class AssetDelivery(BaseModel):
    creator_id: str = Field(min_length=1)
    subscriber_id: str = Field(min_length=1)
    order_id: str = Field(min_length=1)
    asset_id: str = Field(min_length=1)
    download_url: str
    payment_status: Literal["paid", "pending", "refunded"]
    request_id: str = Field(min_length=1)


class ProcessingUpdate(BaseModel):
    creator_id: str = Field(min_length=1)
    asset_id: str = Field(min_length=1)
    stage: Literal["queued", "transcoding", "ready"]
    request_id: str = Field(min_length=1)


def creator_channel(creator_id: str) -> str:
    return f"creator:{creator_id}"


class CreatorRoomService:
    def __init__(self, realtime: RealtimePort) -> None:
        self.realtime = realtime

    async def open_room(self, command: RoomSetup) -> dict[str, Any]:
        channel = creator_channel(command.creator_id)
        result = await self.realtime.create_channel(channel, command.request_id)
        return {"channel": channel, "realtime": result}

    async def subscriber_session(self, command: SubscriberSession) -> dict[str, Any]:
        channel = creator_channel(command.creator_id)
        token = await self.realtime.issue_token(command.subscriber_id, channel)
        return {"channel": channel, "token": token}

    async def deliver_asset(self, command: AssetDelivery) -> dict[str, Any]:
        if command.payment_status != "paid":
            return {"published": False, "reason": "payment_required", "order_id": command.order_id}
        await self.realtime.publish(
            creator_channel(command.creator_id),
            "asset.ready",
            {
                "subscriber_id": command.subscriber_id,
                "order_id": command.order_id,
                "asset_id": command.asset_id,
                "download_url": command.download_url,
            },
            command.creator_id,
            command.request_id,
        )
        return {"published": True, "order_id": command.order_id, "event": "asset.ready"}

    async def report_processing(self, command: ProcessingUpdate) -> dict[str, Any]:
        await self.realtime.publish(
            creator_channel(command.creator_id),
            "asset.processing",
            {"asset_id": command.asset_id, "stage": command.stage},
            command.creator_id,
            command.request_id,
        )
        return {"published": True, "asset_id": command.asset_id, "stage": command.stage}

    async def room_presence(self, creator_id: str) -> dict[str, Any]:
        return await self.realtime.presence(creator_channel(creator_id))
