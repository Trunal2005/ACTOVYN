import asyncio
from unittest.mock import AsyncMock, patch

import httpx
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.inference import (
    DEFAULT_MODEL, MODEL_DIGESTS, Command, InstalledModel, Inventory, Metrics, RunRegistry,
    InferenceError, eligible_models, infer, validate_extraction,
)
from app.main import app

client = TestClient(app, base_url="http://127.0.0.1:8000")
known = InstalledModel(name=DEFAULT_MODEL, digest=MODEL_DIGESTS[DEFAULT_MODEL], quantization="Q4_K_M", bytes=100)
eligible = Inventory(reachable=True, ready=True, default=DEFAULT_MODEL, models=[known])


def fake_http(handler):
    return httpx.AsyncClient(base_url="http://127.0.0.1:11435", transport=httpx.MockTransport(handler),
                             follow_redirects=False, trust_env=False)


def test_inventory_requires_a_matching_installed_local_digest():
    record = {"name": DEFAULT_MODEL, "digest": known.digest, "size": 100, "details": {"format": "gguf"}}
    def respond(request):
        assert str(request.url) == "http://127.0.0.1:11435/api/tags"
        return httpx.Response(200, json={"models": [record, {**record, "remote_model": "cloud"}]})
    with patch("app.inference.api_client", lambda: fake_http(respond)):
        status = asyncio.run(eligible_models())
    assert status.ready and status.default == DEFAULT_MODEL
    assert len(status.models) == 1


def test_empty_or_unavailable_inventory():
    with patch("app.inference.api_client", lambda: fake_http(lambda _: httpx.Response(200, json={"models": []}))):
        status = asyncio.run(eligible_models())
    assert status.reachable and not status.ready
    def no_connection(request):
        raise httpx.ConnectError("test outage", request=request)
    with patch("app.inference.api_client", lambda: fake_http(no_connection)):
        assert not asyncio.run(eligible_models()).reachable


def test_ollama_round_trip_and_no_remote_redirect():
    def local_reply(request):
        assert str(request.url) == "http://127.0.0.1:11435/api/chat"
        return httpx.Response(200, json={"done": True, "message": {"content": "Local reply"}, "eval_count": 3, "eval_duration": 1000000000})
    command = Command(model=DEFAULT_MODEL, prompt="Explain a commit.")
    with patch("app.inference.api_client", lambda: fake_http(local_reply)):
        text, metrics = asyncio.run(infer(command))
    assert text == "Local reply" and metrics.tokens_per_second == 3
    with patch("app.inference.api_client", lambda: fake_http(lambda _: httpx.Response(302, headers={"Location": "https://example.invalid/api/chat"}))):
        with pytest.raises(InferenceError):
            asyncio.run(infer(command))


def test_timeout_has_a_safe_error():
    def timeout(request):
        raise httpx.ReadTimeout("internal context", request=request)
    with patch("app.inference.api_client", lambda: fake_http(timeout)):
        with pytest.raises(InferenceError, match="timed out"):
            asyncio.run(infer(Command(model=DEFAULT_MODEL, prompt="Try again")))


def test_structured_extraction_validates_evidence_and_clears_unstated_fields():
    raw = '{"items":[{"task":"Ship","owner":"Ann","deadline":"Monday","evidence":"Jo must ship."}]}'
    item = validate_extraction(raw, "Note: Jo must ship.").items[0]
    assert item.owner is None and item.deadline is None
    with pytest.raises(InferenceError, match="evidence"):
        validate_extraction(raw, "Check the ticket.")


def test_run_rejects_unapproved_model_and_cancels_active_work():
    async def scenario():
        registry = RunRegistry()
        with pytest.raises(HTTPException) as failure:
            await registry.start(Command(model="https://example.invalid", prompt="Never sent"))
        assert failure.value.status_code == 422
        async def slow(_):
            await asyncio.sleep(30)
            return "Too late", Metrics()
        with patch("app.inference.eligible_models", AsyncMock(return_value=eligible)), patch("app.inference.infer", slow):
            run = await registry.start(Command(model=DEFAULT_MODEL, prompt="Test"))
            with pytest.raises(HTTPException) as conflict:
                await registry.start(Command(model=DEFAULT_MODEL, prompt="Second"))
            assert conflict.value.status_code == 409
            await asyncio.sleep(0)
            assert registry.get(run.id).status == "working"
            assert (await registry.cancel(run.id)).status == "cancelled"
    asyncio.run(scenario())


def test_run_routes_reject_foreign_origins_and_tools_are_allowlisted():
    path = "/api/v1/ai/tools"
    assert client.post(path, json={"tool": "word_count", "text": " a  b\nc "}).json()["values"]["words"] == 3
    assert client.post(path, json={"tool": "text_stats", "text": "a\nb"}).json()["values"] == {"words": 2, "characters": 3, "lines": 2}
    assert client.post(path, json={"tool": "local_date"}).status_code == 200
    assert client.post(path, json={"tool": "shell", "text": "test"}).status_code == 422
    assert client.post(path, json={"tool": "word_count", "text": ""}).status_code == 422
    assert client.post(path, json={"tool": "local_date"}, headers={"Origin": "https://example.invalid"}).status_code == 403
