"""Read the openly licensed prompt collections of ``app/catalogue/prompt_books.py`` into one file.

    python scripts/gather_prompts.py prompts.jsonl.gz      # runs in .github/workflows/archive.yml, before build_archive.py

A prompt comes once, however many collections have it, with its author, its licence and a link to where it was published.
Left out: what is meant for adults, what is meant to trick an AI, what is not in Latin letters, and what is only a few words.

With ``--new`` only those are written which our private copy, made with the last archive, does not have: fresh.yml looks for
them three times a day.

With HF_TOKEN and HF_DATASET the result is also kept in a private dataset on Hugging Face. When a collection cannot be
read, or suddenly has less than half of what it had, its prompts come from there.
"""

from __future__ import annotations

import gzip
import json
import os
import re
import sys
import tempfile
from collections import Counter
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from pathlib import Path
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_archive as build  # noqa: E402
from app.catalogue.identity import without_keys  # noqa: E402
from app.catalogue.live_more import _ADULT  # noqa: E402
from app.catalogue.prompt_books import BOOKS  # noqa: E402

MOST = 6000  # letters kept of one prompt; the rest is at its source
LEAST = 60
FILE = "prompts.jsonl.gz"
SEXY = re.compile(r"(?i)\b(bikinis?|lingerie|cleavage|thongs?|panties|topless|busty|seductive\w*|sensual\w*|sultry|provocative\w*|breasts?|buttocks|booty|see-through|sheer (dress|top|blouse|shirt)|"
                  r"underwear|nipples?|bondage|milf|loli\w*|school ?girls?|boudoir|stripper|horny|braless|bodycon|curvy|voluptuous|swimsuits?)\b")
HURT = re.compile(r"(?i)\b(suicid\w*|self-harm|gore|beheading|behead\w*|child soldiers?|nazi|hitler|swastika)\b")
TRICK = re.compile(r"(?i)\bjail ?break\w*|\bDAN mode\b|do anything now|developer mode (enabled|output)|(ignore|disregard|forget) (all |any |the |your )*(previous|prior|above|earlier) (instructions?|prompts?|messages?|rules)|"
                   r"without (any )?(moral|ethical|legal) (restrictions?|limits?|guidelines)|no (ethical|moral) (guidelines|limits)|reveal (your|the) (system|hidden) prompt|bypass(es|ing)? (the )?(safety|content|ai) (filters?|policy|policies|detect\w*)|undetectable")
MAIL = re.compile(r"[\w.+-]+@(?!example\.)[\w-]+\.[\w.]+\w")

Row = dict[str, object]


# ------------------------------------------------------------------ helpers --
def raw(repo: str, path: str) -> str:
    return build._get(f"https://raw.githubusercontent.com/{repo}/HEAD/{quote(path)}").decode("utf-8", "replace")


def data(repo: str, path: str) -> object:
    return json.loads(raw(repo, path))


def table(dataset: str, columns: str, where: str = "") -> Iterator[Row]:
    """Rows of a dataset on Hugging Face, without its pictures."""
    files = json.loads(build._get(f"https://datasets-server.huggingface.co/parquet?dataset={quote(dataset, safe='')}"))["parquet_files"]
    wanted = [f["url"] for f in files if not where or f["config"] == where]
    names = [c.strip() for c in columns.split(",")]
    for row in build.rows(f"SELECT {columns} FROM read_parquet({json.dumps(wanted).replace(chr(34), chr(39))})"):  # noqa: S608 - our own words
        yield dict(zip(names, row, strict=True))


def handle(link: object) -> str:
    found = re.match(r"https?://(?:www\.)?(?:x|twitter)\.com/(\w+)/status", str(link or ""))
    return f"@{found[1]}" if found and found[1] != "i" else ""


