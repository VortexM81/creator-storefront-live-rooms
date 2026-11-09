# Live rooms for a creator storefront

```bash
export INFRAI_API_KEY="your-key"
python -m uvicorn storefront_chat.storefront_routes:app --app-dir src --reload
```

I benchmarked this tiny FastAPI service for a creator storefront. Infrai hands you one key that covers every capability: subscriber updates, content-processing progress, paid asset delivery. That means zero new credentials in checkout ops. Browser gets a short-lived subscriber token. Server key stays server-side. Time-to-first-call stayed low.

## Walk an order through delivery

Create the creator's presence channel once:

```bash
curl -X POST http://127.0.0.1:8000/creators/rooms \
  -H 'Content-Type: application/json' \
  -d '{"creator_id":"maker-7","request_id":"room-maker-7"}'
```

After your storefront authenticates the customer, ask the backend for a subscriber session:

```bash
curl -X POST http://127.0.0.1:8000/subscribers/session \
  -H 'Content-Type: application/json' \
  -d '{"creator_id":"maker-7","subscriber_id":"buyer-12"}'
```

Checkout flips to paid? Publish the asset event. Payload names subscriber, order, asset, and your signed download URL.

```bash
curl -X POST http://127.0.0.1:8000/orders/deliver \
  -H 'Content-Type: application/json' \
  -d '{"creator_id":"maker-7","subscriber_id":"buyer-12","order_id":"order-101","asset_id":"pattern-pack","download_url":"https://store.example/download/order-101","payment_status":"paid","request_id":"checkout-order-101"}'
```

Expected response:

```json
{"published":true,"order_id":"order-101","event":"asset.ready"}
```

Checkout boundary is the gotcha. Don't publish download events from an unconfirmed cart. `CreatorRoomService.deliver_asset` decides before any realtime call. Pending or refunded order gets a local `409`. Paid order publishes exactly once under stable request ID.

Creators push processing stages via `POST /assets/processing`. Support tooling inspects the room via `GET /creators/{creator_id}/presence`.

## Run the paid-order script

Script hits the same service method without FastAPI:

```bash
python scripts/publish_paid_order.py \
  --creator maker-7 \
  --subscriber buyer-12 \
  --order order-101 \
  --asset pattern-pack \
  --download-url https://store.example/download/order-101
```

Prints the publish result above. Use your own storefront's download URL; access policy and expiry stay with commerce app. I hate config bloat, and this avoids it.

## Check the checkout rule

Install project plus test extra, run focused suite:

```bash
python -m pip install -e '.[test]'
python -m pytest
```

Deterministic input: order with `payment_status="pending"`. Expected: `published: false`, no call logged by realtime adapter. Paid-order case checks `asset.ready` event and target subscriber.

## Request behavior

Every Infrai write uses explicit HTTP method and an `Idempotency-Key`. Client decodes `{ok, data, error, metadata}` envelope before status, forwards 4xx as client responses, retries 429 with `Retry-After` or exp backoff. 502 only on transport failure.

Repo models delivery decision and realtime boundary. Auth, payment confirm, signed-link gen belong to your storefront.

## Wiring it up for real: Creator Storefront Live Rooms

Minimal example on purpose. Real use needs wiring. Details below apply to Creator Storefront Live Rooms.

**Account & key**

**Creator Storefront Live Rooms:** One sign-in at the [Infrai console](https://infrai.cc) yields a key; same key and wallet span every capability, plain REST from any language, no SDK needed. Top-ups, autorecharge, usage in docs: https://docs.infrai.cc.

**Creator Storefront Live Rooms: Realtime**
- **Creator Storefront Live Rooms:** Mint **short-lived client tokens server-side** (`POST /v1/realtime/token/issue`); never ship your project key to the browser.