"""Make the archive of ``app/catalogue/archive.py`` from openly licensed collections and our own export.

    pip install duckdb
    python scripts/build_archive.py own.jsonl.gz archive.db        # runs in .github/workflows/archive.yml

fresh.jsonl.gz beside own.jsonl.gz, what the half-hourly runs found, is taken over too. Beside the archive it leaves known.bin.gz
(what is listed) and built.json (up to when), from which those runs go on.

Read here, each named with its listings and in docs/CATALOGUE.md:
  GitSkills (CC BY 4.0)            distinct SKILL.md files of public repositories, with name and description
  Skills-2M (CC BY 4.0, its index) skills GitSkills does not have: name, description and address
  MCP Toplist (CC BY 4.0)          MCP servers of five registries, merged by the people who publish it
  Plugins Atlas (MIT)              plugins for Claude Code, Codex and Cursor from the marketplaces on GitHub
  ecosyste.ms (CC BY-SA 4.0)       repositories and packages for the smaller categories, by topic and keyword
  Hub Stats (Apache-2.0)           apps, models and datasets on Hugging Face
  GitHub metadata (CC BY 4.0)      every public repository with 3 stars, by Mieaz; those about AI, sorted by shelving.py
  HostedMCP (MIT)                  MCP servers, skills and plugins with a line about each
  ALLAGENTS (CC BY 4.0)            agents that answer by A2A or sell by x402
  ToolDirectory.AI (CC BY 4.0)     AI products
  arXiv (CC0, its metadata)        every paper filed under AI, language, vision, learning, neural computing or robotics
  Papers with Code (CC BY-SA 4.0)  the code of papers, and papers with a task that are not on arXiv
  Daily Papers (CC0)               how many people on Hugging Face liked a paper
  AI Plugin Index (CC BY 4.0)      MCP servers, skills and plugins with a line about each
  Reference Source (CC0)           which servers of the official MCP Registry answer
  Present of AI (CC BY 4.0)        AI products and the companies behind them
  United Compute (CC BY 4.0)       which cloud rents out which GPU
  Awesome AI Agent Stack (CC BY)   repositories sorted by hand, above all for the smaller categories
  LISTS (CC0, CC BY, MIT, Apache)  a hundred and fifty more lists people keep, about harnesses, voice, gateways, memory, testing and more
  Pi packages (Apache-2.0)         extensions, skills and themes for the Pi coding agent, by kth8
  AIToolBuzz (CC BY-SA 4.0)        AI products
  OSSInsight (ODC-BY)              repositories that are newer than the GitHub metadata
  OpenAlex (CC0), by Lassko        articles about AI in journals and at conferences, which arXiv does not have
  ACL Anthology (CC BY 4.0)        papers about language, by KRLabsOrg
  Intelloro (CC BY 4.0)            AI products and agents
  FastGPU (CC BY 4.0)              which cloud rents out which GPU
  papercli (CC BY 4.0)             papers of fourteen conferences and journals, by GenAI4E Lab
  Neuronto (CC BY 4.0)             MCP servers with the tools they name themselves
  Agent Skills Hub (CC BY 4.0)     repositories of skills and servers, with the result of a safety scan
  models.dev (MIT)                 which company serves which model
  gpurentalprices.com (CC BY 4.0)  which cloud rents out which GPU
  GitHub search                    projects of the smaller categories that say what they are but have no topic
  npm and GitLab search            the same, among packages for JavaScript and on GitLab
  Sixteen whole shops (SHOPS)      packages, programs, charts and add-ons for editors and WordPress, whatever has to do with AI
  AwesomeCUA (MIT), by TIGER-Lab   projects where an AI uses a browser or a computer, found by their scans and sorted by us
  bestneoclouds, Kingy, hundredthrun, European Compute Index (CC BY 4.0)  which cloud rents out which GPU
  DataCite (CC0)                   research software about AI that Zenodo and others keep
  prompts.jsonl.gz                 prompts of the collections in app/catalogue/prompt_books.py, read by gather_prompts.py
"""

from __future__ import annotations

import gzip
import html
import io
import json
import lzma
import os
import re
import subprocess
import sys
import tarfile
import tempfile
import time
import unicodedata
import zlib
from array import array
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable, Iterator
from concurrent.futures import Future, ThreadPoolExecutor
from datetime import UTC, date, datetime, timedelta
from functools import lru_cache, partial
from http.client import HTTPException
from pathlib import Path

import duckdb

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.catalogue import archive, ecosystem, shelving  # noqa: E402
from app.catalogue.archive import tidy  # noqa: E402
from app.catalogue.live_addons import stem  # noqa: E402
from app.catalogue.live_registries import image_belongs  # noqa: E402
from app.catalogue.prompt_books import BOOKS  # noqa: E402
from app.intel import market  # noqa: E402

HUB = "hf://datasets/cfahlgren1/hub-stats/"
SKILLS = "hf://datasets/mvaccargiu/gitskills/data/"
SERVERS = "hf://datasets/BIFF-AI/mcptoplist/servers.parquet"
SKILLS_2M = "https://huggingface.co/datasets/zhangdw/skills-2m/resolve/main/skills.db"
PLUGINS = "https://raw.githubusercontent.com/devohmycode/plugins-atlas/main/data/catalog.json.gz"
GITHUB = "hf://datasets/Mieaz/github-repos-metadata-ge3/data/*.parquet"
HOSTED = "https://huggingface.co/datasets/hostedmcp/mcp-servers-dataset/resolve/main/data/"
AGENTS = "https://huggingface.co/datasets/allagents/agent-directory/resolve/main/agents.jsonl.gz"
TOOLS = "https://huggingface.co/datasets/ToolDirectory/ai-tools-and-ai-graveyard/resolve/main/data/ai-tools.json"
MILLIONS = """SELECT owner_slug, repo_slug, github_url, name, substr(json_extract(metadata_json, '$.description'), 1, 400),
                  CAST(json_extract(metadata_json, '$.stars') AS INTEGER) FROM skills WHERE json_valid(metadata_json)"""
ARXIV = "https://huggingface.co/datasets/labofsahil/arXiv-metadata-Dataset/resolve/main/arxiv-metadata.json"  # copied from arXiv's own file every week
PAPERS = [f"https://huggingface.co/datasets/pwc-archive/papers-with-abstracts/resolve/main/data/train-0000{i}-of-00004.parquet" for i in range(4)]
PAPER_CODE = "hf://datasets/pwc-archive/links-between-paper-and-code/data/*.parquet"
DAILY = "hf://datasets/hysts-bot-data/daily-papers"
INDEX = "https://aipluginindex.com/data/listings.json"
ANSWERS = "https://huggingface.co/datasets/referencesource/mcp-server-registry-health/resolve/main/data/endpoints.jsonl"
COMPANIES = "hf://datasets/presentofai/ai-companies/data/ai-companies.csv"
OFFERS = "hf://datasets/united-compute/gpu-prices/data/offers.parquet"
RAW = "https://raw.githubusercontent.com/"
STACK = RAW + "tayyabimam1/awesome-ai-agent-stack/HEAD/categories/{}.md"
SHELVES = {"agent-frameworks-orchestration": "frameworks", "assistants-copilots-personal-agents": "agents", "chat-uis-application-layer": "ui", "coding-agents-harnesses": "coding-agents",
           "computer-use-gui-agents": "browsers", "data-datasets-synthetic-data": "", "deployment-serving-mlops": "", "developer-tools-utilities": "", "document-processing-data-ingestion": "",
           "domain-agents-finance-healthcare-research-more": "agents", "evaluation-observability-code-review": "", "image-video-creative-generation": "", "interpretability-alignment-research": "",
           "local-models-inference-hardware": "local-inference", "mcp-servers-tool-integration": "mcp-servers", "memory-persistent-context": "memory", "model-gateways-routing": "providers",
           "production-architectures-reference-systems": "", "rag-retrieval": "rag", "sandboxes-browsers-computer-use": "", "skills-plugins-context-engineering": "",
           "structured-output-guardrails-safety": "security", "ui-application-layer": "ui", "vision-multimodal": "", "voice-speech-audio": "voice", "workflow-automation": "workflows"}
# A list -> the category of what it holds, or none when it holds all sorts. Each says its licence in its LICENSE file.
LISTS = {"awesome-dsh-plugin/awesome-dsh-plugin": "plugins", "kyrolabs/awesome-ade": "harness", "arjan/awesome-agent-sandboxes": "harness",
         "walkinglabs/awesome-harness-engineering": "harness", "yigitkonur/awesome-webmcp": "browsers", "edwardtay/awesome-scrapers": "browsers", "JuneYaooo/awesome-medical-ai": "",
         "GoekeLab/awesome-genomic-skills": "skills", "philipbankier/awesome-agent-skills": "", "frankxai/awesome-motion-design-agent-skills": "skills",
         "backblaze-labs/awesome-video-generation": "", "Amal-David/awesome-jev": "",  # CC0
         "letta-ai/awesome-letta": "memory", "zenml-io/awesome-open-data-annotation": "tooling", "LHL3341/awesome-claws": "",
         "dipakkr/awesome-ai-engineering": "", "currentslab/awesome-vector-search": "vector-databases", "kairunwen/Awesome-Robot-Use-Agent": "",  # MIT
         "terrytangyuan/awesome-kubeflow": "", "jim-schwoebel/awesome_ai_agents": "",  # Apache-2.0
         "0xsline/awesome-deepseek-harness": "", "weiwei966/awesome-ai-harness": "harness", "backblaze-labs/awesome-agent-infrastructure": "", "fhiltscher/awesome-ai-coding-sandboxes": "",
         "whobot-ai/awesome-voice-agents": "voice", "tugkanboz/awesome-ai-testing": "evaluation", "vonzosten/awesome-LangGraph": "", "taishi-i/awesome-ChatGPT-repositories": "",
         "taishi-i/awesome-japanese-nlp-resources": "", "hanlulong/awesome-ai-for-economists": "",  # CC0
         "0xNyk/awesome-hermes-agent": "", "narrowin/awesome-generative-ui": "ui", "DasterProkio/awesome-ai-companion": "",  # CC BY 4.0
         "sandbaseai/awesome-agent-runtime": "", "ALLBOTSIO/awesome-voice-ai": "voice", "Awesome-llms-labs/awesome-llm-observability": "observability",  # MIT
         "steven2358/awesome-generative-ai": "", "georgezouq/awesome-ai-in-finance": "", "tensorchord/Awesome-LLMOps": "", "Danielskry/Awesome-RAG": "rag",
         "LLMQuant/awesome-trading-agents": "", "Sagargupta16/awesome-mcp-servers": "mcp-servers", "Puliczek/awesome-mcp-security": "security",
         "JackyST0/awesome-agent-skills": "", "jqueryscript/awesome-claude-code": "", "dangkhoasdc/awesome-vector-database": "vector-databases",
         "glincker/awesome-selfhosted-ai": "", "xpaysh/awesome-x402": "", "Yigtwxx/awesome-rag-production": "", "0xNyk/awesome-agent-cortex": "",
         "yzfly/awesome-context-engineering": "", "zackchewa/awesome-china-mcp": "mcp-servers", "Agenta-AI/awesome-ai-agent-platforms": "",
         "cuihuan/awesome-ai-gateway": "providers", "AmanPriyanshu/Awesome-AI-For-Security": "security", "Vvkmnn/awesome-ai-eval": "evaluation",
         "Sami-Uysal/awesome-open-ai-developer-tools": "", "mnemoverse/awesome-agent-memory": "memory", "anhermon/awesome-agent-observability": "observability",
         "yenanjing/awesome-model-routing": "providers", "ai-gateways/awesome-ai-gateways": "providers", "cckuailong/awesome-gpt-security": "security",
         "lobehub/awesome-rsi": "",  # CC0
         "punkpeye/awesome-mcp-servers": "mcp-servers", "wong2/awesome-mcp-servers": "mcp-servers", "soxoj/awesome-osint-mcp-servers": "mcp-servers",
         "punkpeye/awesome-mcp-devtools": "", "rafska/awesome-local-llm": "", "ottosulin/awesome-ai-security": "security", "TalEliyahu/Awesome-AI-Security": "security",
         "RiccardoBiosas/awesome-MLSecOps": "security", "ZeroPointRepo/awesome-hermes-skills": "", "sihyeong/Awesome-LLM-Inference-Engine": "local-inference",
         "NeuraLiying/Awesome-Agent-Harnesses": "harness",  # MIT
         "hashgraph-online/awesome-ai-plugins": "", "rohitg00/awesome-claude-code-toolkit": "", "ccplugins/awesome-claude-code-plugins": "",
         "InftyAI/Awesome-LLMOps": "", "Sri-Krishna-V/awesome-adk-agents": "", "spring-ai-community/awesome-spring-ai": "",  # Apache-2.0
        "0xWelt/awesome-agent-ecosystem": "harness", "1shiharat/awesome-agent-clients": "", "AlexEco1/awesome-eo-agent-benchmarks": "evaluation",
         "CastelDazur/awesome-local-ai": "local-inference", "Ed-Marcavage/awesome-security-agent-harnesses": "security",
         "Egv2/awesome-agentos": "orchestration", "HarnessMD/awesome-agent-capabilities": "", "Lancetnik/awesome-engineering-ai": "",
         "MaxonT/awesome-agent-workflows": "", "MentionNetwork/awesome-agentic-commerce": "", "Mindola-ai/awesome-second-brain": "memory",
         "NipunaRanasinghe/awesome-ai-agents": "", "agamm/awesome-ai-sre": "", "agentrust-io/awesome-ai-governance": "security",
         "ai-gateways/awesome-free-ai-providers": "providers", "aloth/awesome-ai-agents": "", "andyrewlee/awesome-agent-orchestrators": "orchestration",
         "angrykoala/awesome-browser-automation": "browsers", "band-ai/awesome-software-factory": "", "bitrefill/awesome-agentic-payments": "",
         "congvmit/awesome-llm-token-reduction": "", "deepseek-ai/awesome-deepseek-integration": "", "dloss/awesome-agent-sandboxes": "harness",
         "eudk/awesome-ai-tools": "", "fatihkc/awesome-agentic-engineering": "", "frangelbarrera/awesome-ai-agents": "",
         "hammadhaqqani/awesome-devops-ai": "", "hculap/awesome-ai-gtm": "", "jamesmurdza/awesome-ai-devtools": "", "kaushikb11/awesome-llm-agents": "",
         "korchasa/awesome-ai-agents": "", "last9/awesome-sre-agents": "", "mcp-security-project/awesome-agentic-mcp-security": "security",
         "michielhdoteth/awesome-ai-agent-tools": "", "oskar-j/awesome-ai-spotter": "", "samber/awesome-ai-native": "",
         "sthamann/awesome-agentic-commerce": "", "talhaanwarch/awesome-llmops-platforms": "observability", "tdi/awesome-private-ai": "local-inference",
         "thevibeworks/awesome-pi-agent": "", "tonyzedginidze/awesome-opensource-ai": "", "tusKANNy/awesome-agentic-search": "rag",
         "vincentsch/awesome-ai-cli": "", "webmaxru/awesome-microsoft-agent-framework": "", "Piebald-AI/awesome-gemini-cli": "",
         "yeyintminthuhtut/awesome-ai-offensive-security": "security",  # CC0
        "ikaijua/Awesome-AITools": "", "mfornos/awesome-agentic-ai": "", "Gloriaameng/Awesome-Agent-Harness": "harness",  # CC BY 4.0
        "EthicalML/awesome-production-agentic-systems": "", "DevOpsAIguru123/awesome-agentic-devops": "", "ABLingss/awesome-agent-loops": "",
         "Scottcjn/awesome-agents": "", "Snowboard-Software/awesome-ai-analytics": "", "Zijian-Ni/awesome-ai-agents-2026": "", "ai-boost/awesome-a2a": "",
         "ai-for-developers/awesome-ai-coding-tools": "", "slavakurilyak/awesome-ai-agents": "", "pavangudiwada/awesome-ai-sre": "",
         "skyvanguard/awesome-ai-pentesting": "security", "raphabot/awesome-cybersecurity-agentic-ai": "security", "jbesomi/awesome-autonomous-agents": "",
         "frangelbarrera/Awesome-Hacking-with-AI": "security", "jyjyxt/awesome-agent-extensions": "",  # MIT
        "bureado/awesome-agent-runtime-security": "security", "liulanze/awesome-ai-infra": "", "topoteretes/awesome-ai-memory": "memory",
         "XiaomingX/awesome-ai-memory": "memory", "TeleAI-UAGI/Awesome-Agent-Memory": "memory", "IAAR-Shanghai/Awesome-AI-Memory": "memory",
         "opendilab/awesome-ui-agents": "browsers", "LinuxSuRen/awesome-ai": "",  # Apache-2.0
         "mxschmitt/awesome-playwright": "browsers", "AIYantra/awesome-computer-use": "browsers", "ethos-browser/awesome-browser-agents": "browsers",
         "ianwieds/awesome-browser-agents": "browsers", "95percentile/awesome-skydive": "browsers", "lexmount/awesome-moli": "browsers",
         "frankier/awesome-institutional-hpc": "compute", "ai-hpc/awesome-ai-hardware": "compute", "selimaytac/awesome-agent-observability": "observability",
         "danielt69/awesome-agent-observability": "observability", "ianwieds/awesome-agent-observability": "observability",
         "ProdMoh/awesome-ai-cost-tracking": "observability", "Glen-Web-App/best-agent-memory-mcp": "memory", "Glen-Web-App/best-memory-plugins": "memory",
         "tfatykhov/awesome-agent-memory": "memory", "to-real/awesome-agent-harness": "harness", "jamesmurdza/awesome-ai-sandboxes": "harness",
         "ianwieds/awesome-agent-sandboxes": "harness", "ya-luotao/awesome-microsandbox": "harness", "Ar9av/awesome-agent-control-plane": "harness",
         "jackypan1989/awesome-headless-agents": "harness", "Yigtwxx/awesome-claude-multi-agent": "orchestration", "ianwieds/awesome-agent-evals": "evaluation",
         "alleyxd/awesome-llm-evals": "evaluation", "weiwei966/awesome-agent-eval": "evaluation", "V01dMur10c/awesome-agent-rl-environments": "evaluation",
         "hparreao/Awesome-AI-Evaluation-Guide": "evaluation", "ianwieds/awesome-llm-gateways": "providers", "ianwieds/awesome-llm-guardrails": "security",
         "drawerrr-challenge/awesome-ai-safety-projects": "security", "brinhosa/awesome-ai-security": "security", "Joe-B-Security/awesome-prompt-injection": "security",
         "ethicals7s/awesome-local-ai": "local-inference", "amardeeplakshkar/awesome-free-llm-apis": "", "edwardtay/awesome-ai-infrastructure": "",
         "ianwieds/awesome-vibe-coding": "", "ianwieds/awesome-ai-agents": "", "Awesome-llms-labs/awesome-ai-agents": "", "ahmadyan/awesome-personal-agents": "",
         "ahmadyan/awesome-software-factory": "", "rogulia/awesome-agentic-infra": "", "arach/awesome-agent-clients": "", "romanticamaj/awesome-agent-toolkit": "",
         "Wellux/awesome-agent-engineering": "", "0xmsu/awesome-inference-engineering": "", "WagnerAgent/awesome-mcp-servers-devops": "",
         "ianwieds/awesome-agentic-devops": "", "temporalio/awesome-temporal": "", "ShahidYousuf/awesome-job-queues": "",  # CC0
         "supernalintelligence/Awesome-Gui-Agents": "browsers", "yzfly/awesome-computer-use": "browsers",
         "ishandutta2007/Awesome-GPU-Cloud-Serverless-Infrastructure": "compute", "natnew/awesome-agentops": "observability", "cxxz/awesome-agent-memory": "memory",
         "jihoo-kim/awesome-context-engineering": "memory", "msyvr/awesome-agent-sandboxes": "harness", "Awesome-llms-labs/awesome-ai-sandboxes": "harness",
         "bayshier/awesome-agent-harnesses": "harness", "Awesome-llms-labs/awesome-AI-agent-orchestration": "orchestration",
         "Awesome-llms-labs/awesome-multi-agents-workflow": "orchestration", "onejune2018/Awesome-LLM-Eval": "evaluation",
         "serenakeyitan/awesome-ai-agent-benchmarks": "evaluation", "crewAIInc/awesome-crewai": "frameworks", "user1342/Awesome-LLM-Red-Teaming": "security",
         "BerSecHub/awesome-ai-red-team": "security", "natnew/Awesome-Agentic-AI-Security": "security", "awesome-ai-tools/curated-local-ai": "local-inference",
         "dariubs/awesome-workflow-automation": "", "awesome-ai-tools/curated-ai-automation": "", "awesome-ai-tools/curated-ai-agents": "",
         "tonydzi/awesome-verified-agents": "", "EthicalML/awesome-production-machine-learning": "", "mahseema/awesome-ai-tools": "",
         "Amz34/awesome-agent-infrastructure": "", "Epistates/awesome-mcp-devtools": "", "one2nc/awesome-inference-engineering": "",  # MIT
         "taskade/awesome-vibe-coding": "",  # CC BY 4.0
         "enguard-ai/awesome-ai-guardrails": "security", "goabiaryan/awesome-observability": "observability", "meirwah/awesome-workflow-engines": "",
         "akuity/awesome-argo": "", "leenkcool/Blue-Whale-Harness": "",  # Apache-2.0
         "Wellux/awesome-agent-memory": "memory", "Wellux/awesome-mcp-connectors": "", "tornikebolokadze1-cyber/awesome-ai-pulse-georgia": "",
         "bradlishman/awesome-inference-engines": "local-inference", "shinpr/awesome-codex-workflows": "", "ithiria894/awesome-claude-code-workflows": "",
         "chaosync-org/awesome-ai-agent-testing": "evaluation", "lucianosb/awesome-comfyui": "low-code", "KennethanCeyer/awesome-llmops": "",
         "h4ckf0r0day/awesome-ai-web-scraping": "browsers", "rust-unofficial/awesome-rust": "", "jaywcjlove/awesome-mac": "",  # CC0-1.0
         "isekOS/awesome-a2a-agents": "", "sickn33/agentic-awesome-skills": "", "academic/awesome-datascience": "", "avelino/awesome-go": "", "fffaraz/awesome-cpp": "",
         "nik-kale/awesome-autonomous-ops": "", "yh-yao/awesome-edge-ai-agents": "", "bloo-mind/awesome-multi-agent-systems": "",  # MIT
         "nndeploy/awesome-ai-workflow": ""}  # Apache-2.0
ATLAS = RAW + "erson/orchestration-atlas/HEAD/data/projects.csv"  # MIT
DATACITE = "https://api.datacite.org/dois"
DATACITE_ABOUT = ('titles.title:(llm OR llms OR "ai agent" OR "ai agents" OR "machine learning" OR "deep learning" OR "neural network" OR "neural networks" OR rag OR gpu OR chatbot OR "language model" OR "language models") '
                  'OR subjects.subject:("artificial intelligence" OR "machine learning" OR "deep learning" OR llm OR "large language models" OR "ai agents")')
