"""What it costs to use a model at each company that hosts it, and to rent a GPU by the hour.

Both lists are read from the people who keep them, every few hours, and held in memory; nothing is stored.
models.dev (MIT) knows which company serves which model and at what price. gpurentalprices.com (CC BY 4.0) reads the
price pages of the clouds once a day and keeps the address of each price.
"""

from __future__ import annotations

import asyncio
import logging
import re
import time
from collections import Counter, defaultdict
from typing import Any

import httpx

from app.catalogue.connectors import USER_AGENT, SourceUnavailable
from app.catalogue.identity import slugify

log = logging.getLogger(__name__)
ADDRESSES = {"hosts": "https://models.dev/api.json", "rent": "https://gpurentalprices.com/api/latest.json"}
SOURCES = {"hosts": {"name": "models.dev", "url": "https://models.dev", "license": "MIT"},
           "rent": {"name": "gpurentalprices.com", "url": "https://gpurentalprices.com", "license": "CC BY 4.0"}}
FRESH_SECONDS, RETRY_SECONDS, MAX_BYTES = 6 * 3600, 600, 40_000_000
KINDS = ("on-demand", "spot", "marketplace", "community", "secure", "serverless", "reserved")
_held: dict[str, dict[str, Any]] = {name: {"data": None, "next": 0.0} for name in ADDRESSES}
_locks = {name: asyncio.Lock() for name in ADDRESSES}

_CLOUDS = {"aws": "AWS", "gcp": "Google Cloud", "ovh": "OVHcloud", "datacrunch": "DataCrunch", "runpod": "RunPod", "massedcompute": "Massed Compute", "jarvislabs": "Jarvis Labs",
           "gpu-mart": "GPU Mart", "lambda": "Lambda", "lightning-ai": "Lightning AI", "digitalocean": "DigitalOcean", "thundercompute": "Thunder Compute", "coreweave": "CoreWeave",
           "primeintellect": "Prime Intellect", "fal": "fal", "gmicloud": "GMI Cloud", "hotaisle": "Hot Aisle", "hyperai": "HyperAI", "corehu": "CoreHu", "tensordock": "TensorDock",
           "voltagepark": "Voltage Park", "impossiblecloud": "Impossible Cloud", "latitude": "Latitude.sh"}
_WORDS = {"rtx": "RTX", "pro": "PRO", "ti": "Ti", "super": "Super", "ada": "Ada", "quadro": "Quadro", "laptop": "Laptop", "maxq": "Max-Q", "wk": "Workstation", "server": "Server",
          "pcie": "PCIe"}


def cloud_name(ref: str) -> str:
    return _CLOUDS.get(ref) or ref.replace("-", " ").title()


def gpu_name(ref: str) -> str:
    """``rtx-pro-6000-maxq`` is the RTX PRO 6000 Max-Q."""
    name = " ".join(_WORDS.get(w) or (f"{w[:-2]} GB" if re.fullmatch(r"\d+gb", w) else w.upper()) for w in ref.split("-"))
    return re.sub(r"((?:PCIe|SXM\d?) \d+)$", r"\1 GB", name)


def _money(value: Any) -> float | None:
    return round(float(value), 6) if isinstance(value, int | float) and not isinstance(value, bool) and 0 <= value < 100_000 else None


def _size(value: Any) -> int | None:
    return value if isinstance(value, int) and not isinstance(value, bool) and value > 0 else None


def _web(value: Any) -> str | None:
    return value if isinstance(value, str) and re.match(r"https://[^\s\"'<>]+$", value) else None


