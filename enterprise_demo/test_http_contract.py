import json
import threading
import unittest
from http.client import HTTPConnection
from pathlib import Path
from tempfile import TemporaryDirectory
from http.server import ThreadingHTTPServer

from app import DemoStore, Handler
from resilience import RetryPolicy, call_with_retry, degraded_result


class HttpContractTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        Handler.store = DemoStore(str(Path(self.tmp.name) / "contract.db"))
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.host, self.port = self.server.server_address

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        Handler.store.conn.close()
        self.tmp.cleanup()

    def request(self, method, path, body=None, headers=None):
        conn = HTTPConnection(self.host, self.port, timeout=2)
        payload = json.dumps(body, ensure_ascii=False) if body is not None else None
        request_headers = {"X-Trace-ID": "contract-trace", **(headers or {})}
        if payload is not None:
            request_headers["Content-Type"] = "application/json"
        conn.request(method, path, body=payload.encode("utf-8") if payload is not None else None, headers=request_headers)
        response = conn.getresponse()
        data = response.read().decode("utf-8")
        conn.close()
        return response.status, json.loads(data)

    def test_health_order_and_not_found(self):
        status, body = self.request("GET", "/health")
        self.assertEqual(status, 200)
        self.assertEqual(body["status"], "ok")
        status, body = self.request("GET", "/api/v1/xiaomi/orders/SYNTH-XM-001", headers={"X-Role": "agent"})
        self.assertEqual(status, 200)
        self.assertTrue(body["data"]["order_id"].startswith("SYNTH-"))
        status, body = self.request("GET", "/api/v1/xiaomi/orders/NO-SUCH", headers={"X-Role": "agent"})
        self.assertEqual(status, 404)
        self.assertEqual(body["error"], "order_not_found")

    def test_permission_duplicate_and_tenant_isolation(self):
        status, _ = self.request("POST", "/api/v1/xiaomi/review-drafts", {"ticket_id": "T-1", "action": "refund", "idempotency_key": "k-1"}, {"X-Role": "agent"})
        self.assertEqual(status, 403)
        body = {"ticket_id": "T-1", "action": "refund", "idempotency_key": "k-1"}
        status, first = self.request("POST", "/api/v1/xiaomi/review-drafts", body, {"X-Role": "reviewer"})
        self.assertEqual(status, 201)
        self.assertFalse(first["idempotent_replay"])
        status, second = self.request("POST", "/api/v1/xiaomi/review-drafts", body, {"X-Role": "reviewer"})
        self.assertEqual(status, 200)
        self.assertTrue(second["idempotent_replay"])
        self.assertEqual(first["data"]["draft_id"], second["data"]["draft_id"])
        search = {"tenant_id": "ccnu_edu_college_demo", "query": "安全准入"}
        status, _ = self.request("POST", "/api/v1/lab/knowledge/search", search, {"X-Role": "agent", "X-Tenant-ID": "seu_materials_lab_demo"})
        self.assertEqual(status, 403)

    def test_validation_and_audit_permission(self):
        status, body = self.request("POST", "/api/v1/lab/knowledge/search", {"query": "x"}, {"X-Role": "agent"})
        self.assertEqual(status, 400)
        self.assertIn("required", body["error"])
        status, _ = self.request("GET", "/api/v1/audit/logs", headers={"X-Role": "agent"})
        self.assertEqual(status, 403)
        status, body = self.request("GET", "/api/v1/audit/logs", headers={"X-Role": "admin"})
        self.assertEqual(status, 200)
        self.assertGreaterEqual(len(body["data"]), 1)


class ResiliencePolicyTests(unittest.TestCase):
    def test_read_retry_and_write_no_blind_retry(self):
        calls = {"n": 0}

        def flaky_read():
            calls["n"] += 1
            if calls["n"] < 3:
                raise TimeoutError("synthetic timeout")
            return "ok"

        result, attempts = call_with_retry(flaky_read, RetryPolicy(max_attempts=3, retryable=True))
        self.assertEqual((result, attempts), ("ok", 3))

        writes = {"n": 0}

        def failing_write():
            writes["n"] += 1
            raise TimeoutError("synthetic write timeout")

        with self.assertRaises(TimeoutError):
            call_with_retry(failing_write, RetryPolicy(max_attempts=3, retryable=False))
        self.assertEqual(writes["n"], 1)

    def test_degrade_is_explainable(self):
        result = degraded_result("trace-degraded", "upstream_timeout")
        self.assertTrue(result["degraded"])
        self.assertTrue(result["human_required"])
        self.assertEqual(result["trace_id"], "trace-degraded")


if __name__ == "__main__":
    unittest.main()
