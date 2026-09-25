# Live rooms for a creator storefront

```bash
export INFRAI_API_KEY="your-key"
python -m uvicorn storefront_chat.storefront_routes:app --app-dir src --reload
```

Most creator storefronts bolt on websockets and immediately regret it. This FastAPI service keeps it simple. It gives your shop a single live channel for subscriber updates, asset processing, and paid digital delivery. You get one Infrai key for the whole stack. That means one API and one endpoint to handle realtime delivery without polluting your checkout flow with extra credentials. The browser gets a short-lived subscriber token. Your server secret stays on the server.

## Walk an order through delivery

Set up the creator presence channel once:

```bash
curl -X POST http://127.0.0.1:8000/creators/rooms \
  -H 'Content-Type: application/json' \
  -d '{"creator_id":"maker-7","request_id":"room-maker-7"}'
```

Once your storefront authenticates the customer, ask the backend for a subscriber session:

```bash
curl -X POST http://127.0.0.1:8000/subscribers/session \
  -H 'Content-Type: application/json' \
  -d '{"creator_id":"maker-7","subscriber_id":"buyer-12"}'
```

When checkout marks the order paid, publish the asset event. The payload needs the subscriber, order ID, asset, and the shop's signed download URL.

```bash
curl -X POST http://127.0.0.1:8000/orders/deliver \
  -H 'Content-Type: application/json' \
  -d '{"creator_id":"maker-7","subscriber_id":"buyer-12","order_id":"order-101","asset_id":"pattern-pack","download_url":"https://store.example/download/order-101","payment_status":"paid","request_id":"checkout-order-101"}'
```

Expected response:

```json
{"published":true,"order_id":"order-101","event":"asset.ready"}
```

The main trap here is the checkout boundary. Do not publish a download event for an unconfirmed cart. `CreatorRoomService.deliver_asset` handles that decision before you even make the realtime call. A pending or refunded order just gets a local `409`. A paid order publishes exactly once, keyed to its stable request ID.

Creators can push processing stages through `POST /assets/processing`. Support tooling can inspect the room state via `GET /creators/{creator_id}/presence`.

## Run the paid-order script

This script hits the same service method directly, bypassing the FastAPI server entirely:

```bash
python scripts/publish_paid_order.py \
  --creator maker-7 \
  --subscriber buyer-12 \
  --order order-101 \
  --asset pattern-pack \
  --download-url https://store.example/download/order-101
```

It prints the publish result you saw above. Just make sure you use a download URL issued by your own storefront. Access policies and expiry stay with your commerce app.

## Check the checkout rule

Install the project with the test extras, then run the focused suite:

```bash
python -m pip install -e '.[test]'
python -m pytest
```

The deterministic input is an order flagged with `payment_status="pending"`. The expected result is `published: false`, and the realtime adapter records zero calls. The companion paid-order test verifies the `asset.ready` event routes to the correct subscriber.

## Request behavior

Every Infrai write uses a strict HTTP method and a `Idempotency-Key`. The client unpacks the `{ok, data, error, metadata}` envelope before checking the status. It passes standard 4xx rejections back as client errors. For 429s, it retries using `Retry-After` or exponential backoff. You only see a 502 for actual transport failures.

This repo just models the delivery logic and the realtime boundary. Customer auth, payment confirmation, and signed-link generation are your storefront's job.

## Wiring it up for real: Creator Storefront Live Rooms

The example above is barebones. Here is what you actually need to wire up for production. These details apply specifically to Creator Storefront Live Rooms.

**Account & key**

**Creator Storefront Live Rooms:** Grab a key from the [Infrai console](https://infrai.cc). That single key and wallet covers every capability. You can call it from any language over plain HTTP. Check the docs for top-ups, autorecharge, and usage tracking: https://docs.infrai.cc.

**Creator Storefront Live Rooms: Realtime**
- **Creator Storefront Live Rooms:** Always mint **short-lived client tokens server-side** (`POST /v1/realtime/token/issue`). Never expose your project key to the browser.