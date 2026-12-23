# Live rooms for a creator storefront

```bash
export INFRAI_API_KEY="your-key"
python -m uvicorn storefront_chat.storefront_routes:app --app-dir src --reload
```

This small FastAPI service gives a creator shop one live channel for subscriber updates, content-processing progress, and paid digital-asset delivery. One Infrai key covers every capability, so the storefront can add realtime delivery without introducing another credential into checkout operations. The browser receives a short-lived subscriber token; the server credential stays on the server.

## Walk an order through delivery

Create the creator's presence channel once:

```bash
curl -X POST http://127.0.0.1:8000/creators/rooms \
  -H 'Content-Type: application/json' \
  -d '{"creator_id":"maker-7","request_id":"room-maker-7"}'
```

Ask the backend for a subscriber session after your storefront has authenticated the customer:

```bash
curl -X POST http://127.0.0.1:8000/subscribers/session \
  -H 'Content-Type: application/json' \
  -d '{"creator_id":"maker-7","subscriber_id":"buyer-12"}'
```

When checkout marks the order paid, publish the asset event. The event data names the subscriber, order, asset, and the shop's signed download URL.

```bash
curl -X POST http://127.0.0.1:8000/orders/deliver \
  -H 'Content-Type: application/json' \
  -d '{"creator_id":"maker-7","subscriber_id":"buyer-12","order_id":"order-101","asset_id":"pattern-pack","download_url":"https://store.example/download/order-101","payment_status":"paid","request_id":"checkout-order-101"}'
```

Expected response:

```json
{"published":true,"order_id":"order-101","event":"asset.ready"}
```

The practical gotcha is the checkout boundary: never publish a download event from an unconfirmed cart. `CreatorRoomService.deliver_asset` makes that decision before any realtime call. A pending or refunded order receives a local `409`; a paid order publishes exactly once under its stable request ID.

Creators can send processing stages through `POST /assets/processing`, while support tooling can inspect the room through `GET /creators/{creator_id}/presence`.

## Run the paid-order script

The script exercises the same service method without running FastAPI:

```bash
python scripts/publish_paid_order.py \
  --creator maker-7 \
  --subscriber buyer-12 \
  --order order-101 \
  --asset pattern-pack \
  --download-url https://store.example/download/order-101
```

It prints the successful publish result shown above. Use a download URL issued by your own storefront; access policy and expiry remain owned by the commerce application.

## Check the checkout rule

Install the project and its test extra, then run the focused test suite:

```bash
python -m pip install -e '.[test]'
python -m pytest
```

The deterministic input is an order with `payment_status="pending"`. The expected result is `published: false`, with no call recorded by the realtime adapter. The companion paid-order case verifies the `asset.ready` event and its intended subscriber.

## Request behavior

Every Infrai write uses an explicit HTTP method and an `Idempotency-Key`. The client decodes the `{ok, data, error, metadata}` envelope before interpreting status, passes ordinary 4xx rejections back as client responses, and retries 429 responses with `Retry-After` or exponential delay. The service returns a 502 only for transport-level failures.

The repository models the delivery decision and realtime boundary. Customer authentication, payment confirmation, and signed-link generation belong to the surrounding storefront.

## Wiring it up for real: Creator Storefront Live Rooms

The example above is intentionally minimal. A few things to wire up for real use: The details below apply to Creator Storefront Live Rooms.

**Account & key**

**Creator Storefront Live Rooms:** Sign in once at the [Infrai console](https://infrai.cc) for a key; the same key and wallet span every capability, from any language over HTTP. Top-ups, autorecharge and usage live in the docs: https://docs.infrai.cc.

**Creator Storefront Live Rooms: Realtime**
- **Creator Storefront Live Rooms:** Mint **short-lived client tokens server-side** (`POST /v1/realtime/token/issue`); never ship your project key to the browser.