# ------------------------------------------------------------------ models --
def read_hosts(data: Any) -> list[dict[str, Any]]:
    """Every model with the companies that serve it. What a company is about to switch off is left out."""
    models: defaultdict[str, dict[str, Any]] = defaultdict(lambda: {"names": Counter(), "offers": {}})
    for pid, p in data.items() if isinstance(data, dict) else ():
        if not isinstance(p, dict) or not p.get("name"):
            continue
        for m in (p.get("models") or {}).values():
            if not isinstance(m, dict) or not m.get("id") or not m.get("name") or m.get("status") == "deprecated":
                continue
            changed = re.search(r"abliterated|uncensored", str(m["name"]), re.I)  # another model by now
            key = str(not changed and m.get("canonical_model_id") or slugify(str(m["name"]))).lower()
            if not re.fullmatch(r"[\w.:+-]+(/[\w.:+-]+)*", key):
                continue
            cost, limit = m.get("cost") or {}, m.get("limit") or {}
            offer = {"host": str(p["name"])[:80], "host_id": str(pid)[:80], "model_id": str(m["id"])[:200], "name": str(m["name"])[:120], "input": _money(cost.get("input")),
                     "output": _money(cost.get("output")), "context": _size(limit.get("context")), "docs": _web(p.get("doc")),
                     "openai_compatible": p.get("npm") == "@ai-sdk/openai-compatible"}
            it = models[key]
            it["names"][offer["name"]] += 1
            it["open"] = it.get("open") or bool(m.get("open_weights"))
            it["takes"] = it.get("takes") or [str(x) for x in (m.get("modalities") or {}).get("input") or []][:5]
            old = it["offers"].get(offer["host_id"])  # one company, several speeds or places: the cheapest counts
            if old is None or _order(offer) < _order(old):
                it["offers"][offer["host_id"]] = offer
    out = []
    for key, it in models.items():
        offers = sorted(it["offers"].values(), key=_order)
        sizes = Counter(o["context"] for o in offers if o["context"])  # what most say: single companies mistype it
        out.append({"key": key, "name": it["names"].most_common(1)[0][0], "hosts": len(offers), "open_weights": it["open"], "takes": it["takes"],
                    "context": sizes.most_common(1)[0][0] if sizes else None,
                    "cheapest": next((o for o in offers if o["input"]), None), "offers": offers})
    return sorted(out, key=lambda m: (-m["hosts"], m["name"].lower()))


def _order(offer: dict[str, Any]) -> tuple[int, float, float, str]:
    """By the price of a token. Without one it may be part of a plan or not be known, so it comes after."""
    price = offer["input"]
    return (0 if price else 1, price or 0.0, offer["output"] or 0.0, offer["host"].lower())


# -------------------------------------------------------------------- GPUs --
def read_rent(data: Any) -> dict[str, Any]:
    best: dict[tuple[str, str, str], dict[str, Any]] = {}
    stale = {k for k, v in (data.get("providers") or {}).items() if isinstance(v, dict) and v.get("stale")} if isinstance(data, dict) else set()
    for o in data.get("offers") or [] if isinstance(data, dict) else ():
        price, url = _money(o.get("usd_hr")), _web(o.get("source_url"))
        if not price or not url or not o.get("gpu") or not o.get("provider") or o.get("kind") not in KINDS:
            continue
        key = (str(o["provider"]), str(o["gpu"]), str(o["kind"]))
        if key not in best or price < best[key]["usd_hour"]:
            best[key] = {"gpu": key[1], "gpu_name": gpu_name(key[1]), "cloud": cloud_name(key[0]), "cloud_id": key[0], "kind": key[2], "usd_hour": price,
                         "memory_gb": o.get("vram_gb") if isinstance(o.get("vram_gb"), int | float) else None, "min_gpus": _size(o.get("min_gpus")) or 1,
                         "months": _size(o["commitment"].get("months")) if isinstance(o.get("commitment"), dict) else None, "url": url, "checked": str(o.get("fetched_at") or "")[:10] or None,
                         "old": key[0] in stale}
    return {"date": str(data.get("date") or "")[:10] if isinstance(data, dict) else "", "offers": sorted(best.values(), key=lambda o: (o["usd_hour"], o["cloud"], o["gpu"]))}


READERS = {"hosts": read_hosts, "rent": read_rent}