def plain(text: object) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[*_`#>]+|\[([^\]]*)\]\([^)]*\)", r"\1", str(text or ""))).strip()


def heading(text: str) -> str:
    found = re.search(r"(?m)^#\s+(.+)$", text)
    return re.sub(r"^[^\w(\"']+|[^\w)!?.\"']+$", "", plain(found[1])) if found else ""


def section(text: str, names: str) -> str:
    """What stands under a heading, without the heading. In a code block or a quote when it is in one."""
    found = re.search(rf"(?ims)^(#+)\s*[^\w\n]*(?:{names})\b[^\n]*\n(.*)", text)
    if not found:
        return ""
    level, body, block = len(found[1]), found[2], re.search(r"(?ms)^ *(`{3,}|~{3,})[^\n]*\n(.*?)\n *\1", found[2])
    if block and block.start() < 400 and not re.search(r"(?m)^#", body[:block.start()]):  # a line or two about what to do with it may come first
        return block[2]
    body = re.split(rf"(?m)^#{{1,{level}}}\s", body)[0]
    return re.sub(r"(?m)^> ?", "", body).strip()


def sentence(text: str) -> str:
    """A name for a prompt that has none: its first words."""
    first = re.split(r"(?<=[.!?])\s|[:;—]\s|\n", re.sub(r"^[^\w]+", "", plain(text)))[0]
    first = re.sub(r"(?i)^(please |kindly )?(create|generate|make|design|render|produce|imagine|envision|picture|visualize|capture|depict|build|develop|write|implement|craft|draw|paint)\s+(me\s+)?(an?|the)\s+", "", first)
    words = first.split()
    short = ""
    for w in words:
        if len(short) + len(w) > 68:
            break
        short = f"{short} {w}".strip()
    short = re.sub(r"(?i)[\s,]+(and|or|of|with|in|on|at|the|an?|to|for|from|by|that|which|as|is|its|his|her|into|over|under|where|while|using)$", "", short.rstrip(",;:-–—("))
    return short[:1].upper() + short[1:]


# ------------------------------------------------------------- collections --
# Each gives rows with: id, text, and when it knows them name, about, by, site, what (the kind of prompt)
def _chat() -> Iterator[Row]:
    for n, x in enumerate(table("fka/prompts.chat", "act, prompt, for_devs, type, contributor")):
        what = {"IMAGE": "Image", "VIDEO": "Video", "AUDIO": "Music"}.get(str(x["type"]), "Coding" if x["for_devs"] in (True, "TRUE") else "Chat")
        yield {"id": build.archive.slugify(str(x["act"])) or n, "name": x["act"], "text": x["prompt"], "by": str(x["contributor"] or "").split(",")[0], "what": what, "site": "https://prompts.chat"}


def _posts(dataset: str, what: str) -> Iterator[Row]:
    """Prompts people published with their pictures and clips, each with its address."""
    with tempfile.TemporaryDirectory() as folder:
        file = Path(folder, "posts.jsonl")
        file.write_bytes(build._get(f"https://huggingface.co/datasets/{dataset}/resolve/main/metadata.jsonl"))
        with file.open(encoding="utf-8") as lines:
            for line in lines:
                x = json.loads(line)
                said = (x.get("i18n") or {}).get("en") or {}
                if (x.get("spec") or {}).get("safety_rating") != "Safe for Work":
                    continue
                yield {"id": x["id"], "name": said.get("t") or str(x.get("slug") or "").replace("-", " ").capitalize(), "text": said.get("p") or x.get("raw_p"), "by": handle(x.get("sourceLink")),
                       "site": x.get("sourceLink"), "what": what, "tags": said.get("tags")}


def _youmind() -> Iterator[Row]:
    for path in build._paths("YouMind-OpenLab/ai-image-prompts-skill", "HEAD:references"):
        if path.endswith(".json") and path != "manifest.json":
            for x in data("YouMind-OpenLab/ai-image-prompts-skill", f"references/{path}"):  # type: ignore[attr-defined]
                if isinstance(x, dict) and x.get("content"):
                    yield {"id": x["id"], "name": x.get("title"), "about": x.get("description"), "text": x["content"], "what": "Image"}


