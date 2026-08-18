"""JSON API and static host for the web console.

Consumers get a *read* interface. Writes go through the change-request workflow,
because the value of mastering this data disappears the moment a downstream
system can quietly disagree with it. The one exception is the change-request
workflow itself, which the console can drive because that is the governed path.

    GET  /                              the console
    GET  /api/health
    GET  /api/overview                  dashboard totals, areas, activity
    GET  /api/model                     model summary and standards register
    GET  /api/model/{entity}            one entity's declaration
    GET  /api/entities/{entity}         records; q, sort, dir, limit, offset,
                                        business_date, system_time
    GET  /api/entities/{entity}/{id}    record, versions, findings, references
    GET  /api/search?q=
    GET  /api/quality                   scorecard and findings
    GET  /api/glossary
    GET  /api/change-requests
    GET  /api/audit?limit=
    GET  /api/publications/{entity}     hashed snapshot
    POST /api/change-requests           open a request
    POST /api/change-requests/{id}/decision
"""

from __future__ import annotations

import json
import mimetypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

from . import model as model_mod, store, view

WEB_ROOT = Path(__file__).resolve().parents[2] / "web"
MAX_BODY_BYTES = 64 * 1024


class ApiError(Exception):
    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.status = status


def _entity_payload(model, entity):
    return {
        "name": entity.name,
        "label": entity.label,
        "definition": entity.definition,
        "entity_class": entity.entity_class,
        "change_control": entity.change_control,
        "subject_area": entity.subject_area,
        "standard": entity.standard,
        "natural_key": list(entity.natural_key),
        "table": entity.table,
        "columns": view.columns(model, entity),
        "quality_rules": [
            {"id": r.id, "severity": r.severity, "assertion": r.expression,
             "rationale": r.definition}
            for r in entity.quality_rules
        ],
    }


