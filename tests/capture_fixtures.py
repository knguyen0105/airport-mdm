#!/usr/bin/env python3
"""Capture real API payloads for the console rendering tests.

The console tests assert against responses this server actually produced, so a
change to a payload shape breaks a test rather than silently breaking the UI.
Re-run this after changing anything in ``src/mdm/view.py`` or ``src/mdm/api.py``:

    python3 tests/capture_fixtures.py
"""

from __future__ import annotations

import json
import sys
import tempfile
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mdm import api, loader, model as model_mod, store  # noqa: E402

STAND_QUERY = "/entities/aircraft_stand?limit=5&sort=designator&dir=asc"


def main() -> int:
    model = model_mod.load(ROOT / "model")
    with tempfile.TemporaryDirectory() as tmp:
        db_path = str(Path(tmp) / "fixtures.db")
        conn = store.connect(db_path)
        store.init_schema(conn, model)
        loader.load_all(conn, model, ROOT / "seed", valid_from="2026-05-14")
        conn.close()

        api.Handler.model = model
        api.Handler.db_path = db_path
        api.Handler.log_message = lambda *args, **kwargs: None
        server = ThreadingHTTPServer(("127.0.0.1", 0), api.Handler)
        base = f"http://127.0.0.1:{server.server_address[1]}/api"
        threading.Thread(target=server.serve_forever, daemon=True).start()

        def get(path: str):
            with urlopen(base + path, timeout=60) as response:
                return json.loads(response.read())

        try:
            stands = get(STAND_QUERY)
            stand_id = stands["records"][0]["mdm_id"]
            fixtures = {
                "/model": get("/model"),
                "/overview": get("/overview"),
                STAND_QUERY: stands,
                f"/entities/aircraft_stand/{stand_id}":
                    get(f"/entities/aircraft_stand/{stand_id}"),
                "/quality": get("/quality"),
                "/glossary": get("/glossary"),
                "/change-requests": get("/change-requests"),
                "/audit?limit=300": get("/audit?limit=300"),
                "/search?q=C51": get("/search?q=C51"),
            }
        finally:
            server.shutdown()
            server.server_close()

    out = ROOT / "tests" / "fixtures" / "api.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(fixtures, indent=1, sort_keys=True), encoding="utf-8")
    print(f"wrote {out.relative_to(ROOT)} — {len(fixtures)} routes, "
          f"{out.stat().st_size // 1024} KB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