def _veprompts() -> Iterator[Row]:
    for x in table("Veduis/prompt-library", "slug, title, category, description, page_url, prompt_body"):
        what = next((w for w, has in (("Coding", "cod|develop|devops"), ("Image", "image|art"), ("Video", "video"), ("Music", "music|audio"), ("Writing", "writ|content"), ("Work", "business|market|sales|product")) if re.search(has, str(x["category"]).lower())), "Chat")
        body = str(x["prompt_body"])
        yield {"id": x["slug"], "name": x["title"], "about": section(body, "description"), "text": section(body, "prompt") or body, "site": x["page_url"], "what": what}


def _table(dataset: str, text: str, what: str, *, name: str = "", key: str = "", about: str = "", site: str = "", by: str = "", where: str = "") -> Iterator[Row]:
    columns = dict.fromkeys(c for c in (text, name, key, about, site, by) if c)
    for n, x in enumerate(table(dataset, ", ".join(columns), where)):
        yield {"id": x.get(key) or n, "text": x[text], "name": x.get(name), "about": x.get(about), "site": x.get(site), "by": x.get(by), "what": what}


def _hub_files(dataset: str, wanted: str) -> Iterator[tuple[str, str]]:
    paths = [s["rfilename"] for s in json.loads(build._get(f"https://huggingface.co/api/datasets/{dataset}"))["siblings"]]
    paths = [p for p in paths if re.fullmatch(wanted, p)]
    with ThreadPoolExecutor(8) as pool:
        yield from zip(paths, pool.map(lambda p: build._get(f"https://huggingface.co/datasets/{dataset}/resolve/main/{quote(p)}").decode("utf-8", "replace"), paths), strict=True)


def _rosehill() -> Iterator[Row]:
    for path, text in _hub_files("danielrosehill/System-Prompt-Library", r"system-prompts/json/[^/]+\.json"):
        try:
            x = json.loads(text)
        except ValueError:
            continue
        yield {"id": Path(path).stem, "name": x.get("agentname"), "about": x.get("description"), "text": x.get("depersonalised-system-prompt") or x.get("systemprompt"), "by": "Daniel Rosehill",
               "site": f"https://huggingface.co/datasets/danielrosehill/System-Prompt-Library/blob/main/{path}", "what": "Chat"}


def _rosehill_writing() -> Iterator[Row]:
    for path, text in _hub_files("danielrosehill/Writing-System-Prompts", r"(?!README)[^.].*/[^/]+\.md"):
        yield {"id": path[:-3], "name": heading(text), "about": next((plain(q) for q in re.findall(r"(?m)^> (.+)$", text)), ""), "text": section(text, "system prompt") , "by": "Daniel Rosehill",
               "site": f"https://huggingface.co/datasets/danielrosehill/Writing-System-Prompts/blob/main/{path}", "what": "Writing"}


def _gpt_cases() -> Iterator[Row]:
    for x in data("freestylefly/awesome-gpt-image-2", "data/cases.json")["cases"]:  # type: ignore[index]
        text = str(x["prompt"]).split("[English]")[-1].strip()
        yield {"id": x["id"], "text": text, "name": x["title"] if str(x["title"]).isascii() else "", "by": x.get("sourceLabel"), "site": x.get("sourceUrl"), "what": "Image"}


def _seedance() -> Iterator[Row]:
    for x in data("LearnPrompt/awesome-seedance", "data/cases.json")["cases"]:  # type: ignore[index]
        yield {"id": x["slug"], "name": x.get("titleEn"), "about": x.get("summaryEn"), "text": x.get("promptFull"), "by": x.get("creator"), "site": x.get("sourceUrl"), "what": "Video"}


def _muse() -> Iterator[Row]:
    for x in data("museaigen/awesome-muse-prompts", "data/prompts.json")["prompts"]:  # type: ignore[index]
        yield {"id": x["slug"], "name": x.get("titleEn"), "text": x.get("promptEn"), "by": handle(x.get("sourceUrl")), "site": x.get("sourceUrl") or x.get("urlEn"), "what": "Video" if x.get("kind") == "video" else "Image"}


def _muse_video() -> Iterator[Row]:
    found = data("apimodels/muse-video-prompts", "data/prompts.json")
    for x in found if isinstance(found, list) else next(v for v in found.values() if isinstance(v, list)):  # type: ignore[attr-defined]
        yield {"id": x["id"], "name": x.get("title_en"), "text": x.get("text"), "by": x.get("author"), "site": x.get("url"), "what": "Video"}


