"""Who hosts a model and what a GPU costs by the hour, read from two open lists."""

import json

import httpx
import pytest

from app.catalogue.connectors import SourceUnavailable
from app.intel import market


def _model(mid, name, cost=None, **more):
    return {"id": mid, "name": name, "open_weights": True, "modalities": {"input": ["text"]}, "limit": {"context": 1000}, **({"cost": cost} if cost else {}), **more}


def _company(name, *models, **more):
    return {"name": name, "doc": f"https://{name.lower()}.example/docs", "npm": "@ai-sdk/openai-compatible", "models": {m["id"]: m for m in models}, **more}


HOSTS = {
    "one": _company("One", _model("glm", "GLM 5", {"input": 2, "output": 6}, canonical_model_id="z/glm-5"),
                    _model("glm-fast", "GLM 5 Fast", {"input": 9, "output": 9}, canonical_model_id="z/glm-5"),
                    _model("glm-x", "GLM 5 Abliterated", {"input": 0.1, "output": 0.1}, canonical_model_id="z/glm-5")),
    "two": _company("Two", _model("z/glm", "GLM 5", {"input": 1, "output": 9}, canonical_model_id="z/glm-5"), doc="javascript:alert(1)"),
    "plan": _company("Plan", _model("glm", "GLM 5", {"input": 0, "output": 0}, canonical_model_id="z/glm-5", limit={"context": 99_000_000})),
    "old": _company("Old", _model("glm", "GLM 5", {"input": 0.5}, canonical_model_id="z/glm-5", status="deprecated"), _model("a", "Alone", limit={"context": 5000}, open_weights=False)),
}


def _offer(cloud, gpu, price, kind="on-demand", **more):
    return {"provider": cloud, "gpu": gpu, "usd_hr": price, "kind": kind, "vram_gb": 80, "source_url": f"https://{cloud}.example", "fetched_at": "2026-12-26T08:00:00Z", **more}


RENT = {"date": "2026-12-26", "providers": {"vultr": {"stale": True}, "aws": {"stale": False}},
        "offers": [_offer("aws", "h100-pcie", 4), _offer("aws", "h100-pcie", 3), _offer("aws", "h100-pcie", 1.5, "spot"), _offer("vultr", "h100-pcie", 2, min_gpus=8),
                   _offer("vultr", "rtx-4090", 0.4, vram_gb=24, commitment={"type": "term", "months": 12}), _offer("bad", "h100", 0), _offer("bad", "h100", 1, source_url="http://plain.example"), _offer("bad", "h100", 1, "unknown")]}


@pytest.fixture
def lists(monkeypatch):
    for name, data in (("hosts", market.read_hosts(HOSTS)), ("rent", market.read_rent(RENT))):
        monkeypatch.setitem(market._held, name, {"data": data, "next": float("inf")})


def test_companies_are_compared_by_the_price_of_a_token():
    glm = next(m for m in market.read_hosts(HOSTS) if m["key"] == "z/glm-5")
    assert [o["host"] for o in glm["offers"]] == ["Two", "One", "Plan"]  # no price per token is not the cheapest
    assert glm["cheapest"]["input"] == 1 and glm["offers"][1]["model_id"] == "glm" and glm["name"] == "GLM 5"
    assert glm["context"] == 1000  # one mistyped size does not count
    assert glm["offers"][0]["docs"] is None  # only https links


def test_a_changed_model_is_another_model():
    assert "glm-5-abliterated" in {m["key"] for m in market.read_hosts(HOSTS)}


def test_names_of_gpus():
    assert [market.gpu_name(x) for x in ("rtx-pro-6000-maxq", "a100-pcie-40", "rtx-4070-ti-super", "rtx-5060-ti-16gb", "mi300x")] == [
        "RTX PRO 6000 Max-Q", "A100 PCIe 40 GB", "RTX 4070 Ti Super", "RTX 5060 Ti 16 GB", "MI300X"]


def test_one_price_for_each_gpu_cloud_and_kind():
    offers = market.read_rent(RENT)["offers"]
    assert [(o["cloud"], o["kind"], o["usd_hour"]) for o in offers] == [("Vultr", "on-demand", 0.4), ("AWS", "spot", 1.5), ("Vultr", "on-demand", 2.0), ("AWS", "on-demand", 3.0)]
    assert offers[0]["months"] == 12 and offers[1]["months"] is None and offers[0]["old"] and not offers[1]["old"]


def test_routes_answer(lists, monkeypatch):
    from fastapi.testclient import TestClient

    from app.local import api

    c = TestClient(api.app)
    r = c.get("/v1/intel/hosts").json()
    assert r["companies"] == 4 and r["items"][0]["key"] == "z/glm-5" and "offers" not in r["items"][0]
    assert c.get("/v1/intel/hosts", params={"q": "glm-5", "sort": "price"}).json()["total"] == 2
    assert [m["name"] for m in c.get("/v1/intel/hosts", params={"weights": "closed"}).json()["items"]] == ["Alone"]
    assert c.get("/v1/intel/hosts", params={"q": "plan"}).json()["total"] == 1  # by company too
    one = c.get("/v1/intel/hosts/z/glm-5")
    assert len(one.json()["offers"]) == 3
    assert c.get("/v1/intel/hosts/z/none").status_code == 404 and c.get("/v1/intel/hosts", params={"sort": "odd"}).status_code == 422
    rent = c.get("/v1/intel/rent", params={"q": "h100", "memory": 48}).json()
    assert rent["total"] == 3 and rent["gpus"][0] | {"from": 1.5, "clouds": 2} == rent["gpus"][0]
    assert c.get("/v1/intel/rent", params={"kind": "spot"}).json()["total"] == 1

    async def down(*_):
        raise SourceUnavailable("no")

    monkeypatch.setattr(market, "load", down)
    assert {c.get(f"/v1/intel/{p}").status_code for p in ("hosts", "hosts/z/glm-5", "rent")} == {503}


async def test_the_last_list_stays_when_the_source_is_down(monkeypatch):
    monkeypatch.setitem(market._held, "rent", {"data": None, "next": 0.0})
    good = [True]

    def answer(_):
        return httpx.Response(200, content=json.dumps(RENT)) if good[0] else httpx.Response(200, json={"offers": []})

    async with httpx.AsyncClient(transport=httpx.MockTransport(answer)) as client:
        first = await market.load("rent", client)
        good[0] = False
        market._held["rent"]["next"] = 0.0
        assert await market.load("rent", client) is first
        market._held["rent"].update(data=None, next=0.0)
        with pytest.raises(SourceUnavailable):
            await market.load("rent", client)