CUA = "https://huggingface.co/datasets/TIGER-Lab/AwesomeCUA/resolve/main/jsonl/github_candidates.jsonl"
NEOCLOUDS = "https://huggingface.co/datasets/bestneoclouds/gpu-cloud-prices/resolve/main/gpu-prices.csv"
KINGY = "https://huggingface.co/datasets/kingy-ai/kingy-gpu-rental-prices/resolve/main/latest.csv"
HUNDRED = "https://huggingface.co/datasets/hundredthrun/gpu-cloud-prices/resolve/main/gpu_prices.csv"
EUROPE = "https://huggingface.co/datasets/eurocomputeindex/european-gpu-cloud-benchmark/resolve/main/providers-europe-2026-12.csv"
EUROPE_CHIPS = {"h100": "H100", "h200": "H200", "b200": "B200", "rtxPro6000": "RTX PRO 6000", "l40s": "L40S"}
N8N = "n8n-community-node-package"
PI = "https://huggingface.co/datasets/kth8/pi-dev-plugins/resolve/main/dataset.jsonl"
BUZZ = "https://huggingface.co/datasets/aitoolbuzz/ai-tools-database-25k-aitoolbuzz/resolve/main/ai_tools_database_25k_aitoolbuzz.csv"
NEWER = "hf://datasets/ossinsight/github-repos/github_repos/github_repos-{}.parquet"  # the last of 29 hold what was made after the GitHub metadata
ARTICLES = "hf://datasets/Lassko/openalex-ai-articles/data/works/*.parquet"
OTHER_FIELDS = "(?i)quantum|solar|photovolt|cryptograph|wireless|chaos"  # OpenAlex files these under AI
ACL = "hf://datasets/KRLabsOrg/acl-anthology-md/metadata/*.parquet"
INTELLORO = "https://huggingface.co/datasets/sultan57/ai-tools-and-agents/resolve/main/intelloro-data.jsonl"
FASTGPU = "hf://datasets/fastgpu/cloud-gpu-prices/gpu-prices-current.csv"
PYPI = "hf://datasets/semvec/pypi-packages/packages_data/*.parquet"
REVIEWED = "hf://datasets/creativityschapiro/openreview_raw/data/*.parquet"
SKILLS_SH = "https://huggingface.co/datasets/tickleliu/all-skills-from-skills-sh/resolve/main/skills.sh.jsonl"
TANOD = "https://huggingface.co/datasets/tanod/mcp-registry-servers/resolve/main/mcp-registry-servers.csv"
VENUES = "hf://datasets/GenAI4ELab/papercli-papers/browse/*/*.parquet"
VERIFIED = "https://huggingface.co/datasets/AgenticResourceDiscovery/verified-mcp-tools/resolve/main/"
GRADES = "hf://datasets/jasonzhuyansen/agent-skills-security-grades/agent-skills-security-grades.parquet"
ABOUT_AI = r"(^| )(cs\.(AI|CL|CV|LG|MA|NE|RO)|stat\.ML)( |$)"
PRODUCTS = {"agents", "browsers", "coding-agents", "compute", "evaluation", "low-code", "memory", "observability", "orchestration", "providers", "rag", "security",
            "tooling", "ui", "vector-databases", "voice", "workflows"}
GONE = {"skypilot"}  # no longer read, because its list has no licence; older exports still have it
PER_REPOSITORY = 60  # a repository with thousands of entries is a copy machine or a flood
Out = tuple[str, str, int, str, str, str | None, str, tuple[str | None, ...]]

db = duckdb.connect()
db.sql("INSTALL httpfs; LOAD httpfs; SET http_retries=8; SET http_timeout=120000; SET preserve_insertion_order=false")


def log(*what: object) -> None:
    print(time.strftime("%H:%M:%S"), *what, flush=True)


def rows(query: str) -> Iterator[tuple]:
    cursor = db.cursor().execute(query)
    while part := cursor.fetchmany(20_000):
        yield from part