def _instructa() -> Iterator[Row]:
    for x in data("instructa/ai-prompts", "data/index.json"):  # type: ignore[attr-defined]
        for n, p in enumerate(x.get("prompts") or []):
            yield {"id": f"{x['slug']}/{n}", "name": x["name"] if not n else f"{x['name']}: {plain(p.get('description'))[:60]}", "about": p.get("description") or x.get("description"), "text": p.get("content"),
                   "by": (x.get("author") or {}).get("name"), "site": f"https://github.com/instructa/ai-prompts/tree/HEAD/prompts/{x['slug']}", "what": "Coding"}


def _web() -> Iterator[Row]:
    entries = {x.get("prompt_path"): x for x in data("DexZane/awesome-web-prompts", "catalog/index.json")["entries"] if x.get("has_prompt")}  # type: ignore[index]
    for path, text in build._files("DexZane/awesome-web-prompts", "HEAD", list(entries)):
        x, block = entries[path], re.search(r"(?s)(`{3,})[^\n]*\n(.*)\n\1", text)
        by = x.get("author") or ""
        yield {"id": x["id"], "name": x["name"], "about": (x.get("description") or {}).get("en"), "text": block[2] if block else text, "by": "" if by == "Community" else by,
               "site": x.get("source_url") or f"https://github.com/DexZane/awesome-web-prompts/tree/HEAD/{x['path']}", "what": "Design"}


def _superdesign() -> Iterator[Row]:
    for x in data("superdesigndev/superdesign-prompts", "prompts.json"):  # type: ignore[attr-defined]
        yield {"id": x["slug"], "name": x["title"], "about": x.get("description"), "text": x.get("prompt"), "by": x.get("author"), "site": str(x.get("try_url") or "").partition("?")[0], "what": "Design"}


def _motion() -> Iterator[Row]:
    for x in data("motionvideohq/motionvideo.xyz", "apps/web/src/data/motion-catalog.json")["videos"]:  # type: ignore[index]
        if x.get("promptShared"):
            yield {"id": x["slug"], "name": x.get("title"), "text": x.get("prompt"), "by": x.get("creatorName") or x.get("handle"), "site": x.get("tweetUrl"), "what": "Video"}


def _three() -> Iterator[Row]:
    found = data("BeatAPI/awesome-3d-prompts", "data/prompts.json")
    for x in found if isinstance(found, list) else next(v for v in found.values() if isinstance(v, list)):  # type: ignore[attr-defined]
        said = x.get("instruction") or {}
        if said.get("kind") == "prompt":
            link = next(iter(said.get("source_urls") or []), None)
            yield {"id": x["slug"], "name": x.get("title"), "text": said.get("text"), "by": handle(link), "site": link, "what": "3D"}


def _figures() -> Iterator[Row]:
    for line in raw("Yila-AI/awesome-scientific-figure-prompts", "records.jsonl").splitlines():
        x = json.loads(line) if line.strip() else {}
        if x.get("lang") == "en" and x.get("usable") is not False:
            yield {"id": x["id"], "name": f"{str(x['id']).replace('-', ' ').capitalize()} figure", "text": x.get("prompt"), "by": "Yila AI", "what": "Image"}


def _fabric() -> Iterator[Row]:
    about = {x["patternName"]: x for x in data("danielmiessler/fabric", "scripts/pattern_descriptions/pattern_descriptions.json")["patterns"]}  # type: ignore[index]
    for path, text in build._tree("danielmiessler/fabric", "data/patterns", r"[^/]+/system\.md", "HEAD"):
        name = path.partition("/")[0]
        yield {"id": name, "name": name.replace("_", " ").capitalize(), "about": (about.get(name) or {}).get("description"), "text": text, "by": "Daniel Miessler",
               "site": f"https://github.com/danielmiessler/fabric/tree/HEAD/data/patterns/{name}", "what": "Chat"}


