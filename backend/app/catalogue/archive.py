"""A read-only archive of listings beside the database: millions of short entries in one SQLite file.

A free database holds half a gigabyte. The archive carries what does not fit there: skills, MCP servers, apps, models
and datasets from openly licensed collections, and the rest of what we gathered ourselves. ``scripts/build_archive.py``
makes it (every week, on GitHub), ``python -m app.catalogue.archive`` fetches it. Lists show the entries of the
database first and go on with these. Without the file everything works as before.

Beside it lies a small file with what was found since: ``scripts/gather_fresh.py`` adds to it every half hour, and a
running server fetches it again by itself (``keep_fresh``). Its rows lie newest first, so what the large file has taken
over in the meantime is simply the end of each kind and is not read.

Rows lie in the order they are shown in, kind by kind, so a page is read by its row numbers and nothing is sorted.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import sqlite3
import tempfile
import threading
import time
import zlib
from collections.abc import Iterable, Iterator, Mapping, Sequence
from datetime import UTC, datetime, timedelta
from functools import lru_cache
from pathlib import Path
from typing import Any

from app.catalogue import topics
from app.catalogue.identity import fold, slugify, without_keys
from app.catalogue.prompt_books import PAGES as BOOK_PAGES
from app.catalogue.taxonomy import BY_SLUG

log = logging.getLogger(__name__)
RELEASE = "https://github.com/vincenzo-afk/Fyndagent/releases/download/archive/archive.db.gz"
FRESH = "https://github.com/vincenzo-afk/Fyndagent/releases/download/fresh/fresh.db.gz"
CHECK_SECONDS = 600  # how often a running server asks for a newer one
HUGGING_FACE = "https://huggingface.co/"

# How an entry of each collection is linked. OWN rows carry their addresses themselves.
OWN = "own"
TREE = "https://github.com/{0}/{1}/tree/HEAD/{2}"
SOURCES = (OWN, "gitskills", "skills-2m", "mcptoplist", "huggingface-spaces", "huggingface", "huggingface-datasets", "plugins-atlas", "ecosystems",
           "github-index", "hostedmcp", "allagents", "tooldirectory",
           "arxiv", "paperswithcode", "pluginindex", "mcp-health", "presentofai", "united-compute", "agentstack", "curated",
           "pi-plugins", "aitoolbuzz", "ossinsight", "openalex", "aclanthology", "intelloro", "fastgpu",
           "pypi-packages", "openreview", "skills-sh", "tanod",
           "papercli", "neuronto", "agentskillshub", "models-dev-hosts", "gpurentalprices",
           "github-search", "datacite", "npm-search", "gitlab-search", "awesomecua", "bestneoclouds", "kingy",
           "nuget", "packagist", "open-vsx", "wordpress", "aur", "homebrew", "conda-forge", "hex", "jetbrains", "artifact-hub",
           "node-red", "hacs", "grafana", "snapcraft", "f-droid", "nextcloud",
           "bioconda", "ngc", "aws", "azure", "akamai", "scaleway", "vultr",
           "firefox-addons", "apify", "r-universe", "typo3", "thunderbird",
           "verda", "ibm-cloud", "exoscale", "oracle-cloud", "runpod", "cudo", "ovhcloud",
           "spack", "scoop", "nixpkgs", "opentelemetry", "elastic", "macports", "metacpan", "clojars",
           "debian", "alpine", "arduino", "guix", "vcpkg", "raycast", "chocolatey", "google-cloud", "upcloud", "thunder-compute",
           "power-platform", "datadog", "new-relic", "coreweave", "crusoe", "nebius", "digitalocean", "lambda", "hyperstack", "alibaba-cloud",
           "prime-environments", "llama-hub", "langchain-docs", "langfuse", "mlflow", "promptfoo", "nuclei", "tencent-cloud", "huawei-cloud", "baseten", "hf-endpoints", "hundredthrun", "eurocomputeindex",
           "langflow", "sim", "openinference", "openllmetry", "signoz", "steel", "garak", "haystack",
           "modal", "vllm-recipes", "huginn", "pipecat", "cloudflare-agents", "trigger-dev", "adk-samples", "strands", "truss", "crewai-tools",
           "botpress", "browserbase", "hyperbrowser",
           "tinyfish", "dynatrace", "cognee",
           "zep", "copilot-studio", "copilot-pro-dev",
           "dgx-spark", "dynamo", "llm-d",
           "sky-recipes", "aws-training", "gpu-recipes",
           "agent-framework", "temporal", "agentcore",
           "token-factory", "ai-apps", "opik",
           "helicone", "openlit", "litellm-logs",
           "langwatch", "mem0",
           "prompts-chat", "nano-banana-prompts", "gpt-image-prompts", "seedance-prompts", "youmind-prompts", "veprompts", "flux-prompts", "portrait-prompts",
           "coding-prompts", "rosehill-prompts", "rosehill-writing", "rapidata-prompts", "viralio-prompts", "beatapi-prompts", "midjourney-v9", "aigcultra-prompts",
           "magi-prompts", "vcl-prompts", "aimonsoon", "zpic-prompts", "gpt-image-cases", "awesome-seedance", "muse-prompts", "muse-video", "instructa", "web-prompts",
           "superdesign", "motionvideo", "prompts-3d", "figure-prompts", "fabric", "songtianlun", "aishort", "visual-cookbook", "pnp-prompts", "copilot-chat-agents",
           "promptkit", "ai-dev-prompts", "matlab-prompts", "xixu-prompts", "mustvlad-prompts", "llm-prompt-library", "product-prompts", "repowise-prompts",
           "awesome-copilot", "suno-prompts", "office-copilot")  # only add at the end: files hold the place in this list
# Not read any more, as their terms or robots.txt ask for: ngc, snapcraft, metacpan and chocolatey. They keep their place.
# Collections with a page for every entry; the entry carries its site, repository, licence and price.
PAGES = {"github-index": "https://github.com/{}", "hostedmcp": "https://hostedmcp.org/{}", "allagents": "https://allagents.app/agent/{}",
         "tooldirectory": "https://tooldirectory.ai/tools/{}", "arxiv": "https://arxiv.org/abs/{}", "pluginindex": "https://aipluginindex.com/{}",
         "paperswithcode": "https://huggingface.co/datasets/pwc-archive/papers-with-abstracts", "united-compute": "https://huggingface.co/datasets/united-compute/gpu-prices",
         "mcp-health": "https://registry.modelcontextprotocol.io/?q={}", "presentofai": "https://presentofai.com/{}",
         "agentstack": "https://github.com/{}", "curated": "https://github.com/{}", "ossinsight": "https://github.com/{}", "pi-plugins": "https://pi.dev/packages/{}",
         "aitoolbuzz": "https://aitoolbuzz.com/{}",
         "openalex": "https://doi.org/{}", "aclanthology": "https://aclanthology.org/{}/", "intelloro": "https://intelloro.com/{}", "fastgpu": "https://fastgpu.co/dataset",
         "pypi-packages": "https://pypi.org/project/{}/", "openreview": "https://openreview.net/forum?id={}", "skills-sh": "https://skills.sh/{}",
         "tanod": "https://registry.modelcontextprotocol.io/?q={}", "papercli": "https://huggingface.co/datasets/GenAI4ELab/papercli-papers",
         "neuronto": "https://huggingface.co/datasets/AgenticResourceDiscovery/verified-mcp-tools", "agentskillshub": "https://github.com/{}",
         "models-dev-hosts": "https://models.dev", "gpurentalprices": "https://gpurentalprices.com",
         "github-search": "https://github.com", "datacite": "https://datacite.org", "npm-search": "https://www.npmjs.com",
         "gitlab-search": "https://gitlab.com", "awesomecua": "https://awesomecua.com", "bestneoclouds": "https://bestneoclouds.com", "kingy": "https://kingy.ai", "hundredthrun": "https://huggingface.co/datasets/hundredthrun/gpu-cloud-prices",
         "eurocomputeindex": "https://huggingface.co/datasets/eurocomputeindex/european-gpu-cloud-benchmark",
         "nuget": "https://www.nuget.org/packages/{}", "packagist": "https://packagist.org/packages/{}", "open-vsx": "https://open-vsx.org",
         "wordpress": "https://wordpress.org/plugins/{}/", "aur": "https://aur.archlinux.org/packages/{}",
         "homebrew": "https://formulae.brew.sh/{}", "conda-forge": "https://anaconda.org/conda-forge/{}", "hex": "https://hex.pm/packages/{}",
         "jetbrains": "https://plugins.jetbrains.com", "artifact-hub": "https://artifacthub.io/packages/helm/{}",
         "node-red": "https://flows.nodered.org/node/{}", "hacs": "https://github.com/{}", "grafana": "https://grafana.com/grafana/dashboards/{}",
         "snapcraft": "https://snapcraft.io/{}", "f-droid": "https://f-droid.org/packages/{}/", "nextcloud": "https://apps.nextcloud.com/apps/{}",
         "bioconda": "https://anaconda.org/bioconda/{}", "ngc": "https://catalog.ngc.nvidia.com", "aws": "https://aws.amazon.com/ec2/instance-types/",
         "azure": "https://learn.microsoft.com/azure/virtual-machines/sizes/overview", "akamai": "https://www.linode.com/pricing/",
         "scaleway": "https://www.scaleway.com/en/gpu-instances/", "vultr": "https://www.vultr.com/products/cloud-gpu/",
         "firefox-addons": "https://addons.mozilla.org/firefox/addon/{}/", "apify": "https://apify.com/{}", "r-universe": "https://r-universe.dev/search?q={}",
         "typo3": "https://extensions.typo3.org/extension/{}", "thunderbird": "https://addons.thunderbird.net/thunderbird/addon/{}/",
         "verda": "https://verda.com/", "ibm-cloud": "https://cloud.ibm.com/docs/vpc?topic=vpc-profiles", "exoscale": "https://www.exoscale.com/gpu/",
         "oracle-cloud": "https://www.oracle.com/cloud/compute/gpu/", "runpod": "https://www.runpod.io/pricing", "cudo": "https://www.cudocompute.com/",
         "ovhcloud": "https://www.ovhcloud.com/en/public-cloud/gpu/",
         "spack": "https://packages.spack.io/package.html?name={}", "scoop": "https://scoop.sh/#/apps?q={}", "nixpkgs": "https://search.nixos.org/packages?show={}",
         "opentelemetry": "https://opentelemetry.io/ecosystem/registry/", "elastic": "https://www.elastic.co/docs/reference/integrations/{}",
         "macports": "https://ports.macports.org/port/{}/", "metacpan": "https://metacpan.org/dist/{}", "clojars": "https://clojars.org/{}",
         "debian": "https://packages.debian.org/sid/{}", "alpine": "https://pkgs.alpinelinux.org/package/edge/{}", "arduino": "https://docs.arduino.cc/libraries/{}/",
         "guix": "https://packages.guix.gnu.org/packages/{}/", "vcpkg": "https://vcpkg.io/en/package/{}", "raycast": "https://www.raycast.com/{}",
         "chocolatey": "https://community.chocolatey.org/packages/{}", "power-platform": "https://github.com/microsoft/PowerPlatformConnectors/tree/dev/{}", "datadog": "https://docs.datadoghq.com/integrations/",
         "new-relic": "https://github.com/newrelic/newrelic-quickstarts/tree/main/{}", "coreweave": "https://docs.coreweave.com/platform/instances/gpu-instances",
         "crusoe": "https://docs.crusoe.ai/compute/virtual-machines/overview/", "nebius": "https://docs.nebius.com/compute/virtual-machines/types",
         "digitalocean": "https://docs.digitalocean.com/products/droplets/details/features/", "lambda": "https://docs.lambda.com/products/instances/",
         "hyperstack": "https://docs.hyperstack.cloud/docs/hardware/flavors/", "alibaba-cloud": "https://www.alibabacloud.com/help/en/ecs/user-guide/gpu-accelerated-compute-optimized-and-vgpu-accelerated-instance-families-1",
         "google-cloud": "https://cloud.google.com/compute/docs/accelerator-optimized-machines",
         "upcloud": "https://upcloud.com/pricing/", "thunder-compute": "https://www.thundercompute.com/pricing",
         "prime-environments": "https://github.com/PrimeIntellect-ai/community-environments/tree/main/environments/{}",
         "llama-hub": "https://pypi.org/project/{}/",
         "langchain-docs": "https://docs.langchain.com/oss/python/integrations/{}",
         "langfuse": "https://langfuse.com/integrations/{}",
         "mlflow": "https://mlflow.org/docs/latest/genai/tracing/integrations/listing/{}",
         "promptfoo": "https://www.promptfoo.dev/docs/red-team/plugins/{}/",
         "nuclei": "https://github.com/projectdiscovery/nuclei-templates/blob/main/http/{}.yaml",
         "tencent-cloud": "https://www.tencentcloud.com/document/product/560/19701",
         "huawei-cloud": "https://support.huaweicloud.com/intl/en-us/productdesc-ecs/ecs_01_0045.html",
         "baseten": "https://docs.baseten.co/deployment/resources",
         "hf-endpoints": "https://huggingface.co/docs/inference-endpoints/pricing",
         "langflow": "https://github.com/langflow-ai/langflow/blob/main/src/lfx/src/lfx/components/{}",
         "sim": "https://github.com/simstudioai/sim/blob/main/apps/sim/blocks/blocks/{}.ts",
         "openinference": "https://pypi.org/project/{}/", "openllmetry": "https://pypi.org/project/{}/", "haystack": "https://pypi.org/project/{}/",
         "signoz": "https://github.com/SigNoz/dashboards/blob/main/{}",
         "steel": "https://github.com/steel-dev/steel-cookbook/tree/main/examples/{}",
         "garak": "https://github.com/NVIDIA/garak/blob/main/garak/probes/{}.py",
         "modal": "https://github.com/modal-labs/modal-examples/blob/main/{}", "vllm-recipes": "https://github.com/vllm-project/recipes/blob/main/models/{}.yaml",
         "huginn": "https://github.com/huginn/huginn/blob/master/app/models/agents/{}.rb", "pipecat": "https://github.com/pipecat-ai/pipecat-examples/tree/HEAD/{}",
         "cloudflare-agents": "https://github.com/cloudflare/agents/tree/HEAD/examples/{}", "trigger-dev": "https://github.com/triggerdotdev/examples/tree/HEAD/{}",
         "adk-samples": "https://github.com/google/adk-samples/tree/HEAD/{}", "strands": "https://github.com/strands-agents/samples/tree/HEAD/{}",
         "truss": "https://github.com/basetenlabs/truss-examples/tree/HEAD/{}", "crewai-tools": "https://github.com/crewAIInc/crewAI/tree/HEAD/lib/crewai-tools/src/crewai_tools/tools/{}",
         "botpress": "https://github.com/botpress/botpress/tree/master/integrations/{}", "browserbase": "https://github.com/browserbase/cookbook/tree/HEAD/{}", "hyperbrowser": "https://github.com/hyperbrowserai/examples/tree/HEAD/{}",
         "tinyfish": "https://github.com/tinyfish-io/tinyfish-cookbook/tree/HEAD/{}", "dynatrace": "https://github.com/dynatrace-oss/dynatrace-ai-agent-instrumentation-examples/tree/HEAD/{}", "cognee": "https://github.com/topoteretes/cognee-community/tree/HEAD/packages/{}",
         "zep": "https://github.com/getzep/zep/tree/HEAD/{}", "copilot-studio": "https://github.com/microsoft/CopilotStudioSamples/tree/HEAD/{}", "copilot-pro-dev": "https://github.com/pnp/copilot-pro-dev-samples/tree/HEAD/samples/{}",
         "dgx-spark": "https://github.com/NVIDIA/dgx-spark-playbooks/tree/HEAD/nvidia/{}", "dynamo": "https://github.com/ai-dynamo/dynamo/tree/HEAD/recipes/{}", "llm-d": "https://github.com/llm-d/llm-d/tree/HEAD/guides/{}",
         "sky-recipes": "https://github.com/skypilot-org/skypilot/tree/HEAD/llm/{}", "aws-training": "https://github.com/aws-samples/awsome-distributed-training/tree/HEAD/{}", "gpu-recipes": "https://github.com/AI-Hypercomputer/gpu-recipes/tree/HEAD/{}",
         "agent-framework": "https://github.com/microsoft/agent-framework/tree/HEAD/{}", "temporal": "https://github.com/temporalio/samples-python/tree/HEAD/{}", "agentcore": "https://github.com/awslabs/agentcore-samples/tree/HEAD/{}",
         "token-factory": "https://github.com/nebius/token-factory-cookbook/tree/HEAD/{}", "ai-apps": "https://github.com/Arindam200/awesome-ai-apps/tree/HEAD/{}", "opik": "https://github.com/comet-ml/opik/blob/main/apps/opik-documentation/documentation/fern/docs-v2/integrations/{}.mdx",
         "helicone": "https://github.com/Helicone/helicone/blob/main/docs/{}.mdx", "openlit": "https://github.com/openlit/openlit/blob/main/docs/latest/{}.mdx", "litellm-logs": "https://github.com/BerriAI/litellm-docs/blob/main/docs/observability/{}.md",
         "langwatch": "https://github.com/langwatch/langwatch/blob/main/docs/integration/{}.mdx", "mem0": "https://github.com/mem0ai/mem0/blob/main/docs/{}.mdx"}
PAGES |= BOOK_PAGES
# Files hold the place in this list as well: a kind that came later goes to the end.
LATER = ("prompts",)
KINDS = (*sorted(k for k in BY_SLUG if k not in LATER), *LATER)
Row = tuple[str, str, int, str, str, str | None, str, tuple[str | None, ...]]  # kind, source, count, name, ref, publisher, summary, more
SEP = "\x1f"
# Shared beginnings and endings: short texts hardly shrink without a common vocabulary.
VOCABULARY = (
    " This skill should be used when the user asks to Use this skill when working with Use when the user wants to create, review, build, manage, "
    "generate, analyze, write, test, debug, deploy, optimize, implement and configure code, documents, APIs, databases, tests, workflows, projects. "
    "Guide for best practices for Provides comprehensive guidance on Expert in Automate Triggers on Trigger when Helps with Claude Code agent agents skill "
    "development, documentation, integration, security, performance, architecture, frontend, backend, React, TypeScript, Python, GitHub, "
    "An app on Hugging Face. text-generation image-text-to-text automatic-speech-recognition text-to-image transformers diffusers safetensors gguf "
    "dataset for model MCP server https://github.com/ SKILL.md .claude/skills/ .agents/skills/ plugins/ skills/"
).encode()


def tidy(text: object, most: int = 160) -> str:
    line = re.sub(r"\s+", " ", re.sub(r"<[^>]{1,80}>|[\x00-\x1f]", " ", without_keys(str(text or "")))).strip(" |>-\"'")
    return line if len(line) <= most else line[:most].rsplit(" ", 1)[0].rstrip(",;:.") + "…"


def pack(*parts: str | None, words: bytes = VOCABULARY) -> bytes:
    c = _packer(words).copy()  # reading a long vocabulary anew for every entry would take most of the time
    return c.compress(SEP.join(p or "" for p in parts).encode()) + c.flush()


@lru_cache(maxsize=2)
def _packer(words: bytes):  # type: ignore[no-untyped-def]  # zlib does not name its own type
    return zlib.compressobj(9, zlib.DEFLATED, -15, zdict=words)


def vocabulary(rows: Sequence[Row]) -> bytes:
    """Entries from all over a kind, one after the other: whatever is said often in it is in there. As long as zlib looks back."""
    some = rows[:: max(1, len(rows) // 400)]
    return SEP.join(SEP.join(p or "" for p in (name, ref, publisher, summary, *more)) for _, _, _, name, ref, publisher, summary, more in some).encode()[-32000:]


def unpack(blob: bytes, words: bytes = VOCABULARY) -> list[str]:
    d = zlib.decompressobj(-15, zdict=words)
    return (d.decompress(blob) + d.flush()).decode("utf-8", "replace").split(SEP)


def key_of(source: str, ref: str) -> int:
    """Stays the same from one build to the next, so links to an entry keep working."""
    return int.from_bytes(hashlib.sha256(f"{source}:{ref}".encode()).digest()[:6], "big")


def _slug(name: str, key: int) -> str:
    return f"{slugify(name)[:60].strip('-') or 'entry'}--{key:012x}"


def _topic(kind: str, summary: str) -> str:
    """"Image prompt. …" is also found by the one word of its topic, which no other text has."""
    return f" {summary.partition(' ')[0].lower()}prompt" if kind == "prompts" and " prompt." in summary[:16] else ""


# ----------------------------------------------------------------- making one --
def write(target: Path, rows: Iterable[Row], about: dict[str, Any], times: Iterable[str] | None = None, words: Mapping[str, bytes] | None = None) -> dict[str, int]:
    """``rows``: kind, source, count, name, ref, publisher, summary, more. Sorted by kind, own entries first, best first.

    With ``times``, one for every row, it becomes a fresh file: sorted by kind and then newest first.
    ``words`` are the vocabularies of the kinds. They make the texts a quarter to a half smaller and go into the file."""
    words = words or {}
    target.unlink(missing_ok=True)
    db = sqlite3.connect(target)
    db.executescript("""
        PRAGMA page_size=8192; PRAGMA journal_mode=OFF; PRAGMA synchronous=OFF;
        CREATE TABLE about (name TEXT PRIMARY KEY, value TEXT);
        CREATE TABLE span (kind INTEGER, own INTEGER, first INTEGER, last INTEGER);
        CREATE TABLE vocabulary (kind INTEGER PRIMARY KEY, words BLOB);
        CREATE TABLE added (kind INTEGER, at TEXT, last INTEGER, n INTEGER);
        CREATE TABLE entry (id INTEGER PRIMARY KEY, code INTEGER, source INTEGER, count INTEGER, doc BLOB);
        CREATE VIRTUAL TABLE words USING fts5(t, content='', columnsize=0, detail=none, tokenize='porter unicode61 remove_diacritics 2');
    """)
    n, seen, spans, batch, counts = 0, set(), {}, [], {}
    clock, added = iter(times) if times is not None else None, {}

    def flush() -> None:
        db.executemany("INSERT INTO entry VALUES (?,?,?,?,?)", [b[:5] for b in batch])
        db.executemany("INSERT INTO words(rowid, t) VALUES (?,?)", [(b[0], b[5]) for b in batch])
        batch.clear()

    for kind, source, count, name, ref, publisher, summary, more in rows:
        code, at = key_of(source, ref), next(clock) if clock else ""
        if code in seen:
            continue
        seen.add(code)
        n += 1
        own = source == OWN and clock is None
        spans.setdefault((KINDS.index(kind), int(own)), [n, n])[1] = n
        counts[kind] = counts.get(kind, 0) + 1
        if clock:
            added[KINDS.index(kind), at] = (n, added.get((KINDS.index(kind), at), (0, 0))[1] + 1)
        batch.append((n, code, SOURCES.index(source), count, pack(name, ref, publisher, summary, *more, words=words.get(kind, VOCABULARY)), fold(f"{name} {publisher or ''} {summary}{_topic(kind, summary)}").replace("_", " ")))
        if len(batch) >= 5000:
            flush()
    flush()
    db.executemany("INSERT INTO span VALUES (?,?,?,?)", [(k, own, a, b) for (k, own), (a, b) in spans.items()])
    db.executemany("INSERT INTO added VALUES (?,?,?,?)", [(k, at, last, m) for (k, at), (last, m) in added.items()])
    db.executemany("INSERT INTO vocabulary VALUES (?,?)", [(KINDS.index(k), w) for k, w in words.items()])
    db.executemany("INSERT INTO about VALUES (?,?)", [(k, json.dumps(v)) for k, v in {**about, "counts": counts}.items()])
    db.execute("CREATE UNIQUE INDEX by_code ON entry(code)")
    db.execute("INSERT INTO words(words) VALUES ('optimize')")
    db.commit()
    db.close()
    return counts


# -------------------------------------------------------------------- reading --
def path() -> Path:
    return Path(os.environ.get("FYNDAGENT_ARCHIVE") or Path(__file__).resolve().parents[2] / ".local-data" / "archive.db")


def _match(text: str, topic: str | None = None) -> str | None:
    """``topic`` is ready for the index already, see ``topics``."""
    words = [f'"{w}"' for w in re.findall(r"\w+", fold(text.lower()).replace("_", " "))[:8]]
    return " AND ".join(words + ([f"({topic})"] if topic else [])) or None


def _plain(name: str) -> str:
    return re.sub(r"[\W_]+", "", fold(name.lower()))


NAMED, RARE = 3, 200  # how many of the same name go to the front, and with how many matches words still are a name and not a topic


# "google cloud a100": a card, and somebody who rents it out.
_CHIP = re.compile(r"\b(?:\d\s*x\s*)?(?:(?:rtx|gtx)\s*(?:pro\s*)?)?((?:gh|gb|mi|[abhlptv])\d{1,4}[sx]?|a\d000|[2-6]0[5-9]0|[456]000)\b")
_AROUND = frozenset("gpu gpus cloud clouds server servers instance instances machine machines vm vms node nodes rent renting rental rentals hire price prices pricing cost costs cheap cheapest "
                    "nvidia amd rtx gtx pro compute hosting provider providers hour hourly per on at in from with for a an the of to and best buy get x".split())
_ALSO = {"aws": ("aws", "amazon"), "amazon": ("amazon", "aws"), "ec2": ("amazon", "aws"), "gcp": ("google", "gcp"), "oci": ("oracle", "oci"), "linode": ("linode", "akamai"), "akamai": ("akamai", "linode"),
         "microsoft": ("microsoft", "azure")}
RENTED = 12  # how many machines go to the front


def _rental(text: str) -> tuple[str | None, list[tuple[str, ...]]] | None:
    """The card and the words for who rents it out. None when it is not about that."""
    text = re.sub(r"\b(rtx|gtx)(?=\d)", r"\1 ", fold(text.lower()))
    chip = _CHIP.search(text)
    rest = re.findall(r"[^\W_]+", _CHIP.sub(" ", text))
    where = [w for w in rest if w not in _AROUND and not re.fullmatch(r"\d+(gb)?", w)]
    if not where or len(where) > 3 or not (chip or {"gpu", "gpus"} & set(rest)):
        return None
    return chip[1] if chip else None, [_ALSO.get(w, (w,)) for w in where]


class File:
    """One file that is read and never changed. ``since``: leave out what another file has taken over by then."""

    def __init__(self, where: Path, *, own: bool = True, since: str | None = None):
        self.where, self._local, self._sizes, self._named = where, threading.local(), {}, {}
        self.about = {k: json.loads(v) for k, v in self.db.execute("SELECT name, value FROM about")}
        named = self.db.execute("SELECT 1 FROM sqlite_master WHERE name = 'vocabulary'").fetchone()  # files made before 2026-12-28 have none
        self.words = {KINDS[k]: bytes(w) for k, w in self.db.execute("SELECT kind, words FROM vocabulary")} if named else {}
        self.spans: dict[str, list[tuple[int, int]]] = {}
        self.all_spans: list[tuple[int, int, str]] = []
        self.times: list[tuple[str, int]] = []
        ends: dict[int, int] = {}
        if since is not None:
            for kind, at, last, n in self.db.execute("SELECT kind, at, last, n FROM added WHERE at > ?", (since,)):
                ends[kind] = max(ends.get(kind, 0), last)
                self.times.append((at, n))
        for kind, is_own, first, last in self.db.execute("SELECT kind, own, first, last FROM span ORDER BY own DESC"):
            self.all_spans.append((first, last, KINDS[kind]))
            last = last if since is None else ends.get(kind, 0)
            if last >= first and (own or not is_own):
                self.spans.setdefault(KINDS[kind], []).append((first, last))
        self.counts = {kind: sum(b - a + 1 for a, b in parts) for kind, parts in self.spans.items()}

    @property
    def db(self) -> sqlite3.Connection:
        if not hasattr(self._local, "db"):  # a connection belongs to one thread
            self._local.db = sqlite3.connect(f"{self.where.resolve().as_uri()}?mode=ro&immutable=1", uri=True)
        return self._local.db

    def _found(self, match: str, first: int, last: int) -> int:
        key = (match, first, last)
        if key not in self._sizes:
            if len(self._sizes) > 2000:
                self._sizes.clear()
            self._sizes[key] = self.db.execute("SELECT count(*) FROM words WHERE words MATCH ? AND rowid BETWEEN ? AND ?", key).fetchone()[0]
        return self._sizes[key]

    def page(self, category: str | None, match: str | None, offset: int, limit: int) -> tuple[int, list[dict[str, Any]]]:
        parts = self.spans.get(category, []) if category else [p for k in self.spans for p in self.spans[k]]
        total, rows = 0, []
        for first, last in parts:
            size = self._found(match, first, last) if match else last - first + 1
            start, room = max(0, offset - total), limit - len(rows)
            if room > 0 and start < size:
                if match:
                    rows += self.db.execute(
                        "SELECT id, code, source, count, doc FROM entry WHERE id IN (SELECT rowid FROM words WHERE words MATCH ? AND rowid BETWEEN ? AND ? "
                        "ORDER BY rowid LIMIT ? OFFSET ?) ORDER BY id", (match, first, last, room, start)).fetchall()
                else:
                    rows += self.db.execute("SELECT id, code, source, count, doc FROM entry WHERE id BETWEEN ? AND ? ORDER BY id",
                                            (first + start, min(last, first + start + room - 1))).fetchall()
            total += size
        return total, [self._record(x) for x in rows]

    def named(self, category: str | None, text: str) -> list[dict[str, Any]]:
        """The entries that are called exactly this. Not for "image generation": many are called that, and the most used are wanted."""
        match, wanted = _match(text), _plain(text)
        if not match or not wanted:
            return []
        key = (category, match, wanted)
        if key not in self._named:
            parts = [(kind, *part) for kind in ([category] if category else self.spans) for part in self.spans.get(kind, [])]
            sizes = [self._found(match, first, last) for _, first, last in parts]
            rows = []
            for (kind, first, last), size in zip(parts, sizes, strict=True):
                if size and sum(sizes) <= RARE:
                    some = self.db.execute(
                        "SELECT id, code, source, count, doc FROM entry WHERE id IN (SELECT rowid FROM words WHERE words MATCH ? AND rowid BETWEEN ? AND ?) ORDER BY id",
                        (match, first, last))
                    rows += [x for x in some if _plain(unpack(x[4], self.words.get(kind, VOCABULARY))[0]) == wanted]
            if len(self._named) > 2000:
                self._named.clear()
            self._named[key] = rows[:NAMED]
        return [self._record(x) for x in self._named[key]]

    def rented(self, chip: str | None, where: list[tuple[str, ...]]) -> list[dict[str, Any]]:
        """Machines with this card at this cloud. They are called "H100 at RunPod"."""
        match = " AND ".join([f'"{chip}"'] * bool(chip) + ["(" + " OR ".join(f'"{w}"' for w in names) + ")" for names in where])
        out = []
        for first, last in self.spans.get("compute", []):
            for row in self.db.execute("SELECT id, code, source, count, doc FROM entry WHERE id IN (SELECT rowid FROM words WHERE words MATCH ? AND rowid BETWEEN ? AND ? "
                                       "ORDER BY rowid LIMIT 400) ORDER BY id", (match, first, last)):
                what, at, place = unpack(row[4], self.words.get("compute", VOCABULARY))[0].lower().rpartition(" at ")
                at_place = set(re.findall(r"[^\W_]+", fold(place)))
                if at and (not chip or chip in re.findall(r"[^\W_]+", what)) and all(at_place & set(names) for names in where):
                    out.append(row)
        return [self._record(x) for x in out[:RENTED]]

    def mixed(self, offset: int, limit: int) -> list[dict[str, Any]]:
        """Entries of every kind in turn, so that the largest does not fill the whole page."""
        out: list[dict[str, Any]] = []
        turn = 0
        while self.spans and turn * len(self.spans) < offset + limit:
            out += [(kind, parts[0][0] + turn) for kind, parts in self.spans.items() if parts[0][0] + turn <= parts[0][1]]
            turn += 1
        return [self._record(self.db.execute("SELECT id, code, source, count, doc FROM entry WHERE id = ?", (i,)).fetchone())
                for _, i in out[offset: offset + limit]]

    def get(self, code: int) -> dict[str, Any] | None:
        row = self.db.execute("SELECT id, code, source, count, doc FROM entry WHERE code = ?", (code,)).fetchone()
        return self._record(row) if row else None

    def _record(self, row: tuple[int, int, int, int, bytes]) -> dict[str, Any]:
        kind = next((k for a, b, k in self.all_spans if a <= row[0] <= b), "tools")
        return _record(row, kind, self.words.get(kind, VOCABULARY))


class _Open:
    """The files in use. A fresh one replaces the last while others may still be reading that."""

    main: File | None = None
    fresh: File | None = None
    own = True  # the local API holds our own entries in memory already
    running = False  # only a server looks for newer files; commands and tests do not
    checked = 0.0
    etag = ""
    lock = threading.Lock()


def reset() -> None:
    _Open.main = _Open.fresh = None
    _Open.own, _Open.checked, _Open.etag = True, 0.0, ""


def leave_out_own() -> None:
    _Open.own, _Open.main = False, None


def with_own() -> None:
    _Open.own, _Open.main = True, None


def _main() -> File | None:
    if _Open.main is None and path().exists():
        _Open.main = File(path(), own=_Open.own)
    return _Open.main


def _fresh() -> File | None:
    beside = path().with_name("fresh.db")
    if _Open.fresh is None and beside.exists():
        _use(beside)
    return _Open.fresh


def _use(where: Path) -> None:
    main = _main()
    _Open.fresh = File(where, since=str(main.about.get("folded") or "") if main else "")


def _files() -> list[File]:
    return [f for f in (_fresh(), _main()) if f]


def counts() -> dict[str, int]:
    out: dict[str, int] = {}
    for f in _files():
        for kind, n in f.counts.items():
            out[kind] = out.get(kind, 0) + n
    return out


def news() -> dict[str, Any] | None:
    """When the sources were last read, and how much was new within a day."""
    if (f := _fresh()) is None:
        return None
    day = (datetime.now(UTC) - timedelta(days=1)).isoformat(timespec="seconds")
    return {"updated_at": f.about.get("built"), "today": sum(n for at, n in f.times if at > day)}


def page(category: str | None, text: str, offset: int, limit: int, topic: str | None = None) -> tuple[int, list[dict[str, Any]]]:
    """How many entries there are, and those from ``offset`` on. What was found lately comes first."""
    match = _match(text, topic)
    if (text.strip() and not _match(text)) or not (match or category):
        return 0, []
    total, rows = 0, []
    for f in _files():
        size, some = f.page(category, match, max(0, offset - total), limit - len(rows))
        total += size
        rows += some
    return total, rows


def get(slug: str) -> dict[str, Any] | None:
    code = slug.rpartition("--")[2]
    if "--" not in slug or not re.fullmatch(r"[0-9a-f]{12}", code):
        return None
    return next((rec for f in _files() if (rec := f.get(int(code, 16)))), None)


def _record(row: tuple[int, int, int, int, bytes], kind: str, words: bytes = VOCABULARY) -> dict[str, Any]:
    """The entry the way every source hands its records in."""
    _, code, source, count, doc = row
    name, ref, publisher, summary, *more = unpack(doc, words)
    source = SOURCES[source]
    rec: dict[str, Any] = {"slug": _slug(name, code), "name": name, "resource_type": kind, "categories": [kind], "summary": summary,
                           "publisher": publisher or None, "source": source, "source_id": ref, "popularity": count, "information_status": "extracted", "pricing": "unknown"}
    if source == OWN:
        site, repo, rec["source"], rec["source_id"], rec["license"], rec["pricing"] = (x or None for x in (*more, *[""] * 6)[:6])
        rec |= {"website_url": site, "repo_url": repo, "pricing": rec["pricing"] or "unknown"}
    elif source in ("gitskills", "skills-2m"):
        owner, repo, folder = (*ref.split("/", 2), "")[:3]
        rec |= {"website_url": TREE.format(owner, repo, folder).rstrip("/"), "repo_url": f"https://github.com/{owner}/{repo}", "pricing": "free",
                "attributes": {"github_stars": count} if count else {}}
    elif source == "mcptoplist":
        rec |= {"attributes": {"github_stars": count} if count else {}}
        if more and more[0]:
            rec |= {"repo_url": f"https://github.com/{more[0]}", "website_url": f"https://github.com/{more[0]}"}
        else:
            rec["website_url"] = f"https://registry.modelcontextprotocol.io/?q={ref}"
    elif source == "ecosystems":  # "github/owner/name" is a repository, "pypi/name" a package
        site, repo, licence = (x or None for x in (*more, "", "", "")[:3])
        rec |= {"website_url": site, "repo_url": repo, "license": licence, "pricing": "free" if licence else "unknown",
                "source_url": site or repo, "attributes": {"github_stars": count} if count and ref.startswith("github/") else {}}
        return rec
    elif source in PAGES:
        site, repo, licence, price = (x or None for x in (*more, *[""] * 4)[:4])
        rec |= {"website_url": site or (None if source == "arxiv" else repo) or PAGES[source].format(ref), "repo_url": repo, "license": licence, "source_url": PAGES[source].format(ref),
                "pricing": price or ("free" if licence else "unknown"), "attributes": {"github_stars": count} if count and repo and source not in ("arxiv", "pi-plugins", "pypi-packages") else {}}
        if kind == "prompts":  # the prompt itself, and the collection it was found in
            rec |= {"prompt": more[4] if len(more) > 4 else None, "source_url": PAGES[source]}
        return rec
    elif source == "plugins-atlas":  # "owner/marketplace#plugin", and the plugin's own repository when it is another one
        shelf = f"https://github.com/{ref.partition('#')[0]}"
        link = f"https://github.com/{more[0]}" if more and more[0] else shelf
        rec |= {"website_url": link, "repo_url": link, "source_url": shelf, "pricing": "free", "attributes": {"github_stars": count} if count else {}}
        return rec
    else:
        folder = {"huggingface-spaces": "spaces/", "huggingface-datasets": "datasets/"}.get(source, "")
        rec |= {"website_url": f"{HUGGING_FACE}{folder}{ref}", "pricing": "free" if source != "huggingface" else "unknown", "license": (more or [""])[0] or None}
    rec["source_url"] = rec["website_url"] or rec.get("repo_url")
    return rec


class Entry(dict):
    """A record that is read like a row of the database; what it does not have is None."""

    def __getattr__(self, name: str) -> Any:
        return self.get(name)


def named(category: str | None, text: str) -> list[dict[str, Any]]:
    """The few entries that are called exactly what was typed."""
    return list({rec["slug"]: rec for f in _files() for rec in f.named(category, text)}.values())[:NAMED]


def rented(category: str | None, text: str) -> list[dict[str, Any]]:
    asked = _rental(text) if category in (None, "compute") else None
    return list({rec["slug"]: rec for f in _files() for rec in f.rented(*asked)}.values())[:RENTED] if asked else []


def entries(records: Iterable[dict[str, Any]]) -> Iterator[Entry]:
    from app.catalogue import service

    for rec in records:
        try:
            yield Entry(service.prepare(rec))
        except ValueError:  # an address nobody can open
            continue


def extend(result: dict[str, Any], category: str | None, text: str, *, sort: str, narrowed: bool, typed: str = "", topic: str | None = None) -> dict[str, Any]:
    """Let a page of the database's list go on with the archive. Filters and dates are only known in the database, topics also by their words."""
    from app.catalogue import service

    if narrowed:
        return result
    if sort == "newest" and (fresh := _fresh()):  # some of what came in lately on every page, before the database's own
        size = result["per_page"] // 2
        at, match = (result["page"] - 1) * size, _match(text, topic)
        if category or match:
            new, records = fresh.page(category, match, at, size)
        else:
            new, records = sum(fresh.counts.values()), fresh.mixed(at, size)
        if new:
            result["with_filters"] = result["total"]
            result["items"] = [service.card(e) for e in entries(records)] + result["items"]
            result["total"] += new
            result["pages"] = max(result["pages"], (new + size - 1) // size)
        return result
    if sort not in ("relevance", "popular") or not (category or text.strip()):
        return result
    size, page_no, have = result["per_page"], result["page"], result["total"]
    more, records = page(category, text, max(0, (page_no - 1) * size - have), size - len(result["items"]) if page_no * size > have else 0, topic)
    exact = named(category, typed or text) or rented(category, typed or text) if sort == "relevance" and not topic else []
    if exact:  # what is called just like that, or the machines asked for, goes to the front of the first page and is not shown again further on
        ahead = {rec["slug"] for rec in exact}
        records, more = [rec for rec in records if rec["slug"] not in ahead], max(more, len(exact))
        if page_no == 1:
            wanted = _plain(typed or text)
            same = [x for x in result["items"] if _plain(x["name"]) == wanted]
            result["items"] = same + [service.card(e) for e in entries(exact)] + [x for x in result["items"] if _plain(x["name"]) != wanted]
    if more:
        result["items"] += [service.card(e) for e in entries(records)]
        result["with_filters"] = have  # what filters and their counts are about
        result["total"] = have + more
        result["pages"] = (result["total"] + size - 1) // size
    return result


def go_on(result: dict[str, Any], subcategory: str | None, sort: str, typed: str = "") -> dict[str, Any]:
    """``extend`` for the answer of a search, as it was understood."""
    keep_fresh()
    asked = result["query"]
    category, text = asked["category"], asked["text"] or ""
    topic = topics.asked_for(category, subcategory, asked["filters"])
    if category == "prompts":  # all of them are here, and nothing came in lately
        return extend(result, category, text, sort="relevance", narrowed=False, typed=typed, topic=topic)
    narrowed = bool((subcategory or any(asked["filters"].values())) and not topic or asked["ranges"])
    return extend(result, category, text, sort=sort, narrowed=narrowed, typed=typed, topic=topic)


def entry(slug: str) -> Entry | None:
    return next(entries([rec] if (rec := get(slug)) else []), None)


def detail(slug: str) -> dict[str, Any] | None:
    from app.catalogue import service

    found = entry(slug)
    if found is None:
        return None
    _, alike = page(found["resource_type"], found["name"].replace("-", " "), 0, 7)
    said = Entry(source=found["source"], source_id=found["source_id"], source_url=found["source_url"], fields={})
    return {**service.detail(found, [], [said]), "id": found["slug"], **({"prompt": found["prompt"]} if found.get("prompt") else {}), "versions": [], "releases": [], "works_with": [],
            "alternatives": [service.card(e) for e in entries(alike) if e["slug"] != slug][:6]}


# ------------------------------------------------------------------- fetching --
def _download(url: str, target: Path, etag: str = "") -> str | None:
    """Put the unpacked file in place. Returns its tag, or None when it is still the one we have."""
    import gzip
    import shutil
    import urllib.error
    import urllib.request

    target.parent.mkdir(parents=True, exist_ok=True)
    part = target.with_suffix(f".{os.getpid()}.part")
    request = urllib.request.Request(url, headers={"User-Agent": "Fyndagent-catalogue", **({"If-None-Match": etag} if etag else {})})  # noqa: S310 - our own https address
    try:
        with urllib.request.urlopen(request, timeout=60) as answer, gzip.open(answer) as packed, part.open("wb") as out:  # noqa: S310  # nosec B310
            tag = answer.headers.get("ETag") or ""
            shutil.copyfileobj(packed, out, 1 << 20)
    except urllib.error.HTTPError as exc:
        if exc.code == 304:
            return None
        raise
    check = sqlite3.connect(part)
    whole = check.execute("SELECT count(*) FROM about").fetchone()[0]
    check.close()
    if not whole:
        raise RuntimeError("the file is empty")
    part.replace(target)
    return tag


def fetch() -> int:
    """Download the newest archive, and what was found since, for a host that keeps them with the program."""
    _download(RELEASE, path())
    try:
        _download(FRESH, path().with_name("fresh.db"))
    except (OSError, EOFError, RuntimeError, sqlite3.Error) as exc:  # the servers ask for it by themselves too
        log.warning("fresh: %s", exc)
    return path().stat().st_size


def _refresh() -> None:
    folder = Path(tempfile.gettempdir()) / "fyndagent"
    try:
        if (tag := _download(FRESH, target := folder / f"fresh-{os.getpid()}-{time.time_ns()}.db", _Open.etag)) is not None:
            old = _Open.fresh
            _use(target)
            _Open.etag = tag
            if old and old.where.parent == folder:
                time.sleep(20)  # somebody may be about to open it
                old.where.unlink(missing_ok=True)
    except (OSError, EOFError, RuntimeError, sqlite3.Error) as exc:  # it is asked for again later; the last one stays in use
        log.info("fresh: %s", exc)


def serve() -> None:
    _Open.running = True


def keep_fresh() -> None:
    """Called with every list that is asked for: now and then it looks for a newer file, without making anyone wait."""
    if not _Open.running:
        return
    with _Open.lock:
        if _main() is None or time.monotonic() - _Open.checked < CHECK_SECONDS and _Open.checked:
            return
        _Open.checked = time.monotonic()
    threading.Thread(target=_refresh, daemon=True, name="fresh").start()


if __name__ == "__main__":
    print(f"archive: {fetch() // 10**6} MB, {sum(counts().values()):,} listings")  # noqa: T201
