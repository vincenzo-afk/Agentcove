"""Projects and packages for the smaller categories, from ecosyste.ms (open data, CC BY-SA 4.0).

It indexes repositories on GitHub, GitLab, Codeberg and others by topic, and packages of PyPI, npm, crates.io, Go, Maven,
NuGet, CRAN, Julia and dozens more by keyword. Both are asked for the words the live sources use already. An entry gets one
category: the first in ``ORDER`` whose words it has, narrow ones before broad ones.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from typing import Any
from urllib.parse import quote

from app.catalogue import facts, live, live_registries
from app.catalogue.live_more import _ADULT, about_ai

SOURCE = "ecosystems"
REPOSITORIES = "https://repos.ecosyste.ms/api/v1/topics/"
PACKAGES = "https://packages.ecosyste.ms/api/v1/keywords/"
PER_PAGE = 100
Row = dict[str, Any]

ORDER = ("skill-packaging", "memory", "vector-databases", "observability", "security", "browsers", "ui", "voice", "evaluation", "compute",
         "research", "low-code", "harness", "orchestration", "local-inference", "providers", "integrations", "rag", "frameworks", "sdks", "tooling",
         "coding-agents")
# What these are about counts as AI by itself; anywhere else an entry has to say that it is.
OF_ITSELF = {"vector-databases", "voice"}
# Words too broad for whole pages of results that belong here, or another category's own.
BROAD = {"agent-skills", "claude-skills", "claude-code", "sandbox", "vector", "chat", "speech", "modal", "skills", "skill", "pii", "tts", "asr", "no-code", "agents",
         "llm", "openai", "chatgpt", "machine-learning", "chatbot", "streamlit", "gemini", "codex", "playwright", "llama", "anthropic", "ai-agent",
         "ai-agents", "transformers", "mcp"}
_MODELS = {"huggingface", "docker"}  # models and images, which have places of their own
# Topics that only this source is asked for.
MORE = {
    "low-code": "no-code-ai ai-workflow ai-automation visual-programming llm-app app-builder agent-builder text-to-sql comfyui "
        "nocode no-code-platform low-code-platform visual-workflow flow-based-programming node-editor chatbot-builder bot-builder internal-tools appsmith "
        "budibase nocobase dify-plugin coze botpress typebot lovable bolt-new zapier make-com activepieces power-automate power-platform node-red "
        "comfyui-nodes comfyui-custom-nodes",
    "sdks": "openai-sdk anthropic-sdk mistral-api chatgpt-api claude-api llm-sdk ollama-api huggingface-api openai-compatible function-calling "
        "tool-calling structured-output replicate-api mistralai cohere",
    "browsers": "ai-scraper browser-mcp chrome-devtools-mcp ai-web-scraper browser-agents web-agents computer-use-agent browserbase firecrawl "
        "crawl4ai desktop-automation puppeteer selenium headless-browser web-scraping webscraping rpa gui-automation ui-automation chrome-automation "
        "web-crawler",
    "harness": "agent-infrastructure ralph-loop claude-code-hooks claude-hooks microvm firecracker e2b agentic-coding agent-tools subagents "
        "ai-harness code-execution agentic-loop worktree git-worktree tmux claude-code-hook spec-driven-development autonomous-coding swe-agent gvisor webcontainers",
    "orchestration": "agent-coordination agent-collaboration agent-workflow agent-protocol multiagent multi-agent-system crewai autogen "
        "swarm-intelligence llm-agents crewai-tools agent-teams workflow-orchestration ai-orchestrator agent-orchestrator multi-agents agent-network",
    "ui": "ai-ui chat-application llm-chat ai-chatbot chat-widget webui chatui chatgpt-app ollama-ui stable-diffusion-webui gradio-interface sillytavern",
    "skill-packaging": "cursorrules slash-commands claude-code-commands custom-instructions copilot-instructions prompt-library prompt-templates system-prompt "
        "system-prompts windsurf-rules",
    "memory": "ai-agent-memory context-management context-window agent-context knowledge-graphs temporal-knowledge-graph second-brain "
        "personal-knowledge-management session-memory claude-memory semantic-memory",
    "observability": "llm-ops token-tracking claude-usage prompt-engineering-tool ai-cost opentelemetry cost-tracking "
        "usage-tracker drift-detection data-drift ml-monitoring llm-analytics claude-code-usage ccusage",
    "security": "llm-jailbreak ai-red-team red-teaming adversarial-machine-learning model-security agent-guardrails deepfake-detection ai-detection "
        "privacy-preserving-machine-learning",
    "evaluation": "llm-benchmarking agent-benchmark llm-as-a-judge llm-judge humaneval ai-testing",
    "compute": "gpu-cloud cluster-management slurm nvidia-docker tensorrt gpu-acceleration gpu-programming fpga hpc nvidia-smi model-parallelism "
        "skypilot triton ray opencl",
    "research": "paper-list emnlp acl2024 iclr2025 neurips-2024 icml-2024 aaai literature-search systematic-review",
    "providers": "free-llm free-llm-api bedrock vertex-ai amazon-bedrock groq-api together-ai litellm-proxy openrouter-api new-api "
        "claude-proxy gemini-proxy qwen-api aws-bedrock free-gpt free-chatgpt gpt4free",
    "integrations": "homeassistant home-assistant-integration wechat-bot whatsapp-chatbot whatsapp-bot telegram-bot discord-bot slack-bot raycast-extension "
        "alfred-workflow zotero-plugin",
    "vector-databases": "ann-search vector-index vectordb opensearch vespa sqlite-vec",
    "frameworks": "agent-sdk openai-agents langchain4j spring-ai langchain-python langchain-js agno google-adk ai-framework strands-agents "
        "agents-sdk openai-agents-sdk",
    "voice": "tts-engine asr-model voicebot voice-chat voice-recognition kokoro piper-tts vosk coqui-tts livekit audio-generation "
        "speaker-recognition speaker-verification voice-activity-detection",
    "local-inference": "llm-local local-llms offline-ai private-ai jetson jetson-nano localai ollama-python llm-server openvino tflite webllm inference-engine",
    "rag": "rag-pipeline rag-system knowledge-base question-answering document-ai information-retrieval pdf-chat graph-rag chunking text-splitter",
    "tooling": "finetuning-llms fine-tuning-llm model-compression knowledge-distillation automl hyperparameter-optimization experiment-tracking "
        "feature-store data-annotation dvc model-registry unsloth",
    "coding-agents": "ai-code-assistant code-generation ai-code-generation ai-developer-tools claude-code-cli ai-programming code-assistant copilot-chat "
        "ai-ide",
}
# What projects of the smaller categories say they are. Half of the repositories that say it have no topic, so no list by topic has them.
# GitHub's own search is asked for these, the smallest category first.
PHRASES = {
    "low-code": "no-code ai|low-code ai|no-code agent|visual agent builder|ai workflow builder|ai app builder|agent builder|chatbot builder|n8n nodes|n8n ai|dify plugin|"
        "comfyui custom nodes|comfyui nodes|flowise|langflow|text to app|ai website builder|drag and drop ai|visual llm|"
        "prompt to app|ai agent studio|node-based ai|no-code chatbot|n8n community node|ai form builder|visual ai|coze"
        "|ai chatbot platform|workflow automation ai|n8n template|n8n mcp|ai landing page|screenshot to code|figma to code"
        "|comfyui extension|ai agent platform|build chatbots|custom gpt|gradio app|streamlit ai"
        "|n8n automation|n8n self-hosted|n8n workflow templates|make.com ai|zapier ai|dify workflow|dify apps|coze plugin|no-code automation"
        "|no-code app builder|low-code platform ai|ai spreadsheet|ai website generator|ai app generator|lovable app|bolt.new|v0 app|ai form"
        "|ai dashboard builder|chatflow|visual workflow builder|workflow editor ai|node editor llm|botpress|typebot|rasa chatbot|voiceflow"
        "|power automate ai|copilot studio|appsmith|budibase|node-red ai|activepieces|langflow component|flowise chatflow|comfyui workflows"
        "|comfyui node pack|streamlit chatbot|gradio demo|ai no code|vibe coding platform|prompt to website|text to website|ai internal tools"
        ""
        "|ai workflow automation|workflow builder for ai|drag-and-drop workflow|agent workflow builder|visual programming ai|ai agent builder"
        "|no-code llm|low-code llm|no-code machine learning|low-code machine learning|ai slide generator|ai presentation generator|ai game maker"
        "|website builder ai|ai cms|natural language to sql|text-to-sql|text2sql|chat with database|ai bi|ai chatbot builder|ai automation platform"
        "|automation workflows n8n|n8n integration|n8n ai agent|n8n node for|dify extension|comfyui plugin|comfyui wrapper|comfyui api"
        "|gradio interface|streamlit app llm|rpa ai|replit agent|base44",
    "harness": "agent harness|coding agent harness|agent loop|ralph loop|agent sandbox|sandbox for ai agents|code execution sandbox|agent runtime|claude code hooks|"
        "autonomous coding|spec-driven development|agent worktrees|parallel agents|llm harness|agent scaffold|context engineering|"
        "agentic coding|codex cli|claude code wrapper|sandboxed agents|agent cli|microvm|autonomous agent loop|coding agent orchestrator"
        "|agent os|agent environment|agent daemon|coding agents in|run claude code|claude code in docker|claude code container"
        "|codex harness|coding agent cli|terminal agent|ai coding workflow|agent workspace|agent skills framework|tmux agents"
        "|agent supervisor|agent kanban|remote claude code|claude code remote|claude code web|agent runner|headless claude"
        "|background agents|agent control plane"
        "|agent harness engineering|harness engineering|deepseek harness|dsh plugin|claude code setup|claude code config|claude code template"
        "|claude code framework|claude code plugin framework|claude agent sdk|codex config|codex plugin|opencode plugin|opencode agent"
        "|pi agent extension|hermes agent plugin|openclaw plugin|agents.md|agent guardrails hooks|agent permission|agent approval"
        "|human in the loop agent|agent verification loop|agent self-improvement|agent task runner|agent job queue|long-running agents|agent cron"
        "|agent session manager|coding agent sandbox|devcontainer claude|docker sandbox agent|firecracker sandbox|wasm sandbox ai"
        "|code interpreter|python sandbox llm|remote coding agent|mobile coding agent|agent terminal multiplexer|git worktree agents|agent ide"
        "",
    "browsers": "browser agent|browser automation agent|ai browser automation|browser use|browser mcp|computer use agent|computer-use|web agent|ai web scraper|llm scraper|"
        "ai scraper|playwright ai|playwright agent|gui agent|desktop agent|ai crawler|headless browser for ai|"
        "stagehand|puppeteer ai|web automation llm|android agent|mobile agent|web browsing agent|ai browser extension|screen agent"
        "|browser extension ai|ai web automation|web scraping ai|cdp browser|browser control|chrome devtools mcp|playwright mcp"
        "|selenium ai|ai form filler|website to markdown|web page to markdown|browser skill|browser copilot|ai sidebar"
        "|summarize web pages"
        "|browser automation mcp|browser automation llm|web agent benchmark|ai browser|agentic browser|chrome extension ai agent"
        "|chrome extension llm|firefox extension ai|webmcp|browser-use agent|playwright skill|puppeteer mcp|selenium mcp|web scraper mcp|crawl4ai"
        "|firecrawl|web crawler llm|scraping agent|html to markdown llm|page to markdown|computer use mcp|desktop automation ai"
        "|windows automation mcp|macos automation mcp|gui automation|ui automation agent|android automation ai|ios automation agent|phone agent"
        "|adb mcp|screenshot agent|captcha ai|web navigation agent|browser session agent|cloud browser|browser sandbox|userscript ai"
        "|web clipper ai|tab manager ai|ai page summarizer"
        ""
        "|web automation agent|browser automation tool|browser automation framework|playwright automation|puppeteer automation|selenium automation"
        "|playwright scraper|stealth browser|undetected browser|anti-detect browser|browser automation python|browser testing ai|ai test automation"
        "|ai e2e testing|self-healing tests|web scraper llm|scraper api|scrape websites ai|structured data extraction web|url to markdown"
        "|web content extraction|readability markdown|chrome extension chatgpt|chrome extension gemini|chrome extension claude|chrome extension ai"
        "|edge extension ai|ai reading assistant|youtube summarizer|ai translate extension|browser extension llm|browser extension mcp|chrome mcp"
        "|control chrome|browser tools for agents|browser cli agent|agent browser|remote browser|ai search extension|ai bookmark",
    "compute": "gpu cluster|gpu cloud|gpu scheduler|gpu sharing|serverless gpu|distributed training|llm training cluster|gpu monitoring|model parallelism|"
        "gpu kernels|cuda kernels|ai infrastructure|gpu orchestration|kubernetes gpu|ai accelerator|deep learning cluster|"
        "multi-gpu|gpu passthrough|slurm gpu|gpu benchmark|gpu utilization|model serving kubernetes|gpu operator|gpu rental"
        "|cuda library|gpu server|gpu programming|gpu accelerated|llm inference server|inference server|ray cluster|gpu container"
        "|nvidia gpu|rocm|vulkan compute|tensor compiler|npu|gpu exporter|vram calculator|gpu fan control|triton inference"
        "|distributed inference|gpu memory|fpga accelerator|llm deployment|ai cluster|gpu pool|training infrastructure"
        "|cuda toolkit|gpu virtualization|vgpu|gpu metrics|gpu power|gpu temperature|gpu overclocking llm|gpu inference server"
        "|gpu kubernetes operator|nccl|rdma training|fsdp training|deepspeed training|megatron|elastic training|mlir compiler|openxla"
        "|onnx runtime gpu|webgpu compute|metal compute|sycl|gpu kernel optimization|llm serving|vllm deployment|sglang|kserve|runpod|vast.ai"
        "|modal gpu|skypilot|slurm cluster|jupyter gpu|gpu dashboard|gpu queue|job scheduler gpu|ai workstation|multi-node training|tpu"
        "|ascend npu|jetson orin|neural processing unit|ai chip|inference accelerator|gpu cost|spot gpu|dgx spark|gpu cluster management"
        "|apple silicon gpu"
        ""
        "|gpu acceleration|cuda implementation|cuda python|gpu computing|parallel training|distributed deep learning|data parallel training"
        "|pipeline parallelism|tensor parallel|mixed precision training|gpu allocation|gpu resource management|gpu node|gpu provisioning|gpu instances"
        "|gpu marketplace|decentralized compute ai|gpu stress test|gpu docker|nvidia container|cuda docker|gpu setup script|gpu drivers deep learning"
        "|nvidia driver|amd gpu|intel gpu|intel arc|opencl|cuda gpu|hpc ai|hpc machine learning|deep learning compiler|ai compiler"
        "|neural network accelerator|ai inference chip|systolic array|risc-v ai|llm on kubernetes|kubernetes ai|kubernetes machine learning"
        "|inference autoscaling|disaggregated inference|kv cache|model serving|gpu memory calculator|homelab ai|ai homelab",
    "observability": "llm observability|agent observability|llm monitoring|ai observability|agent monitoring|llm tracing|agent tracing|token usage tracker|claude code usage|"
        "llm cost|ai cost tracking|llm analytics|model drift|ml monitoring|agent dashboard|agent telemetry|"
        "langfuse|opentelemetry llm|claude usage|codex usage|ai usage tracker|llm logging|agent replay|llm telemetry"
        "|token counter|token usage|codex monitor|claude code monitor|claude code dashboard|claude code statusline"
        "|statusline for claude|llm dashboard|ai agent logs|session viewer|claude code sessions|agent traces|prompt logging"
        "|llm metrics|model monitoring|rate limit monitor|agent debugger|openinference"
        "|claude code cost|claude code analytics|claude code usage monitor|codex usage tracker|cursor usage|copilot usage|token monitor"
        "|token budget|token meter|ai spending|llm budget|llm cost tracker|openai usage|openai cost|llm trace viewer|agent trace viewer"
        "|agent logs|agent activity|agent audit log|agent analytics|mcp observability|mcp inspector|mcp logging|otel agent|opentelemetry ai"
        "|prometheus llm|grafana llm|grafana ai|ai log analysis|log analysis llm|anomaly detection logs|root cause analysis llm|aiops"
        "|incident agent|sre agent|transcript viewer|session replay agent|claude code logs|menu bar usage|quota monitor ai|model drift detection"
        "|data drift monitoring"
        ""
        "|agent monitor|agent status|claude code status|claude code hud|claude code notifications|claude code history|codex sessions|codex status line"
        "|ai usage dashboard|ai usage monitor|llm usage|llm usage tracking|token tracking|token cost|token cost calculator|llm pricing"
        "|ai token counter|api cost tracker|ai quota|usage limits claude|claude quota|copilot metrics|cursor analytics|gemini usage|openrouter usage"
        "|llm proxy logging|llm request log|agent event log|agent timeline|trace ai agents|debug ai agents|langsmith|phoenix tracing|mlflow tracing"
        "|monitoring machine learning models|model performance monitoring|ml model monitoring|log analyzer ai|ai log analyzer|ai incident response"
        "|kubernetes troubleshooting ai|k8s ai agent|ai sre|ai monitoring",
    "ui": "chat ui|llm ui|ai chat interface|chatgpt clone|chatgpt ui|ollama ui|ollama web|generative ui|ai chat app|chat interface for|webui for|llm frontend|ai chat widget|"
        "agent ui",
    "memory": "agent memory|memory for ai agents|llm memory|long-term memory|persistent memory|memory layer|memory mcp|ai second brain|context management|"
        "knowledge graph memory|claude memory|semantic memory|memory server|"
        "session memory|vector memory|ai memory|remember across sessions|agent recall|obsidian memory"
        "|context window|context compression|token compression|knowledge base for ai|ai knowledge base|codebase memory"
        "|project memory|context layer|context engine|memory bank|conversation memory|episodic memory|memory plugin|context mcp"
        "|knowledge graph mcp|ai notes"
        "|memory for claude code|memory for codex|memory for llm agents|memory system for ai|ai agent context|agent context|context manager llm"
        "|context optimization|context pruning|context window management|long context memory|local memory mcp|shared memory agents|memory graph"
        "|temporal knowledge graph|personal knowledge base ai|pkm ai|zettelkasten ai|notes mcp|obsidian mcp|obsidian claude|notion mcp memory"
        "|memory benchmark|memory retrieval agent|agent knowledge base|code knowledge graph|repository context llm|codebase context"
        "|codebase index mcp|llm wiki|ai wiki|decision log agents|handoff between sessions|chat history search|conversation history ai"
        "|user memory llm|memory compaction|sqlite memory|markdown memory"
        ""
        "|memory for agents|memory for ai|memory for claude|memory for llms|ai agent memory|persistent context|cross-session memory|memory store ai"
        "|hierarchical memory|graph memory|memory management llm|long term memory llm|local-first memory|memory engine|memory framework|memory api"
        "|memory os|memory skill|knowledge graph llm|knowledge graph for ai|knowledge graph rag|second brain|ai note taking|personal knowledge graph"
        "|personal ai memory|digital brain|ai journal|obsidian plugin ai|obsidian llm|claude obsidian|chat history export|export chatgpt conversations"
        "|claude conversations|context compaction|context compressor|reduce tokens|save tokens|token optimization|token saver|context retrieval"
        "|context server|context for coding agents|repo map|code graph mcp|codebase knowledge graph|code indexing",
    "orchestration": "agent orchestration|multi-agent orchestration|multi-agent system|multi-agent framework|agent swarm|agent orchestrator|ai orchestrator|agent team|"
        "agent coordination|crewai agents|langgraph agents|agent workflow|agent mesh"
        "|agents collaborate|agent collaboration|agent fleet|agent council|llm council|agent to agent|a2a protocol|agent hierarchy"
        "|ai agents team|agent pipeline|agent delegation|subagent orchestration|agent dispatcher|multi-model orchestration"
        "|multi-agent collaboration|multi-agent workflow|multi-agent platform|multi-agent simulation|multi-agent debate|multi-agent coding"
        "|multi-agent reinforcement learning llm|multi agent llm|agent coordination protocol|agent communication|agent message bus"
        "|agent chat room|agent marketplace|agent registry|agent gateway|agent router|agent planner|task decomposition agent|supervisor agent"
        "|manager agent|hierarchical agents|swarm of agents|swarm intelligence llm|crewai|autogen agents|langgraph multi-agent|a2a server"
        "|a2a agent|agent interoperability|agent workforce|ai company agents|ai employees|virtual company agents|agent society|agent organization"
        "|parallel coding agents|temporal agents"
        ""
        "|agent orchestration platform|multi-agent|multi-agent ai|multi-agent systems|multi-agent orchestrator|orchestrate agents"
        "|orchestrates ai agents|agent swarms|claude code agents|claude code teams|codex subagents|team of ai agents|autonomous agents team"
        "|agent runtime orchestration|agent workflows|agent factory|ai software factory|ai dev team|agent negotiation|agent discovery|agent network",
    "integrations": "chatgpt bot|ai telegram bot|ai discord bot|ai slack bot|ai whatsapp bot|gpt telegram bot|claude telegram|claude slack|claude discord|home assistant ai|"
        "obsidian ai|notion ai|raycast ai|mcp client|openai integration|ai chrome extension|"
        "chatgpt telegram|llm discord|wechat ai|feishu ai|ai email assistant|google sheets ai|jira ai|vscode ai extension",
    "evaluation": "llm evaluation|agent evaluation|llm benchmark|agent benchmark|rag evaluation|llm as a judge|prompt testing|eval framework|ai evaluation|evals for|"
        "benchmark for agents|benchmarking llms|"
        "llm leaderboard|hallucination detection|prompt evaluation|swe-bench|model evaluation llm"
        "|benchmark for llm|llm testing|agent testing|ai testing framework|red teaming llm|evaluating agents|llm comparison"
        "|llm arena|coding benchmark|agent evals|eval harness|prompt regression|mcp testing|skill evaluation"
        "|llm eval|llm evals|eval suite|evaluation harness llm|llm judge|benchmark suite llm|benchmark dataset llm|reasoning benchmark"
        "|math benchmark llm|code generation benchmark|tool use benchmark|function calling benchmark|safety benchmark llm|multimodal benchmark"
        "|vlm benchmark|long context benchmark|agent leaderboard|model comparison ai|compare llms|compare ai models|prompt testing tool"
        "|prompt benchmark|prompt a/b testing|rag benchmark|ragas|deepeval|promptfoo|lm-eval|hallucination benchmark|factuality evaluation"
        "|bias evaluation llm|robustness evaluation llm|llm regression test|chatbot testing|voice agent testing|agent simulation testing"
        "|synthetic evaluation data|skill eval|mcp benchmark"
        "",
    "frameworks": "agent framework|ai agent framework|llm framework|agentic framework|framework for ai agents|framework for building agents|agent sdk|agent toolkit|"
        "build ai agents|llm library|agent library|agents in rust|agents in go"
        "|agents framework|agent development kit|agent starter|agent template|agents in typescript|agents in python|agents in java"
        "|llm orchestration|agent engine|ai sdk|agent boilerplate|llm toolkit"
        "|agentic ai framework|lightweight agent framework|minimal agent framework|multi-agent sdk|autonomous agent framework"
        "|agent runtime framework|agent orchestration framework|llm application framework|llm app framework|genai framework|agents in c#"
        "|agents in dotnet|agents in kotlin|agents in ruby|agents in php|agents in swift|agents in elixir|agents in c++|laravel ai agents"
        "|spring ai agent|langchain agent|langchain4j|langgraph template|langgraph agent|pydantic ai|pydantic-ai agent|openai agents sdk"
        "|google adk|semantic kernel agent|strands agents|mastra|vercel ai sdk|llamaindex agent|haystack pipeline|smolagents|agno agent"
        "|react agent from scratch|tool calling agent|mcp agent framework|type-safe agents|agent building blocks"
        ""
        "|ai agent sdk|agent framework in rust|agent framework in go|agent framework for python|agent framework for typescript|agent framework java"
        "|agent framework .net|open-source agent framework|simple agent framework|modular agent framework|production-ready agents"
        "|building llm applications|building llm apps|llm apps framework|llm agent framework|llm agents|llm abstraction|llm pipeline|llm chains"
        "|prompt orchestration|agentic workflows|agentic system|ai agent template|ai agent starter kit|ai agent boilerplate|agent starter kit"
        "|agent scaffolding|langgraph|langchain app|langchain tools|llamaindex|semantic kernel|autogen|crewai project|openai agents|google adk agents"
        "|microsoft agent framework|pydantic ai agents|dspy|vercel ai sdk agent|ai agents from scratch|build your own agent|function calling agent"
        "|cognitive architecture",
    "skill-packaging": "cursor rules|claude code commands|slash commands for|prompt library|system prompts|agent instructions|copilot instructions|skill manager|"
        "agents.md|claude.md|prompt templates|skills registry|"
        "cursorrules|ai rules|prompt collection|awesome prompts|subagents for|plugin marketplace|agent config"
        "|skills for claude|agent skills collection"
        "|skill marketplace|prompt engineering guide|claude code plugins|codex skills|skill pack|skill installer|prompt pack"
        "|ai coding rules|gemini cli extension|opencode plugin",
    "rag": "rag pipeline|rag system|rag chatbot|rag application|chat with pdf|chat with documents|document question answering|graph rag|agentic rag|rag api|hybrid search rag",
    "workflows": "ai workflow|agentic workflow|n8n workflow|n8n workflows|comfyui workflow|ai automation|llm workflow|ai pipeline",
    "tooling": "fine-tuning llm|llm fine-tuning|lora training|llm training|dataset generation llm|llm quantization|prompt management|mlops pipeline",
    "providers": "llm gateway|ai gateway|llm proxy|llm router|openai compatible|openai proxy|claude proxy|model router|free llm api",
    "security": "prompt injection|llm security|ai security|agent security|llm guardrails|ai red team|llm firewall|mcp security|jailbreak llm|agent permissions",
    "local-inference": "local llm|run llm locally|llama.cpp|ollama|mlx|llm inference engine|on-device ai|offline ai|local ai",
}
SEARCH = "https://api.github.com/search/repositories"


def phrases() -> Iterator[tuple[str, str]]:
    """(category, phrase), taking turns, so that every category gets something when time runs out."""
    lines = [[(c, p) for p in some.split("|")] for c, some in PHRASES.items()]
    for i in range(max(map(len, lines))):
        yield from (some[i] for some in lines if i < len(some))


def searched(x: Row, category: str) -> Row | None:
    """A repository the way GitHub itself describes it."""
    licence = x.get("license") if isinstance(x.get("license"), dict) else {}
    spdx = licence.get("spdx_id")
    row = repository({**x, "license": None if spdx == "NOASSERTION" else spdx}, category)
    return {**row, "source": "github-search", "id": row["id"].partition("/")[2]} if row else None


# Homework and copies: thousands of them, and nobody looks for one.
_EMPTY = re.compile(r"^(my |a |the )?(first|test|testing|demo|hello world|homework|assignment|practice|untitled|todo|tbd|coming soon|fork of|mirror of|"
                    r"created with|this is my|repository for my)\b", re.I)

# Accounts with a generated name (two random words and a number) copy popular AI projects, often to spread malware.
_GENERATED = re.compile(r"^[A-Za-z]{3,}-[a-z]{4,}\d{2,4}$")
# So do copies with a number behind the name of something known, by accounts nobody has heard of.
_NUMBERED = re.compile(r"-(?!(19|20)\d\d$)\d{3,4}$")
# Cheats for games and cracked programs often carry AI words, and malware.
_CHEAT = re.compile(r"\b(aim ?bots?|wall ?hacks?|undetect(ed|able)|cheats?|(mod|hack) menu|trainer 20\d\d|(external|game) trainer|spoofer|keygen|cracked|"
                    r"(free|license|activation) crack|(roblox|fivem|script) executor|auto ?farm|account generator)\b", re.I)


def generated(owner: str, stars: int) -> bool:
    return stars < 25 and bool(_GENERATED.match(owner))


def words(category: str) -> list[str]:
    """Every topic and package keyword we look for in this category anywhere else."""
    out: dict[str, None] = {}
    for table in (live.LOOKUPS, live_registries.LOOKUPS):
        for key in ("gh", "npm", "gl", "crates", "nuget", "packagist", "hex", "conda"):
            for word in table.get(category, {}).get(key, []):
                if re.fullmatch(r"[a-z0-9][a-z0-9.-]{2,40}", word) and word not in BROAD:
                    out[word] = None
    return list(dict.fromkeys([*out, *MORE.get(category, "").split()]))


def places() -> Iterator[tuple[str, str]]:
    """(category, word), every word once and with the narrowest category that has it."""
    seen: set[str] = set()
    for category in ORDER:
        for word in words(category):
            if word not in seen:
                seen.add(word)
                yield category, word


def address(kind: str, word: str, page: int, *, newest: bool = False) -> str:
    if kind == "packages":  # these come in an order of their own
        return f"{PACKAGES}{quote(word)}?per_page={PER_PAGE}&page={page}"
    return f"{REPOSITORIES}{quote(word)}?per_page={PER_PAGE}&page={page}&sort={'created_at' if newest else 'stargazers_count'}&order=desc"


def _belongs(category: str, name: str, text: str, tags: list[str]) -> bool:
    if len(text) < 20 or not re.search(r"\w{3}", text) or _EMPTY.search(text) or _ADULT.search(f"{name} {text} {' '.join(tags)}") \
            or _CHEAT.search(f"{name.replace('-', ' ')} {text}"):
        return False
    said = " ".join(t.replace("-", " ") for t in tags)
    return category in OF_ITSELF or about_ai(name, text) or bool(facts._AI.search(said))


def _short(text: Any, most: int = 200) -> str:
    line = re.sub(r"\s+", " ", re.sub(r"<[^>]{1,80}>|[\x00-\x1f]", " ", str(text or ""))).strip()
    return line if len(line) <= most else line[:most].rsplit(" ", 1)[0] + "…"


def repository(x: Row, category: str) -> Row | None:
    url, full = str(x.get("html_url") or ""), str(x.get("full_name") or "")
    text, tags = _short(x.get("description")), [str(t) for t in x.get("topics") or []]
    if x.get("fork") or x.get("archived") or x.get("private") or x.get("status") or "/" not in full or not url.startswith("https://"):
        return None
    owner, _, name = full.rpartition("/")
    stars = int(x.get("stargazers_count") or 0)
    if generated(owner, stars) or (stars < 3 and _NUMBERED.search(name)) or not _belongs(category, name, text, tags):
        return None
    host = re.sub(r"^www\.", "", url.split("/")[2]).split(".")[0]
    return {"kind": category, "source": SOURCE, "id": f"{host}/{full}", "name": name, "publisher": owner, "summary": text, "site": url, "repo": url,
            "license": x.get("license"), "pricing": "free" if x.get("license") else "unknown", "count": int(x.get("stargazers_count") or 0),
            "made": str(x.get("created_at") or "")[:19]}


def package(x: Row, category: str) -> Row | None:
    url, name, shop = str(x.get("registry_url") or ""), str(x.get("name") or ""), str(x.get("ecosystem") or "")
    text, tags = _short(x.get("description")), [str(t) for t in x.get("keywords_array") or []]
    if not name or not url.startswith("https://") or x.get("status") or shop in _MODELS or not _belongs(category, name, text, tags):
        return None
    repo = str(x.get("repository_url") or "")
    meta = x.get("repo_metadata") if isinstance(x.get("repo_metadata"), dict) else {}
    return {"kind": category, "source": SOURCE, "id": f"{shop}/{name}", "name": name, "publisher": meta.get("owner") or x.get("namespace") or shop, "summary": text,
            "site": url, "repo": repo if repo.startswith("https://") else None, "license": str(x.get("licenses") or "")[:40] or None,
            "pricing": "free", "count": 0, "rank": int(x.get("downloads") or 0) / 500, "made": str(x.get("created_at") or "")[:19]}


MAKERS = {"repositories": repository, "packages": package}


def read(kind: str, category: str, data: Any) -> tuple[list[Row], int]:
    """The entries of one answer that belong here, and how many it held."""
    found = data.get(kind) if isinstance(data, dict) else None
    found = found if isinstance(found, list) else []
    return [r for x in found if isinstance(x, dict) and (r := MAKERS[kind](x, category))], len(found)


# ------------------------------------------------------------ telling twins --
def marks(row: Row) -> set[str]:
    """What an entry can be known by. Two entries that share one of these are the same thing."""
    repo = re.sub(r"^https?://(www\.)?|\.git$|/$", "", str(row.get("repo") or "").lower())
    out = {f"i:{row['source']}|{row['id']}".lower()}
    if repo.count("/") == 2:
        # One repository often holds many skills or plugins, and then the name tells them apart.
        out.add(f"n:{repo}|{str(row['name']).lower()}" if row["kind"] in ("skills", "plugins") else f"r:{repo}")
    return out