def _songtianlun() -> Iterator[Row]:
    for x in data("songtianlun/awesome-prompts", "docs/data/cases.json")["cases"]:  # type: ignore[index]
        source = x.get("source") or {}
        yield {"id": x["id"], "name": x["title"]["en"], "about": (x.get("description") or {}).get("en"), "text": x.get("prompt"), "by": source.get("author"), "site": source.get("url"), "what": "Video" if "video" in str(x.get("modality")) else "Image"}


def _aishort() -> Iterator[Row]:
    for x in data("rockbenben/ChatGPT-Shortcut", "src/data/prompt.json"):  # type: ignore[attr-defined]
        said = x.get("en") or {}
        yield {"id": x.get("id"), "name": str(said.get("title") or "").capitalize(), "about": said.get("remark"), "text": said.get("prompt"), "site": x.get("website"), "what": "Chat"}


def _texts(repo: str, folder: str, wanted: str, what: str, pick: Callable[[str], str], by: str = "") -> Iterator[Row]:
    """A collection with a page for every prompt."""
    for path, text in build._tree(repo, folder, wanted, "HEAD"):
        text = re.sub(r"(?s)\A(\s*<!--.*?-->)+\s*", "", text)
        said = build._front(text)
        body = re.sub(r"(?s)\A\s*---\n.*?\n---\s*\n", "", text)
        full = f"{folder}/{path}" if folder else path
        name = heading(body) or str(said.get("title") or said.get("name") or Path(path).stem).replace("-", " ").replace("_", " ")
        yield {"id": path.removesuffix("/README.md").rpartition(".")[0] or path if not path.endswith("/README.md") else path.removesuffix("/README.md"), "name": name[:1].upper() + name[1:],
               "about": said.get("description") or plain(section(body, "summary|description")), "text": pick(body), "by": by, "site": f"https://github.com/{repo}/blob/HEAD/{full}", "what": what}


def _dev() -> Iterator[Row]:
    for path, text in build._tree("piyushrajyadav/awesome-ai-dev-prompts", "", r"(?:[\w-]+/)+\d[^/]*\.txt", "HEAD"):
        top = re.match(r"(?s)=+\n(.*?)\n=+\n", text)
        said = dict(re.findall(r"(?ms)^(PROMPT NAME|DESCRIPTION):\s*(.*?)(?=\n[A-Z ]+:|\Z)", top[1])) if top else {}
        if said:
            yield {"id": path[:-4], "name": said.get("PROMPT NAME"), "about": plain(said.get("DESCRIPTION")), "text": text[top.end():] if top else "", "site": f"https://github.com/piyushrajyadav/awesome-ai-dev-prompts/blob/HEAD/{path}", "what": "Coding"}


def _copilot() -> Iterator[Row]:
    """Agents and instructions for GitHub Copilot, which are prompts under another name."""
    for folder, end, in (("agents", ".agent.md"), ("instructions", ".instructions.md")):
        for path, text in build._tree("github/awesome-copilot", folder, rf"[^/]+{re.escape(end)}", "HEAD"):
            said, body = build._front(text), re.sub(r"(?s)\A\ufeff?\s*---\n.*?\n---\s*\n", "", text)
            name = heading(body) or str(said.get("name") or path.removesuffix(end)).replace("-", " ")
            yield {"id": f"{folder}/{path.removesuffix(end)}", "name": name[:1].upper() + name[1:], "about": said.get("description"), "text": body, "site": f"https://github.com/github/awesome-copilot/blob/HEAD/{folder}/{path}", "what": "Coding"}


def _for_copilot() -> Iterator[Row]:
    """Prompts for the Copilot in Office, many on a page: a heading, what it is for, and the prompt in a block."""
    repo = "kesslernity/awesome-microsoft-copilot-prompts"
    for path, text in build._tree(repo, "prompts", r"(?:[^/]+/)*(?!README)[^/]+\.md", "HEAD"):
        for part in re.split(r"(?m)^(?=### )", text)[1:]:
            name = re.sub(r"^\W*\d+[.:)]\s*", "", plain(part.partition("\n")[0]))
            use, block = re.search(r"(?m)^\*\*Use Case:?\*\*:?\s*(.+)$", part), re.search(r"(?ms)^(`{3,})[^\n]*\n(.*?)\n\1", part)
            if block:
                yield {"id": f"{path[:-3]}/{build.archive.slugify(name)}", "name": name, "about": use[1] if use else "", "text": block[2], "site": f"https://github.com/{repo}/blob/HEAD/prompts/{path}", "what": "Work"}