class Handler(BaseHTTPRequestHandler):
    server_version = "AirportMDM/1.0"
    protocol_version = "HTTP/1.1"
    model: model_mod.CanonicalModel
    db_path: str

    def log_message(self, fmt, *args):
        print(f"{self.address_string()} {fmt % args}")

    # -- plumbing --------------------------------------------------------

    def _send_json(self, payload, status: int = 200) -> None:
        body = json.dumps(payload, default=str).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _send_file(self, path: Path) -> None:
        try:
            body = path.read_bytes()
        except OSError:
            self._send_json({"error": "not found"}, 404)
            return
        mime, _ = mimetypes.guess_type(path.name)
        self.send_response(200)
        self.send_header("Content-Type", mime or "application/octet-stream")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(body)

    def _static(self, parts: list[str]) -> bool:
        """Serve the console. Unknown paths fall through to the API router."""
        if not parts:
            self._send_file(WEB_ROOT / "index.html")
            return True
        candidate = (WEB_ROOT / "/".join(parts)).resolve()
        try:
            candidate.relative_to(WEB_ROOT.resolve())
        except ValueError:  # path traversal attempt
            return False
        if candidate.is_file():
            self._send_file(candidate)
            return True
        return False

    def _read_body(self) -> dict:
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0:
            return {}
        if length > MAX_BODY_BYTES:
            raise ApiError("request body too large", 413)
        try:
            return json.loads(self.rfile.read(length).decode("utf-8"))
        except (ValueError, UnicodeDecodeError) as exc:
            raise ApiError(f"malformed JSON body: {exc}") from exc

    # -- entry points ----------------------------------------------------

    def do_GET(self) -> None:  # noqa: N802 - http.server naming
        url = urlparse(self.path)
        parts = [unquote(p) for p in url.path.strip("/").split("/") if p]
        query = {k: v[0] for k, v in parse_qs(url.query).items()}
        if parts and parts[0] == "api":
            self._dispatch(lambda conn: self._route_api(parts[1:], query, conn))
            return
        if not self._static(parts):
            self._send_json({"error": f"no route for /{'/'.join(parts)}"}, 404)

    def do_POST(self) -> None:  # noqa: N802
        url = urlparse(self.path)
        parts = [unquote(p) for p in url.path.strip("/").split("/") if p]
        if not parts or parts[0] != "api":
            self._send_json({"error": "not found"}, 404)
            return
        self._dispatch(lambda conn: self._route_post(parts[1:], conn))

    def _dispatch(self, work) -> None:
        conn = store.connect(self.db_path)
        try:
            work(conn)
        except ApiError as exc:
            self._send_json({"error": str(exc)}, exc.status)
        except model_mod.ModelError as exc:
            self._send_json({"error": str(exc)}, 404)
        except store.StoreError as exc:
            self._send_json({"error": str(exc)}, 409)
        except Exception as exc:  # surfaced rather than swallowed
            self._send_json({"error": f"{type(exc).__name__}: {exc}"}, 500)
        finally:
            conn.close()

    # -- routes ----------------------------------------------------------

    def _route_api(self, parts, query, conn) -> None:
        model = self.model
        head = parts[0] if parts else "health"

        if head == "health":
            self._send_json({
                "status": "ok",
                "model": model.meta["model_name"],
                "model_version": model.meta["model_version"],
                "entities": len(list(model)),
            })

        elif head == "overview":
            self._send_json(view.overview(conn, model))

        elif head == "model":
            if len(parts) == 1:
                self._send_json({
                    "name": model.meta["model_name"],
                    "version": model.meta["model_version"],
                    "owner": model.meta["owner"],
                    "description": model.meta["description"],
                    "subject_areas": model.subject_areas,
                    "lifecycle_states": model.meta["lifecycle_states"],
                    "change_control_levels": model.meta["change_control_levels"],
                    "severity_levels": model.meta["severity_levels"],
                    "standards": model.meta["standards_register"],
                    "entities": [
                        {"name": e.name, "label": e.label,
                         "subject_area": e.subject_area,
                         "entity_class": e.entity_class,
                         "change_control": e.change_control,
                         "standard": e.standard,
                         "definition": e.definition}
                        for e in sorted(model, key=lambda e: e.label)
                    ],
                })
            else:
                self._send_json(_entity_payload(model, model[parts[1]]))

        elif head == "entities" and len(parts) >= 2:
            entity_name = parts[1]
            model[entity_name]  # raises ModelError -> 404 for an unknown entity
            if len(parts) == 2:
                self._send_json(view.listing(
                    conn, model, entity_name,
                    business_date=query.get("business_date") or None,
                    system_time=query.get("system_time") or None,
                    query=query.get("q", ""),
                    sort=query.get("sort") or None,
                    direction=query.get("dir", "asc"),
                    limit=_int(query.get("limit"), 50, 1, 500),
                    offset=_int(query.get("offset"), 0, 0, 1_000_000),
                ))
            else:
                payload = view.detail(conn, model, entity_name, parts[2])
                if payload is None:
                    self._send_json({"error": "record not found"}, 404)
                else:
                    self._send_json(payload)

        elif head == "search":
            self._send_json({
                "query": query.get("q", ""),
                "results": view.search(conn, model, query.get("q", ""),
                                       _int(query.get("limit"), 30, 1, 100)),
            })

        elif head == "quality":
            self._send_json(view.quality_report(conn, model))

        elif head == "glossary":
            self._send_json({"terms": view.glossary(model)})

        elif head == "change-requests":
            self._send_json({"change_requests": [
                dict(r) for r in conn.execute(
                    "SELECT * FROM mdm_change_request ORDER BY requested_at DESC")
            ]})

        elif head == "audit":
            limit = _int(query.get("limit"), 100, 1, 1000)
            self._send_json({"events": [
                dict(r) for r in conn.execute(
                    "SELECT occurred_at, actor, action, entity_name, mdm_id,"
                    " version_no, change_request FROM mdm_audit"
                    " ORDER BY audit_id DESC LIMIT ?", (limit,))
            ]})

        elif head == "publications" and len(parts) == 2:
            result = store.publish(conn, model, parts[1],
                                   query.get("business_date") or None, "console")
            conn.commit()
            view.invalidate()
            self._send_json(result)

        else:
            self._send_json({"error": f"no route for /api/{'/'.join(parts)}"}, 404)

    def _route_post(self, parts, conn) -> None:
        body = self._read_body()

        if parts == ["change-requests"]:
            required = ("cr_id", "title", "entity_name", "rationale", "requested_by")
            missing = [f for f in required if not str(body.get(f, "")).strip()]
            if missing:
                raise ApiError(f"missing required fields: {', '.join(missing)}")
            if body["entity_name"] != "*" and body["entity_name"] not in self.model:
                raise ApiError(f"unknown entity {body['entity_name']!r}", 404)
            store.open_change_request(
                conn, body["cr_id"].strip(), body["title"].strip(),
                body["entity_name"], body["rationale"].strip(),
                body["requested_by"].strip(),
            )
            conn.commit()
            view.invalidate()
            self._send_json({"cr_id": body["cr_id"].strip(), "state": "SUBMITTED"}, 201)

        elif len(parts) == 3 and parts[0] == "change-requests" \
                and parts[2] == "decision":
            decision = str(body.get("decision", "")).upper()
            if decision not in ("APPROVE", "REJECT"):
                raise ApiError("decision must be APPROVE or REJECT")
            if not str(body.get("decided_by", "")).strip():
                raise ApiError("decided_by is required")
            store.decide_change_request(
                conn, parts[1], decision == "APPROVE",
                body["decided_by"].strip(), str(body.get("note", "")).strip(),
            )
            conn.commit()
            view.invalidate()
            self._send_json({
                "cr_id": parts[1],
                "state": "APPROVED" if decision == "APPROVE" else "REJECTED",
            })

        else:
            self._send_json({"error": f"no route for /api/{'/'.join(parts)}"}, 404)


def _int(raw, default: int, low: int, high: int) -> int:
    try:
        return max(low, min(high, int(raw)))
    except (TypeError, ValueError):
        return default


def serve(db_path: str, model_dir: str, host: str = "127.0.0.1",
          port: int = 8080) -> None:
    Handler.model = model_mod.load(model_dir)
    Handler.db_path = db_path
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"Airport MDM console   http://{host}:{port}")
    print(f"  database {db_path}")
    print(f"  JSON API http://{host}:{port}/api/model")
    print("  Ctrl-C to stop")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nstopped")
    finally:
        server.server_close()
