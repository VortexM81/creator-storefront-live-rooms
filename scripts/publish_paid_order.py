import argparse
import asyncio
import json

from storefront_chat.creator_room_service import AssetDelivery, CreatorRoomService, RoomSetup
from storefront_chat.infrai_realtime import RealtimeClient


async def main() -> None:
    parser = argparse.ArgumentParser(description="Publish delivery for a paid digital order")
    parser.add_argument("--creator", required=True)
    parser.add_argument("--subscriber", required=True)
    parser.add_argument("--order", required=True)
    parser.add_argument("--asset", required=True)
    parser.add_argument("--download-url", required=True)
    args = parser.parse_args()

    client = RealtimeClient()
    try:
        rooms = CreatorRoomService(client)
        await rooms.open_room(RoomSetup(creator_id=args.creator, request_id=f"room:{args.creator}"))
        result = await rooms.deliver_asset(
            AssetDelivery(
                creator_id=args.creator,
                subscriber_id=args.subscriber,
                order_id=args.order,
                asset_id=args.asset,
                download_url=args.download_url,
                payment_status="paid",
                request_id=f"delivery:{args.order}",
            )
        )
        print(json.dumps(result, indent=2))
    finally:
        await client.close()


if __name__ == "__main__":
    asyncio.run(main())