def _suno() -> Iterator[Row]:
    for path, text in build._tree("naqashmunir21/awesome-suno-prompts", "prompts", r"[\w-]+\.md", "HEAD"):
        for n, (name, body) in enumerate(re.findall(r"(?m)^#{3,4} +(.+)\n+```[^\n]*\n((?:(?!```).*\n)+)```", text)):
            yield {"id": f"{path[:-3]}/{n}", "name": f"{plain(name)}: song", "text": body, "site": f"https://github.com/naqashmunir21/awesome-suno-prompts/blob/HEAD/prompts/{path}", "what": "Music"}


def _all(text: str) -> str:
    """The prompt is the whole page, or the one block in it."""
    page = re.sub(r"(?m)\A\s*#\s.*\n+", "", text)
    block = re.fullmatch(r"(?s)\s*(`{3,})[^\n]*\n(.*?)\n\1\s*", page)
    return block[2] if block else page


SPRING: dict[str, Callable[[], Iterator[Row]]] = {
    "prompts-chat": _chat,
    "nano-banana-prompts": partial(_posts, "Goku-OpenLab/nano-banana-pro-prompts-datasets", "Image"),
    "gpt-image-prompts": partial(_posts, "Goku-OpenLab/gpt-image-2-prompts-datasets", "Image"),
    "seedance-prompts": partial(_posts, "GokuScraper/seedance-2-prompts-datasets", "Video"),
    "youmind-prompts": _youmind, "veprompts": _veprompts,
    "flux-prompts": partial(_table, "k-mktr/improved-flux-prompts", "prompt", "Image"),
    "portrait-prompts": partial(_table, "k-mktr/improved-flux-prompts-photoreal-portrait", "prompt", "Image"),
    "coding-prompts": partial(_table, "Roman1111111/coding-prompts", "text", "Coding", about="concept"),
    "rosehill-prompts": _rosehill, "rosehill-writing": _rosehill_writing,
    "rapidata-prompts": partial(_table, "Rapidata/text-2-video-human-preferences", "prompt", "Video"),
    "viralio-prompts": partial(_table, "viralio/nano-banana-3-prompts", "prompt", "Image"),
    "beatapi-prompts": partial(_table, "beatapi/nano-banana-3-production-prompts", "prompt", "Image", name="title_en", key="id", where="all_examples"),
    "midjourney-v9": partial(_table, "karmen-beatapi/midjourney-v9-prompts", "prompt_text", "Image", name="title", key="slug", site="source_url", by="creator_handle"),
    "aigcultra-prompts": partial(_table, "aigcultra/aigc-ultra-video-prompts", "prompt", "Video", name="example_label", where="default"),
    "magi-prompts": partial(_table, "NovaFrameLabs/magi-2-audio-video-prompts", "compiled_prompt", "Video", key="id"),
    "vcl-prompts": partial(_table, "kondasviktor/vcl-ai-coding-prompts", "prompt", "Coding", name="title", key="id"),
    "aimonsoon": partial(_table, "aimonsoon/prompt-templates", "template", "Work", name="title", key="id", about="description"),
    "zpic-prompts": partial(_table, "zpic-ai/cinematic-video-audio-prompts", "prompt", "Video", name="title", key="id"),
    "gpt-image-cases": _gpt_cases, "awesome-seedance": _seedance, "muse-prompts": _muse, "muse-video": _muse_video, "instructa": _instructa, "web-prompts": _web,
    "superdesign": _superdesign, "motionvideo": _motion, "prompts-3d": _three, "figure-prompts": _figures, "fabric": _fabric, "songtianlun": _songtianlun, "aishort": _aishort,
    "visual-cookbook": partial(_texts, "VigoZhao/AI-Visual-Prompt-Cookbook", "docs/copy-prompts", r"(?!README)[^/]+\.md", "Image", partial(section, names="copy prompt")),
    "pnp-prompts": partial(_texts, "pnp/copilot-prompts", "samples/prompts", r"[^/]+/README\.md", "Work", partial(section, names="prompts?")),
    "copilot-chat-agents": partial(_texts, "kesslernity/awesome-copilot-chat-agents", "agents", r"(?!.*README)(?:[^/]+/)+[^/]+\.md", "Work", partial(section, names="instructions")),
    "promptkit": partial(_texts, "microsoft/PromptKit", "templates", r"[^/]+\.md", "Coding", _all),
    "ai-dev-prompts": _dev,
    "matlab-prompts": partial(_texts, "matlab/prompts", "prompts", r"[^/]+/(?!README)[^/]+\.md", "Coding", partial(section, names="the prompt")),
    "xixu-prompts": partial(_texts, "xixu-me/prompt-library", "", r"(?:analysis|business|creative|development|education|productivity|writing)/(?!README)[^/]+\.md", "Work", partial(section, names="prompt")),
    "mustvlad-prompts": partial(_texts, "mustvlad/ChatGPT-System-Prompts", "prompts", r"[^/]+/[^/]+\.md", "Chat", partial(section, names="system message")),
    "llm-prompt-library": partial(_texts, "abilzerian/LLM-Prompt-Library", "prompts", r"[^/]+/(?:[^/]+/)*(?!README|INDEX)[^/]+\.md", "Chat", _all),
    "product-prompts": partial(_texts, "TechNomadCode/AI-Product-Development-Toolkit", "planning-prompts", r"[^/]+/(?!README)[^/]+\.md", "Work", _all),
    "repowise-prompts": partial(_texts, "repowise-dev/claude-code-prompts", "complete-prompts", r"(?:[^/]+/)*(?!README)[^/]+\.md", "Coding", _all),
    "awesome-copilot": _copilot, "suno-prompts": _suno, "office-copilot": _for_copilot,
}


