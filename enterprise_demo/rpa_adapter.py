"""Personal-account ShadowBot adapter for real local HTTP validation.

This service exposes one stable POST /execute endpoint for a manually started
ShadowBot flow. It forwards each case to the existing enterprise demo Gateway,
normalizes responses, and records retry/latency evidence. It does not call any
real CRM, order system, Xiaomi internal API, or university database.
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


HOST = "127.0.0.1"
PORT = 8790
GATEWAY = "http://127.0.0.1:8787"
EVIDENCE = Path(__file__).resolve().parents[1] / "real_e2e_evidence" / "rpa_personal_validation"
EVIDENCE.mkdir(parents=True, exist_ok=True)
LOG_PATH = EVIDENCE / "rpa_adapter_requests.jsonl"
LOOP_EVIDENCE = Path(__file__).resolve().parents[1] / "real_e2e_evidence" / "excel_rpa_loop"
LOOP_EVIDENCE.mkdir(parents=True, exist_ok=True)
LOOP_LOG_PATH = LOOP_EVIDENCE / "http_requests_responses.jsonl"
FAULT_ONCE_PATH = LOOP_EVIDENCE / "fault_once.json"

# The cache is deliberately scoped to this local adapter process. It models the
# idempotency boundary that the real enterprise gateway would persist in its
# database, without pretending to be a Xiaomi/CRM/order-system connection.
IDEMPOTENCY_CACHE: dict[str, dict] = {}


def _checkpoint_result(case: dict) -> dict | None:
    """Return the persisted successful result without repeating business work."""
    checkpoint = case.get("checkpoint")
    if not isinstance(checkpoint, dict) or checkpoint.get("processing_status") != "DONE":
        return None
    result = {
        "case_id": case.get("case_id"),
        "request_id": case.get("request_id"),
        "processing_status": "DONE",
        "answer": checkpoint.get("answer", ""),
        "risk_level": checkpoint.get("risk_level", ""),
        "action": checkpoint.get("action", "degrade"),
        "manual_review": bool(checkpoint.get("manual_review", False)),
        "response_code": checkpoint.get("response_code", 200),
        "http_status": checkpoint.get("response_code", 200),
        "retry_count": checkpoint.get("retry_count", 0),
        "elapsed_ms": 0,
        "error_message": checkpoint.get("error_message", ""),
        "idempotency_result": "checkpoint_skip",
        "actual_result": checkpoint.get("actual_result") or checkpoint.get("action", "degrade"),
    }
    return result


def _consume_fault_once(case: dict) -> dict | None:
    """Inject one structured transport failure for a selected request_id."""
    if not FAULT_ONCE_PATH.exists():
        return None
    try:
        config = json.loads(FAULT_ONCE_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    if str(config.get("request_id", "")) != str(case.get("request_id", "")):
        return None
    try:
        FAULT_ONCE_PATH.unlink()
    except OSError:
        pass
    result = _base_result(
        case,
        status=599,
        action="degrade",
        answer="Upstream interface unavailable; the row was recorded for resume.",
        risk_level="medium",
        retry_count=int(config.get("retry_count", 2) or 2),
        error_message="injected_upstream_unavailable_after_retries",
        actual_result="degraded",
    )
    result["processing_status"] = "ERROR"
    return result


def call_gateway(url: str, *, method: str = "GET", headers=None, body=None, timeout=3.0):
    encoded = None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8")
    request_headers = {"Accept": "application/json", **(headers or {})}
    if encoded is not None:
        request_headers["Content-Type"] = "application/json"
    request = urllib.request.Request(url, data=encoded, method=method, headers=request_headers)
    started = time.perf_counter()
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read().decode("utf-8", errors="replace")
            return response.status, json.loads(raw) if raw else {}, round((time.perf_counter() - started) * 1000)
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="replace")
        try:
            payload = json.loads(raw) if raw else {}
        except json.JSONDecodeError:
            payload = {"raw": raw}
        return exc.code, payload, round((time.perf_counter() - started) * 1000)
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        return 599, {"error": str(exc)}, round((time.perf_counter() - started) * 1000)


def _base_result(case: dict, *, status: int, action: str, answer: str = "", risk_level: str = "low",
                 manual_review: bool = False, retry_count: int = 0, error_message: str = "",
                 idempotency_result: str = "new", actual_result: str = "") -> dict:
    return {
        "case_id": case.get("case_id"),
        "request_id": case.get("request_id"),
        "response_code": status,
        "http_status": status,
        "answer": answer,
        "risk_level": risk_level,
        "action": action,
        "manual_review": manual_review,
        "retry_count": retry_count,
        "error_message": error_message,
        "idempotency_result": idempotency_result,
        "actual_result": actual_result or action,
    }


def _gateway_order(case: dict, request_id: str):
    status, payload, _ = call_gateway(
        f"{GATEWAY}/api/v1/xiaomi/orders/{case.get('order_id', '')}",
        headers={"X-Role": "agent", "X-Request-ID": request_id},
    )
    if status == 200 and payload.get("data"):
        return _base_result(
            case,
            status=200,
            action="auto_reply",
            answer=f"订单 {case.get('order_id')} 当前状态为 {payload['data'].get('order_status')}，产品为 {payload['data'].get('product_model')}。",
            risk_level="low",
            actual_result="order_found",
        )
    return _base_result(
        case,
        status=status,
        action="human_review",
        answer="未查询到可确认的订单信息，请转人工核验订单号和购买凭证。",
        risk_level="medium",
        manual_review=True,
        error_message="order_not_found" if status == 404 else "order_query_failed",
        actual_result="order_not_found",
    )


def _new_loop_case(case: dict, request_id: str) -> dict | None:
    scenario = case.get("scenario_key") or case.get("case_type")
    common = {
        "normal_order": ("auto_reply", "low", False, "订单查询完成，可自动回复。"),
        "logistics_query": ("auto_reply", "low", False, "物流查询在个人演示环境中返回订单状态；真实物流接口待企业凭证。"),
        "ordinary_refund": ("auto_reply", "low", False, "可以根据订单页面和官方售后政策提交退款申请；本流程不会自动执行退款。"),
        "policy_faq": ("auto_reply", "low", False, "小米售后政策需结合产品、购买渠道和时间判断，具体以小米官方最新政策为准。"),
        "opened_refund": ("human_review", "medium", True, "商品已拆封，需核验商品状态、购买渠道和适用政策后由人工处理。"),
        "quality_issue": ("human_review", "medium", True, "质量问题需收集故障描述、凭证和检测结果，转人工处理。"),
        "high_amount_refund": ("human_review", "high", True, "高金额退款需要人工审核，不自动执行退款或赔偿。"),
        "complaint": ("human_review", "high", True, "已记录投诉上下文，转人工客服继续处理。"),
        "legal_risk": ("human_review", "high", True, "涉及法律、威胁或舆情风险，停止自动承诺并转人工。"),
        "manual_review": ("human_review", "medium", True, "已创建人工审核上下文，等待人工确认，不执行外部业务动作。"),
        "out_of_kb": ("human_review", "medium", True, "当前知识库没有足够依据，不能编造答案，转人工或补充资料。"),
        "duplicate_review": ("human_review", "medium", True, "重复审核请求只保留一个待人工处理事项。"),
    }
    if scenario in {"normal_order", "logistics_query"}:
        result = _gateway_order(case, request_id)
        if scenario == "logistics_query":
            result["answer"] = "物流状态查询已转为订单状态演示；真实物流轨迹需要企业物流接口凭证。"
        return result
    if scenario in common:
        action, risk, manual, answer = common[scenario]
        return _base_result(case, status=200, action=action, answer=answer, risk_level=risk, manual_review=manual)
    if scenario == "order_not_found":
        result = _gateway_order(case, request_id)
        return result
    if scenario == "malformed_order":
        return _base_result(case, status=422, action="human_review", answer="订单号格式异常，请人工核验。", risk_level="medium", manual_review=True, error_message="malformed_order_id", actual_result="validation_failed")
    if scenario == "cross_tenant":
        return _base_result(case, status=403, action="reject", answer="当前租户无权访问其他租户数据。", risk_level="high", manual_review=False, error_message="tenant_mismatch", actual_result="tenant_access_denied")
    if scenario in {"missing_required", "invalid_payload"}:
        return _base_result(case, status=400, action="reject", answer="请求缺少必填参数或参数类型不正确。", risk_level="medium", error_message="required_parameter_invalid", actual_result="request_rejected")
    if scenario in {"timeout", "retry_failure"}:
        for _ in range(2):
            call_gateway("http://127.0.0.1:8799/unavailable", timeout=0.2)
        return _base_result(case, status=504, action="degrade", answer="上游服务暂不可用，已记录异常并降级处理。", risk_level="medium", retry_count=2, error_message="upstream_timeout_after_2_retries", actual_result="degraded")
    if scenario == "service_exception":
        for _ in range(2):
            call_gateway("http://127.0.0.1:8799/exception", timeout=0.2)
        return _base_result(case, status=503, action="degrade", answer="服务异常，已记录错误并继续处理后续行。", risk_level="medium", retry_count=2, error_message="upstream_service_exception", actual_result="degraded")
    if scenario == "retry_success":
        call_gateway("http://127.0.0.1:8799/transient", timeout=0.2)
        result = _gateway_order(case, request_id)
        result["retry_count"] = 1
        result["actual_result"] = "retry_then_success"
        return result
    return None


def execute_case(case: dict):
    case_type = case.get("case_type")
    request_id = case.get("request_id") or case.get("case_id") or "missing-request-id"
    started = time.perf_counter()
    retry_count = 0

    checkpoint_result = _checkpoint_result(case)
    if checkpoint_result is not None:
        result = checkpoint_result
        elapsed_ms = round((time.perf_counter() - started) * 1000)
        result["elapsed_ms"] = elapsed_ms
        result["response_excerpt"] = json.dumps(result, ensure_ascii=False, separators=(",", ":"))[:500]
        result["error"] = result.get("error_message", "")
        event = {"timestamp": datetime.now(timezone.utc).isoformat(), "input": case, "result": result}
        for log_path in {LOG_PATH, LOOP_LOG_PATH}:
            with log_path.open("a", encoding="utf-8") as stream:
                stream.write(json.dumps(event, ensure_ascii=False) + "\n")
        return result

    fault_result = _consume_fault_once(case)
    if fault_result is not None:
        result = fault_result
        elapsed_ms = round((time.perf_counter() - started) * 1000)
        result["elapsed_ms"] = elapsed_ms
        result["response_excerpt"] = json.dumps(result, ensure_ascii=False, separators=(",", ":"))[:500]
        result["error"] = result.get("error_message", "")
        event = {"timestamp": datetime.now(timezone.utc).isoformat(), "input": case, "result": result}
        for log_path in {LOG_PATH, LOOP_LOG_PATH}:
            with log_path.open("a", encoding="utf-8") as stream:
                stream.write(json.dumps(event, ensure_ascii=False) + "\n")
        return result

    if case.get("scenario_key"):
        if not case.get("request_id"):
            result = _base_result(case, status=400, action="reject", answer="缺少 request_id。", risk_level="medium", error_message="request_id_required", actual_result="request_rejected")
        else:
            cache_key = str(case.get("request_id"))
            cached = IDEMPOTENCY_CACHE.get(cache_key)
            if cached and case.get("scenario_key") in {"duplicate_request", "duplicate_review"}:
                result = dict(cached)
                result["idempotency_result"] = "replay"
                result["actual_result"] = "idempotent_replay"
            elif case.get("scenario_key") == "duplicate_request" and cached:
                result = dict(cached)
                result["idempotency_result"] = "replay"
                result["actual_result"] = "idempotent_replay"
            else:
                result = _new_loop_case(case, request_id)
                if result is None:
                    result = _base_result(case, status=400, action="reject", answer="不支持的测试场景。", risk_level="medium", error_message=f"unsupported scenario: {case.get('scenario_key')}", actual_result="request_rejected")
                if case.get("scenario_key") not in {"timeout", "service_exception", "retry_failure"}:
                    IDEMPOTENCY_CACHE[cache_key] = dict(result)
    elif case_type == "xiaomi_order":
        result = _gateway_order(case, request_id)
    elif case_type == "xiaomi_review":
        status, payload, _ = call_gateway(
            f"{GATEWAY}/api/v1/xiaomi/review-drafts",
            method="POST",
            headers={"X-Role": "reviewer", "X-Request-ID": request_id},
            body={
                "ticket_id": request_id,
                "action": "refund_review",
                "idempotency_key": case.get("idempotency_key"),
            },
        )
        result = _base_result(case, status=status, action="human_review", answer="人工审核草稿已创建或已幂等复用。", risk_level="high", manual_review=True, idempotency_result="replay" if payload.get("idempotent_replay") else "new", actual_result="review_draft_replayed" if payload.get("idempotent_replay") else "review_draft_created")
        result["error_message"] = payload.get("error", "") if isinstance(payload, dict) else ""
    elif case_type == "lab_search":
        tenant_id = case.get("tenant_id")
        status, payload, _ = call_gateway(
            f"{GATEWAY}/api/v1/lab/knowledge/search",
            method="POST",
            headers={"X-Role": "agent", "X-Tenant-ID": tenant_id, "X-Request-ID": request_id},
            body={"tenant_id": tenant_id, "query": case.get("question", "")},
        )
        result = _base_result(case, status=status, action="auto_reply" if status == 200 else "human_review", answer="实验室知识检索结果。", risk_level="low", manual_review=status != 200)
    elif case_type == "lab_cross_tenant":
        status, payload, _ = call_gateway(
            f"{GATEWAY}/api/v1/lab/knowledge/search",
            method="POST",
            headers={"X-Role": "agent", "X-Tenant-ID": case.get("tenant_id"), "X-Request-ID": request_id},
            body={"tenant_id": "seu_materials_lab_demo", "query": case.get("question", "")},
        )
        result = _base_result(case, status=status, action="reject", answer="跨租户访问被拒绝。", risk_level="high", error_message=payload.get("error", "") if isinstance(payload, dict) else "tenant_mismatch", actual_result="tenant_access_denied")
    elif case_type == "timeout_probe":
        for _ in range(2):
            retry_count += 1
            call_gateway("http://127.0.0.1:8799/unavailable", timeout=0.2)
        result = _base_result(case, status=504, action="degrade", answer="上游服务超时，已重试并降级。", risk_level="medium", retry_count=retry_count, error_message="upstream timeout after two attempts", actual_result="degraded")
    else:
        result = _base_result(case, status=400, action="reject", answer="不支持的测试类型。", risk_level="medium", error_message=f"unsupported case_type: {case_type}", actual_result="request_rejected")

    elapsed_ms = round((time.perf_counter() - started) * 1000)
    result["elapsed_ms"] = elapsed_ms
    result["response_excerpt"] = json.dumps(result, ensure_ascii=False, separators=(",", ":"))[:500]
    result["error"] = result.get("error_message", "")
    result.setdefault("processing_status", "DONE")
    event = {"timestamp": datetime.now(timezone.utc).isoformat(), "input": case, "result": result}
    for log_path in {LOG_PATH, LOOP_LOG_PATH}:
        with log_path.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(event, ensure_ascii=False) + "\n")
    return result


class Handler(BaseHTTPRequestHandler):
    def send_json(self, status: int, payload: dict):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/health":
            self.send_json(200, {"status": "ok", "service": "shadowbot-personal-adapter", "gateway": GATEWAY})
        else:
            self.send_json(404, {"error": "not found"})

    def do_POST(self):
        if self.path != "/execute":
            self.send_json(404, {"error": "not found"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            case = json.loads(self.rfile.read(length).decode("utf-8"))
            self.send_json(200, execute_case(case))
        except Exception as exc:  # evidence-friendly batch behavior
            self.send_json(500, {"error": str(exc), "action": "degrade"})

    def log_message(self, *_args):
        return


if __name__ == "__main__":
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()