def whole(url: str) -> str:
    """Fetch a large file with one request and say where it lies. Read piece by piece, some thousand requests, Hugging Face stops answering."""
    target = Path(tempfile.gettempdir()) / url.rpartition("/")[2]
    for turn in range(6):  # goes on where a broken transfer stopped
        if subprocess.run(["curl", "-fsSL", "-C", "-", "--retry", "5", "-A", "Fyndagent-catalogue", "-o", str(target), url], check=False).returncode == 0:  # noqa: S603, S607 - fixed addresses
            log("fetched", target.name, target.stat().st_size // 10**6, "MB")
            return target.as_posix()
        time.sleep(30 * (turn + 1))
    raise RuntimeError(f"{url} cannot be fetched")


def repository(url: object) -> str:
    found = re.match(r"https?://(?:www\.)?github\.com/([\w.-]+/[\w.-]+)", str(url or ""), re.I)
    return found[1].removesuffix(".git") if found else ""


def host_of(url: object) -> str:
    return str(url or "").lower().partition("://")[2].partition("/")[0].removeprefix("www.")


class Known:
    """What our own entries and the database list already."""

    def __init__(self) -> None:
        self.ids: set[str] = set()
        self.repos: defaultdict[str, set[str]] = defaultdict(set)
        self.skills: set[tuple[str, str]] = set()
        self.plugins: set[tuple[str, str]] = set()  # maker's account and name
        self.marks: set[int] = set()
        self.titles: set[int] = set()  # of papers
        self.clouds: set[str] = set()  # "gpu at cloud"
        self.sites: set[str] = set()  # pages of products, without what follows the host

    def mark(self, kind: str, source: str, ref: str, name: str, repo: str | None) -> bool:
        """Remember an entry. False when we had it, seen from what the half-hourly runs compare too."""
        codes = {archive.key_of("mark", m) for m in ecosystem.marks({"kind": kind, "source": source, "id": ref, "name": name, "repo": repo})}
        new = not codes & self.marks
        self.marks |= codes
        return new

    def add(self, r: dict) -> bool:
        """Remember one of ours for every part of the build. False when we had it."""
        repo = repository(r["repo"]) or repository(r["site"])
        self.ids.add(f"{r['source']}|{r['id']}".lower())
        if repo:
            self.repos[r["kind"]].add(repo.lower())
            self.skills.add((repo.lower(), r["name"].lower()))
        self.sites.add(host_of(r["site"]))
        if r["kind"] == "plugins":
            self.plugins.add(((r["id"].strip("@") if r["source"] == "claude-plugins" else repo).split("/")[0].lower(), r["name"].lower()))
        return self.mark(r["kind"], r["source"], r["id"], r["name"], r["repo"] or (f"https://github.com/{repo}" if repo else None))


def own(file: Path, known: Known) -> list[Out]:
    out: list[Out] = []
    with gzip.open(file, "rt", encoding="utf-8") as lines:
        for line in lines:
            r = json.loads(line)
            if r["source"] in GONE:
                continue
            known.add(r)
            if r["source"] == "docker-hub" and not image_belongs(r["name"], r["summary"] or ""):
                continue
            if not r.get("online"):
                out.append((r["kind"], archive.OWN, r["count"], r["name"], f"{r['source']}|{r['id']}", r["publisher"], tidy(r["summary"], 220),
                            (r["site"], r["repo"], r["source"], r["id"], r["license"], r["pricing"])))
    return out


@lru_cache
def all_stars() -> dict[str, int]:
    return {name.lower(): n or 0 for name, n in rows(f"SELECT full_name, stars FROM '{SKILLS}repos/*.parquet'")}


def plugins(known: Known) -> Iterator[tuple[float, Out]]:
    import urllib.request

    stars, per, texts = all_stars(), Counter(), set()
    with urllib.request.urlopen(PLUGINS, timeout=120) as answer:  # noqa: S310 - a fixed https address
        every = json.loads(gzip.decompress(answer.read()))["plugins"]
    for p in sorted(every, key=lambda p: not p.get("official")):
        shelf = str((p["marketplace"].get("source") or {}).get("repo") or "")
        home = str((p.get("source") or {}).get("repo") or "") or repository(p.get("repository"))
        name, about = tidy(p["name"], 90), tidy(p.get("description"))
        makers = {r.split("/")[0].lower() for r in (shelf, home) if r}
        if not re.fullmatch(r"[\w.-]+/[\w.-]+", shelf) or len(about) < 10 or (name.lower(), about) in texts or any((m, name.lower()) in known.plugins for m in makers):
            continue
        texts.add((name.lower(), about))
        known.plugins |= {(m, name.lower()) for m in makers}
        per[shelf] += 1
        n = stars.get((home or shelf).lower(), 0)
        maker = tidy((p.get("author") or {}).get("name"), 60) or shelf.split("/")[0]
        yield (n + 1) * (100 if p.get("official") else 1) / per[shelf], ("plugins", "plugins-atlas", n, name, f"{shelf}#{p['name']}", maker, about,
                                                                         (home if re.fullmatch(r"[\w.-]+/[\w.-]+", home) and home.lower() != shelf.lower() else "",))


def skills(known: Known) -> Iterator[tuple[float, Out]]:
    stars = all_stars()
    log("repositories", len(stars))
    per: Counter[str] = Counter()

    def take(source: str, repo: str, folder: str, name: object, about: object) -> tuple[float, Out] | None:
        label, text = tidy(name, 90), tidy(about)
        same = (repo.lower(), label.lower())
        if not re.search(r"\w", label) or len(text) < 15 or same in known.skills:
            return None
        known.skills.add(same)
        per[repo] += 1
        n = stars.get(repo.lower(), 0)
        # The second skill of a repository counts half its stars and so on: a page shows many makers, not one.
        return n / per[repo], ("skills", source, n, label, f"{repo}/{folder}".rstrip("/"), repo.split("/")[0], text, ())

    for repo, file, name, about in rows(f"SELECT repo_full_name, path, name, left(description, 400) FROM '{SKILLS}artifacts/*.parquet' WHERE dedup_primary = 1 AND frontmatter_valid = 1"):
        if found := take("gitskills", repo, file.rpartition("/")[0], name, about):
            yield found
    log("after GitSkills", len(known.skills))
    copy = Path("skills-2m.db")
    if not copy.exists():
        import urllib.request

        urllib.request.urlretrieve(SKILLS_2M, copy)  # noqa: S310 - a fixed https address
    import sqlite3

    texts: set[int] = set()
    for owner, repo, url, name, about, n in sqlite3.connect(copy).execute(MILLIONS):
        where = f"{owner}/{repo}"
        text = hash((str(name).lower(), str(about)))
        if text in texts:  # the same skill copied into another repository
            continue
        texts.add(text)
        if where.lower() not in stars:
            stars[where.lower()] = int(n or 0)
        folder = str(url).partition("/tree/")[2].partition("/")[2]
        if found := take("skills-2m", where, folder, name, about):
            yield found
    log("after the two million", len(known.skills))
    for ref, name, about in rows(f"SELECT name, skill_name, left(description, 400) FROM read_json('{whole(SKILLS_SH)}', format='newline_delimited', maximum_object_size=50000000, "
                                 "columns={name: 'VARCHAR', skill_name: 'VARCHAR', description: 'VARCHAR'})"):
        if str(ref).count("/") == 2 and (found := take("skills-sh", ref.rpartition("/")[0], ref.rpartition("/")[2], name, about)):
            rank, (kind, source, n, label, _, owner, text, _) = found
            yield rank, (kind, source, n, label, ref, owner, text, (None, f"https://github.com/{ref.rpartition('/')[0]}", None, "free"))


def servers(known: Known) -> Iterator[tuple[float, Out]]:
    per: Counter[str] = Counter()
    places = ("the official MCP Registry", "Glama", "Smithery", "mcp.so", "PulseMCP")
    for name, url, rank, stars, how, *on in rows(f"SELECT name, repo_url, mcptoplist_rank, repo_stars_current, setup_classification, on_official_mcp_registry, on_glama, on_smithery, "
                                                f"on_mcp_so, on_pulsemcp FROM '{SERVERS}' WHERE is_active AND (repo_url IS NOT NULL OR on_official_mcp_registry) ORDER BY mcptoplist_rank NULLS LAST"):
        repo = repository(url)
        per[repo] += 1
        if (url and not repo) or (repo and (per[repo] > PER_REPOSITORY or repo.lower() in known.repos["mcp-servers"])) or f"mcp-registry|{name}".lower() in known.ids:
            continue
        label = re.sub(r"^(glama|mcp\.so|smithery|pulsemcp)/", "", name)
        maker, _, short = label.rpartition("/")
        listed = [p for p, yes in zip(places, on, strict=True) if yes]
        setup = {"runs_out_of_the_box": " Runs without an account.", "needs_credentials": " Needs a key or an account.", "hosted_remote_auth": " Hosted by its maker; you sign in."}.get(how, "")
        text = f"MCP server listed on {' and '.join(filter(None, [', '.join(listed[:-1]), listed[-1] if listed else 'a registry']))}.{setup}"
        yield -(rank or 10**9), ("mcp-servers", "mcptoplist", stars or 0, tidy(short or label, 90), name, (repo or maker).split("/")[0], text, (repo,))


# What an app can be, beside a tool. A page about a model or a paper is still an app.
APPS = {"voice", "rag", "evaluation", "browsers", "memory", "security", "observability", "orchestration", "low-code", "coding-agents", "agents", "mcp-servers", "ui", "providers"}
# Pages that offer a program to download, mostly game cheats, and mostly malware.
LURE = re.compile(r"(?i)\.exe\b|free download|download (free|now)|\bcracked?\b|for windows (10|11)")
# Data made to measure models. The name has to say so: "evaluation" somewhere in a text says little.
MEASURES = re.compile(r"(?i)\b(\w*bench(mark(s|ing)?)?|\w*leaderboards?|(?!\w*(retri|medi|prim)eval\b)\w+eval|evaluation (set|data|suite))\b")


def hub(known: Known) -> Iterator[tuple[float, Out]]:
    for ref, likes, data in rows(f"SELECT id, likes, cardData FROM '{HUB}spaces.parquet' WHERE likes >= 1 AND NOT coalesce(private, false)"):
        if f"huggingface-spaces|{ref}".lower() in known.ids:
            continue
        try:
            card = json.loads(data or "{}")
        except ValueError:
            card = {}
        org, _, short = ref.partition("/")
        title, about = tidy(card.get("title") or short, 90) or short, tidy(card.get("short_description"))
        if LURE.search(f"{title} {about}") or ecosystem._CHEAT.search(f"{title} {about}"):
            continue
        kind = shelving.shelf(title, f"AI. {about}", []) if about else None
        yield likes, (kind if kind in APPS else "tools", "huggingface-spaces", likes, title, ref, org,
                      about or f"App published by {org} on Hugging Face Spaces.", (tidy(card.get("license"), 40),))
    log("spaces done")
    for ref, downloads, tag, library, tags in rows(f"SELECT id, downloads, pipeline_tag, library_name, tags FROM '{HUB}models.parquet' WHERE (downloads >= 10 OR likes >= 1)"):
        if f"huggingface|{ref}".lower() in known.ids or "/" not in ref:
            continue
        marks = dict(t.split(":", 1) for t in reversed(tags or []) if ":" in t)
        base = next((t.rpartition(":")[2] for t in tags or [] if t.startswith("base_model:") and t.count(":") >= 1), "")
        what = str(tag or "").replace("-", " ").capitalize() or "Model"
        text = f"{what}{' model' if tag else ''}{f' made from {base}' if base else ''}{f', for {library}' if library else ''}."
        yield downloads or 0, ("models", "huggingface", downloads or 0, ref.partition("/")[2], ref, ref.partition("/")[0], tidy(text), (tidy(marks.get("license"), 40),))
    log("models done")
    for ref, downloads, about, tags in rows(f"SELECT id, downloads, left(description, 500), tags FROM '{HUB}datasets.parquet' WHERE (downloads >= 50 OR likes >= 1 OR (downloads >= 20 AND length(description) > 60)) AND NOT coalesce(disabled, false)"):
        if {f"huggingface-datasets|{ref}".lower(), f"huggingface|{ref}".lower()} & known.ids or "/" not in ref:
            continue
        marks = dict(t.split(":", 1) for t in reversed(tags or []) if ":" in t)
        org, _, short = ref.partition("/")
        text = tidy(re.sub(r"See the full description.*", "", str(about or ""), flags=re.S))
        yield downloads or 0, ("evaluation" if MEASURES.search(re.sub(r"[-_./]", " ", short)) else "datasets", "huggingface-datasets", downloads or 0, short, ref, org, text if len(text) > 25 else f"Dataset published by {org} on Hugging Face.", (tidy(marks.get("license"), 40),))


PLAIN = {"Accept": "application/json", "Content-Type": "application/json"}  # a few answer with a web page, or not at all, without these


def _get(url: str, headers: dict[str, str] | None = None) -> bytes:
    """Fetch a small file. A server that is busy for a moment is asked again; a missing file is an error at once."""
    import urllib.request
    from urllib.error import HTTPError

    for turn in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Fyndagent-catalogue", **(headers or {})}), timeout=120) as answer:  # noqa: S310 - fixed https addresses
                return answer.read()
        except (OSError, HTTPException) as exc:  # HTTPError is one too
            if turn == 4 or (isinstance(exc, HTTPError) and exc.code < 500 and exc.code != 429):
                raise
            time.sleep(10 * (turn + 1))
    raise AssertionError


def _lines(url: str) -> list[dict]:
    """A file of JSON lines of one of the smaller collections, or one document with a list of tools."""
    data = _get(url)
    text = (gzip.decompress(data) if url.endswith(".gz") else data).decode("utf-8")
    return next(v for v in json.loads(text).values() if isinstance(v, list)) if url.endswith(".json") else [json.loads(line) for line in text.split("\n") if line.strip()]


def hosted(known: Known) -> Iterator[tuple[float, Out]]:
    """Servers, skills and plugins with a line their editors wrote, so before the collections that only know the name."""
    page, per = "https://hostedmcp.org/", Counter()
    ours = set(known.repos["mcp-servers"])
    for kind, file in (("mcp-servers", "servers"), ("skills", "skills"), ("plugins", "plugins")):
        for r in sorted(_lines(f"{HOSTED}{file}.jsonl"), key=lambda r: -(r.get("stars") or 0)):
            repo, name, text = repository(r.get("repo") or r.get("marketplace_repo")), tidy(r["name"], 90), tidy(r.get("summary"))
            low, maker = repo.lower(), repo.split("/")[0]
            if not repo or len(text) < 15 or not str(r["url"]).startswith(page):
                continue
            site = f"https://github.com/{repo}"
            if kind == "mcp-servers":
                listed = f"mcp-registry|{r.get('registry_name')}".lower()
                if low in ours or listed in known.ids:
                    continue
                known.ids.add(listed)
                known.repos[kind].add(low)
            elif kind == "skills":
                name = name.rpartition(":")[2] or name
                if (low, name.lower()) in known.skills:
                    continue
                known.skills.add((low, name.lower()))
                site = archive.TREE.format(*repo.split("/"), str(r.get("path") or "").strip("/")).rstrip("/")
            else:
                if (maker.lower(), name.lower()) in known.plugins:
                    continue
                known.plugins.add((maker.lower(), name.lower()))
            per[kind, low] += 1
            if per[kind, low] <= PER_REPOSITORY:
                n, licence = r.get("stars") or 0, r.get("license")
                yield n / per[kind, low], (kind, "hostedmcp", n, name, r["url"].removeprefix(page), maker, text, (site, f"https://github.com/{repo}", None if licence == "Other" else licence, "free" if kind != "mcp-servers" else None))


def directories(known: Known) -> Iterator[tuple[float, Out]]:
    """Agents and products with a site of their own."""
    seen, per = set(), Counter()
    for r in _lines(AGENTS):
        is_ = r.get("is_known") or {}
        doors = [str(e.get("url") or "") for e in r.get("endpoints") or []]
        name, text = tidy(r["name"], 90), tidy(r.get("description"))
        # What only speaks MCP is a server, and those come from their registries.
        if (is_.get("mcp") and not (is_.get("a2a") or is_.get("x402"))) or len(text) < 25 or not doors or name.lower() in seen:
            continue
        seen.add(name.lower())
        host = next((re.match(r"https://[^/?#]+", d)[0] for d in doors if d.startswith("https://")), None)
        per[host and ".".join(host.split(".")[-2:])] += 1  # one of them has hundreds of machine-made agents
        if host and per[".".join(host.split(".")[-2:])] <= PER_REPOSITORY:
            maker = host.removeprefix("https://").removeprefix("www.")
            yield 2 * bool((r.get("is_answering") or {}).get("a2a")), ("agents", "allagents", 0, name, r["slug"], maker, text, (f"https://{host.removeprefix('https://')}/", None, None, "usage-based" if is_.get("x402") else None))
    for r in _lines(TOOLS):
        site, text = str(r.get("visitURL") or ""), tidy(r.get("description"))
        if site.startswith("https://") and len(text) > 20:
            known.sites.add(host_of(site))
            price = {"free": "free", "freemium": "freemium", "free trial": "freemium", "paid": "paid"}.get(str(r.get("pricingModel") or "").lower())
            yield 50 + 10 * (r.get("editorScore") or 0), ("tools", "tooldirectory", 0, tidy(r["name"], 90), r["url"].rpartition("/")[2], site.split("/")[2].removeprefix("www."), text, (site, None, None, price))


def plugin_index(known: Known) -> Iterator[tuple[float, Out]]:
    """Servers, skills and plugins of the AI Plugin Index that nobody else had, with the line its editors wrote."""
    page, per = "https://aipluginindex.com/", Counter()
    ours = set(known.repos["mcp-servers"])
    for r in sorted(_lines(INDEX), key=lambda r: -(r.get("stars") or 0)):
        kind = {"mcp": "mcp-servers", "skill": "skills", "plugin": "plugins"}.get(r["type"])
        repo, name, text = repository(r.get("repository")), tidy(r["name"], 90), tidy(r.get("description"))
        low, maker = repo.lower(), repo.split("/")[0]
        if not kind or not repo or len(text) < 15 or not str(r["url"]).startswith(page):
            continue
        if kind == "mcp-servers":
            if low in ours:
                continue
            known.repos[kind].add(low)
        else:
            had, one = (known.skills, (low, name.lower())) if kind == "skills" else (known.plugins, (maker.lower(), name.lower()))
            if one in had:
                continue
            had.add(one)
        per[kind, low] += 1
        if per[kind, low] <= PER_REPOSITORY:
            n, licence = r.get("stars") or 0, r.get("licence")
            site = f"https://github.com/{repo}"
            yield n / per[kind, low], (kind, "pluginindex", n, name, r["url"].removeprefix(page), maker, text, (site, site, None if licence == "NOASSERTION" else licence, "free" if kind != "mcp-servers" else None))


def answering(known: Known) -> Iterator[tuple[float, Out]]:
    """Servers of the official registry that answered when Reference Source last called, and that no other list has."""
    per: Counter[str] = Counter()
    for r in _lines(ANSWERS):
        name, host, n = str(r["name"]), str(r["host"]), r.get("tools") or 0
        if r["verdict"] not in ("healthy", "gated") or f"mcp-registry|{name}".lower() in known.ids:
            continue
        maker, _, short = name.rpartition("/")
        per[host] += 1
        if per[host] > PER_REPOSITORY or not known.mark("mcp-servers", "mcp-registry", name, name, None):
            continue
        how = f"answers with {n} tool{'s' if n != 1 else ''}" if r["verdict"] == "healthy" else "answers, and asks you to sign in"
        yield n - 10**9, ("mcp-servers", "mcp-health", 0, tidy(short, 90), name, maker, f"MCP server at {host}. It {how} (called on {r['last_probe']}).", ())


def companies(known: Known) -> Iterator[tuple[float, Out]]:
    """AI products by the companies that make them. What the text says decides about the category, else it is a tool."""
    for ref, name, site, text, listed in rows(f"SELECT presentofai_url, name, website, one_liner, listing_type FROM read_csv('{COMPANIES}', header=true, all_varchar=true)"):
        host, text = host_of(site), tidy(text).lstrip(",. ")
        if not str(site).startswith("https://") or len(text) < 25 or host in known.sites:
            continue
        known.sites.add(host)
        kind = shelving.shelf(name, text, [])
        yield 10 * (listed == "spotlight"), (kind if kind in PRODUCTS else "tools", "presentofai", 0, tidy(name, 90), ref.removeprefix("https://presentofai.com/"), host, text, (site, None, None, None))


def offers(known: Known) -> Iterator[tuple[float, Out]]:
    """One entry for every GPU at every cloud. No prices: they change within the hour."""
    for gpu, ref, vendor, memory, cloud, cloud_id, site, most, spot, here in rows(
            f"SELECT gpu_name, gpu_id, any_value(vendor), max(vram_gb), provider_name, provider_id, any_value(provider_url), max(gpu_count), bool_or(pricing = 'spot'), bool_or(in_stock) "
            f"FROM '{OFFERS}' WHERE fresh GROUP BY gpu_name, gpu_id, provider_name, provider_id ORDER BY ALL"):
        if str(site).startswith("https://"):
            text = f"Rent the {vendor} {gpu} {f'with {float(memory):g} GB ' if memory else ''}at {cloud}, {f'up to {most} in one machine' if most > 1 else 'one in a machine'}{', also as cheaper spot machines' if spot else ''}."
            known.clouds.add(_same(f"{gpu} at {cloud}"))
            yield int(here), ("compute", "united-compute", 0, f"{gpu} at {cloud}", f"{cloud_id}/{ref}", cloud, text, (site, None, None, "usage-based"))


def _same(text: str) -> str:
    return re.sub(r"(?i)nvidia|amd|geforce|[^a-z0-9]+", "", text.lower())


def more_offers(known: Known) -> Iterator[tuple[float, Out]]:
    for gpu, ref, memory, cloud, cloud_id, site, here in rows(
            f"SELECT any_value(gpu_model), gpu_slug, max(TRY_CAST(vram_gb AS DOUBLE)), any_value(provider_label), provider, min(source_url), sum(TRY_CAST(available_count AS INTEGER)) "
            f"FROM read_csv('{FASTGPU}', header=true, all_varchar=true) WHERE source_url LIKE 'https://%' GROUP BY gpu_slug, provider ORDER BY ALL"):
        if gpu and cloud and _same(f"{gpu} at {cloud}") not in known.clouds:
            text = f"Rent the {gpu} {f'with {memory:g} GB ' if memory and 'GB' not in gpu else ''}at {cloud}."
            yield int(bool(here)), ("compute", "fastgpu", 0, tidy(f"{gpu} at {cloud}", 90), f"{cloud_id}/{ref}", cloud, text, (site, None, None, "usage-based"))


def rented(known: Known) -> Iterator[tuple[float, Out]]:
    seen = set()
    for o in market.read_rent(json.loads(_get(market.ADDRESSES["rent"])))["offers"]:
        name = f"{o['gpu_name']} at {o['cloud']}"
        if (o["gpu"], o["cloud_id"]) not in seen and _same(name) not in known.clouds:
            seen.add((o["gpu"], o["cloud_id"]))
            text = f"Rent the {o['gpu_name']} {f'with {o['memory_gb']:g} GB ' if o['memory_gb'] and 'GB' not in o['gpu_name'] else ''}at {o['cloud']}."
            yield 0, ("compute", "gpurentalprices", 0, name, f"{o['cloud_id']}/{o['gpu']}", o["cloud"], text, (o["url"], None, None, "usage-based"))


TAKES = {"text": "text", "image": "images", "audio": "sound", "video": "video", "pdf": "PDFs"}


def hosting(known: Known) -> Iterator[tuple[float, Out]]:
    """One entry for every model at every company that serves it. No prices: the site reads them every few hours."""
    for m in market.read_hosts(json.loads(_get(market.ADDRESSES["hosts"]))):
        for o in m["offers"]:
            if not o["docs"]:
                continue
            takes = [TAKES[t] for t in m["takes"] or [] if t in TAKES]
            text = (f"Use {m['name']} through {o['host']}." + (f" It takes {' and '.join([', '.join(takes[:-1]), takes[-1]] if takes[1:] else takes)}" if takes else " It takes requests")
                    + (f", up to {o['context']:,} tokens at once" if o["context"] else "") + "." + (" Works with programs made for OpenAI." if o["openai_compatible"] else "")
                    + (" The model's weights are open." if m["open_weights"] else ""))
            yield m["hosts"] / 100, ("providers", "models-dev-hosts", 0, tidy(f"{m['name']} at {o['host']}", 90), f"{o['host_id']}/{m['key']}", o["host"], text,
                                     (o["docs"], None, None, "usage-based" if o["input"] else None))


def intelloro(known: Known) -> Iterator[tuple[float, Out]]:
    price = {"FREE": "free", "FREEMIUM": "freemium", "PAID": "paid", "USAGE_BASED": "usage-based"}
    for r in _lines(INTELLORO):
        site, text, page = str(r.get("website_url") or ""), tidy(r.get("tagline")), str(r.get("url") or "")
        host = host_of(site)
        if not site.startswith("https://") or len(text) < 20 or host in known.sites or not page.startswith("https://intelloro.com/"):
            continue
        known.sites.add(host)
        kind = shelving.shelf(r["name"], f"AI. {text}", [])
        yield 1, ("agents" if r.get("type") == "agent" else kind if kind in PRODUCTS else "tools", "intelloro", 0, tidy(r["name"], 90), page.removeprefix("https://intelloro.com/"),
                  tidy(r.get("companyName"), 60) or host, text, (site, None, None, price.get(str(r.get("pricing_type")))))


def packages(known: Known) -> Iterator[tuple[float, Out]]:
    """AI packages for Python that people download. Most of the half million have nothing to do with AI."""
    copied = Copies()
    for name, about, words, links, home, licence, weekly in rows(
            f"SELECT name, left(summary, 400), left(keywords, 300), project_urls, home_page, coalesce(license_expression, left(license, 60)), recent_7d_downloads FROM '{PYPI}' "
            "WHERE length(summary) >= 20 AND recent_7d_downloads >= 20 ORDER BY recent_7d_downloads DESC, name"):
        kind = shelving.shelf(name, about, [w.strip().lower().replace(" ", "-") for w in re.split(r"[,;]", words or "")])
        places = [str(link).partition(",")[2].strip() for link in links or []] + [str(home or "")]
        repo = next((r for place in places if (r := repository(place)) and not r.lower().startswith("sponsors/")), "")
        if not kind or f"pypi|{name}".lower() in known.ids or ecosystem.generated(repo.partition("/")[0], weekly) or copied(about):
            continue
        link = f"https://github.com/{repo}" if repo else None
        if known.mark(kind, ecosystem.SOURCE, f"pypi/{name}", name, link):
            yield weekly / 1000, (kind, "pypi-packages", weekly, tidy(name, 90), name, repo.partition("/")[0], tidy(about), (None, link, tidy(licence, 40) or None, "free"))


def reviewed(known: Known) -> Iterator[tuple[float, Out]]:
    """Papers discussed in the open before a conference, with their reviews."""
    for ref, name, about, authors, venue, year in rows(
            f"SELECT forum_id, any_value(forum_title), left(any_value(forum_abstract), 500), any_value(forum_authors), any_value(venue), TRY_CAST(any_value(year) AS INTEGER) FROM '{REVIEWED}' GROUP BY forum_id ORDER BY forum_id"):
        name, text = tidy(_plain(name), 200), tidy(_plain(about), 200)
        if len(name) > 12 and len(text) > 40 and year and re.fullmatch(r"[\w-]+", ref) and _title(name) not in known.titles:
            known.titles.add(_title(name))
            yield (year - 2000) * 12, ("research", "openreview", 0, name, ref, tidy(", ".join(authors or []), 60) or None, text, (None, None, None, "free"))


def tanod(known: Known) -> Iterator[tuple[float, Out]]:
    """Servers of the official MCP Registry that no other part of the build has."""
    for name, title, about, repo in rows(f"SELECT name, title, left(description, 400), repository_url FROM read_csv('{TANOD}', header=true, all_varchar=true) WHERE status = 'active' AND length(description) >= 20 ORDER BY name"):
        maker, _, short = name.rpartition("/")
        repo = repository(repo)
        link = f"https://github.com/{repo}" if repo else None
        if f"mcp-registry|{name}".lower() not in known.ids and repo.lower() not in known.repos["mcp-servers"] and known.mark("mcp-servers", "mcp-registry", name, title or short, link):
            yield 0, ("mcp-servers", "tanod", 0, tidy(title or short, 90), name, repo.partition("/")[0] or maker, tidy(about), (None, link, None, None))


def venues(known: Known) -> Iterator[tuple[float, Out]]:
    """Papers of the large conferences, linked to the page of the conference itself."""
    for venue, year, name, about, link in rows(f"SELECT venue, year, title, left(snippet, 500), url FROM '{VENUES}' WHERE url LIKE 'https://%' AND title NOT LIKE 'Proceedings of%' ORDER BY url"):
        name, text = tidy(_plain(name), 200), tidy(_plain(about), 200)
        if len(name) > 12 and year and _title(name) not in known.titles:
            known.titles.add(_title(name))
            yield (year - 2000) * 12, ("research", "papercli", 0, name, link, None, text if len(text) > 40 else f"Paper at {venue} {year}.", (link, None, None, "free"))


def verified(known: Known) -> Iterator[tuple[float, Out]]:
    """Servers that were asked which tools they have. What they answered says more than any directory."""
    tools: defaultdict[str, list[str]] = defaultdict(list)
    for server, tool in rows(f"SELECT server, tool FROM read_json('{whole(VERIFIED + 'tools.jsonl.gz')}', format='newline_delimited', columns={{server: 'VARCHAR', tool: 'VARCHAR'}}) WHERE length(tool) < 60"):
        if len(tools[server]) < 5:
            tools[server].append(tool)
    per: Counter[str] = Counter()
    for r in _lines(VERIFIED + "servers.jsonl.gz"):
        _, _, maker, _, short, *_ = (*str(r["server"]).split(":"), *[""] * 5)
        host, name, n = host_of(r["endpoint"]), tidy(r["name"].rpartition("/")[2] or short, 90), r["tools"] or 0
        if r["outcome"] not in ("answers", "sign_in") or not maker or not name or host.endswith((".trycloudflare.com", ".ngrok-free.app", "github.com")) or f"mcp-registry|{maker}/{short}".lower() in known.ids:
            continue
        names = tools.get(r["server"], [])
        if r["outcome"] == "answers" and not names:
            continue
        operator = ".".join(host.split(".")[-2:])
        per[operator] += 1
        if per[operator] > PER_REPOSITORY or not known.mark("mcp-servers", "mcp-registry", f"{maker}/{short}", name, None):
            continue
        about = f"MCP server at {host}. It has {n} tool{'s' if n != 1 else ''}: {', '.join(names)}{' and more' if n > len(names) else ''}." if names else f"MCP server at {host}. It answers, and asks you to sign in."
        yield n - 10**9, ("mcp-servers", "neuronto", 0, name, f"{maker}/{short}", maker, tidy(about), (f"https://{host}", None, None, None))


GRADED = {"mcp-server": ("mcp-servers", "an MCP server"), "claude-skill": ("skills", "a skill for Claude"), "codex-skill": ("skills", "a skill for Codex"), "agent-tool": ("tools", "a tool for AI agents")}
SAID = {"safe": "found nothing serious", "caution": "advises care", "unsafe": "calls it UNSAFE", "reject": "warns against using it"}


def graded(known: Known) -> Iterator[tuple[float, Out]]:
    """Repositories of skills and servers that Agent Skills Hub scanned. Those it did not scan say nothing and are left out."""
    for repo, category, stars, grade, language, licence in rows(
            f"SELECT repo_full_name, category, stars, security_grade, language, license FROM '{GRADES}' WHERE security_grade IN ('safe', 'caution', 'unsafe', 'reject') ORDER BY stars DESC, repo_full_name"):
        kind, what = GRADED.get(category, ("", ""))
        maker, _, name = repo.partition("/")
        link = f"https://github.com/{repo}"
        if not kind or any(repo.lower() in seen for seen in known.repos.values()) or not known.mark(kind, "github", repo, name, link):
            continue
        about = f"Listed by Agent Skills Hub as {what}{f', written in {language}' if language else ''}. Its safety scan {SAID[grade]} (July 2026)."
        yield stars / 100 - 10**6, (kind, "agentskillshub", stars, tidy(name, 90), repo, maker, about, (link, link, None if licence in (None, "NOASSERTION") else tidy(licence, 40), "free"))


def _title(text: str) -> int:
    return hash(re.sub(r"\W+", "", text.lower()))


def articles(known: Known) -> Iterator[tuple[float, Out]]:
    """Papers that are not on arXiv: at the conferences about language, then in journals. The more a paper is cited, the further up."""
    for ref, name, about, authors, venue, year in rows(f"SELECT anthology_id, title, left(abstract_raw, 500), author_string, venue, TRY_CAST(year AS INTEGER) FROM '{ACL}' WHERE bibtype IN ('article', 'inproceedings') AND anthology_id NOT LIKE '%.pdf'"):
        name, text = tidy(_plain(name), 200), tidy(_plain(about), 200)
        if len(name) > 12 and year and _title(name) not in known.titles:
            known.titles.add(_title(name))
            venue = ", ".join(venue) if isinstance(venue, list) else venue
            yield (year - 2000) * 12, ("research", "aclanthology", 0, name, ref, tidy(authors, 60) or None, text if len(text) > 40 else f"Paper of {year}{f' at {venue.upper()}' if venue else ''}.", (None, None, None, "free"))
    for doi, name, about, cited, year, open_ in rows(f"SELECT doi, title, left(abstract, 500), cited_by_count, publication_year, is_oa FROM '{ARTICLES}' WHERE doi LIKE 'https://doi.org/%' "
                                                     f"AND NOT regexp_matches(coalesce(topic_name, ''), '{OTHER_FIELDS}') AND length(abstract) > 80"):
        name = tidy(_plain(name), 200)
        if len(name) > 12 and "arxiv" not in doi.lower() and _title(name) not in known.titles:
            known.titles.add(_title(name))
            yield (year - 2000) * 12 + min(cited or 0, 600) / 4, ("research", "openalex", 0, name, doi.removeprefix("https://doi.org/"), None, tidy(_plain(about), 200), (None, None, None, "free" if open_ else None))


def _plain(text: object) -> str:
    """Without the TeX of accents, braces and mathematics: Bal\\'azs is Balázs."""
    marks = {"`": "\u0300", "'": "\u0301", "^": "\u0302", "~": "\u0303", '"': "\u0308", "c": "\u0327", "v": "\u030c", "H": "\u030b", "u": "\u0306", "=": "\u0304", ".": "\u0307", "k": "\u0328"}
    said = re.sub(r"\\([`'^~\"=.])\s*\{?\\?([A-Za-z])\}?|\\([cvHuk])\{([A-Za-z])\}", lambda m: unicodedata.normalize("NFC", (m[2] or m[4]) + marks[m[1] or m[3]]), str(text or ""))
    said = re.sub(r"\\(?:text|math|emph|bf|it|rm|tt|sc)[a-z]*\b", "", said)
    return re.sub(r"[{}$]", "", re.sub(r"\\([oOlL])\b\s?", lambda m: dict(zip("oOlL", "øØłŁ", strict=True))[m[1]], said)).replace("\\ss", "ß")


def _maker(authors: object) -> str:
    first, *others = re.split(r",\s*|\s+and\s+", re.sub(r"\s*\([^)]*\)?", "", tidy(_plain(authors), 400)))
    return tidy(first, 60) + (" and others" if others else "")


def papers(known: Known) -> Iterator[tuple[float, Out]]:
    """Papers about AI: those people liked or built upon first, then the newest."""
    code: dict[str, tuple[str, int]] = {}
    for paper, repo, n in rows(f"SELECT paper_arxiv_id, first(repo_url ORDER BY is_official DESC, mentioned_in_paper DESC, repo_url), count(DISTINCT repo_url) FROM '{PAPER_CODE}' "
                               "WHERE paper_arxiv_id IS NOT NULL AND repo_url LIKE 'https://%' GROUP BY 1"):
        code[paper] = (repo, n)
    liked: dict[str, int] = {}
    for paper, repo, n in rows(f"SELECT p.arxiv_id, p.github, coalesce(s.upvotes, 0) FROM read_json('{DAILY}/data.json') p LEFT JOIN read_json('{DAILY}-stats/data.json') s USING (arxiv_id)"):
        liked[paper] = n
        if repository(repo):
            code[paper] = (repo, code.get(paper, ("", 1))[1])
    log("papers with code", len(code), "liked", len(liked))

    seen: set[str] = set()
    file = whole(ARXIV)
    for ref, title, about, authors, licence in rows(
            f"SELECT id, title, left(abstract, 500), authors, license FROM read_json('{file}', format='newline_delimited', columns={{id: 'VARCHAR', title: 'VARCHAR', "
            f"abstract: 'VARCHAR', authors: 'VARCHAR', license: 'VARCHAR', categories: 'VARCHAR'}}) WHERE regexp_matches(categories, '{ABOUT_AI}')"):
        if ref in seen or not tidy(title):
            continue
        seen.add(ref)
        known.titles.add(_title(tidy(_plain(title), 200)))
        month = int(ref[:2]) * 12 + int(ref[2:4]) if re.match(r"\d{4}\.", ref) else 0
        repo, copies = code.get(ref, ("", 0))
        cc = re.match(r"https?://creativecommons\.org/(?:licenses|publicdomain)/([a-z-]+)/([\d.]+)", licence or "")
        yield (12 * liked.get(ref, 0) + 12 * min(copies, 200) + month,
               ("research", "arxiv", liked.get(ref, 0), tidy(_plain(title), 200), ref, _maker(authors), tidy(_plain(about), 200),
                (None, repo or None, f"CC {'0' if cc[1] == 'zero' else cc[1].upper()} {cc[2]}" if cc else None, "free")))
    Path(file).unlink()
    log("arXiv done", len(seen))
    parts = [whole(p) for p in PAPERS]
    titles: set[str] = set()
    for ref, title, about, authors, site in rows(f"SELECT paper_url, title, left(abstract, 500), authors, url_abs FROM read_parquet({parts}) WHERE arxiv_id IS NULL AND len(tasks) > 0"):
        name, text = tidy(_plain(title), 200), tidy(_plain(about), 200)
        if len(name) > 8 and len(text) > 40 and str(site).startswith("https://") and name.lower() not in titles:
            titles.add(name.lower())
            known.titles.add(_title(name))
            yield 0, ("research", "paperswithcode", 0, name, ref.rpartition("/")[2], _maker(", ".join(authors or [])), text, (site, None, None, "free"))


def github(known: Known) -> Iterator[tuple[float, Out]]:
    copied = Copies()
    for full, about, topics, stars, licence in rows(f"SELECT full_name, left(description, 600), topics, stars, license FROM '{GITHUB}' WHERE length(description) >= 20 ORDER BY stars DESC"):
        owner, _, name = str(full).partition("/")
        kind = shelving.shelf(name, about, topics)
        if kind and not ecosystem.generated(owner, stars or 0) and not copied(about) and known.mark(kind, "github-index", full, name, f"https://github.com/{full}"):
            yield stars or 0, (kind, "github-index", stars or 0, name, full, owner, tidy(about), (None, f"https://github.com/{full}", tidy(licence, 40) or None, None))


ENTRY = re.compile(r"^\s*(?:[-*+]|\|)[^\[]*\[([^\]]+)\]\((https://github\.com/[\w.-]+/[\w.-]+)/?\)(.*)$", re.M)


def entries(page: str) -> Iterator[tuple[str, str]]:
    """Repository and the line about it, from a list in Markdown: points or table rows."""
    for _, url, rest in ENTRY.findall(page):
        rest = re.sub(r"!\[[^\]]*\]\([^)]*\)|<[^>]+>|\bby \[[^\]]+\]\([^)]*\)", " ", rest)  # badges and makers
        rest = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", rest)
        said = max((c for c in rest.split("|") if not c.strip().startswith("`")), key=len, default="") if "|" in rest else rest  # the longest cell says what it is
        said = re.sub(r"\(?~?[\d.,]+k?\+? ?⭐\)?|⭐ ?~?[\d.,]*k?\+?", "", re.sub(r"[*`]", "", said))
        yield repository(url), tidy(re.sub(r"^[^\w(\"']+", "", said).strip(" -–—:|.·"))


def _page(url: str) -> str:
    return _get(url).decode("utf-8", "replace")


def lists(known: Known) -> Iterator[tuple[float, Out]]:
    """What people sorted by hand. It comes before the large indexes, because a person's category beats a guessed one."""
    import csv

    found: dict[str, tuple[str, str, str, str]] = {}

    def keep(source: str, kind: str, repo: str, text: str, topics: list[str]) -> None:
        guess = shelving.shelf(repo.partition("/")[2], text, topics)
        if len(text) > 19 and repo.count("/") == 1 and (kind or guess) and not re.search(r"(?i)awesome|course|tutorial", repo):
            found.setdefault(repo.lower(), (source, kind or guess or "", repo, text))

    for name, kind in SHELVES.items():
        for repo, text in entries(_page(STACK.format(name))):
            keep("agentstack", kind, repo, text, [])
    for name, kind in LISTS.items():
        try:
            try:
                page = _page(f"{RAW}{name}/HEAD/README.md")
            except OSError:
                page = _page(f"{RAW}{name}/HEAD/readme.md")
        except OSError as exc:  # taken down or renamed: the others go on
            log("no list", name, exc)
            continue
        for repo, text in entries(page):
            keep("curated", kind, repo, text, [])
    for r in csv.DictReader(_page(ATLAS).splitlines()):
        if r["status"] not in ("Unavailable", "Archived"):
            keep("curated", "orchestration" if r["category"] in ("swarms", "tasks") else "", r["repo"], tidy(r["description"]), r["topics"].split(";"))
    db.execute("CREATE OR REPLACE TEMP TABLE wanted (name TEXT)")
    db.executemany("INSERT INTO wanted VALUES (?)", [(n,) for n in found])
    stars = {n: s or 0 for n, s in db.execute(f"SELECT lower(full_name), max(stars) FROM '{GITHUB}' WHERE lower(full_name) IN (SELECT name FROM wanted) GROUP BY 1").fetchall()}
    for low, (source, kind, repo, text) in found.items():
        owner, _, name = repo.partition("/")
        if known.mark(kind, source, repo, name, f"https://github.com/{repo}"):
            n = stars.get(low, 0)
            yield max(n, 20), (kind, source, n, name, repo, owner, text, (None, f"https://github.com/{repo}", None, None))


def pi(known: Known) -> Iterator[tuple[float, Out]]:
    for r in _lines(PI):
        name, text, repo = str(r["name"]), tidy(r.get("description")), repository(r.get("repo_url"))
        low = (repo.split("/")[0].lower(), name.lower())
        if len(text) < 20 or low in known.plugins:
            continue
        known.plugins.add(low)
        site = f"https://github.com/{repo}" if repo else None
        yield (r.get("downloads_monthly") or 0) / 100, ("plugins", "pi-plugins", r.get("downloads_monthly") or 0, tidy(name, 90), name, tidy(r.get("author"), 60), text, (r.get("npm_url"), site, None, "free"))


def buzz(known: Known) -> Iterator[tuple[float, Out]]:
    """Products no other directory has. The text decides about the category, else it is a tool."""
    file = whole(BUZZ)
    for name, page, site, text in rows(f"SELECT Name, Link, Website, \"Short Description\" FROM read_csv('{file}', header=true, all_varchar=true, ignore_errors=true) WHERE Status = 'OK'"):
        host, text = host_of(site), tidy(text)
        if not str(site).startswith("https://") or len(text) < 40 or "." not in host or host in known.sites or shelving._ADULT.search(f"{name} {text}") or not str(page).startswith("https://aitoolbuzz.com/"):
            continue
        known.sites.add(host)
        kind = shelving.shelf(name, f"AI. {text}", [])
        yield 0, (kind if kind in PRODUCTS else "tools", "aitoolbuzz", 0, tidy(name, 90), page.removeprefix("https://aitoolbuzz.com/"), host, text, (site, None, None, None))


def newer(known: Known) -> Iterator[tuple[float, Out]]:
    """Repositories with 3 stars made since the GitHub metadata was collected."""
    copied, files = Copies(), [NEWER.format(n) for n in (26, 27, 28)]
    for full, about, stars, licence in rows(f"SELECT repo_name, left(description, 600), stars, license FROM read_parquet({files}) WHERE stars >= 3 AND length(description) >= 20 "
                                            "AND NOT coalesce(is_fork, false) AND NOT coalesce(is_archived, false) AND NOT coalesce(is_deleted, false) ORDER BY stars DESC"):
        owner, _, name = str(full).partition("/")
        kind = None if "apimart" in f"{full} {about}".lower() else shelving.shelf(name, about, [])  # hundreds of adverts for one shop
        if kind and not ecosystem.generated(owner, stars) and not copied(about) and known.mark(kind, "ossinsight", full, name, f"https://github.com/{full}"):
            yield stars, (kind, "ossinsight", stars, name, full, owner, tidy(about), (None, f"https://github.com/{full}", tidy(licence, 40) or None, None))


def _ask(url: str) -> dict:
    """One answer of ecosyste.ms. It allows 5,000 questions an hour and says how many are left."""
    import urllib.error
    import urllib.request

    for turn in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Fyndagent-catalogue"}), timeout=60) as answer:  # noqa: S310 - fixed https addresses
                left, reset = int(answer.headers.get("x-ratelimit-remaining") or 999), int(answer.headers.get("x-ratelimit-reset") or 0)
                data = json.load(answer)
            if left < 20:
                time.sleep(min(3700, max(0, reset - time.time()) + 5))
            return data
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                return {}
            time.sleep(min(3700, max(60, int(exc.headers.get("x-ratelimit-reset") or 0) - time.time() + 5)) if exc.code == 429 else 5 * (turn + 1))
        except (OSError, ValueError, HTTPException):  # the last: an answer cut off halfway
            time.sleep(5 * (turn + 1))
    return {}


def _projects(read: set[str]) -> Iterator[dict]:
    """The repositories, the best first, and packages of every word not read yet: 6,000 of each at most, by four at a time.
    Of the broad words the newest 3,000 repositories, because the better known ones are in the GitHub index.

    A line {"word": …} follows the entries of each."""
    def word_(job: tuple[str, str, str]) -> list[dict]:
        kind, category, word = job
        out: list[dict] = []
        newest = not category and kind == "repositories"
        for page in range(1, 31 if newest else 61):
            data = _ask(ecosystem.address(kind, word, page, newest=newest))
            rows, n = ecosystem.read(kind, category, data) if category else shelving.read(kind, data)
            out += rows
            if n < ecosystem.PER_PAGE:
                break
        return [*out, {"word": f"{kind}:{word}" if category else f"wide {kind}:{word}"}]

    with ThreadPoolExecutor(4) as four:
        jobs = [(kind, category, w) for kind in ecosystem.MAKERS for category, w in ecosystem.places() if f"{kind}:{w}" not in read]
        jobs += [(kind, "", w) for kind, w in shelving.wide() if f"wide {kind}:{w}" not in read]
        for i, some in enumerate(four.map(word_, jobs)):  # in this order, so that the narrowest category gets an entry
            if i % 40 == 0:
                log("words", i, "of", len(jobs))
            yield from some


def _search(phrase: str, since: str, until: str, until_time: float) -> Iterator[dict]:
    """All repositories with these words. GitHub shows 1,000 of an answer, so a larger one is asked for in two halves."""
    import urllib.error
    import urllib.request
    from urllib.parse import urlencode

    page, total = 1, 0
    while page <= 10 and time.time() < until_time:
        words = f'"{phrase}" in:name,description stars:>=1 fork:false archived:false created:{since}..{until}'
        ask = urllib.request.Request(f"{ecosystem.SEARCH}?{urlencode({'q': words, 'sort': 'stars', 'per_page': 100, 'page': page})}", headers={  # noqa: S310 - a fixed https address
            "User-Agent": "Fyndagent-catalogue", "Accept": "application/vnd.github+json", "Authorization": f"Bearer {os.environ['GH_TOKEN']}"})
        try:
            with urllib.request.urlopen(ask, timeout=60) as answer:  # noqa: S310
                data, left, reset = json.load(answer), int(answer.headers.get("x-ratelimit-remaining") or 1), int(answer.headers.get("x-ratelimit-reset") or 0)
        except urllib.error.HTTPError as exc:
            if exc.code == 422:  # it does not like the question
                return
            if exc.code not in (403, 429, 500, 502, 503, 504):
                raise
            time.sleep(int(exc.headers.get("retry-after") or 0) or 61)
            continue
        except (OSError, ValueError, HTTPException):  # the last: an answer cut off halfway
            time.sleep(10)
            continue
        if left < 1:
            time.sleep(min(61, max(0, reset - time.time()) + 1))
        total = int(data.get("total_count") or 0)
        first, last = date.fromisoformat(since), date.fromisoformat(until)
        if page == 1 and total > 1000 and (last - first).days > 1:
            middle = first + (last - first) * 2 // 3  # most projects are young
            yield from _search(phrase, str(middle + timedelta(1)), until, until_time)
            yield from _search(phrase, since, str(middle), until_time)
            return
        yield from data.get("items") or []
        if page * 100 >= total:
            return
        page += 1
    if time.time() >= until_time:
        yield {"unfinished": True}


KEPT = Path("searched.jsonl.gz")
ELSEWHERE = ("mcp-servers", "skills", "plugins", "research", "datasets")  # what a phrase of another category is often only mentioned in


def _shelved(x: dict, category: str, make=ecosystem.searched) -> dict | None:
    """In the category of the phrase, unless it clearly is something else that only mentions it. No homework."""
    row = make(x, category)
    where = shelving.shelf(row["name"], row["summary"], x.get("topics")) if row else None
    return {**row, "kind": where if where in ELSEWHERE else category} if row and where else None


def _answers() -> dict[str, dict]:
    """What earlier builds were answered, by phrase."""
    if not KEPT.exists():
        return {}
    with gzip.open(KEPT, "rt", encoding="utf-8") as lines:
        return {r["phrase"]: r for r in map(json.loads, lines)}


def _keep(every: dict[str, dict]) -> None:
    with gzip.open(KEPT, "wt", encoding="utf-8") as out:
        out.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in every.values())