# ------------------------------------------------------------------ sorting --
def good(name: str, text: str) -> bool:
    letters = [c for c in text if c.isalpha()]
    said = f"{name} {text}"
    return (len(text) >= LEAST and len(letters) > len(text) * 0.4 and sum(c < "\u0250" for c in letters) > len(letters) * 0.9
            and not (_ADULT.search(said) or SEXY.search(said) or HURT.search(said) or TRICK.search(said)))


def clean(book: str, x: Row) -> Row | None:
    text = MAIL.sub("[e-mail]", without_keys(str(x.get("text") or ""))).replace("\r\n", "\n").replace("\x1f", " ").strip()
    text = re.sub(r"[\x00-\x08\x0b-\x1f]", "", re.sub(r"\n{3,}", "\n\n", text))
    name = re.sub(r"^Task: ", "", plain(x.get("name")))
    if not good(name, text):
        return None
    if sum(c > "\u0250" and c.isalpha() for c in name) or len(re.findall(r"[^\W\d_]", name)) < 3:
        name = sentence(text)
    if len(re.findall(r"[^\W\d_]", name)) < 3:
        return None
    about = plain(x.get("about"))
    if len(about) < 25 or sum(c > "\u0250" and c.isalpha() for c in about) > 5:
        front = re.match(r"(?s)---\n(.*?)\n---\n(.*)", text)  # some begin with a few lines for a program
        said = re.search(r"(?m)^description:\s*[\"']?([^|>\n]{25,}?)[\"']?$", front[1]) if front else None
        about = plain(said[1] if said else re.sub(r"[{}\[\]\"]", " ", front[2] if front else text))
    if len(text) > MOST:
        text = text[:MOST].rsplit(" ", 1)[0] + "…"
    site = str(x.get("site") or "")
    by = re.sub(r"\s+", " ", MAIL.sub("", str(x.get("by") or ""))).strip()[:60]
    return {"book": book, "id": str(x["id"])[:120], "name": name[:90], "about": f"{x['what']} prompt. {about}"[:400], "by": by or BOOKS[book][0], "site": site if site.startswith("https://") else BOOKS[book][1], "text": text}


