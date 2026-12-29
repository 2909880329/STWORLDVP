from __future__ import annotations

import json
import logging
import re

from fastapi import FastAPI
from fastapi.testclient import TestClient

from taoistworld.config import Settings
from taoistworld.errors import install_exception_handlers
from taoistworld.logging_setup import JsonFormatter
from taoistworld.main import create_app
from taoistworld.middleware import install_request_middleware


class CaptureHandler(logging.Handler):
    def __init__(self):
        super().__init__()
        self.records = []

    def emit(self, record):
        self.records.append(record)


def client_for(settings: Settings | None = None) -> TestClient:
    app = create_app(settings or Settings(environment="test"))
    return TestClient(app)


def test_health_returns_the_frozen_m0_contract_and_a_request_id():
    with client_for() as client:
        response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "taoistworld-api",
        "version": "0.1.0",
        "environment": "test",
    }
    request_id = response.headers["X-Request-ID"]
    assert re.fullmatch(r"[0-9a-f]{32}", request_id)
    assert response.headers["content-type"].startswith("application/json")


def test_valid_request_id_is_echoed_and_invalid_one_is_replaced():
    with client_for() as client:
        echoed = client.get("/health", headers={"X-Request-ID": "trace_12345678"})
        assert echoed.headers["X-Request-ID"] == "trace_12345678"
        replaced = client.get("/health", headers={"X-Request-ID": "bad id!"})
        assert replaced.headers["X-Request-ID"] != "bad id!"
        assert re.fullmatch(r"[0-9a-f]{32}", replaced.headers["X-Request-ID"])


def test_request_log_is_json_allowlisted_and_does_not_log_query_or_headers():
    app = create_app(Settings(environment="test", log_level="INFO"))
    capture = CaptureHandler()
    logger = logging.getLogger("taoistworld")
    logger.addHandler(capture)
    try:
        with TestClient(app) as client:
            response = client.get(
                "/health?birth_date=do-not-log&token=also-secret",
                headers={
                    "Authorization": "Bearer top-secret-token",
                    "X-Request-ID": "trace_abcdefgh",
                },
            )
    finally:
        logger.removeHandler(capture)
    assert response.status_code == 200
    completed = [record for record in capture.records if getattr(record, "event", None) == "request_completed"]
    assert len(completed) == 1
    record = completed[0]
    assert record.request_id == "trace_abcdefgh"
    assert record.method == "GET"
    assert record.path == "/health"
    assert record.status_code == 200
    assert isinstance(record.duration_ms, float) and record.duration_ms >= 0

    rendered = JsonFormatter().format(record)
    parsed = json.loads(rendered)
    assert parsed["event"] == "request_completed"
    assert parsed["request_id"] == "trace_abcdefgh"
    assert parsed["path"] == "/health"
    for forbidden in ("do-not-log", "also-secret", "top-secret-token", "Authorization", "body", "query"):
        assert forbidden not in rendered


def test_not_found_and_method_not_allowed_use_error_envelope():
    with client_for() as client:
        for response, status, code in (
            (client.get("/missing"), 404, "NOT_FOUND"),
            (client.post("/health"), 405, "METHOD_NOT_ALLOWED"),
        ):
            assert response.status_code == status
            body = response.json()
            assert set(body) == {"error"}
            assert body["error"]["code"] == code
            assert body["error"]["request_id"] == response.headers["X-Request-ID"]
            assert isinstance(body["error"]["message"], str) and body["error"]["message"]
            assert "traceback" not in response.text.lower()


def test_validation_error_has_stable_envelope_without_echoing_bad_value():
    app = FastAPI()
    install_request_middleware(app)
    install_exception_handlers(app)

    @app.get("/number")
    async def number(value: int):
        return {"value": value}

    with TestClient(app, raise_server_exceptions=False) as client:
        response = client.get("/number?value=private-bad-value")
    assert response.status_code == 422
    body = response.json()["error"]
    assert body["code"] == "VALIDATION_ERROR"
    assert body["request_id"] == response.headers["X-Request-ID"]
    assert body["details"][0]["location"] == "query.value"
    assert "private-bad-value" not in response.text


def test_unhandled_exception_returns_generic_500_envelope_and_keeps_process_available():
    app = FastAPI()
    install_request_middleware(app)
    install_exception_handlers(app)

    @app.get("/boom")
    async def boom():
        raise RuntimeError("internal-detail-must-not-reach-client")

    with TestClient(app, raise_server_exceptions=False) as client:
        failed = client.get("/boom", headers={"X-Request-ID": "boom_trace_1"})
        assert failed.status_code == 500
        error = failed.json()["error"]
        assert error["code"] == "INTERNAL_ERROR"
        assert error["message"] == "An unexpected error occurred."
        assert error["request_id"] == failed.headers["X-Request-ID"] == "boom_trace_1"
        assert "internal-detail" not in failed.text
        # The 500 path does not leave app state broken for subsequent requests.
        assert client.get("/health").status_code == 404  # this minimal test app has no health route


def test_openapi_exposes_only_health_under_m0_scope_and_can_be_disabled():
    with client_for() as client:
        schema = client.get("/openapi.json")
        assert schema.status_code == 200
        assert set(schema.json()["paths"]) == {"/health"}
        assert "get" in schema.json()["paths"]["/health"]
        assert client.get("/docs").status_code == 200

    with client_for(Settings(environment="test", docs_enabled=False)) as client:
        assert client.get("/openapi.json").status_code == 404
        assert client.get("/docs").status_code == 404