def _due(every: dict[str, dict], prefix: str = "") -> list[tuple[str, str]]:
    """(category, phrase) that were not asked for in the last days, the oldest first."""
    old = str(datetime.now(UTC).date() - timedelta(6))
    return sorted((p for p in ecosystem.phrases() if every.get(prefix + p[1], {}).get("at", "") < old), key=lambda p: every.get(prefix + p[1], {}).get("at", ""))


def _of_npm(phrase: str, category: str) -> list[dict]:
    """Packages that carry the phrase. The registry answers with whatever has one of the words, the best fit first."""
    from urllib.parse import quote

    out: list[dict] = []
    words = phrase.replace("-", " ")
    for start in range(0, 1000, 250):
        found = _ask(f"https://registry.npmjs.org/-/v1/search?text={quote(phrase)}&size=250&from={start}").get("objects") or []
        fits = [x for x in found if words in f"{x['package'].get('name', '')} {x['package'].get('description') or ''}".lower().replace("-", " ") and (x.get("downloads") or {}).get("monthly", 0) >= 20]
        for x in fits:
            p, links = x["package"], x["package"].get("links") or {}
            repo = repository(re.sub(r"^git\+", "", str(links.get("repository") or "")))
            row = ecosystem.package({"registry_url": f"https://www.npmjs.com/package/{p['name']}", "name": p["name"], "ecosystem": "npm", "description": p.get("description"),
                                     "keywords_array": p.get("keywords") or [], "repository_url": f"https://github.com/{repo}" if repo else None, "licenses": p.get("license"),
                                     "namespace": (p.get("publisher") or {}).get("username"), "downloads": x["downloads"]["monthly"]}, category)
            where = shelving.shelf(row["name"], row["summary"], p.get("keywords")) if row else None
            if row and where:
                out.append({**row, "kind": where if where in ELSEWHERE else category})
        if len(found) < 250 or len(fits) < 25:
            break
    return out


def _of_gitlab(phrase: str, category: str) -> list[dict]:
    from urllib.parse import quote

    words = phrase.replace("-", " ")
    found = _ask(f"https://gitlab.com/api/v4/projects?search={quote(phrase)}&per_page=100&order_by=star_count&simple=true")
    return [row for x in (found if isinstance(found, list) else []) if x.get("star_count")
            and words in f"{x['path_with_namespace']} {x.get('description') or ''}".lower().replace("-", " ") and (row := _shelved(
        {"html_url": x["web_url"], "full_name": x["path_with_namespace"], "description": x.get("description"), "topics": x.get("topics"), "stargazers_count": x["star_count"]}, category, ecosystem.repository))]


RUNNING: dict[str, Future] = {}  # what is asked for while the rest of the build goes on


def _result(work: Callable) -> object:
    """What was asked for meanwhile, or the answers now when nobody began."""
    return RUNNING.pop(work.__name__).result() if work.__name__ in RUNNING else work()


def ask_elsewhere(minutes: int = 40) -> dict[str, dict]:
    every, new, end = _answers(), {}, time.time() + minutes * 60
    for prefix, ask in (("npm:", _of_npm), ("gitlab:", _of_gitlab)):
        for category, phrase in _due(every, prefix):
            if time.time() >= end:
                break
            new[prefix + phrase] = {"phrase": prefix + phrase, "at": str(datetime.now(UTC).date()), "rows": ask(phrase, category)}
            time.sleep(0.3)
    return new


def elsewhere(known: Known) -> Iterator[tuple[float, Out]]:
    """The same phrases on npm and GitLab."""
    every = _answers() | _result(ask_elsewhere)
    _keep(every)
    copied = Copies()
    first: dict[str, tuple[str, dict]] = {}
    for prefix, source in (("npm:", "npm-search"), ("gitlab:", "gitlab-search")):
        for _, phrase in ecosystem.phrases():
            for r in every.get(prefix + phrase, {}).get("rows", []):
                first.setdefault(r["id"].lower(), (source, r))
    for source, r in sorted(first.values(), key=lambda x: -max(x[1]["count"], x[1].get("rank", 0))):
        # Remembered as what ecosyste.ms calls it, so that nothing is listed twice.
        if not copied(r["summary"]) and known.mark(r["kind"], ecosystem.SOURCE, r["id"], r["name"], r["repo"]):
            yield max(r["count"], r.get("rank", 0)), (r["kind"], source, r["count"], tidy(r["name"], 90), r["id"], r["publisher"] or "", tidy(r["summary"]), (r["site"], r["repo"], r["license"], r["pricing"]))


def screens(known: Known) -> Iterator[tuple[float, Out]]:
    """Projects where an AI uses a browser or a computer. Nobody has looked at them, so each is sorted by what it says."""
    copied = Copies()
    for line in _get(CUA).splitlines():
        r = json.loads(line)
        name, about = str(r["full_name"]), tidy(r.get("source_description"))
        kind = None if r["archived"] or r["fork"] or r["private"] else shelving.shelf(name.partition("/")[2], about, r.get("github_topics"))
        if not kind or ecosystem.generated(name.partition("/")[0], 0) or ecosystem._CHEAT.search(f"{name} {about}".replace("-", " ")) or copied(about):
            continue
        if known.mark(kind, "awesomecua", name, name.partition("/")[2], f"https://github.com/{name}"):
            yield 0, (kind, "awesomecua", 0, name.partition("/")[2], name, name.partition("/")[0], about, (None, f"https://github.com/{name}", None, None))


def _european() -> Iterator[dict]:
    """The clouds of Europe, one row each, with a price for every GPU they rent out by the hour."""
    import csv

    for r in csv.DictReader(_get(EUROPE).decode("utf-8").splitlines()):
        for key, gpu in EUROPE_CHIPS.items():
            if r.get(f"{key}OnDemandEurHr"):
                yield {"gpu": gpu, "provider": r["name"], "source_url": r["website"], "country": r["hqCountry"]}


SMALL = {"bestneoclouds": NEOCLOUDS, "kingy": KINGY, "hundredthrun": HUNDRED, "eurocomputeindex": EUROPE}