async def load(name: str, client: httpx.AsyncClient | None = None) -> Any:
    held = _held[name]
    if held["data"] is not None and time.monotonic() < held["next"]:
        return held["data"]
    async with _locks[name]:
        if held["data"] is not None and time.monotonic() < held["next"]:
            return held["data"]
        own = client is None
        client = client or httpx.AsyncClient(timeout=30, headers={"User-Agent": USER_AGENT})
        try:
            resp = await client.get(ADDRESSES[name])
            resp.raise_for_status()
            if len(resp.content) > MAX_BYTES:
                raise ValueError("too large")
            data = await asyncio.to_thread(lambda: READERS[name](resp.json()))
            if not (data["offers"] if name == "rent" else data):
                raise ValueError("empty")
            held.update(data=data, next=time.monotonic() + FRESH_SECONDS)
        except (httpx.HTTPError, ValueError, AttributeError, TypeError) as exc:
            log.warning("market: %s: %s", name, exc.__class__.__name__)
            if held["data"] is None:
                raise SourceUnavailable(f"{SOURCES[name]['name']} cannot be reached") from exc
            held["next"] = time.monotonic() + RETRY_SECONDS  # the last list stays in use
        finally:
            if own:
                await client.aclose()
        return held["data"]


SORTS = {"hosts": lambda m: (-m["hosts"], m["name"].lower()), "name": lambda m: m["name"].lower(),
         "price": lambda m: (m["cheapest"] is None, (m["cheapest"] or {}).get("input") or 0, m["name"].lower()),
         "context": lambda m: (-(m["context"] or 0), m["name"].lower())}


def _has(text: str, q: str) -> bool:
    plain = re.sub(r"[\s_-]+", " ", text.lower())
    return all(w in plain for w in re.sub(r"[\s_-]+", " ", q.lower()).split())


async def models(q: str = "", sort: str = "hosts", weights: str = "", page: int = 1, per_page: int = 50) -> dict[str, Any]:
    rows = await load("hosts")
    companies = len({o["host_id"] for m in rows for o in m["offers"]})
    found = [m for m in rows if (not weights or m["open_weights"] == (weights == "open")) and
             (_has(f"{m['name']} {m['key']}", q) or any(_has(o["host"], q) for o in m["offers"]))]
    found.sort(key=SORTS[sort])
    return {"items": [{k: v for k, v in m.items() if k != "offers"} for m in found[(page - 1) * per_page:page * per_page]], "total": len(found), "page": page,
            "per_page": per_page, "companies": companies, "source": SOURCES["hosts"]}


async def model(key: str) -> dict[str, Any] | None:
    found = next((m for m in await load("hosts") if m["key"] == key.lower()), None)
    return {**found, "source": SOURCES["hosts"]} if found else None


async def rent(q: str = "", kind: str = "", memory: int = 0, page: int = 1, per_page: int = 50) -> dict[str, Any]:
    """The cheapest price of each GPU at each cloud, and above them the cheapest cloud for each GPU."""
    data = await load("rent")
    found = [o for o in data["offers"] if (not kind or o["kind"] == kind) and (o["memory_gb"] or 0) >= memory and _has(f"{o['gpu_name']} {o['gpu']} {o['cloud']}", q)]
    gpus: dict[str, dict[str, Any]] = {}
    for o in found:  # cheapest first
        g = gpus.setdefault(o["gpu"], {"gpu": o["gpu"], "gpu_name": o["gpu_name"], "memory_gb": o["memory_gb"], "from": o["usd_hour"], "cloud": o["cloud"], "clouds": set()})
        g["clouds"].add(o["cloud_id"])
    top = sorted(({**g, "clouds": len(g["clouds"])} for g in gpus.values()), key=lambda g: (-g["clouds"], g["from"]))
    return {"items": found[(page - 1) * per_page:page * per_page], "total": len(found), "page": page, "per_page": per_page, "gpus": top[:12],
            "clouds": len({o["cloud_id"] for o in data["offers"]}), "date": data["date"], "source": SOURCES["rent"]}
