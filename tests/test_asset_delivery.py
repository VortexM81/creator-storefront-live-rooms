import asyncio
from typing import Any

from storefront_chat.creator_room_service import AssetDelivery, CreatorRoomService


class RecordingRealtime:
    def __init__(self) -> None:
        self.published: list[dict[str, Any]] = []

    async def publish(self, channel: str, event: str, data: dict[str, Any], account_id: str, request_id: str) -> dict:
        self.published.append({"channel": channel, "event": event, "data": data, "account_id": account_id, "request_id": request_id})
        return {"accepted": True}


def test_pending_order_does_not_release_download() -> None:
    realtime = RecordingRealtime()
    result = asyncio.run(
        CreatorRoomService(realtime).deliver_asset(
            AssetDelivery(
                creator_id="maker-7",
                subscriber_id="buyer-12",
                order_id="order-101",
                asset_id="pattern-pack",
                download_url="https://store.example/download/order-101",
                payment_status="pending",
                request_id="checkout-order-101",
            )
        )
    )
    assert result == {"published": False, "reason": "payment_required", "order_id": "order-101"}
    assert realtime.published == []


def test_paid_order_publishes_targeted_asset_event() -> None:
    realtime = RecordingRealtime()
    result = asyncio.run(
        CreatorRoomService(realtime).deliver_asset(
            AssetDelivery(
                creator_id="maker-7",
                subscriber_id="buyer-12",
                order_id="order-101",
                asset_id="pattern-pack",
                download_url="https://store.example/download/order-101",
                payment_status="paid",
                request_id="checkout-order-101",
            )
        )
    )
    assert result["published"] is True
    assert realtime.published[0]["event"] == "asset.ready"
    assert realtime.published[0]["data"]["subscriber_id"] == "buyer-12"
