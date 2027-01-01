"""The words by which the archive knows a topic of a section.

The database has sorted its entries into topics; the archive's millions only have their words. With these a topic goes on
in the archive instead of ending after the few entries of the database. "a b | c" finds what has both a and b, or c.
Endings do not matter ("test" also finds "testing"). A topic that words cannot decide ("Official", "Specialised") is not
here and keeps to the database.
"""

from __future__ import annotations

import re

WORDS: dict[str, dict[str, str]] = {
    "models": {
        "small-language-models": "small language model | slm", "vision-language-models": "image text to | vision language | vlm",
        "image-generation": "text to image | image generation | diffusion lora", "video-generation": "text to video | image to video | video generation",
        "text-to-speech": "text to speech | tts", "speech-to-text": "automatic speech recognition | speech to text | asr | whisper",
        "audio-generation": "text to audio | music generation | audio generation", "multimodal": "multimodal | any to any | image text to text",
        "embedding": "sentence similarity | embedding | feature extraction", "reranking": "rerank | reranker | text ranking", "coding": "code | coder | coding",
        "reasoning": "reasoning | thinking", "mathematics": "math | mathematics", "ocr": "ocr", "document-understanding": "document question | document understanding | docvqa | layoutlm",
        "classification-and-extraction": "classification | token classification | ner", "translation": "translation | translate", "3d-generation": "text to 3d | image to 3d | 3d generation",
        "time-series-and-forecasting": "time series | forecasting",
    },
    "agents": {
        "autonomous": "autonomous | autonomously", "research": "research | researcher", "browser": "browser | chrome | playwright", "computer-use": "computer use | desktop control | gui agent",
        "personal-assistants": "personal assistant | personal agent", "business-automation": "business | sales | invoice | crm | marketing", "multi-agent-systems": "multi agent | multiagent | swarm | crew",
        "enterprise": "enterprise", "voice": "voice | speech | phone call", "customer-support": "customer support | customer service | helpdesk", "data-analysis": "data analysis | data analyst | analytics | sql",
        "devops": "devops | kubernetes | terraform | docker | deployment | sre", "security": "security | pentest | vulnerability", "communication": "email | slack | telegram | whatsapp | discord | messaging",
    },
    "browsers": {
        "browser-assistants": "browser assistant | browser extension | chrome extension", "autonomous-browser-agents": "browser agent | web agent", "automation-libraries": "playwright | puppeteer | selenium | automation library",
        "headless-environments": "headless", "browser-control-apis": "browser api | cdp | devtools", "remote-browsers": "remote browser | cloud browser", "testing-agents": "test | e2e", "scraping-agents": "scrape | scraper | crawler | crawl",
    },
    "mcp-servers": {
        "databases": "database | sql | postgres | mysql | sqlite | mongodb | redis", "file-system": "filesystem | file system | files", "browser": "browser | playwright | puppeteer | chrome", "search": "search",
        "developer-tools": "git | github | gitlab | developer | debug | ide", "cloud-services": "aws | azure | gcp | cloudflare | kubernetes | cloud", "communication": "email | gmail | slack | telegram | whatsapp | discord | messaging",
        "productivity": "calendar | notion | todo | notes | productivity | jira", "ai-models": "openai | llm | gemini | claude model | image generation", "enterprise": "enterprise | salesforce | sap", "security": "security | vulnerability | audit",
        "self-hosted": "self hosted | selfhosted",
    },
    "tools": {
        "web-search": "web search | search engine", "web-scraping": "scrape | scraper | scraping | crawler", "code-execution": "code execution | code interpreter | run code", "ocr": "ocr", "pdf-processing": "pdf",
        "document-extraction": "document extract | document parse | document parser", "speech-to-text": "speech to text | transcription | transcribe | whisper", "text-to-speech": "text to speech | tts",
        "image-generation": "image generator | image generation | text to image", "video-generation": "video generator | video generation | text to video", "audio-processing": "audio", "translation": "translate | translation | translator",
        "data-analysis": "data analysis | analytics", "integrations": "integration | connector", "computer-use": "computer use | desktop automation", "ai-security": "security | guardrail | jailbreak",
    },
    "skills": {
        "coding": "code | coding | refactor | programming", "research": "research", "browser": "browser | playwright", "file-processing": "file | csv | excel | pdf", "document-generation": "document | docx | pptx | report",
        "data-analysis": "data analysis | analytics | sql", "security": "security | vulnerability", "devops": "devops | kubernetes | terraform | docker | deploy", "testing": "test", "automation": "automation | automate",
        "productivity": "productivity | calendar | notion | todo", "communication": "email | slack | telegram | message | messaging", "api-integration": "api integration | rest api | api client",
    },
    "workflows": {
        "multi-agent": "multi agent | multiagent", "research": "research", "rag": "rag | retrieval", "coding": "code | github | coding", "business-automation": "business | sales | crm | invoice | lead", "data-processing": "data | etl | spreadsheet | sheets",
        "customer-support": "customer support | support ticket | helpdesk", "document-processing": "document | pdf | docs", "browser-automation": "browser | scrape", "content-generation": "content | blog | social media | video",
        "devops": "devops | deploy | monitoring", "scheduled": "schedule | daily | weekly | cron", "event-driven": "webhook | trigger | event driven",
    },
    "coding-agents": {
        "ai-ides": "ide | vscode | editor", "terminal-agents": "terminal | cli | tui", "cloud-agents": "cloud", "repository-level-agents": "repository | repo | codebase", "code-review": "code review | reviewer", "debugging": "debug | debugger", "testing": "test",
        "code-generation": "code generation | generate code | codegen",
    },
    "frameworks": {
        "multi-agent": "multi agent | multiagent | swarm", "tool-calling": "tool call | function call | tool use", "planning": "planning | planner", "memory": "memory", "browser-agent": "browser", "conversational": "chatbot | conversation | conversational", "enterprise": "enterprise",
    },
    "sdks": {"python": "python", "typescript-javascript": "typescript | javascript | nodejs | npm", "java": "java | kotlin | spring", "go": "golang", "rust": "rust"},
    "orchestration": {
        "multi-agent-orchestration": "multi agent | multiagent | swarm", "task-scheduling": "schedule | scheduler | queue", "workflow-execution": "workflow", "distributed-agents": "distributed", "event-driven": "event driven | events",
        "human-in-the-loop": "human loop | human approval | approval", "agent-protocols": "protocol | a2a | acp",
    },
    "low-code": {"visual-agent-builders": "visual agent | agent builder", "workflow-builders": "workflow", "app-builders": "app builder", "rag-builders": "rag | knowledge base", "chatbot-builders": "chatbot", "enterprise-automation": "enterprise | automation"},
    "integrations": {
        "api-integration": "api", "automation": "automation | automate", "enterprise-connectors": "enterprise | salesforce | sap | erp", "databases": "database | sql | postgres | mysql | mongodb", "cloud": "aws | azure | gcp | cloud",
        "communication": "email | slack | telegram | whatsapp | discord | messaging",
    },
    "tooling": {
        "datasets-processing": "dataset", "experiment-tracking": "experiment track | experiment tracking | mlflow | wandb", "training": "training | trainer", "fine-tuning": "fine tuning | finetune | finetuning | lora", "conversion": "convert | converter | conversion | onnx",
        "quantization": "quantization | quantize | gguf", "inference-optimization": "inference optimization | inference faster | speculative decoding", "deployment": "deploy | deployment | serving", "testing-and-debugging": "test | debug",
    },
    "plugins": {"ide-plugins": "vscode | jetbrains | ide | neovim | editor", "browser-extensions": "browser extension | chrome extension | firefox"},
    "skill-packaging": {"package-managers": "package manager | npm", "registries": "registry | marketplace", "installers": "install | installer", "validation": "validate | validator | lint", "security-scanning": "security | scanner"},
    "harness": {"sandboxing": "sandbox", "permission-systems": "permission | policy", "runtimes": "runtime", "context-management": "context", "evaluation-harnesses": "evaluation | benchmark", "computer-use-infrastructure": "computer use | desktop", "human-approval": "approval | human loop"},
    "local-inference": {
        "local-runtimes": "local runtime | ollama | run locally", "inference-engines": "inference engine | vllm", "model-servers": "model server | serving | server", "cpu-inference": "cpu", "gpu-inference": "gpu | cuda", "edge-inference": "edge | mobile | raspberry",
        "distributed-inference": "distributed | cluster",
    },
    "datasets": {"training": "training | instruction | sft", "evaluation": "benchmark | evaluation", "multimodal": "multimodal", "speech": "speech | audio | asr", "vision": "image | vision", "code": "code | programming"},
    "vector-databases": {"embedded": "embedded | sqlite", "managed": "managed | cloud", "postgres-extensions": "postgres | pgvector | postgresql"},
    "rag": {"frameworks": "framework", "document-loaders": "document loader | loader | parser", "chunking": "chunk | splitter", "embedding-pipelines": "embedding", "rerankers": "rerank | reranker", "evaluation": "evaluation | evaluate"},
    "evaluation": {"model-benchmarks": "benchmark | leaderboard", "agent-evaluations": "agent", "coding-benchmarks": "code benchmark | coding | swe bench", "reasoning": "reasoning", "hallucination": "hallucination", "frameworks": "framework"},
    "observability": {"tracing": "trace | opentelemetry", "logging": "log | logger", "cost-tracking": "cost | usage | spend", "production-evaluation": "evaluation | monitoring"},
    "security": {"prompt-injection": "prompt injection | jailbreak", "guardrails": "guardrail", "red-teaming": "red team | red teaming | pentest | adversarial", "policy-enforcement": "policy | governance | compliance", "model-security": "model security | model scan | backdoor"},
    "ui": {"chat-ui": "chat | chatbot", "generative-ui": "generative ui", "streaming": "stream", "templates": "template | starter | boilerplate"},
    "memory": {"short-term": "short term | session", "long-term": "long term | persistent", "vector": "vector | embedding", "graph": "graph", "shared": "shared | team"},
    "voice": {
        "speech-recognition": "speech recognition | asr | whisper | transcribe | transcription", "speech-synthesis": "speech synthesis | tts | text to speech", "voice-cloning": "voice clone | voice cloning | voice conversion | rvc",
        "real-time-voice": "real time | realtime | streaming", "diarization": "diarization | speaker",
    },
    "prompts": {t: f"{t}prompt" for t in ("image", "video", "music", "3d", "coding", "design", "writing", "work", "chat")},
}
# The kinds of agents in the filters are the same as some of the topics.
AGENT_TYPES = {"research": "research", "browser": "browser", "computer-use": "computer-use", "assistant": "personal-assistants", "multi-agent": "multi-agent-systems", "voice": "voice",
               "support": "customer-support", "data": "data-analysis", "devops": "devops", "security": "security"}


def _expression(words: str) -> str:
    """ "a b | c" in the language of the word index."""
    return " OR ".join("(" + " AND ".join(f'"{w}"' for w in re.findall(r"\w+", one)) + ")" for one in words.split("|"))


def asked_for(category: str | None, subcategory: str | None, filters: dict[str, list[str]]) -> str | None:
    """What to look for in the archive for a topic or a kind of agent; None when words cannot tell."""
    here = WORDS.get(category or "", {})
    wanted = {k: v for k, v in filters.items() if v}
    if wanted:
        if category != "agents" or subcategory or set(wanted) != {"agent_type"} or not all(v in AGENT_TYPES for v in wanted["agent_type"]):
            return None
        return " OR ".join(_expression(here[AGENT_TYPES[v]]) for v in wanted["agent_type"])
    return _expression(here[subcategory]) if subcategory in here else None