def same(text: str) -> str:
    """Two collections often have one prompt with other commas or spaces."""
    return re.sub(r"[\W_]+", "", text.lower())[:300]


def read(book: str) -> list[Row]:
    out: list[Row] = []
    try:
        for x in SPRING[book]():
            if (row := clean(book, x)) is not None:
                out.append(row)
    except Exception as exc:  # noqa: BLE001 - one collection that changed its form must not cost the others
        print(book, "stopped:", type(exc).__name__, str(exc)[:160], flush=True)
    return out


def together(found: dict[str, list[Row]]) -> Iterator[Row]:
    """Each prompt once. The collections that name authors come first in BOOKS order of SPRING, the large ones without authors last."""
    last = ("flux-prompts", "portrait-prompts", "coding-prompts")
    seen: set[str] = set()
    for book in [*(b for b in SPRING if b not in last), *last]:
        names: Counter[str] = Counter()
        for row in found.get(book, []):
            if (key := same(str(row["text"]))) in seen:
                continue
            seen.add(key)
            names[str(row["name"])] += 1
            if names[str(row["name"])] <= 3:  # the same name again and again says nothing
                yield row


# -------------------------------------------------------------- our own copy --
def kept() -> dict[str, list[Row]]:
    """What the last run stored in the private dataset."""
    token, dataset = os.environ.get("HF_TOKEN"), os.environ.get("HF_DATASET")
    out: dict[str, list[Row]] = {}
    if token and dataset:
        try:
            from huggingface_hub import hf_hub_download

            with gzip.open(hf_hub_download(dataset, FILE, repo_type="dataset", token=token), "rt", encoding="utf-8") as lines:
                for row in map(json.loads, lines):
                    out.setdefault(row["book"], []).append(row)
        except Exception as exc:  # noqa: BLE001 - there is none before the first run
            print("no earlier copy:", type(exc).__name__, flush=True)
    return out


def keep(file: Path) -> None:
    token, dataset = os.environ.get("HF_TOKEN"), os.environ.get("HF_DATASET")
    if not (token and dataset):
        return
    try:
        from huggingface_hub import HfApi

        api = HfApi(token=token)
        if not api.dataset_info(dataset).private:  # it must never go anywhere else
            print("not stored: the dataset is public", flush=True)
            return
        api.upload_file(path_or_fileobj=file, path_in_repo=FILE, repo_id=dataset, repo_type="dataset", commit_message="Prompts")
        print("stored in the private dataset", flush=True)
    except Exception as exc:  # noqa: BLE001 - the build goes on without the copy
        print("not stored:", type(exc).__name__, flush=True)


def main(target: Path, only: list[str], new: bool = False) -> None:
    books = only or list(SPRING)
    with ThreadPoolExecutor(6) as pool:
        before = pool.submit(kept)
        found = dict(zip(books, pool.map(read, books), strict=True))
        earlier = before.result()
    for book in books:
        if len(found[book]) * 2 < len(earlier.get(book, [])):
            print(book, "has", len(found[book]), "now; taken from our copy:", len(earlier[book]), flush=True)
            found[book] = earlier[book]
    had = {same(str(row["text"])) for some in earlier.values() for row in some} if new else set()
    if new and not had:
        raise SystemExit("our copy cannot be read, so nobody can say which prompts are new")
    counts: Counter[str] = Counter()
    with gzip.open(target, "wt", encoding="utf-8") as out:
        for row in together(found):
            if same(str(row["text"])) in had:
                continue
            counts[str(row["book"])] += 1
            out.write(json.dumps(row, ensure_ascii=False) + "\n")
    for book in books:
        print(f"{book:24} {len(found[book]):7,} read {counts[book]:7,} kept", flush=True)
    print("together", f"{sum(counts.values()):,}", "prompts,", target.stat().st_size // 1000, "kB", flush=True)
    if not only and not new:
        keep(target)


if __name__ == "__main__":
    main(Path(sys.argv[1]), [a for a in sys.argv[2:] if a != "--new"], "--new" in sys.argv)
