import asyncio
import sys
from pathlib import Path
from runpy import run_path


def test_script_creates_room_before_publish(monkeypatch, capsys):
    calls = []

    class FakeClient:
        async def create_channel(self, channel, request_id):
            calls.append(("create", channel, request_id))
            return {}

        async def publish(self, channel, event, data, account_id, request_id):
            calls.append(("publish", channel, event))
            return {}

        async def close(self):
            pass

    script = run_path(str(Path(__file__).resolve().parents[1] / "scripts/publish_paid_order.py"))
    monkeypatch.setitem(script["main"].__globals__, "RealtimeClient", FakeClient)
    monkeypatch.setattr(sys, "argv", ["publish_paid_order.py", "--creator", "maker-7", "--subscriber", "buyer-12", "--order", "order-101", "--asset", "pattern-pack", "--download-url", "https://store.example/download/order-101"])

    asyncio.run(script["main"]())

    assert calls == [
        ("create", "creator:maker-7", "room:maker-7"),
        ("publish", "creator:maker-7", "asset.ready"),
    ]
    assert '"published": true' in capsys.readouterr().out