def small_clouds(known: Known) -> Iterator[tuple[float, Out]]:
    """GPUs at clouds the other price lists do not have."""
    import csv

    def table(url: str) -> Callable[[], Iterable[dict]]:
        return lambda: csv.DictReader(_get(url).decode("utf-8").splitlines())

    for source, url in SMALL.items():
        read = _european if url == EUROPE else table(url)
        try:
            found = list(read())
        except OSError as exc:  # moved or down: the others go on
            log("no clouds from", source, exc)
            continue
        for r in found:
            name, site = f"{r['gpu']} at {r['provider']}", str(r["source_url"])
            if not r["gpu"] or r.get("status", "current") != "current" or not site.startswith("https://") or _same(name) in known.clouds:
                continue
            known.clouds.add(_same(name))
            text = f"Rent the {r['gpu']} at {r['provider']}{f', a cloud from {r['country']}' if r.get('country') else ''}, paid by the hour."
            yield 0, ("compute", source, 0, tidy(name, 90), re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-"), r["provider"], text, (site, None, None, "usage-based"))


AMAZON = "https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonEC2/current/us-east-1/index.csv"
AZURE = "https://prices.azure.com/api/retail/prices?$filter=serviceName%20eq%20%27Virtual%20Machines%27%20and%20priceType%20eq%20%27Consumption%27%20and%20contains(armSkuName,%27Standard_N%27)"
AMAZON_CHIPS = {"p2": "K80", "p3": "V100", "p3dn": "V100", "p4d": "A100", "p4de": "A100", "p5": "H100", "p5e": "H200", "p5en": "H200", "p6-b200": "B200", "p6-b300": "B300", "g3": "M60", "g3s": "M60",
                "g4dn": "T4", "g4ad": "Radeon Pro V520", "g5": "A10G", "g5g": "T4G", "g6": "L4", "gr6": "L4", "g6e": "L40S", "trn1": "Trainium", "trn1n": "Trainium", "trn2": "Trainium2",
                "inf1": "Inferentia", "inf2": "Inferentia2"}


def _amazon() -> Iterator[dict]:
    """Amazon has one file for everything it rents out in a region, too long to hold at once."""
    import csv
    import io
    import urllib.request

    with urllib.request.urlopen(urllib.request.Request(AMAZON, headers={"User-Agent": "Fyndagent-catalogue"}), timeout=120) as answer:  # noqa: S310 - a fixed https address
        lines = io.TextIOWrapper(answer, "utf-8")
        for _ in range(5):  # about the file itself
            lines.readline()
        seen = set()
        for r in csv.DictReader(lines):
            name = str(r.get("Instance Type") or "")
            family = name.partition(".")[0]
            if "." not in name or name in seen or not re.fullmatch(r"[1-9]\d*", r.get("GPU") or ""):
                continue
            seen.add(name)
            yield {"id": name, "gpu": AMAZON_CHIPS.get(family, ""), "count": int(r["GPU"]), "cores": r["vCPU"], "memory": r["Memory"].replace(".0 ", " ").replace("GiB", "GB"), "site": f"https://aws.amazon.com/ec2/instance-types/{family.partition('-')[0]}/"}


def _azure() -> Iterator[dict]:
    address, seen = AZURE, set()
    for _ in range(60):
        page = json.loads(_get(address))
        for x in page["Items"]:
            name = str(x["armSkuName"])
            chip = re.search(r"_(RTXPRO6000|GB\d+|MI\d+X|[AHTVB]\d{1,3})(?=[A-Z_]|$)", name)
            if chip and name not in seen and not name.endswith("_Promo"):
                seen.add(name)
                cores = re.search(r"_N[A-Z]+(\d+)", name)
                yield {"id": name, "gpu": chip[1].replace("RTXPRO", "RTX PRO "), "cores": cores[1] if cores else None,
                       "site": "https://learn.microsoft.com/azure/virtual-machines/sizes/overview"}
        address = str(page.get("NextPageLink") or "").replace(" ", "%20")
        if not address.startswith("https://prices.azure.com/"):
            return


def _akamai() -> Iterator[dict]:
    for x in json.loads(_get("https://api.linode.com/v4/linode/types?page_size=500"))["data"]:
        if x["gpus"]:
            chip = re.search(r"RTX\s?\w+(?: Ada)?", x["label"])
            yield {"id": x["id"], "name": x["label"], "gpu": chip[0] if chip else "", "count": x["gpus"], "cores": x["vcpus"], "memory": f"{x['memory'] // 1024} GB", "site": "https://www.linode.com/pricing/"}


def _scaleway() -> Iterator[dict]:
    seen = set()
    for zone in ("fr-par-1", "fr-par-2", "nl-ams-1", "pl-waw-2"):
        for name, x in json.loads(_get(f"https://api.scaleway.com/instance/v1/zones/{zone}/products/servers?per_page=100"))["servers"].items():
            if x.get("gpu") and name not in seen and not x.get("end_of_service"):
                seen.add(name)
                yield {"id": name, "gpu": (x.get("gpu_info") or {}).get("gpu_name") or "", "count": x["gpu"], "cores": x["ncpus"], "memory": f"{x['ram'] // 2**30} GB", "site": "https://www.scaleway.com/en/gpu-instances/"}


def _vultr() -> Iterator[dict]:
    for x in json.loads(_get("https://api.vultr.com/v2/plans?type=vcg&per_page=500"))["plans"]:
        yield {"id": x["id"], "gpu": x["gpu_type"].replace("NVIDIA_", "").replace("_", " "), "count": x.get("gpu_count") or 0, "cores": x["vcpu_count"], "memory": f"{x['ram'] // 1024} GB", "site": "https://www.vultr.com/products/cloud-gpu/"}


def _verda() -> Iterator[dict]:
    for x in json.loads(_get("https://api.verda.com/v1/instance-types")):
        if (n := (x.get("gpu") or {}).get("number_of_gpus") or 0) and x.get("model"):
            yield {"id": x["instance_type"], "gpu": x["model"], "count": n, "cores": x["cpu"]["number_of_cores"], "memory": f"{x['memory']['size_in_gigabytes']} GB", "site": "https://verda.com/"}


def _ibm() -> Iterator[dict]:
    """The profile says it all: gx3-48x240x2l40s has 48 cores, 240 GB and two L40S."""
    for family in ("gx2", "gx3", "gx4"):
        for x in json.loads(_get(f"https://globalcatalog.cloud.ibm.com/api/v1?q={family}&_limit=200"))["resources"]:
            if has := re.fullmatch(r"gx\d\w*-(\d+)x(\d+)x(\d+)([a-z]\w*)", str(x.get("name"))):
                chip = {"a100p": "A100", "gaudi3": "Gaudi 3"}.get(has[4], has[4].upper())
                yield {"id": x["name"], "gpu": chip, "count": int(has[3]), "cores": has[1], "memory": f"{has[2]} GB", "site": "https://cloud.ibm.com/docs/vpc?topic=vpc-profiles"}


EXOSCALE = {"gpu": "Tesla P100", "gpu2": "Tesla V100", "gpu3": "A40", "gpua5000": "RTX A5000", "gpu3080ti": "RTX 3080 Ti", "gpua30": "A30", "gpurtx6000pro": "RTX PRO 6000", "gpub300": "B300"}


def _exoscale() -> Iterator[dict]:
    for x in json.loads(_get("https://api-ch-gva-2.exoscale.com/v2/instance-type"))["instance-types"]:
        if x.get("gpus") and x["family"] in EXOSCALE:
            yield {"id": f"{x['family']}.{x['size']}", "gpu": EXOSCALE[x["family"]], "count": x["gpus"], "cores": x["cpus"], "memory": f"{x['memory'] // 2**30} GB", "site": "https://www.exoscale.com/gpu/"}


def _oracle() -> Iterator[dict]:
    """Oracle's price list has a line per chip. E3 and E4 are its machines' generations, not chips."""
    seen = set()
    for x in json.loads(_get("https://apexapps.oracle.com/pls/apex/cetools/api/v1/products/?currencyCode=USD"))["items"]:
        chip = re.fullmatch(r"(?:OCI ?- |Oracle Cloud Infrastructure - )?Compute\s+- GPU - ((?!E\d)[A-Z][\w ]+?)(?: - v\d)?", str(x.get("displayName")).strip())
        if chip and chip[1] not in seen:
            seen.add(chip[1])
            yield {"id": x["displayName"].strip(), "name": f"{chip[1]} machines", "gpu": chip[1], "site": "https://www.oracle.com/cloud/compute/gpu/"}


def _runpod() -> Iterator[dict]:
    from urllib.parse import quote

    for x in json.loads(_get(f"https://api.runpod.io/graphql?query={quote('{gpuTypes{id displayName memoryInGb}}')}", PLAIN))["data"]["gpuTypes"]:
        if x.get("displayName") and x.get("memoryInGb") and x["id"] != "unknown":
            yield {"id": x["id"], "name": x["displayName"] if "GB" in x["displayName"] else f"{x['displayName']} with {x['memoryInGb']} GB", "gpu": x["displayName"], "site": "https://www.runpod.io/pricing"}


def _cudo() -> Iterator[dict]:
    seen = set()
    for x in json.loads(_get("https://rest.compute.cudo.org/v1/vms/machine-types"))["machineTypes"]:
        if x.get("gpuModel") and x["machineType"] not in seen:
            seen.add(x["machineType"])
            yield {"id": x["machineType"], "gpu": x["gpuModel"].partition(" (")[0], "site": "https://www.cudocompute.com/"}


def _ovh() -> Iterator[dict]:
    """The same machine is sold by the hour, by the month and with Windows. The plan by the hour stands for all of them."""
    for x in json.loads(_get("https://api.ovh.com/1.0/order/catalog/public/cloud?ovhSubsidiary=IE"))["addons"]:
        has, name = (x.get("blobs") or {}).get("technical") or {}, re.fullmatch(r"(?!win-|ai-|quantum)([a-z]+\d+\w*(?:-[a-z]+)?-\d+)\.consumption", str(x.get("planCode")))
        chip = has.get("gpu") or {}
        if name and chip.get("model") and chip.get("number"):
            yield {"id": name[1], "gpu": re.sub(r"^(NVIDIA|AMD) |\b(Ampere|Hopper|Lovelace|Blackwell) ", "", chip["model"]), "count": chip["number"], "cores": (has.get("cpu") or {}).get("cores"),
                   "memory": f"{has['memory']['size']} GB" if has.get("memory") else "", "site": "https://www.ovhcloud.com/en/public-cloud/gpu/"}


def _google() -> Iterator[dict]:
    """Google's guide has a table for every series, with the number of GPUs in one column and their name in its title."""
    seen, columns = set(), []
    for row in _cells(_get("https://cloud.google.com/compute/docs/accelerator-optimized-machines").decode("utf-8")):
        if row and row[0].startswith("Machine type"):  # the tables about disks have the same machines
            columns = row
        chip = next((i for i, c in enumerate(columns) if c.endswith("GPU count")), 0)
        if not chip or len(row) != len(columns) or not re.fullmatch(r"[a-z]\d\w*(-\w+)+", row[0]) or row[0] in seen or "/" in row[chip]:  # a part of a GPU is not one
            continue
        seen.add(row[0])
        gpu = re.sub(r"^NVIDIA |( Blackwell)? GPU count$", "", columns[chip])
        cores, memory = (next((row[i] for i, c in enumerate(columns) if t in c), "") for t in ("vCPU count", "nstance memory"))
        yield {"id": row[0], "gpu": gpu, "count": int(row[chip]) if row[chip].isdigit() else 0, "cores": cores, "memory": f"{memory} GB" if memory else "",
               "site": "https://cloud.google.com/compute/docs/accelerator-optimized-machines"}


def _upcloud() -> Iterator[dict]:
    seen = set()
    for row in _cells(_get("https://upcloud.com/pricing/").decode("utf-8")):
        if len(row) > 2 and (m := re.fullmatch(r"(\d+) x (?:NVIDIA|AMD) (.+)", row[0])) and re.fullmatch(r"\d+ cores", row[1]) and re.fullmatch(r"[\d,]+ GB", row[2]):
            what = f"{m[1]}x {m[2]}, {row[1]}, {row[2]}"
            if what not in seen:
                seen.add(what)
                yield {"id": what, "name": what, "gpu": m[2], "count": int(m[1]), "cores": row[1].split()[0], "memory": row[2], "site": "https://upcloud.com/pricing/"}


THUNDER = {"a6000": "RTX A6000", "a100xl": "A100 80 GB", "h100": "H100", "l40": "L40"}


def _thunder() -> Iterator[dict]:
    for ref in json.loads(_get("https://api.thundercompute.com:8443/pricing"))["pricing"]:
        if (m := re.fullmatch(r"(\w+)_x(\d)", ref)) and m[1] in THUNDER:
            yield {"id": ref, "name": f"{m[2]}x {THUNDER[m[1]]}", "gpu": THUNDER[m[1]], "count": int(m[2]), "site": "https://www.thundercompute.com/pricing"}


def _cells(page: str) -> Iterator[list[str]]:
    """The rows of the tables of a page, as texts."""
    for row in re.findall(r"(?s)<tr\b[^>]*>(.*?)</tr>", page):
        yield [re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", c))).strip() for c in re.findall(r"(?s)<t[dh]\b[^>]*>(.*?)</t[dh]>", row)]


def _bars(page: str) -> Iterator[list[str]]:
    """The rows of the tables of a page in Markdown. Links and marks are taken off."""
    for line in page.splitlines():
        if line.startswith("|") and not re.fullmatch(r"[|:\s-]+", line):
            yield [re.sub(r"\s+", " ", re.sub(r"<sup>.*?</sup>|[`*®™]", "", re.sub(r"\[([^\]]*)\]\(([^)]*)\)", r"\1", c))).strip() for c in line.strip().strip("|").split("|")]


def _coreweave() -> Iterator[dict]:
    site = "https://docs.coreweave.com/platform/instances/gpu-instances"
    page = _get(f"{site}.md").decode("utf-8")
    names = dict(re.findall(r"(?m)^\| \[([^\]]+)\]\([^)]*/gpu/([\w-]+)\.md\)", page))
    for row in _bars(page):
        if len(row) > 5 and row[0] in names and row[1].isdigit():
            gpu = re.sub(r" Blackwell Server Edition|-powered instances|[()]", "", row[0])
            yield {"id": names[row[0]], "name": f"{row[1]}x {gpu}", "gpu": gpu, "count": int(row[1]), "cores": row[3], "memory": row[4].lower().replace("gb", "GB").replace("tb", "TB").replace("lpddr5", "").strip(), "site": site}


def _crusoe() -> Iterator[dict]:
    site = "https://docs.crusoe.ai/compute/virtual-machines/overview/"
    for row in _cells(_get(site).decode("utf-8")):
        if len(row) > 3 and (m := re.fullmatch(r"(\d+)x (?:AMD|Nvidia|NVIDIA) (\S+) (\d+GB)\b.*", row[2])):
            yield {"id": row[0], "gpu": f"{m[2].upper()} {m[3]}", "count": int(m[1]), "cores": row[1].split()[0], "memory": row[3].replace("GB", " GB"), "site": site}


def _nebius() -> Iterator[dict]:
    site = "https://docs.nebius.com/compute/virtual-machines/types"
    for row in _bars(_get(f"{site}.md").decode("utf-8")):
        if len(row) == 4 and row[1].startswith("gpu-") and "only)" not in row[3]:
            yield {"id": row[1], "gpu": re.sub(r"^NVIDIA | (NVLink|SM|Intel|AMD)\b", "", row[0]).strip(), "site": site}


def _digitalocean() -> Iterator[dict]:
    seen, site = set(), "https://docs.digitalocean.com/products/droplets/details/features/"
    for row in _bars(_get(f"{site}index.html.md").decode("utf-8")):
        if len(row) > 5 and row[1].startswith("gpu-") and row[4].isdigit() and (plain := re.sub(r"(-lc|-spot|-contracted)+$", "", row[1])) not in seen:
            seen.add(plain)
            many = re.search(r"\((\d+)x\)", row[0])
            gpu = re.sub(r",.*| \(.*", "", row[0]).replace("L40s", "L40S")
            yield {"id": plain, "name": f"{many[1] if many else 1}x {gpu}", "gpu": gpu, "count": int(many[1]) if many else 1, "cores": row[4], "memory": row[3], "site": site}


def _lambda() -> Iterator[dict]:
    site, gpu = "https://docs.lambda.com/products/instances/", ""
    for row in _cells(_get(site).decode("utf-8")):
        if len(row) == 6 and row[1].isdigit() and row[3].isdigit():
            gpu = row[0] or gpu
            chip = gpu if row[2].split()[0] in gpu else f"{gpu} {row[2]}"
            yield {"id": f"{row[1]}x {chip}", "name": f"{row[1]}x {chip}", "gpu": chip, "count": int(row[1]), "cores": row[3], "memory": row[4], "site": site}


def _hyperstack() -> Iterator[dict]:
    site, seen = "https://docs.hyperstack.cloud/docs/hardware/flavors/", set()
    text = re.sub(r"[|\s\u200b]{2,}", "|", html.unescape(re.sub(r"<[^>]+>", "|", re.sub(r"(?s)<(script|style).*?</\1>", "", _get(site).decode("utf-8")))))
    for count, chip, ref, cores, memory in re.findall(r"\|(\d+)\|([\w-]+)\|#\|API name\|(n\d-[\w-]+)\|(\d+)\|([\d,]+)\|GB\|", text):
        if ref not in seen:
            seen.add(ref)
            yield {"id": ref, "gpu": chip.replace("-", " "), "count": int(count), "cores": cores, "memory": f"{memory} GB", "site": site}


def _alibaba() -> Iterator[dict]:
    """Only the tables that name the GPU. Parts of one, "NVIDIA A10 * 1/12", are left out."""
    site, columns = "https://www.alibabacloud.com/help/en/ecs/user-guide/gpu-accelerated-compute-optimized-and-vgpu-accelerated-instance-families-1", []
    for row in _cells(_get(site).decode("utf-8")):
        if row and row[0] == "Instance type":
            columns = row
        chip = next((i for i, c in enumerate(columns) if c in ("GPU", "GPUs")), 0)
        if chip and len(row) == len(columns) and row[0].startswith("ecs.") and (m := re.fullmatch(r"(?:(\d+) [×*] )?(?:NVIDIA )?([A-Z]\d+\w*)(?: [×*] (\d+))?", row[chip])):
            yield {"id": row[0], "gpu": m[2], "count": int(m[1] or m[3] or 1), "cores": row[1], "memory": f"{row[2]} GB", "site": site}


def _tencent() -> Iterator[dict]:
    site, seen = "https://www.tencentcloud.com/document/product/560/19701", set()
    for row in _cells(_get(site).decode("utf-8")):
        row = [c.strip("\ufeff ") for c in row]
        if len(row) > 5 and (m := re.fullmatch(r"NVIDIA ([A-Z]\d+\w*) [*×] (\d+)", row[1])) and re.fullmatch(r"[A-Z0-9]+\.\w+", row[0]) and row[0] not in seen:
            seen.add(row[0])
            yield {"id": row[0], "gpu": m[1], "count": int(m[2]), "cores": row[3], "memory": f"{row[4]} GB", "site": site}


def _huawei() -> Iterator[dict]:
    """Parts of a GPU, "1/8 × T4", are left out."""
    site, columns, seen = "https://support.huaweicloud.com/intl/en-us/productdesc-ecs/ecs_01_0045.html", [], set()
    for row in _cells(_get(site).decode("utf-8")):
        if row and row[0] == "Flavor":
            columns = row
        elif "GPUs" in columns and len(row) == len(columns) and row[0] not in seen and (m := re.fullmatch(r"(\d+) [×x*] (?:NVIDIA )?([A-Z]\d+\w*)( NVLink)?", row[columns.index("GPUs")])):
            seen.add(row[0])
            yield {"id": row[0], "gpu": m[2], "count": int(m[1]), "cores": row[1], "memory": f"{row[2]} GB", "site": site}


def _baseten() -> Iterator[dict]:
    site = "https://docs.baseten.co/deployment/resources"
    for row in _cells(_get(site).decode("utf-8")):
        if len(row) == 6 and (m := re.fullmatch(r"(\d+) NVIDIA (.+?)s?", row[5])):
            yield {"id": row[0], "gpu": m[2].replace("-", " "), "count": int(m[1]), "cores": row[3], "memory": row[4].replace("GiB", "GB"), "site": site}


def _hf_endpoints() -> Iterator[dict]:
    site = "https://huggingface.co/docs/inference-endpoints/pricing"
    for row in _cells(_get(site).decode("utf-8")):
        if len(row) == 7 and row[4].isdigit() and row[6].startswith("NVIDIA "):
            yield {"id": "-".join(row[:3]), "gpu": row[6].removeprefix("NVIDIA "), "count": int(row[4]), "site": site}


CLOUDS = {"aws": ("Amazon", _amazon), "azure": ("Azure", _azure), "akamai": ("Akamai", _akamai), "scaleway": ("Scaleway", _scaleway), "vultr": ("Vultr", _vultr),
          "verda": ("Verda", _verda), "ibm-cloud": ("IBM Cloud", _ibm), "exoscale": ("Exoscale", _exoscale), "oracle-cloud": ("Oracle Cloud", _oracle),
          "runpod": ("RunPod", _runpod), "cudo": ("CUDO Compute", _cudo), "ovhcloud": ("OVHcloud", _ovh),
          "google-cloud": ("Google Cloud", _google), "upcloud": ("UpCloud", _upcloud), "thunder-compute": ("Thunder Compute", _thunder),
          "coreweave": ("CoreWeave", _coreweave), "crusoe": ("Crusoe", _crusoe), "nebius": ("Nebius", _nebius), "digitalocean": ("DigitalOcean", _digitalocean),
          "lambda": ("Lambda", _lambda), "hyperstack": ("Hyperstack", _hyperstack), "alibaba-cloud": ("Alibaba Cloud", _alibaba),
          "tencent-cloud": ("Tencent Cloud", _tencent), "huawei-cloud": ("Huawei Cloud", _huawei), "baseten": ("Baseten", _baseten), "hf-endpoints": ("Hugging Face", _hf_endpoints)}


def ask_clouds() -> dict[str, list[dict]]:
    def read(cloud: str) -> list[dict]:
        out: list[dict] = []
        try:
            out.extend(CLOUDS[cloud][1]())
        except (OSError, ValueError, KeyError, TypeError, HTTPException) as exc:
            log("not all of", cloud, exc)
        return out

    with ThreadPoolExecutor(len(CLOUDS)) as each:
        return dict(zip(CLOUDS, each.map(read, CLOUDS), strict=True))


def machines(known: Known) -> Iterator[tuple[float, Out]]:
    """Every machine with GPUs, from the price lists of the clouds themselves. No prices: they differ by region and change."""
    for cloud, found in _result(ask_clouds).items():
        where = CLOUDS[cloud][0]
        for x in found:
            count = x.get("count") or 0
            chips = f"{count} {x['gpu']} {'chips' if x['gpu'].startswith(('Trainium', 'Inferentia')) else 'GPUs'}" if count > 1 else f"{'one ' if count else ''}{x['gpu']} {'chip' if x['gpu'].startswith(('Trainium', 'Inferentia')) else 'GPU' if count else 'GPUs'}"
            rest = " and ".join(t for t in (f"{x['cores']} processor cores" if x.get("cores") else "", f"{x['memory']} of memory" if x.get("memory") else "") if t)
            text = f"Rent a machine at {where} with {re.sub(' +', ' ', chips)}{f', {rest}' if rest else ''}.{f" Its name there is {x['id']}." if x['id'] != x.get('name') else ''}"
            yield 0, ("compute", cloud, 0, tidy(f"{x.get('name') or x['id'].removeprefix('Standard_').replace('_', ' ')}{f' ({x['gpu']})' if x['gpu'] and not x.get('name') else ''} at {where}", 90),
                      x["id"], where, text, (x["site"], None, None, "usage-based"))
        log(cloud, len(found))


def ask_github(minutes: int = 75) -> dict[str, dict]:
    """Each build asks for the phrases it has the oldest answers to."""
    new, now, end = {}, datetime.now(UTC).date(), time.time() + minutes * 60
    for category, phrase in _due(_answers()) if os.environ.get("GH_TOKEN") else []:
        if time.time() >= end:
            break
        rows = list(_search(phrase, "2015-01-01", str(now), end))
        if any("unfinished" in r for r in rows):  # the next build begins with it
            break
        new[phrase] = {"phrase": phrase, "at": str(now), "rows": [row for r in rows if (row := _shelved(r, category))]}
    return new


def phrased(known: Known) -> Iterator[tuple[float, Out]]:
    """Projects of the smaller categories, found by what they say they are."""
    new = _result(ask_github)
    every = _answers() | new
    _keep(every)
    log("phrases asked", len(new), "answers", sum(len(r["rows"]) for r in every.values()))
    copied = Copies()
    order = [p for _, p in ecosystem.phrases() if p in every]
    first: dict[str, dict] = {}
    for phrase in order:
        for r in every[phrase]["rows"]:
            first.setdefault(r["id"].lower(), r)
    for r in sorted(first.values(), key=lambda r: -r["count"]):
        if not copied(r["summary"]) and known.mark(r["kind"], r["source"], r["id"], r["name"], r["repo"]):
            yield r["count"], (r["kind"], r["source"], r["count"], r["name"], r["id"], r["publisher"] or "", tidy(r["summary"]), (None, r["repo"], r["license"], "free" if r["license"] else "unknown"))


def _pages(address: str, field: str, size: int, most: int) -> Iterator[dict]:
    """The entries of one question. {} in the address is where a page begins; without it the number of the page goes at the end."""
    for page in range(most):
        data = _ask(address.format(page * size) if "{}" in address else address + str(page + 1))
        found = data if isinstance(data, list) else data.get(field) or []
        yield from found
        if len(found) < size:
            return
        time.sleep(0.5)


NUGET = "llm openai mcp rag semantic-kernel ai-agent anthropic claude chatgpt gpt embeddings machine-learning onnx ollama gemini whisper langchain vector-search copilot prompt chatbot".split()
PACKAGIST = "llm openai mcp ai agent rag chatgpt claude anthropic gemini ollama embeddings vector chatbot prompt neuron langchain".split()
EDITORS = "ai agent llm mcp claude copilot chatgpt codex ollama prompt token memory".split()
WORDPRESS = "ai chatgpt openai mcp llm chatbot ai-agent claude gemini llms.txt".split()


def _nuget() -> Iterator[dict]:
    for word in NUGET:  # it stops at 3,000
        for x in _pages(f"https://azuresearch-usnc.nuget.org/query?q={word}&take=1000&prerelease=true&skip={{}}", "data", 1000, 3):
            if not x.get("vulnerabilities") and not x.get("deprecation") and int(x.get("totalDownloads") or 0) >= 100:
                owners = x.get("owners") or x.get("authors") or [""]
                yield {"id": x["id"], "name": x["id"], "about": x.get("description"), "tags": x.get("tags"), "by": owners[0] if isinstance(owners, list) else owners, "code": x.get("projectUrl"), "rank": int(x["totalDownloads"]) / 5000}


def _packagist() -> Iterator[dict]:
    for word in PACKAGIST:
        for x in _pages(f"https://packagist.org/search.json?q={word}&per_page=100&page=", "results", 100, 30):
            if not x.get("abandoned") and int(x.get("downloads") or 0) >= 5:
                yield {"id": x["name"], "name": x["name"], "about": x.get("description"), "by": x["name"].partition("/")[0], "code": x.get("repository"), "rank": int(x["downloads"]) / 1000}


def _editors() -> Iterator[dict]:
    for word in EDITORS:
        for x in _pages(f"https://open-vsx.org/api/-/search?query={word}&size=100&offset={{}}", "extensions", 100, 60):
            if not x.get("deprecated") and int(x.get("downloadCount") or 0) >= 50:
                yield {"id": f"{x['namespace']}.{x['name']}", "name": x.get("displayName") or x["name"], "about": x.get("description"), "by": x["namespace"], "rank": int(x["downloadCount"]) / 5000,
                       "site": f"https://open-vsx.org/extension/{x['namespace']}/{x['name']}"}


def _wordpress() -> Iterator[dict]:
    less = "".join(f"&request[fields][{f}]=0" for f in ("sections", "description", "screenshots", "versions", "contributors", "ratings", "icons", "banners"))
    for word in WORDPRESS:
        for x in _pages(f"https://api.wordpress.org/plugins/info/1.2/?action=query_plugins&request[search]={word}&request[per_page]=250{less}&request[page]=", "plugins", 250, 14):
            if int(x.get("active_installs") or 0) >= 10:
                yield {"id": x["slug"], "name": x.get("name"), "about": x.get("short_description"), "tags": list(x["tags"].values()) if isinstance(x.get("tags"), dict) else [], "by": x.get("author"), "rank": int(x["active_installs"]) / 1000}


def _arch() -> Iterator[dict]:
    """One program often has a package per way to build it. The one most people voted for counts."""
    best: dict[str, dict] = {}
    for x in sorted(json.loads(gzip.decompress(_get("https://aur.archlinux.org/packages-meta-v1.json.gz"))), key=lambda x: (-(x.get("NumVotes") or 0), len(x["Name"]))):
        if x.get("Maintainer") and not x.get("OutOfDate"):
            best.setdefault(stem(x["Name"]), x)
    for name, x in best.items():
        yield {"id": x["Name"], "same": name, "name": name, "about": x.get("Description"), "code": x.get("URL"), "rank": (x.get("NumVotes") or 0) / 5}


def _brew() -> Iterator[dict]:
    for kind in ("cask", "formula"):
        for x in json.loads(_get(f"https://formulae.brew.sh/api/{kind}.json")):
            if not x.get("deprecated") and not x.get("disabled"):
                ref = x["token"] if kind == "cask" else x["name"]
                yield {"id": f"{kind}/{ref}", "name": (x["name"] or [ref])[0] if kind == "cask" else ref, "about": x.get("desc"), "code": x.get("homepage"), "site": x.get("homepage"), "licence": x.get("license"), "rank": 5}


def _conda() -> Iterator[dict]:
    for name, x in json.loads(_get("https://conda.anaconda.org/conda-forge/channeldata.json"))["packages"].items():
        code = next((str(u) for u in (x.get("dev_url"), x.get("home")) if repository(u)), None)
        yield {"id": name, "name": name, "about": x.get("summary"), "code": code, "licence": x.get("license"), "rank": 3}


def _hex() -> Iterator[dict]:
    for word in "llm ai agent mcp openai rag anthropic claude ollama embedding prompt nx".split():
        for x in _pages(f"https://hex.pm/api/packages?search={word}&sort=recent_downloads&page=", "", 100, 10):
            meta, loads = x.get("meta") or {}, int((x.get("downloads") or {}).get("all") or 0)
            if loads >= 50 and not x.get("retirements", {}).get(x.get("latest_version")):
                yield {"id": x["name"], "name": x["name"], "about": meta.get("description"), "code": next((u for u in (meta.get("links") or {}).values() if repository(u)), None),
                       "licence": (meta.get("licenses") or [None])[0], "rank": loads / 5000}


def _jetbrains() -> Iterator[dict]:
    for word in "ai llm agent mcp claude copilot chatgpt codex ollama prompt token".split():
        for x in _pages(f"https://plugins.jetbrains.com/api/searchPlugins?search={word}&max=20&offset={{}}", "plugins", 20, 110):
            if str(x.get("link") or "").startswith("/plugin/") and int(x.get("downloads") or 0) >= 50:
                yield {"id": str(x.get("xmlId") or x["id"]), "name": x["name"], "about": x.get("preview"), "tags": x.get("tags"), "by": (x.get("vendor") or {}).get("name"),
                       "site": f"https://plugins.jetbrains.com{x['link']}", "price": {"FREE": "free", "FREEMIUM": "freemium", "PAID": "paid"}.get(str(x.get("pricingModel"))), "rank": int(x["downloads"]) / 5000}


def _charts() -> Iterator[dict]:
    """What runs on Kubernetes. The first question is for everything its makers filed under AI."""
    for ask in ("category=1", *(f"ts_query_web={w}" for w in "ai llm gpu agent mcp ollama vector inference rag".split())):
        for x in _pages(f"https://artifacthub.io/api/v1/packages/search?{ask}&kind=0&limit=60&offset={{}}", "packages", 60, 25):
            shelf = x.get("repository") or {}
            if not x.get("deprecated") and shelf.get("name"):
                yield {"id": f"{shelf['name']}/{x['normalized_name']}", "name": f"{x['name']} Helm chart", "about": x.get("description"), "tags": ["helm", "kubernetes"],
                       "by": shelf.get("organization_display_name") or shelf.get("display_name") or shelf["name"], "rank": int(x.get("stars") or 0)}


# Words that mean something else beside these: GPT is also a table of partitions and a timer, Mistral a part of OpenStack.
OTHERWISE = ((re.compile(r"(?i)partition|fdisk|\bdisks?\b|\bmbr\b|\btimers?\b|\bguid\b|\bpwm\b|chromium ?os|bootloader"), re.compile(r"(?i)\b[cg]?gpt\b")),
             (re.compile(r"(?i)openstack"), re.compile(r"(?i)mistral")), (re.compile(r"(?i)ladspa|synth\b|\bcan[- ]?(bus|2\.0|protocol|controller)"), re.compile(r"(?i)(?<![a-z])mcp(?![a-z])")),
             (re.compile(r"(?i)ai[- ]thinker"), re.compile(r"(?i)ai[- ]thinker")))


def _of_ai(name: str, about: object) -> bool:
    """For shops about homes and machines, where MCP3008 is a chip and "voice" a keyword of everything."""
    name, about = re.sub(r"(?i)mcp[-_ ]?\d+\w*", "", name), re.sub(r"(?i)\bmcp[-_ ]?\d+\w*", "", str(about or ""))
    for where, word in OTHERWISE:
        if where.search(f"{name} {about}"):
            name, about = word.sub("", name), word.sub("", about)
    return shelving.about_ai(name, about)


def _node_red() -> Iterator[dict]:
    """Blocks for the automation builder Node-RED."""
    for x in json.loads(_get("https://catalogue.nodered.org/catalogue.json"))["modules"]:
        if _of_ai(x["id"], x.get("description")):
            yield {"id": x["id"], "name": x["id"], "about": x.get("description"), "tags": x.get("keywords"), "rank": 2}


def _home_assistant() -> Iterator[dict]:
    """What HACS, the shop most Home Assistants use, has."""
    for kind in ("integration", "plugin"):
        for x in json.loads(_get(f"https://data-v2.hacs.xyz/{kind}/data.json")).values():
            full = str(x.get("full_name") or "")
            if repository(f"https://github.com/{full}") and _of_ai(full.partition("/")[2], x.get("description")):
                yield {"id": full, "name": (x.get("manifest") or {}).get("name") or full.partition("/")[2], "about": x.get("description"), "by": full.partition("/")[0],
                       "code": f"https://github.com/{full}", "rank": int(x.get("stargazers_count") or 0)}


def _grafana() -> Iterator[dict]:
    """Dashboards that show how models, agents and GPUs do."""
    for word in "llm gpu openai ollama vllm langfuse nvidia dcgm claude gemini mcp agent token".split():
        for x in _pages(f"https://grafana.com/api/dashboards?orderBy=downloads&direction=desc&pageSize=100&filter={word}&page=", "items", 100, 3):
            about = re.sub(r"[#*`_]+|\[([^\]]*)\]\([^)]*\)", r"\1", str(x.get("description") or ""))
            if re.search(r"\b(llms?|gpus?|openai|ollama|vllm|langfuse|nvidia|dcgm|claude|gemini|mcp|ai|agentic|inference)\b", f"{x['name']} {about}", re.I) and len(about) >= 20:
                yield {"id": str(x["id"]), "name": x["name"], "about": about, "kind": "observability", "by": x.get("orgName") or x.get("orgSlug"), "rank": int(x.get("downloads") or 0) / 5000}


def _english(texts: object) -> str:
    return str(texts.get("en-US") or texts.get("en") or "") if isinstance(texts, dict) else ""


def _f_droid() -> Iterator[dict]:
    for ref, x in json.loads(_get("https://f-droid.org/repo/index-v2.json"))["packages"].items():
        about = x["metadata"]
        yield {"id": ref, "name": _english(about.get("name")), "about": _english(about.get("summary")), "by": about.get("authorName"), "code": about.get("sourceCode"), "licence": about.get("license"), "rank": 2}


def _nextcloud() -> Iterator[dict]:
    for x in json.loads(_get("https://apps.nextcloud.com/api/v1/apps.json")):
        about = (x.get("translations") or {}).get("en") or {}
        yield {"id": x["id"], "name": about.get("name") or x["id"], "about": about.get("summary"), "by": ((x.get("authors") or [{}])[0] or {}).get("name"), "rank": 2}


def _bioconda() -> Iterator[dict]:
    for name, x in json.loads(_get("https://conda.anaconda.org/bioconda/channeldata.json"))["packages"].items():
        code = next((str(u) for u in (x.get("dev_url"), x.get("home")) if repository(u)), None)
        yield {"id": name, "name": name, "about": x.get("summary"), "code": code, "licence": x.get("license"), "rank": 1}


def _add_ons(host: str, app: str, words: str, most: int) -> Iterator[dict]:
    """Mozilla's shops for Firefox and Thunderbird."""
    for word in words.split():
        for x in _pages(f"https://{host}/addons/search/?q={word}&app={app}&type=extension&page_size=50&lang=en-US&page=", "results", 50, most):
            name, about = (t if isinstance(t, str) else _english(t) for t in (x.get("name"), x.get("summary")))
            users = int(x.get("average_daily_users") or 0)
            if name and len(about) >= 20 and users >= 2 and _of_ai(name, about):
                yield {"id": x["slug"], "name": name, "about": about, "by": next((a.get("name") for a in x.get("authors") or [] if a.get("name")), ""), "site": x["url"].partition("?")[0], "rank": users / 500}


def _firefox() -> Iterator[dict]:
    yield from _add_ons("addons.mozilla.org/api/v5", "firefox", "ai chatgpt llm claude gemini agent copilot openai ollama prompt mcp grok deepseek", 200)


def _thunderbird() -> Iterator[dict]:
    yield from _add_ons("addons.thunderbird.net/api/v4", "thunderbird", "ai chatgpt llm", 5)


def _apify() -> Iterator[dict]:
    """The whole shop, page by page. Most of it copies web pages; what stays has to do with AI and is used by somebody."""
    for x in _shop_of_apify():
        users, about = int((x.get("stats") or {}).get("totalUsers") or 0), str(x.get("description") or "")
        if users >= 5 and x.get("title") and len(about) >= 25 and _of_ai(x["title"], about):
            how = (x.get("currentPricingInfo") or {}).get("pricingModel")
            yield {"id": f"{x['username']}/{x['name']}", "name": x["title"], "about": about, "by": x.get("userFullName") or x["username"], "rank": users / 500, "price": "free" if how == "FREE" else "usage-based" if how else "unknown",
                   "kind": "mcp-servers" if "MCP_SERVERS" in (x.get("categories") or []) else None}


def _shop_of_apify() -> Iterator[dict]:
    for begin in range(0, 300_000, 1000):
        found = _ask(f"https://api.apify.com/v2/store?limit=1000&offset={begin}")["data"]["items"]
        yield from found
        if not found:
            return


def _r_universe() -> Iterator[dict]:
    # The answers hold the e-mail addresses of the makers. Only their names are taken.
    for word in ("llm", "openai", "chatgpt", "claude", "gemini", "ollama", "mcp", "embeddings", "machine%20learning", "deep%20learning", "neural%20network"):
        for x in _pages(f"https://r-universe.dev/api/search?q={word}&limit=100&skip={{}}", "results", 100, 25):
            yield {"id": x["Package"], "name": x["Package"], "about": x.get("Title"), "tags": x.get("topics"), "by": (x.get("maintainer") or {}).get("name") or x.get("_user"), "rank": int(x.get("stars") or 0)}


def _typo3() -> Iterator[dict]:
    """Add-ons of the website builder TYPO3."""
    for word in ("ai", "llm", "mcp", "openai", "chatgpt"):
        for page in range(1, 40):
            found = json.loads(_get(f"https://extensions.typo3.org/api/v1/extension?per_page=50&filter%5Bsearch%5D={word}&page={page}", PLAIN))["extensions"]
            for x in found:
                now = x.get("current_version") or {}
                if not _of_ai(str(now.get("title")), now.get("description")):
                    continue
                yield {"id": x["key"], "name": now.get("title") or x["key"], "about": now.get("description"), "tags": [t["title"] for t in (x.get("meta") or {}).get("tags") or []], "by": x.get("owner"),
                       "code": (x.get("meta") or {}).get("repository_url"), "rank": int(x.get("downloads") or 0) / 5000}
            if len(found) < 50:
                break


def _inside(repo: str, branch: str, wanted: str, most: int = 200_000) -> Iterator[tuple[str, bytes]]:
    """The files of a repository whose path fits, read from one download instead of a question for each."""
    with tarfile.open(fileobj=io.BytesIO(_get(f"https://codeload.github.com/{repo}/tar.gz/refs/heads/{branch}")), mode="r:gz") as files:
        for f in files:
            path = f.name.partition("/")[2]
            if f.isfile() and f.size < most and re.fullmatch(wanted, path) and (data := files.extractfile(f)):
                yield path, data.read()


def _spack() -> Iterator[dict]:
    """Software for supercomputers. Python and R packages are in the lists of those already."""
    for x in json.loads(_get("https://packages.spack.io/data/packages.json")):
        about = re.sub(r"-\n\s*", "-", str(x.get("description") or ""))
        if not re.match(r"(py|r|perl)-", x["name"]) and _of_ai(x["name"], about):
            yield {"id": x["name"], "name": x["name"], "about": about, "rank": 2}


def _scoop() -> Iterator[dict]:
    """Programs for Windows, from the two lists its makers keep."""
    for bucket in ("Main", "Extras"):
        for path, data in _inside(f"ScoopInstaller/{bucket}", "master", r"bucket/[^/]+\.json"):
            try:
                x = json.loads(data)
            except ValueError:
                continue
            name, licence = path[7:-5], x.get("license")
            if _of_ai(name, x.get("description")):
                yield {"id": name, "name": name, "about": x["description"], "code": x.get("homepage"), "site": x.get("homepage") if str(x.get("homepage")).startswith("https://") else None,
                       "licence": licence.get("identifier") if isinstance(licence, dict) else licence, "price": None if licence else "unknown", "rank": 3}


def _nix() -> Iterator[dict]:
    """The largest list of programs there is. Its sets of libraries, with a dot in the name, repeat other shops."""
    import brotli

    for ref, x in json.loads(brotli.decompress(_get("https://channels.nixos.org/nixos-unstable/packages.json.br")))["packages"].items():
        about = x.get("meta") or {}
        if "." in ref or about.get("broken") or about.get("insecure") or not _of_ai(ref, about.get("description")):
            continue
        home, licence = about.get("homepage"), about.get("license")
        home, licence = (v[0] if isinstance(v, list) and v else v for v in (home, licence))
        yield {"id": ref, "name": x.get("pname") or ref, "about": about["description"], "code": home, "site": home if str(home).startswith("https://") else None,
               "licence": (licence.get("spdxId") or licence.get("shortName")) if isinstance(licence, dict) else None, "price": "unknown" if about.get("unfree") else "free", "rank": 3}


def _telemetry() -> Iterator[dict]:
    """What measures AI in OpenTelemetry's registry."""
    import yaml

    for path, data in _inside("open-telemetry/opentelemetry.io", "main", r"data/registry/[^/]+\.ya?ml"):
        try:
            x = yaml.safe_load(data)
        except yaml.YAMLError:
            continue
        if isinstance(x, dict) and not x.get("deprecated") and _of_ai(str(x.get("title")), x.get("description")):
            urls, makers = x.get("urls") or {}, x.get("authors") or [{}]
            yield {"id": path.rpartition("/")[2].partition(".")[0], "name": x["title"], "about": x["description"], "kind": "observability", "by": (makers[0] or {}).get("name"), "code": urls.get("repo"),
                   "site": urls.get("website") or urls.get("docs") or urls.get("repo"), "licence": x.get("license"), "rank": 5}


def _elastic() -> Iterator[dict]:
    for x in json.loads(_get("https://epr.elastic.co/search?prerelease=false")):
        about = str(x.get("description") or "")
        if _of_ai(x["title"], re.sub("Elastic Agent", "", about)) or x["name"].startswith("nvidia"):
            yield {"id": x["name"], "name": f"{x['title']} for Elastic", "about": about, "kind": "observability", "by": "Elastic", "price": "unknown", "rank": 5}


def _macports() -> Iterator[dict]:
    for word in ("llm", "machine%20learning", "openai", "neural", "speech", "claude", "ollama", "mcp"):
        for page in range(1, 6):
            found = json.loads(_get(f"https://ports.macports.org/api/v1/ports/?search={word}&page_size=100&page={page}"))
            for x in found["results"]:
                if x.get("active") and not re.match(r"(py\d*|R|p5[.\d]*)-", x["name"]) and _of_ai(x["name"], x.get("description")):
                    yield {"id": x["name"], "name": x["name"], "about": x["description"], "code": x.get("homepage"), "licence": x.get("license"), "rank": 2}
            if not found.get("next"):
                break


def _clojars() -> Iterator[dict]:
    for word in "llm openai anthropic claude ollama mcp embeddings agent rag gemini".split():
        for x in _pages(f"https://clojars.org/search?q={word}&format=json&page=", "results", 24, 5):
            ref = x["jar_name"] if x["group_name"] == x["jar_name"] else f"{x['group_name']}/{x['jar_name']}"
            yield {"id": ref, "name": x["jar_name"], "about": x.get("description"), "by": x["group_name"], "rank": 2}


PIECES = re.compile(r"^(lib|python3?-|py3-|r-|node-|ruby-|golang-|perl-|php-|gir1|texlive|task-|fonts-)|-(dev|doc|docs|data|common|dbg|dbgsym|examples|tools-dev|openrc|pyc|(ba|z|fi)sh-completion|lang)$")


def _debian() -> Iterator[dict]:
    """Programs of Debian. Most of its packages are pieces of others, or libraries that other shops have first."""
    for entry in lzma.decompress(_get("https://deb.debian.org/debian/dists/sid/main/binary-amd64/Packages.xz")).decode("utf-8", "replace").split("\n\n"):
        x = dict(line.split(": ", 1) for line in entry.split("\n") if ": " in line and line[0] != " ")
        name, about = x.get("Package", ""), x.get("Description", "")
        if name and not PIECES.search(name) and not re.search(r"transitional|metapackage|dummy", about) and _of_ai(name, about):
            yield {"id": name, "name": name, "about": about, "same": x.get("Source", name).partition(" ")[0], "code": x.get("Homepage"), "site": x.get("Homepage") if x.get("Homepage", "").startswith("https://") else None, "rank": 2}


def _alpine() -> Iterator[dict]:
    for shelf in ("community", "testing"):
        with tarfile.open(fileobj=io.BytesIO(_get(f"https://dl-cdn.alpinelinux.org/alpine/edge/{shelf}/x86_64/APKINDEX.tar.gz")), mode="r:gz") as files:
            index = files.extractfile("APKINDEX")
            for entry in (index.read().decode("utf-8", "replace") if index else "").split("\n\n"):
                x = dict(line.split(":", 1) for line in entry.split("\n") if ":" in line)
                name = x.get("P", "")
                if name and name == x.get("o") and not PIECES.search(name) and _of_ai(name, x.get("T")):
                    yield {"id": f"{shelf}/x86_64/{name}", "name": name, "about": x["T"], "same": name, "code": x.get("U"), "site": x.get("U") if x.get("U", "").startswith("https://") else None, "licence": x.get("L"), "rank": 2}


def _arduino() -> Iterator[dict]:
    """Libraries for small boards that hear, see and learn. The newest version of each comes last."""
    for x in {x["name"]: x for x in json.loads(_get("https://downloads.arduino.cc/libraries/library_index.json"))["libraries"]}.values():
        about = f"{str(x.get('sentence') or '').rstrip('.')}. {x.get('paragraph') or ''}"
        if _of_ai(x["name"], x.get("sentence")):  # the paragraph after it names every chip and timer
            yield {"id": re.sub(r"[^a-z0-9.-]+", "-", x["name"].lower()).strip("-"), "name": f"{x['name']} for Arduino", "about": about, "kind": "sdks", "by": x.get("author"), "code": x.get("repository"), "rank": 2}


def _guix() -> Iterator[dict]:
    data = _get("https://guix.gnu.org/packages.json")  # packed, whether asked for or not
    for x in json.loads(gzip.decompress(data) if data[:2] == b"\x1f\x8b" else data):
        if not PIECES.search(x["name"]) and not re.match(r"(ghc|julia|rust|emacs|ocaml|go|sbcl|cl|ecl)-", x["name"]) and _of_ai(x["name"], x.get("synopsis")):
            home = str(x.get("homepage") or "")
            yield {"id": x["name"], "name": x["name"], "about": x["synopsis"], "code": home, "site": home if home.startswith("https://") else None, "rank": 1}


def _vcpkg() -> Iterator[dict]:
    """Libraries for C++."""
    for _, data in _inside("microsoft/vcpkg", "master", r"ports/[^/]+/vcpkg\.json"):
        x = json.loads(data)
        about = " ".join(x["description"]) if isinstance(x.get("description"), list) else x.get("description")
        if _of_ai(x["name"], about):
            yield {"id": x["name"], "name": x["name"], "about": about, "kind": "sdks", "code": x.get("homepage"), "licence": x.get("license"), "rank": 2}


def _files(repo: str, branch: str, paths: Iterable[str]) -> Iterator[tuple[str, str]]:
    """Some files of a repository that is too large to download for them."""
    def read(path: str) -> tuple[str, str]:
        from urllib.parse import quote

        try:
            return path, _get(f"https://raw.githubusercontent.com/{repo}/{branch}/{quote(path)}").decode("utf-8", "replace")
        except (OSError, HTTPException):
            return path, ""

    with ThreadPoolExecutor(6) as each:
        yield from (x for x in each.map(read, paths) if x[1])


def _paths(repo: str, tree: str) -> list[str]:
    key = os.environ.get("GH_TOKEN")
    return [x["path"] for x in json.loads(_get(f"https://api.github.com/repos/{repo}/git/trees/{tree}", {"Authorization": f"Bearer {key}"} if key else None))["tree"]]


NAMED_AFTER_AI = re.compile(r"(^|[-_/ ])(ai|gpt|chatgpt|chatbot|claude|llms?|lm|ollama|openai|gemini|mcp|copilot|perplexity|deepseek|mistral|grok|groq|whisper|agents?|agentcore|anthropic|codex|cursor|prompts?|"
                            r"hugging-?face|openrouter|replicate|elevenlabs|nvidia|gpu|vllm|bedrock|azure-openai|lang(chain|graph|fuse|smith)|litellm|mlflow|pinecone|qdrant|weaviate|milvus|chroma|raycast-ollama)([-_/ .]|$)", re.I)


def _raycast() -> Iterator[dict]:
    """Extensions of the launcher Raycast, from their public code (MIT). Its site does not want to be read by programs."""
    folders = [f"extensions/{x}/package.json" for x in _paths("raycast/extensions", "main:extensions") if NAMED_AFTER_AI.search(x)]
    for _, text in _files("raycast/extensions", "main", folders):
        x = json.loads(text)
        by = str(x.get("owner") or x.get("author") or "")
        if by and _of_ai(x["title"], x.get("description")):
            yield {"id": f"{by}/{x['name']}", "name": f"{x['title']} for Raycast", "about": x["description"], "kind": "plugins", "by": by, "licence": "MIT", "rank": 3}


def _power_platform() -> Iterator[dict]:
    """What Power Automate and Copilot Studio can connect to (MIT). As with n8n, what they connect is seldom AI, but the agents and automations use them."""
    from urllib.parse import quote

    for path, data in _inside("microsoft/PowerPlatformConnectors", "dev", r"(certified|independent-publisher)-connectors/[^/]+/apiDefinition\.swagger\.json", 5_000_000):
        try:
            x = json.loads(data.decode("utf-8-sig"))["info"]
        except (ValueError, KeyError):  # a few are damaged
            continue
        folder, about = path.rpartition("/")[0], re.sub(r"\s+", " ", str(x.get("description") or "")).strip()
        if len(about) >= 25 and x.get("title") and not shelving._ADULT.search(f"{x['title']} {about}"):
            yield {"id": folder, "name": f"{str(x['title']).strip()} for Power Automate", "about": about, "kind": "low-code", "by": "Power Platform connectors", "price": "unknown",
                   "site": f"https://github.com/microsoft/PowerPlatformConnectors/tree/dev/{quote(folder)}", "rank": 4 if _of_ai(x["title"], about) else 1}


def _datadog() -> Iterator[dict]:
    for repo in ("integrations-core", "integrations-extras"):
        for path, data in _inside(f"DataDog/{repo}", "master", r"[^/]+/manifest\.json"):
            x = json.loads(data).get("tile") or {}
            if x.get("title") and ("Category::AI/ML" in (x.get("classifier_tags") or []) or _of_ai(x["title"], x.get("description"))):
                folder = path.partition("/")[0]
                yield {"id": folder, "name": f"{x['title']} for Datadog", "about": x.get("description"), "kind": "observability", "by": "Datadog", "price": "unknown",
                       "site": f"https://github.com/DataDog/{repo}/tree/master/{folder}", "rank": 5}


def _new_relic() -> Iterator[dict]:
    """Ready dashboards and alerts. They are in folders of folders, and only the names say which are about AI."""
    paths = [x for x in _paths("newrelic/newrelic-quickstarts", "main:quickstarts?recursive=1") if x.endswith("/config.yml") and NAMED_AFTER_AI.search(x) and not re.search(r"^ads/|aws-chatbot", x)]  # GPT is Google Publisher Tags there
    for path, text in _files("newrelic/newrelic-quickstarts", "main", (f"quickstarts/{x}" for x in paths)):
        title = re.search(r"(?m)^title:[ \t]*[\"']?(.+?)[\"']?[ \t]*$", text)
        about = re.search(r"(?m)^summary:[ \t]*(?:[|>][-+]?[ \t]*\n((?:[ \t]+.*\n?)+)|(.+))", text)
        if title and about:
            folder = path.rpartition("/")[0]
            yield {"id": folder, "name": f"{title[1]} for New Relic", "about": re.sub(r"\s+", " ", about[1] or about[2]).strip(" \"'"), "kind": "observability", "by": "New Relic", "licence": "Apache-2.0", "price": "unknown",
                   "site": f"https://github.com/newrelic/newrelic-quickstarts/tree/main/{folder}", "rank": 5}


def _tree(repo: str, folder: str, wanted: str, branch: str = "main") -> Iterator[tuple[str, str]]:
    """The files of a folder whose path in it fits, one by one: these repositories are too large to download for a few texts."""
    start = f"{folder}/" if folder else ""
    paths = [f"{start}{x}" for x in _paths(repo, f"{branch}:{folder}?recursive=1") if re.fullmatch(wanted, x)]
    for path, text in _files(repo, branch, paths):
        yield path[len(start):], text


def _front(text: str) -> dict:
    """What a page says about itself between the lines of dashes at its top."""
    import yaml

    try:
        x = yaml.safe_load(text.removeprefix("\ufeff").split("---", 2)[1]) if text.removeprefix("\ufeff").lstrip().startswith("---") else None
    except (yaml.YAMLError, IndexError):
        return {}
    return x if isinstance(x, dict) else {}


TO_AN_AI = re.compile(r"(?i)\bif you('re| are) an? (ai|llm|agent|coding agent|assistant)\b|\b(read and follow|ignore (all|any|previous|prior))\b")  # orders to whoever reads, which an AI must not get from us


def _first(text: str) -> str:
    """The first sentences of a page in Markdown that are more than a heading or a link."""
    for part in re.split(r"\n\s*\n", re.sub(r"(?s)^---.*?\n---|```.*?```|<!--.*?-->", "", text)):
        plain = re.sub(r"\s+", " ", re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", part)).strip()
        plain = re.sub(r"^(Abstract|Description|Overview)\s*:?\s*", "", re.sub(r"[`*_>]", "", plain))
        if len(plain) >= 60 and not TO_AN_AI.search(plain) and not re.match(r"#|\d+\. |From the |In case it |If published|This (folder|directory) contains|Run the |Install |Before you |Make sure |\||!|<|- |Title\b|Homepage\b|Paper\b|https?:|@|import |To (authenticate|run|install|get started|successfully)|The result will|Note\b|Recommended workflow|By default|Follow ", plain):
            return plain
    return ""


def _prime() -> Iterator[dict]:
    """Places where a model practises and is marked (Apache 2.0)."""
    import tomllib

    for path, text in _tree("PrimeIntellect-ai/community-environments", "environments", r"[^/]+/pyproject\.toml"):
        try:
            x = tomllib.loads(text)["project"]
        except (tomllib.TOMLDecodeError, KeyError):
            continue
        folder, about = path.partition("/")[0], str(x.get("description") or "")
        if len(about) >= 25 and "your environment description" not in about.lower():
            yield {"id": folder, "name": f"{folder.replace('_', '-')} environment", "about": about, "kind": "evaluation", "by": "Prime Intellect community", "licence": "Apache-2.0",
                   "site": f"https://github.com/PrimeIntellect-ai/community-environments/tree/main/environments/{folder}", "rank": 3}


LLAMA = {"vector_stores": "vector-databases", "memory": "memory", "storage": "memory", "observability": "observability", "callbacks": "observability", "tools": "integrations", "agent": "frameworks", "protocols": "integrations"}


def _llama_hub() -> Iterator[dict]:
    """The parts of LlamaIndex, each a package on PyPI (MIT)."""
    import tomllib

    for path, text in _tree("run-llama/llama_index", "llama-index-integrations", r"[^/]+/[^/]+/pyproject\.toml"):
        try:
            x = tomllib.loads(text)["project"]
        except (tomllib.TOMLDecodeError, KeyError):
            continue
        part, about = path.partition("/")[0], str(x.get("description") or "")
        what = re.sub(r"[-_ ]+", " ", x["name"].removeprefix("llama-index-"))
        if part != "llms":
            yield {"id": x["name"], "name": x["name"], "about": f"{about[0].upper()}{about[1:]}. A part for apps built with LlamaIndex: {what}." if about else f"A part for apps built with LlamaIndex: {what}.",
                   "kind": LLAMA.get(part, "rag"), "by": "LlamaIndex", "licence": "MIT", "rank": 3}


LANGCHAIN = {"vectorstores": "vector-databases", "retrievers": "rag", "document_loaders": "rag", "document_transformers": "rag", "embeddings": "rag", "splitters": "rag", "memory": "memory", "chat_message_histories": "memory",
             "long-term-memory": "memory", "stores": "memory", "checkpointers": "memory", "caches": "memory", "callbacks": "observability", "sandboxes": "harness", "middleware": "orchestration", "tools": "integrations", "graphs": "integrations"}


def _langchain() -> Iterator[dict]:
    """What LangChain works with, from the source of its handbook (MIT)."""
    for path, text in _tree("langchain-ai/docs", "src/oss/python/integrations", rf"({'|'.join(LANGCHAIN)})/(?!index)[^/]+\.mdx"):
        x, (part, _, page) = _front(text), path.removesuffix(".mdx").partition("/")
        about = _first(text) or str(x.get("description") or "")
        name = str((x.get("integration") or {}).get("name") or re.sub(r" integrations?$", "", str(x.get("title") or "")))
        if name and len(about) >= 25:
            yield {"id": f"{part}/{page}", "name": name if "langchain" in name.lower() else f"{name} for LangChain", "about": about, "kind": LANGCHAIN[part], "by": "LangChain", "licence": "MIT",
                   "site": f"https://docs.langchain.com/oss/python/integrations/{part}/{page}", "rank": 4}


def _handbook(repo: str, branch: str, folder: str, wanted: str, by: str, licence: str, where: str, kind: str = "observability", end: str = "") -> Iterator[dict]:
    """The pages of a handbook about what a program works with, mostly one that watches AI."""
    seen: set[str] = set()
    for path, text in _tree(repo, folder, wanted, branch):
        x, page = _front(text), re.sub(r"\.mdx?$", "", path)
        about = str(x.get("description") or "") or _first(text)
        if x.get("title") and len(about) >= 25:
            name = re.sub(r"^(Tracing|Trace the|Trace|Observability (and \w+ )?for|Monitor|Instrument) |[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200D]", "", str(x["title"])).strip()
            name = re.sub(r"(?i) (using OpenTelemetry|integration|instrumentation)$", "", name) if end else name
            name = name if by.lower() in name.lower() else f"{name} with {by}"
            if end and name.lower() in seen:  # the same for another programming language
                continue
            seen.add(name.lower())
            yield {"id": page, "name": name, "about": about, "kind": kind, "by": by, "licence": licence, "site": f"{where}/{page}{end and path[len(page):]}", "rank": 4}


def _handbooks(shop: str) -> Iterator[dict]:
    """Those whose pages are linked on GitHub."""
    repo, branch, folder, wanted, by, licence, kind = HANDBOOKS[shop]
    yield from _handbook(repo, branch, folder, wanted, by, licence, f"https://github.com/{repo}/blob/{branch}/{folder}", kind, "file")


def _langfuse() -> Iterator[dict]:
    yield from _handbook("langfuse/langfuse-docs", "main", "content/integrations", r"(?!native/)[^/]+/(?!index)[^/]+\.mdx?", "Langfuse", "MIT", "https://langfuse.com/integrations")


def _mlflow() -> Iterator[dict]:
    yield from _handbook("mlflow/mlflow", "master", "docs/docs/genai/tracing/integrations/listing", r"[^/]+\.mdx?", "MLflow", "Apache-2.0", "https://mlflow.org/docs/latest/genai/tracing/integrations/listing")


def _promptfoo() -> Iterator[dict]:
    """What Promptfoo can try on an AI app to find its weak spots (MIT)."""
    for path, text in _tree("promptfoo/promptfoo", "site/docs/red-team/plugins", r"(?!index|custom)[^/_]+\.md"):
        x, page = _front(text), path.removesuffix(".md")
        name = str(x.get("sidebar_label") or x.get("title") or "")
        if name and len(str(x.get("description") or "")) >= 25:
            yield {"id": page, "name": f"{name} test by Promptfoo", "about": x["description"], "kind": "security", "by": "Promptfoo", "licence": "MIT", "site": f"https://www.promptfoo.dev/docs/red-team/plugins/{page}/", "rank": 4}


def _nuclei() -> Iterator[dict]:
    """Checks whether a server of one's own with AI on it is open to strangers or known to be weak (MIT). Only those that say they are about AI."""
    import yaml

    for path, text in _tree("projectdiscovery/nuclei-templates", "http", r".*(ollama|langflow|llm|mlflow|gradio|open-?webui|comfy|jupyter|flowise|dify|n8n|weaviate|qdrant|milvus|chroma|langchain|langfuse|mcp|librechat|lobe-?chat|ray-dashboard|kubeflow).*\.yaml"):
        try:
            x = yaml.safe_load(text)["info"]
        except (yaml.YAMLError, KeyError, TypeError):
            continue
        about = re.sub(r"\s+", " ", str(x.get("description") or "")).strip()
        if x.get("name") and len(about) >= 25:
            yield {"id": path.removesuffix(".yaml"), "name": f"{x['name']} (Nuclei check)", "about": about, "kind": "security", "by": "ProjectDiscovery", "licence": "MIT",
                   "site": f"https://github.com/projectdiscovery/nuclei-templates/blob/main/http/{path}", "rank": 3}


def _langflow() -> Iterator[dict]:
    """The blocks of the visual builder Langflow (MIT). Those it calls old are left out."""
    for path, text in _tree("langflow-ai/langflow", "src/lfx/src/lfx/components", r"(?:[^/]+/)+(?!_)[^/]+\.py"):
        for part in re.split(r"(?m)^class ", text)[1:]:
            name = re.search(r"(?m)^    display_name(?:: str)? = \(?\s*f?[\"'](.+?)[\"']\)?$", part)
            about = re.search(r"(?m)^    description(?:: str)? = \(?\s*([\"'].*[\"'](?:[ \t]*\n\s*[\"'].*[\"'])*)\s*\)?$", part)
            said = "".join(re.findall(r"[\"'](.*?)[\"']\s*(?:\n|$)", about[1])) if about else ""
            if name and len(said) >= 25 and not re.search(r"(?m)^    legacy(?:: bool)? = True", part):
                yield {"id": f"{path}#{part.split('(')[0].split(':')[0]}", "name": f"{name[1]} for Langflow", "about": said, "kind": "low-code", "by": "Langflow", "licence": "MIT",
                       "site": f"https://github.com/langflow-ai/langflow/blob/main/src/lfx/src/lfx/components/{path}", "rank": 4}


def _sim() -> Iterator[dict]:
    """What the visual agent builder Sim can connect to (Apache 2.0)."""
    for path, text in _tree("simstudioai/sim", "apps/sim/blocks/blocks", r"[^/.]+\.ts"):
        said = re.findall(r"(?m)^  (name|description|longDescription|docsLink):\s*(?:'((?:[^'\\]|\\.)*)'|\"((?:[^\"\\]|\\.)*)\")", text)
        x: dict[str, str] = {}
        for key, one, two in said:
            x.setdefault(key, re.sub(r"\\(.)", r"\1", one or two))
        about, page = x.get("longDescription") or x.get("description") or "", path.removesuffix(".ts")
        if x.get("name") and len(about) >= 25:
            yield {"id": page, "name": f"{re.sub(r' \((Legacy|v[0-9]+)\)$', '', x['name'])} for Sim", "about": about, "kind": "low-code", "by": "Sim", "licence": "Apache-2.0", "rank": 4,
                   "site": x["docsLink"] if x.get("docsLink", "").startswith("https://docs.sim.ai/") else f"https://github.com/simstudioai/sim/blob/main/apps/sim/blocks/blocks/{path}"}


def _watchers(repo: str, folder: str, prefix: str, by: str) -> Iterator[dict]:
    """Packages that record what an AI library does (Apache 2.0). Their own texts only repeat the name."""
    import tomllib

    for _, text in _tree(repo, folder, rf"{prefix}[^/]+/pyproject\.toml"):
        try:
            x = tomllib.loads(text)
            name = (x.get("project") or x["tool"]["poetry"])["name"]
        except (tomllib.TOMLDecodeError, KeyError):
            continue
        what = name.removeprefix(prefix).replace("-", " ")
        yield {"id": name, "name": name, "about": f"Records what programs built with {what} do, step by step, as OpenTelemetry traces. A Python package of {by}.", "kind": "observability", "by": by,
               "licence": "Apache-2.0", "site": f"https://pypi.org/project/{name}/", "rank": 4}


def _openinference() -> Iterator[dict]:
    yield from _watchers("Arize-ai/openinference", "python/instrumentation", "openinference-instrumentation-", "OpenInference")


def _openllmetry() -> Iterator[dict]:
    yield from _watchers("traceloop/openllmetry", "packages", "opentelemetry-instrumentation-", "OpenLLMetry")


def _signoz() -> Iterator[dict]:
    """Ready dashboards for SigNoz (Apache 2.0) that are about AI."""
    for path, data in _inside("SigNoz/dashboards", "main", r"[^/]+/[^/]+\.json", 3_000_000):
        try:
            x = json.loads(data)
        except ValueError:  # one or two are damaged
            continue
        shown = (x.get("spec") or {}).get("display") or {}
        name, about = str(shown.get("name") or x.get("title") or ""), str(shown.get("description") or x.get("description") or "")
        if name and len(about) >= 25 and (NAMED_AFTER_AI.search(path) or _of_ai(name, about)):
            yield {"id": path, "name": f"{name} for SigNoz" if "signoz" not in name.lower() else name, "about": about, "kind": "observability", "by": "SigNoz", "licence": "Apache-2.0",
                   "site": f"https://github.com/SigNoz/dashboards/blob/main/{path}", "rank": 4}


def _steel() -> Iterator[dict]:
    """Worked examples of agents that use a browser (MIT)."""
    for path, text in _tree("steel-dev/steel-cookbook", "examples", r"[^/]+/README\.md"):
        title, about, folder = re.search(r"(?m)^# (.+)$", text), _first(text), path.partition("/")[0]
        if title and about:
            yield {"id": folder, "name": f"{re.sub(r'[*`]', '', title[1]).strip()}: browser example by Steel", "about": about, "kind": "browsers", "by": "Steel", "licence": "MIT",
                   "site": f"https://github.com/steel-dev/steel-cookbook/tree/main/examples/{folder}", "rank": 4}


def _garak() -> Iterator[dict]:
    """The attacks NVIDIA's garak tries on a model to find its weak spots (Apache 2.0)."""
    import ast

    for path, text in _tree("NVIDIA/garak", "garak/probes", r"(?!_|base|test)[^/]+\.py"):
        said = ast.get_docstring(ast.parse(text)) or ""
        title, _, rest = said.partition("\n")
        about, page = re.sub(r"\s+", " ", rest.strip().split("\n\n")[0]), path.removesuffix(".py")
        if len(about) >= 25:
            yield {"id": page, "name": f"{re.sub(r' *[Pp]robes?$', '', re.sub(r'[*`.]', '', title).strip()) or page} test by garak", "about": about.replace("``", ""), "kind": "security", "by": "NVIDIA garak", "licence": "Apache-2.0",
                   "site": f"https://github.com/NVIDIA/garak/blob/main/garak/probes/{path}", "rank": 4}


def _haystack() -> Iterator[dict]:
    """What the framework Haystack works with (Apache 2.0)."""
    import tomllib

    for _, text in _tree("deepset-ai/haystack-core-integrations", "integrations", r"[^/]+/pyproject\.toml"):
        try:
            x = tomllib.loads(text)["project"]
        except (tomllib.TOMLDecodeError, KeyError):
            continue
        about = str(x.get("description") or "")
        if len(about) >= 25:
            yield {"id": x["name"], "name": x["name"], "about": about if "haystack" in about.lower() else f"{about.rstrip('.')}. A part for apps built with Haystack.", "by": "deepset", "licence": "Apache-2.0", "rank": 3,
                   "kind": "vector-databases" if re.search(r"(?i)document store|vector", about) else "memory" if re.search(r"(?i)\bmemory\b", about) else "observability" if re.search(r"(?i)trac(e|ing)|monitor", about) else "rag"}


GUIDES = {  # repository, folder, its pages, what they are, shelf, by, licence, what has to be in the text
    "pipecat": ("pipecat-ai/pipecat-examples", "", r"[^/]+/README\.md", "voice example by Pipecat", "voice", "Pipecat", "BSD-2-Clause", ""),
    "cloudflare-agents": ("cloudflare/agents", "examples", r"[^/]+/README\.md", "agent example by Cloudflare", "orchestration", "Cloudflare", "MIT", ""),
    "trigger-dev": ("triggerdotdev/examples", "", r"[^/]+/README\.md", "example by Trigger.dev", "orchestration", "Trigger.dev", "Apache-2.0", r"\bAI\b|\b[Aa]gents?\b|LLM|GPT|Claude|OpenAI|Gemini|Whisper|Replicate"),
    "adk-samples": ("google/adk-samples", "", r"(?:core|contrib)/[^/]+/[^/]+/README\.md", "sample for Google ADK", "frameworks", "Google", "Apache-2.0", ""),
    "strands": ("strands-agents/samples", "", r"(?:python|typescript|rust)/(?:0[2-9][^/]*/)(?:[^/]+/){1,2}README\.md", "sample for Strands Agents", "frameworks", "Strands Agents", "Apache-2.0", r"(?i)agent"),
    "truss": ("basetenlabs/truss-examples", "", r"(?!11-)(?:[^/]+/){1,2}README\.md", "deployment example by Baseten", "compute", "Baseten", "MIT", ""),
    "crewai-tools": ("crewAIInc/crewAI", "lib/crewai-tools/src/crewai_tools/tools", r"[^/]+/README\.md", "for CrewAI", "frameworks", "CrewAI", "MIT", ""),
    "browserbase": ("browserbase/cookbook", "", r"(?:examples/[^/]+|integrations(?:/[^/]+)*)/[^/]+/README\.md", "browser example by Browserbase", "browsers", "Browserbase", "MIT", ""),
    "hyperbrowser": ("hyperbrowserai/examples", "", r"(?:[^/]+/)+README\.md", "browser example by Hyperbrowser", "browsers", "Hyperbrowser", "MIT", ""),
    "tinyfish": ("tinyfish-io/tinyfish-cookbook", "", r"[^/]+/README\.md", "browser example by TinyFish", "browsers", "TinyFish", "MIT", ""),
    "dynatrace": ("dynatrace-oss/dynatrace-ai-agent-instrumentation-examples", "", r"(?!.*tests?/)(?:[^/]+/)+README\.md", "tracing example by Dynatrace", "observability", "Dynatrace", "Apache-2.0", ""),
    "cognee": ("topoteretes/cognee-community", "packages", r"[^/]+/[^/]+/README\.md", "for Cognee", "memory", "Cognee", "Apache-2.0", ""),
    "zep": ("getzep/zep", "", r"(?:examples|integrations)/[^/]+/(?:[^/]+/)+README\.md", "memory example by Zep", "memory", "Zep", "Apache-2.0", ""),
    "copilot-studio": ("microsoft/CopilotStudioSamples", "", r"(?!.*/pkg/)(?:[^/]+/)+README\.md", "sample for Copilot Studio", "low-code", "Microsoft", "MIT", ""),
    "copilot-pro-dev": ("pnp/copilot-pro-dev-samples", "samples", r"[^/]+/README\.md", "agent sample for Microsoft 365 Copilot", "low-code", "Microsoft 365 community", "MIT", ""),
    "dgx-spark": ("NVIDIA/dgx-spark-playbooks", "nvidia", r"[^/]+/README\.md", "guide for NVIDIA DGX Spark", "compute", "NVIDIA", "Apache-2.0", ""),
    "dynamo": ("ai-dynamo/dynamo", "recipes", r"(?!.*(?:/perf/|tests?/))(?:[^/]+/)+README\.md", "serving recipe by Dynamo", "compute", "NVIDIA Dynamo", "Apache-2.0", ""),
    "llm-d": ("llm-d/llm-d", "guides", r"[^/]+/README\.md", "serving guide by llm-d", "compute", "llm-d", "Apache-2.0", ""),
    "sky-recipes": ("skypilot-org/skypilot", "llm", r"[^/]+/README\.md", "GPU recipe by SkyPilot", "compute", "SkyPilot", "Apache-2.0", ""),
    "aws-training": ("aws-samples/awsome-distributed-training", "", r"(?!.*(?:tests?|fixtures)/)examples/(?:[^/]+/){2,}README\.md", "GPU cluster example by AWS", "compute", "AWS", "MIT-0", ""),
    "gpu-recipes": ("AI-Hypercomputer/gpu-recipes", "", r"(?:training|inference|RL)/(?:[^/]+/)+README\.md", "GPU recipe by Google Cloud", "compute", "Google Cloud", "Apache-2.0", ""),
    "agent-framework": ("microsoft/agent-framework", "", r"(?:python|dotnet)/samples/(?:[^/]+/){2,}README\.md", "sample for Microsoft Agent Framework", "orchestration", "Microsoft", "MIT", ""),
    "temporal": ("temporalio/samples-python", "", r"(?:[^/]+/)+README\.md", "example by Temporal", "orchestration", "Temporal", "MIT", r"\bAI\b|\b[Aa]gents?\b|LLM|GPT|Claude|OpenAI|Gemini|LangChain|LangGraph|MCP"),
    "agentcore": ("awslabs/agentcore-samples", "", r"0\d-[^/]+/(?:[^/]+/){1,2}README\.md", "sample for Amazon Bedrock AgentCore", "orchestration", "AWS", "Apache-2.0", ""),
    "token-factory": ("nebius/token-factory-cookbook", "", r"(?:[^/]+/)+README\.md", "example by Nebius", "workflows", "Nebius", "MIT", ""),
    "ai-apps": ("Arindam200/awesome-ai-apps", "", r"[a-z_]+/[^/]+/README\.md", "example app", "workflows", "Awesome AI Apps", "MIT", ""),
}
HANDBOOKS = {  # repository, branch, folder, its pages, by, licence, shelf
    "opik": ("comet-ml/opik", "main", "apps/opik-documentation/documentation/fern/docs-v2/integrations", r"(?!overview|index)[^/]+\.mdx", "Opik", "Apache-2.0", "observability"),
    "helicone": ("Helicone/helicone", "main", "docs", r"(?:(?:gateway/)?integrations|getting-started/integration-method)/(?:[^/]+/)*(?!overview|index)[^/]+\.mdx", "Helicone", "Apache-2.0", "observability"),
    "openlit": ("openlit/openlit", "main", "docs/latest", r"(?:[^/]+/)*integrations/(?!overview|index|introduction)[^/]+\.mdx", "OpenLIT", "Apache-2.0", "observability"),
    "litellm-logs": ("BerriAI/litellm-docs", "main", "docs/observability", r"(?!.*migration)[^/]+\.mdx?", "LiteLLM", "MIT", "observability"),
    "langwatch": ("langwatch/langwatch", "main", "docs/integration", r"(?:python|typescript|go|java)/integrations/(?:[^/]+/)*(?!overview|index)[^/]+\.mdx", "LangWatch", "Apache-2.0", "observability"),
    "mem0": ("mem0ai/mem0", "main", "docs", r"(?:integrations|cookbooks)/(?:[^/]+/)*(?!overview|index)[^/]+\.mdx", "Mem0", "Apache-2.0", "memory"),
}


def _guides(shop: str) -> Iterator[dict]:
    """Worked examples, each with a page of its own."""
    repo, folder, wanted, what, kind, by, licence, has = GUIDES[shop]
    seen: set[str] = set()
    for path, text in _tree(repo, folder, wanted, "HEAD"):
        title, about, page = re.search(r"(?m)^# +(.+)$", re.sub(r"(?s)```.*?```", "", text)), _first(text), path.rpartition("/")[0]
        name = re.sub(r"(?i)\s+(documentation|example|sample)$", "", re.sub(r"\[([^\]]*)\]\([^)]*\)|<[^>]*>|[*`]", r"\1", title[1]).strip()) if title else ""
        name = re.sub(r"^(?i:overview of the )|^[^\w(]+|[^\w)!?.]+$", "", name)
        if re.search(r"\w{2}", name) and about and name.lower() not in seen and re.search(has, f"{name} {about}"):
            seen.add(name.lower())  # the same example in another language is not another one
            yield {"id": page, "name": f"{name}: {what}" if not what.startswith("for ") else name if by.lower() in name.lower() else f"{name} {what}", "about": about, "kind": kind, "by": by, "licence": licence,
                   "site": f"https://github.com/{repo}/tree/HEAD/{f'{folder}/' if folder else ''}{page}", "rank": 4}


def _modal() -> Iterator[dict]:
    """Worked examples of running AI on rented GPUs (MIT). The text stands in the comments of the program."""
    for path, text in _tree("modal-labs/modal-examples", "", r"\d\d_[^/]+/(?:[^/]+/)*[^_/][^/]*\.py"):
        page = re.sub(r"(?m)^# ?", "", re.sub(r"(?s)^# ---\n.*?\n# ---\n", "", text).split("\nimport ")[0].split("\nfrom ")[0])
        title, about = re.search(r"(?m)^# +(.+)$", page), _first(page)
        if title and about:
            yield {"id": path, "name": f"{re.sub(r'[*`]', '', title[1]).strip()}: example by Modal", "about": about, "kind": "compute", "by": "Modal", "licence": "MIT",
                   "site": f"https://github.com/modal-labs/modal-examples/blob/main/{path}", "rank": 4}


def _vllm() -> Iterator[dict]:
    """How to serve one model with vLLM, and the graphics memory it needs (Apache 2.0)."""
    import yaml

    for path, text in _tree("vllm-project/recipes", "models", r"[^/]+/[^/]+\.yaml"):
        try:
            x = yaml.safe_load(text)
            meta, model = x["meta"], x["model"]["model_id"]
            least = min((v["vram_minimum_gb"] for v in (x.get("variants") or {}).values() if v.get("vram_minimum_gb")), default=None)
        except (yaml.YAMLError, KeyError, TypeError, AttributeError):
            continue
        about = str(meta.get("description") or "").strip()
        if len(about) >= 25:
            yield {"id": path.removesuffix(".yaml"), "name": f"{meta.get('title') or model}: how to run it with vLLM", "about": about.rstrip(".") + "." + (f" Needs {least} GB of graphics memory or more." if least else ""),
                   "kind": "local-inference", "by": "vLLM", "licence": "Apache-2.0", "site": f"https://github.com/vllm-project/recipes/blob/main/models/{path}", "rank": 4}


def _huginn() -> Iterator[dict]:
    """The building blocks of Huginn, which watches the web and acts for you on your own computer (MIT)."""
    for path, text in _tree("huginn/huginn", "app/models/agents", r"(?!hipchat)[^/]+_agent\.rb", "HEAD"):
        name, said = re.search(r"(?m)^  class (\w+)Agent\b", text), re.search(r"(?s)\n    description (?:do\n)?\s*<<[-~]['\"]?(\w+)['\"]?\n(.*?)\n\s*\1\n", text)
        about = _first(re.sub(r"(?m)^ +", "", said[2])) if said else ""
        if name and about and "#{" not in about:
            yield {"id": path.removesuffix(".rb"), "name": f"{re.sub(r'(?<=[a-z])(?=[A-Z])', ' ', name[1])} block for Huginn", "about": about, "kind": "low-code", "by": "Huginn", "licence": "MIT",
                   "site": f"https://github.com/huginn/huginn/blob/master/app/models/agents/{path}", "rank": 3}


def _botpress() -> Iterator[dict]:
    """What bots made with the visual builder Botpress can connect to (MIT)."""
    for path, text in _tree("botpress/botpress", "integrations", r"[^/]+/integration\.definition\.ts", "master"):
        said = {k: re.sub(r"\\(.)", r"\1", one or two) for k, one, two in reversed(re.findall(r"(?m)^  (title|description):\s*(?:'((?:[^'\\]|\\.)*)'|\"((?:[^\"\\]|\\.)*)\")", text))}
        folder = path.partition("/")[0]
        if said.get("title") and "deprecated" not in said["title"].lower() and len(said.get("description", "")) >= 25:
            yield {"id": folder, "name": f"{said['title']} for Botpress", "about": said["description"], "kind": "low-code", "by": "Botpress", "licence": "MIT",
                   "site": f"https://github.com/botpress/botpress/tree/master/integrations/{folder}", "rank": 3}


SHOPS = {"nuget": _nuget, "packagist": _packagist, "open-vsx": _editors, "wordpress": _wordpress, "aur": _arch,
         "homebrew": _brew, "conda-forge": _conda, "hex": _hex, "jetbrains": _jetbrains, "artifact-hub": _charts,
         "node-red": _node_red, "hacs": _home_assistant, "grafana": _grafana, "f-droid": _f_droid, "nextcloud": _nextcloud,
         "bioconda": _bioconda, "firefox-addons": _firefox, "thunderbird": _thunderbird, "apify": _apify, "r-universe": _r_universe, "typo3": _typo3,
         "spack": _spack, "scoop": _scoop, "nixpkgs": _nix, "opentelemetry": _telemetry, "elastic": _elastic, "macports": _macports, "clojars": _clojars,
         "debian": _debian, "alpine": _alpine, "arduino": _arduino, "guix": _guix, "vcpkg": _vcpkg, "raycast": _raycast,
         "power-platform": _power_platform, "datadog": _datadog, "new-relic": _new_relic,
         "prime-environments": _prime,
         "llama-hub": _llama_hub, "langchain-docs": _langchain, "langfuse": _langfuse, "mlflow": _mlflow, "promptfoo": _promptfoo, "nuclei": _nuclei,
         "langflow": _langflow, "sim": _sim, "openinference": _openinference, "openllmetry": _openllmetry, "signoz": _signoz, "steel": _steel, "garak": _garak, "haystack": _haystack,
         "modal": _modal, "vllm-recipes": _vllm, "huginn": _huginn, "botpress": _botpress, **{x: partial(_guides, x) for x in GUIDES}, **{x: partial(_handbooks, x) for x in HANDBOOKS}}
LIBRARIES = {"nuget": "nuget", "packagist": "packagist", "conda-forge": "conda", "hex": "hex", "r-universe": "cran", "clojars": "clojars", "vcpkg": "vcpkg", "llama-hub": "pypi", "haystack": "pypi"}  # what ecosyste.ms calls the shops of things to build with


def ask_shops() -> dict[str, dict[str, dict]]:
    """What the shops have under these words, each shop by itself. One that is down is left out this time."""
    def read(shop: str) -> dict[str, dict]:
        out: dict[str, dict] = {}
        try:
            for x in SHOPS[shop]():
                out.setdefault(str(x["id"]).lower(), x)
        except (OSError, ValueError, KeyError, TypeError, EOFError, zlib.error, HTTPException, ImportError, lzma.LZMAError, tarfile.TarError, SyntaxError) as exc:  # the last one is damaged XML
            log("no more of", shop, exc)
        return out

    with ThreadPoolExecutor(len(SHOPS)) as each:
        return dict(zip(SHOPS, each.map(read, SHOPS), strict=True))


def shops(known: Known) -> Iterator[tuple[float, Out]]:
    """Packages, programs and add-ons of whole shops. Sorted by what each says, because they are found by broad words."""
    copied = Copies()
    for shop, entries in _result(ask_shops).items():
        n = 0
        for x in sorted(entries.values(), key=lambda x: -x["rank"]):
            name, about = tidy(html.unescape(str(x["name"] or "")), 90), tidy(html.unescape(str(x["about"] or "")))
            kind = x.get("kind") or shelving.shelf(name, about, [str(t).lower().replace(" ", "-") for t in x.get("tags") or []])
            same, repo = str(x.get("same") or x["id"]), repository(x.get("code"))
            if not kind or f"{shop}|{same}".lower() in known.ids or ecosystem._CHEAT.search(f"{name} {about}".replace("-", " ")) or copied(about):
                continue
            library = LIBRARIES.get(shop)
            if kind in ("tools", "research") or (kind == "models" and shop == "r-universe"):  # software that mentions machine learning is not a paper
                kind = "sdks" if library else "tools"
            link = f"https://github.com/{repo}" if repo else None
            if known.mark(kind, ecosystem.SOURCE if library else shop, f"{library}/{same}" if library else same, name, link):
                n += 1
                by = tidy(html.unescape(re.sub(r"<[^>]*>|\(?\S+@\S+\.\w+\)?", "", str(x.get("by") or repo.partition("/")[0]))), 80)
                yield x["rank"], (kind, shop, 0, name, str(x["id"]), by, about, (x.get("site"), link, tidy(x.get("licence"), 40) or None, x.get("price") or ("unknown" if not x.get("licence") and shop in ("open-vsx", "jetbrains", "homebrew") else "free")))
        log(shop, len(entries), "new", n)


def blocks(known: Known) -> Iterator[tuple[float, Out]]:
    """Blocks to put into automations of n8n. What they connect is seldom AI, but what they are put into is."""
    copied = Copies()
    for page in range(1, 251):
        found = (_ask(ecosystem.address("packages", N8N, page)) or {}).get("packages") or []
        for x in found:
            name, about, url = str(x.get("name") or ""), tidy(x.get("description")), str(x.get("registry_url") or "")
            if x.get("ecosystem") != "npm" or x.get("status") or not re.search(r"n8n", name) or len(about) < 25 or not url.startswith("https://") or shelving._ADULT.search(f"{name} {about}") or copied(about):
                continue
            repo = repository(x.get("repository_url"))
            if repo.lower().endswith("/n8n-nodes-starter"):  # the template it was begun from, not its code
                repo = ""
            link = f"https://github.com/{repo}" if repo else None
            if known.mark("low-code", ecosystem.SOURCE, f"npm/{name}", name, link):
                rank = int(x.get("downloads") or 0) / 500
                yield rank, ("low-code", ecosystem.SOURCE, 0, tidy(name, 90), f"npm/{name}", repo.partition("/")[0] or str(x.get("namespace") or ""), about, (url, link, str(x.get("licenses") or "")[:40] or None))
        if len(found) < ecosystem.PER_PAGE:
            break


def software(known: Known) -> Iterator[tuple[float, Out]]:
    """Software of researchers, with a DOI. Only what links to its code: the rest is mostly texts filed in the wrong place."""
    from urllib.parse import urlencode

    copied, url = Copies(), f"{DATACITE}?{urlencode({'resource-type-id': 'software', 'query': DATACITE_ABOUT, 'page[size]': 1000, 'page[cursor]': 1})}"
    for _ in range(150):
        data = _ask(url)
        for x in data.get("data") or []:
            a = x.get("attributes") or {}
            links = [r for r in a.get("relatedIdentifiers") or [] if isinstance(r, dict)]
            repo = next((r for link in links if link.get("relationType") in ("IsSupplementTo", "IsDerivedFrom", "IsIdenticalTo", "HasVersion") and (r := repository(link.get("relatedIdentifier")))), "")
            if not repo:
                continue
            title = str(((a.get("titles") or [{}])[0] or {}).get("title") or "")
            name = repo.partition("/")[2]
            text = re.sub(r"<[^>]*>", " ", next((str(d.get("description") or "") for d in a.get("descriptions") or [] if isinstance(d, dict)), ""))
            headline = re.sub(r"^[\w.-]+/[\w.-]+:\s*", "", title)
            about = tidy(f"{headline}. {text}" if len(headline) > 20 else text, 160)
            kind = shelving.shelf(name, about, [str(s.get("subject") or "").strip().lower().replace(" ", "-") for s in a.get("subjects") or [] if isinstance(s, dict)])
            if not kind or copied(about) or not known.mark(kind, "datacite", str(a.get("doi")), name, f"https://github.com/{repo}"):
                continue
            rights = next((str(r.get("rightsIdentifier") or "") for r in a.get("rightsList") or [] if isinstance(r, dict)), "")
            yield 0, (kind, "datacite", 0, tidy(name, 90), str(a["doi"]), repo.partition("/")[0], about, (f"https://doi.org/{a['doi']}", f"https://github.com/{repo}", tidy(rights, 40) or None, "free"))
        url = (data.get("links") or {}).get("next")
        if not url or not data.get("data"):
            break


class Copies:
    """The same text under many accounts is copying. Two of them stay, the best known, because those come first."""

    def __init__(self) -> None:
        self.seen: Counter[int] = Counter()

    def __call__(self, text: str) -> bool:
        code = hash(re.sub(r"\W+", " ", text.lower())[:120])
        self.seen[code] += 1
        return self.seen[code] > 2


def projects(known: Known) -> Iterator[tuple[float, Out]]:
    kept, every = Path("projects.jsonl.gz"), []
    if kept.exists():  # read a few days ago: there is no need to ask for all of it again
        with gzip.open(kept, "rt", encoding="utf-8") as lines:
            every = [json.loads(line) for line in lines]
    read = {r["word"] for r in every if "word" in r}
    if every and not read:  # the first build did not say which words it had read
        more = {w for some in ecosystem.MORE.values() for w in some.split()}
        read = {f"{kind}:{w}" for kind in ecosystem.MAKERS for _, w in ecosystem.places() if w not in more}
        every += [{"word": w} for w in sorted(read)]
    every += _projects(read)
    with gzip.open(kept, "wt", encoding="utf-8") as out:
        out.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in every)
    log("projects read", len(every))
    copied = Copies()
    for r in sorted((r for r in every if "word" not in r), key=lambda r: -max(r["count"], r.get("rank", 0))):
        if ecosystem.generated(str(r["publisher"] or ""), r["count"]) or copied(r["summary"]):
            continue
        if known.mark(r["kind"], r["source"], r["id"], r["name"], r["repo"]):
            yield max(r["count"], r.get("rank", 0)), row_of(r)


def row_of(r: dict) -> Out:
    return r["kind"], ecosystem.SOURCE, r["count"], r["name"], r["id"], r["publisher"] or "", tidy(r["summary"]), (r["site"], r["repo"], r["license"])


def lately(file: Path, known: Known) -> tuple[list[tuple[float, Out]], str]:
    """What the half-hourly runs found, and when the last of it was found."""
    out, last = [], ""
    if file.exists():
        with gzip.open(file, "rt", encoding="utf-8") as lines:
            for r in map(json.loads, lines):
                last = max(last, r["at"])
                if r["kind"] != "prompts" and r["source"] not in GONE and known.add(r):  # gather_prompts.py has just read all of those
                    out.append((r["count"], row_of(r) if r["source"] == ecosystem.SOURCE else (
                        r["kind"], archive.OWN, r["count"], r["name"], f"{r['source']}|{r['id']}", r["publisher"], r["summary"],
                        (r["site"], r["repo"], r["source"], r["id"], r["license"], r["pricing"]))))
    return out, last


def earlier(file: Path, known: Known) -> Iterator[tuple[float, Out]]:
    """What the last archive had from our own sources and no source names any more. It stays, so that older finds can still be searched."""
    if not file.exists():
        return
    last = archive.File(file)
    wanted = [archive.SOURCES.index(s) for s in (archive.OWN, ecosystem.SOURCE)]
    for first, end, kind in last.all_spans:
        words = last.words.get(kind, archive.VOCABULARY)
        for source, count, doc in last.db.execute("SELECT source, count, doc FROM entry WHERE id BETWEEN ? AND ? AND source IN (?, ?) ORDER BY id", (first, end, *wanted)):
            name, ref, publisher, summary, *more = (*archive.unpack(doc, words), *[""] * 6)
            mine = archive.SOURCES[source] == archive.OWN
            size = 6 if mine else 3
            more = [x or None for x in more[:size]]
            where, key = (more[2] or "", more[3] or "") if mine else (ecosystem.SOURCE, ref)
            if where in GONE or (where == "docker-hub" and not image_belongs(name, summary)) or (not mine and ecosystem.generated(publisher, count)):
                continue
            if known.mark(kind, where, key, name, more[1]):
                yield count, (kind, archive.SOURCES[source], count, name, ref, publisher, summary, tuple(more))


def remember(known: Known, row: Out) -> None:
    kind, source, _, name, ref, _, _, more = row
    repo = "/".join(ref.split("/")[:2]) if source in ("gitskills", "skills-2m", "skills-sh") else more[0] if source == "mcptoplist" else (more[0] or ref.partition("#")[0]) if source == "plugins-atlas" else repository(more[1]) if source in ("hostedmcp", "pluginindex") else ""
    known.mark(kind, "mcp-registry" if source == "mcptoplist" else source, ref, name, f"https://github.com/{repo}" if repo else None)


NAMELESS = ("flux-prompts", "portrait-prompts", "coding-prompts")  # large, and without authors or titles


def prompts(file: Path) -> Iterator[tuple[float, Out]]:
    """What gather_prompts.py read: one of each collection in turn, and the three large ones without names after all others."""
    if not file.exists():
        return
    place: Counter[str] = Counter()
    with gzip.open(file, "rt", encoding="utf-8") as lines:
        for x in map(json.loads, lines):
            place[x["book"]] += 1
            yield -place[x["book"]] - 10**6 * (x["book"] in NAMELESS), ("prompts", x["book"], 0, x["name"], x["id"], x["by"], archive.tidy(x["about"]), (x["site"], None, BOOKS[x["book"]][2], "free", x["text"]))


def main(export: Path, target: Path) -> None:
    known = Known()
    mine = own(export, known)
    log("own", len(mine))
    begun = datetime.now(UTC).isoformat(timespec="seconds")
    found: defaultdict[str, list[tuple[float, Out]]] = defaultdict(list)
    late, folded = lately(export.with_name("fresh.jsonl.gz"), known)
    mine += [row for _, row in late if row[1] == archive.OWN]
    for rank, row in late:
        if row[1] != archive.OWN:
            found[row[0]].append((rank, row))
    log("found lately", len(late), folded)
    found["prompts"] += prompts(export.with_name("prompts.jsonl.gz"))
    log("prompts", len(found["prompts"]))
    aside, missing = ThreadPoolExecutor(4), set()
    RUNNING.update({work.__name__: aside.submit(work) for work in (ask_github, ask_elsewhere, ask_shops, ask_clouds)})
    for part in (hosted, plugin_index, servers, answering, hub, plugins, lists, projects, github, newer, packages, tanod, verified, graded, phrased, blocks, elsewhere, shops, screens, software, pi, directories, companies, intelloro, buzz, offers, more_offers, rented, small_clouds, machines, hosting, papers, articles, reviewed, venues, skills):
        n = 0
        for rank, row in part(known):
            if row[1] not in archive.SOURCES:  # one that is not entered yet must not cost the whole build
                missing.add(row[1])
                continue
            found[row[0]].append((rank, row))
            if part not in (lists, projects, github, newer, packages, tanod, verified, graded, phrased, blocks, elsewhere, shops, screens, software, answering):
                remember(known, row)
            n += 1
        log(part.__name__, n)
    stays = list(earlier(export.with_name("previous.db"), known))
    for rank, row in stays:  # our own lie together at the beginning of each kind
        if row[1] == archive.OWN:
            mine.append(row)
        else:
            found[row[0]].append((rank, row))
    log("kept from the last archive", len(stays))
    if missing:
        log("NOT TAKEN, because they are not in archive.SOURCES:", *sorted(missing))
    ours: defaultdict[str, list[Out]] = defaultdict(list)
    for row in mine:
        ours[row[0]].append(row)

    def ordered() -> Iterator[Out]:
        for kind in archive.KINDS:
            yield from ours[kind]  # exported best known first
            found[kind].sort(key=lambda x: -x[0])
            yield from (row for _, row in found.pop(kind, []))

    said = {"built": begun, "folded": folded}
    words = {kind: archive.vocabulary([*ours[kind], *(row for _, row in found[kind])]) for kind in archive.KINDS if ours[kind] or found[kind]}
    print(json.dumps(archive.write(target, ordered(), said, words=words), indent=1), target.stat().st_size // 10**6, "MB")
    target.with_name("known.bin.gz").write_bytes(gzip.compress(array("Q", sorted(known.marks)).tobytes(), 1))
    target.with_name("built.json").write_text(json.dumps(said), "utf-8")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
