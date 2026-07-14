"""Local enterprise-demo gateway for the two upgraded AI projects.

Standard-library only. It uses synthetic order data and public-source knowledge
metadata; it never connects to Xiaomi or university internal systems.
"""

from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import uuid
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


class DemoStore:
    def __init__(self, db_path: str):
        self.db_path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self) -> None:
        self.conn.executescript(
            """
            PRAGMA journal_mode=WAL;
            CREATE TABLE IF NOT EXISTS orders (
                order_id TEXT PRIMARY KEY,
                product_model TEXT NOT NULL,
                purchase_date TEXT NOT NULL,
                order_status TEXT NOT NULL,
                warranty_status TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS review_drafts (
                draft_id TEXT PRIMARY KEY,
                ticket_id TEXT NOT NULL,
                action TEXT NOT NULL,
                status TEXT NOT NULL,
                idempotency_key TEXT NOT NULL UNIQUE,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS knowledge_chunks (
                chunk_id TEXT PRIMARY KEY,
                tenant_id TEXT NOT NULL,
                title TEXT NOT NULL,
                text TEXT NOT NULL,
                source_url TEXT NOT NULL,
                status TEXT NOT NULL,
                effective_from TEXT,
                effective_to TEXT
            );
            CREATE TABLE IF NOT EXISTS audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                actor TEXT NOT NULL,
                role TEXT NOT NULL,
                tenant_id TEXT,
                action TEXT NOT NULL,
                resource TEXT NOT NULL,
                result TEXT NOT NULL,
                trace_id TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS feedback (
                feedback_id TEXT PRIMARY KEY,
                trace_id TEXT NOT NULL,
                tenant_id TEXT NOT NULL,
                label TEXT NOT NULL,
                comment TEXT,
                created_at TEXT NOT NULL
            );
            """
        )
        self.conn.execute(
            "INSERT OR IGNORE INTO orders VALUES (?, ?, ?, ?, ?)",
            ("SYNTH-XM-001", "Xiaomi 15", "2026-06-01", "paid", "in_warranty"),
        )
        seeds = [
            (
                "xm-charge-001",
                "xiaomi_public",
                "无法充电官方帮助",
                "小米官方帮助建议检查充电器、数据线和接口状态；出现异常发热时停止充电并联系授权维修中心。",
                "https://www.mi.com/service/support/charge",
            ),
            (
                "xm-policy-001",
                "xiaomi_public",
                "小米售后政策摘要",
                "通用售后政策仅作参考，具体退换货和保修期限应以对应产品品类的最新官方政策为准。",
                "https://www.mi.com/c/service/exchange",
            ),
            (
                "lab-ccnu-001",
                "ccnu_edu_college_demo",
                "实验室安全准入",
                "公开制度要求进入实验室的人员完成安全培训、考试和承诺等准入流程，具体规则适用于华中师范大学教育学院公开制度范围。",
                "https://edu.ccnu.edu.cn/info/1389/9611.htm",
            ),
            (
                "lab-seu-001",
                "seu_materials_lab_demo",
                "实验室预约与开放",
                "公开文件要求繁忙设备提前预约，具体开放时间和借用手续适用于来源文件对应实验室。",
                "https://atc.seu.edu.cn/_upload/article/82/ca/07fe4eea44bca54b7968c5cb13b1/0d841cc8-03f9-4b8d-ba88-2b65a75ae320.pdf",
            ),
        ]
        for chunk_id, tenant_id, title, text, source_url in seeds:
            self.conn.execute(
                """INSERT OR IGNORE INTO knowledge_chunks
                (chunk_id, tenant_id, title, text, source_url, status, effective_from, effective_to)
                VALUES (?, ?, ?, ?, ?, 'approved', '2026-01-01', NULL)""",
                (chunk_id, tenant_id, title, text, source_url),
            )
        self.conn.commit()

    def audit(self, actor: str, role: str, tenant_id: str | None, action: str,
              resource: str, result: str, trace_id: str) -> None:
        self.conn.execute(
            """INSERT INTO audit_logs
            (actor, role, tenant_id, action, resource, result, trace_id, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (actor, role, tenant_id, action, resource, result, trace_id, now()),
        )
        self.conn.commit()

    def get_order(self, order_id: str) -> dict[str, Any] | None:
        row = self.conn.execute("SELECT * FROM orders WHERE order_id = ?", (order_id,)).fetchone()
        return dict(row) if row else None

    def create_review_draft(self, ticket_id: str, action: str, idempotency_key: str) -> tuple[dict[str, Any], bool]:
        existing = self.conn.execute(
            "SELECT * FROM review_drafts WHERE idempotency_key = ?", (idempotency_key,)
        ).fetchone()
        if existing:
            return dict(existing), False
        draft = {
            "draft_id": f"draft-{uuid.uuid4().hex[:12]}",
            "ticket_id": ticket_id,
            "action": action,
            "status": "pending_human_review",
            "idempotency_key": idempotency_key,
            "created_at": now(),
        }
        self.conn.execute(
            "INSERT INTO review_drafts VALUES (?, ?, ?, ?, ?, ?)", tuple(draft.values())
        )
        self.conn.commit()
        return draft, True

    def search(self, tenant_id: str, query: str) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            "SELECT * FROM knowledge_chunks WHERE tenant_id = ? AND status = 'approved'",
            (tenant_id,),
        ).fetchall()
        terms = [x for x in query.lower().split() if x]
        result = []
        for row in rows:
            item = dict(row)
            haystack = f"{item['title']} {item['text']}".lower()
            score = sum(haystack.count(term) for term in terms)
            if score:
                item["score"] = min(1.0, 0.5 + 0.1 * score)
                result.append(item)
        return sorted(result, key=lambda x: x["score"], reverse=True)[:5]

    def add_feedback(self, trace_id: str, tenant_id: str, label: str, comment: str | None) -> dict[str, Any]:
        feedback = {
            "feedback_id": f"fb-{uuid.uuid4().hex[:12]}",
            "trace_id": trace_id,
            "tenant_id": tenant_id,
            "label": label,
            "comment": comment,
            "created_at": now(),
        }
        self.conn.execute(
            "INSERT INTO feedback VALUES (?, ?, ?, ?, ?, ?)", tuple(feedback.values())
        )
        self.conn.commit()
        return feedback

    def recent_audit(self) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            "SELECT * FROM audit_logs ORDER BY id DESC LIMIT 50"
        ).fetchall()
        return [dict(row) for row in rows]


def json_body(handler: BaseHTTPRequestHandler) -> dict[str, Any]:
    length = int(handler.headers.get("Content-Length", "0"))
    raw = handler.rfile.read(length) if length else b"{}"
    return json.loads(raw.decode("utf-8"))


class Handler(BaseHTTPRequestHandler):
    store: DemoStore

    def _send(self, status: int, payload: dict[str, Any]) -> None:
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _context(self) -> tuple[str, str, str, str]:
        actor = self.headers.get("X-Actor", "demo-user")
        role = self.headers.get("X-Role", "agent")
        tenant_id = self.headers.get("X-Tenant-ID", "")
        trace_id = self.headers.get("X-Trace-ID", f"trace-{uuid.uuid4().hex[:12]}")
        return actor, role, tenant_id, trace_id

    def _deny(self, actor: str, role: str, tenant_id: str, action: str,
              resource: str, trace_id: str, message: str) -> None:
        self.store.audit(actor, role, tenant_id, action, resource, "denied", trace_id)
        self._send(403, {"error": message, "trace_id": trace_id})

    def do_GET(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        actor, role, tenant_id, trace_id = self._context()
        if path == "/health":
            self._send(200, {"status": "ok", "service": "enterprise-demo-gateway"})
            return
        if path.startswith("/api/v1/xiaomi/orders/"):
            if role not in {"agent", "reviewer", "admin"}:
                self._deny(actor, role, tenant_id, "read_order", path, trace_id, "role_not_allowed")
                return
            order_id = path.rsplit("/", 1)[-1]
            order = self.store.get_order(order_id)
            self.store.audit(actor, role, "xiaomi_public", "read_order", order_id,
                             "found" if order else "not_found", trace_id)
            if not order:
                self._send(404, {"error": "order_not_found", "trace_id": trace_id})
            else:
                self._send(200, {"data": order, "trace_id": trace_id})
            return
        if path == "/api/v1/audit/logs":
            if role != "admin":
                self._deny(actor, role, tenant_id, "read_audit", path, trace_id, "admin_only")
                return
            self._send(200, {"data": self.store.recent_audit(), "trace_id": trace_id})
            return
        self._send(404, {"error": "not_found", "trace_id": trace_id})

    def do_POST(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        actor, role, tenant_id, trace_id = self._context()
        try:
            payload = json_body(self)
        except (ValueError, UnicodeDecodeError):
            self._send(400, {"error": "invalid_json", "trace_id": trace_id})
            return

        if path == "/api/v1/xiaomi/review-drafts":
            if role not in {"reviewer", "admin"}:
                self._deny(actor, role, tenant_id, "create_review_draft", path, trace_id, "reviewer_only")
                return
            required = {"ticket_id", "action", "idempotency_key"}
            if not required.issubset(payload):
                self._send(400, {"error": "missing_required_fields", "fields": sorted(required - set(payload)), "trace_id": trace_id})
                return
            draft, created = self.store.create_review_draft(
                str(payload["ticket_id"]), str(payload["action"]), str(payload["idempotency_key"])
            )
            audit_result = "created" if created else "idempotent_replay"
            self.store.audit(actor, role, "xiaomi_public", "create_review_draft", draft["ticket_id"], audit_result, trace_id)
            self._send(201 if created else 200, {"data": draft, "idempotent_replay": not created, "trace_id": trace_id})
            return

        if path == "/api/v1/lab/knowledge/search":
            requested_tenant = str(payload.get("tenant_id", tenant_id))
            query = str(payload.get("query", "")).strip()
            if not requested_tenant or not query:
                self._send(400, {"error": "tenant_id_and_query_required", "trace_id": trace_id})
                return
            if tenant_id and tenant_id != requested_tenant:
                self._deny(actor, role, tenant_id, "search_knowledge", requested_tenant, trace_id, "tenant_mismatch")
                return
            results = self.store.search(requested_tenant, query)
            self.store.audit(actor, role, requested_tenant, "search_knowledge", requested_tenant, "ok", trace_id)
            self._send(200, {"data": results, "trace_id": trace_id})
            return

        if path == "/api/v1/lab/feedback":
            requested_tenant = str(payload.get("tenant_id", tenant_id))
            if not requested_tenant or not payload.get("trace_id") or not payload.get("label"):
                self._send(400, {"error": "tenant_id_trace_id_label_required", "trace_id": trace_id})
                return
            if tenant_id and tenant_id != requested_tenant:
                self._deny(actor, role, tenant_id, "write_feedback", requested_tenant, trace_id, "tenant_mismatch")
                return
            feedback = self.store.add_feedback(
                str(payload["trace_id"]), requested_tenant, str(payload["label"]), payload.get("comment")
            )
            self.store.audit(actor, role, requested_tenant, "write_feedback", feedback["feedback_id"], "accepted", trace_id)
            self._send(200, {"data": feedback, "trace_id": trace_id})
            return

        self._send(404, {"error": "not_found", "trace_id": trace_id})

    def log_message(self, format: str, *args: Any) -> None:
        return


def run() -> None:
    default_db = Path(__file__).resolve().parents[2] / "work" / "enterprise_demo" / "enterprise_demo.db"
    db_path = os.environ.get("ENTERPRISE_DEMO_DB", str(default_db))
    store = DemoStore(db_path)
    Handler.store = store
    server = ThreadingHTTPServer(("127.0.0.1", int(os.environ.get("PORT", "8787"))), Handler)
    print(f"enterprise-demo-gateway listening on http://127.0.0.1:{server.server_port}")
    print(f"sqlite database: {db_path}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        store.conn.close()


if __name__ == "__main__":
    run()
