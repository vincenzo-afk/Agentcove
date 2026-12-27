"""The parts of the archive build that ask GitHub's search, ecosyste.ms and DataCite. No network."""

import gzip
import importlib.util
import json
import sys
import time
from datetime import UTC, date, datetime
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import parse_qs, urlsplit

import pytest


@pytest.fixture
def build(monkeypatch, tmp_path):
    fake = SimpleNamespace(connect=lambda: SimpleNamespace(sql=lambda *_: None))
    monkeypatch.setitem(sys.modules, "duckdb", fake)
    spec = importlib.util.spec_from_file_location("build_archive_here", Path(__file__).parents[2] / "scripts" / "build_archive.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("GH_TOKEN", "none")
    return module


def repo(name, about, stars=5, **more):
    return {"full_name": name, "html_url": f"https://github.com/{name}", "description": about, "stargazers_count": stars, "topics": [], "license": {"spdx_id": "MIT"}, **more}


class Answer:
    def __init__(self, data):
        self.data, self.headers = data, {"x-ratelimit-remaining": "9"}

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def read(self, *_):
        return json.dumps(self.data).encode()


def test_a_large_answer_is_asked_for_in_parts(build, monkeypatch):
    asked = []

    def urlopen(request, timeout):
        q = parse_qs(urlsplit(request.full_url).query)
        since, _, until = q["q"][0].rpartition("created:")[2].partition("..")
        days = (date.fromisoformat(until) - date.fromisoformat(since)).days + 1
        asked.append((since, until))
        return Answer({"total_count": days, "items": [repo(f"a/{since}", "x")] if q["page"] == ["1"] else []})

    monkeypatch.setattr("urllib.request.urlopen", urlopen)
    list(build._search("agent harness", "2020-01-01", "2025-12-31", time.time() + 60))
    whole = sorted({a for a in asked if (date.fromisoformat(a[1]) - date.fromisoformat(a[0])).days < 1000})
    assert whole[0][0] == "2020-01-01" and whole[-1][1] == "2025-12-31"
    for (_, end), (begin, _) in zip(whole, whole[1:], strict=False):
        assert (date.fromisoformat(begin) - date.fromisoformat(end)).days == 1  # no day is left out or asked for twice


def test_answers_are_kept_and_the_oldest_asked_for_again(build, monkeypatch):
    today = str(datetime.now(UTC).date())
    monkeypatch.setattr(build.ecosystem, "phrases", lambda: iter([("harness", "agent harness"), ("memory", "agent memory"), ("ui", "chat ui")]))
    row = {"kind": "ui", "source": "github-search", "id": "u/ui", "name": "ui", "publisher": "u", "summary": "A chat ui for LLMs", "count": 3, "repo": "https://github.com/u/ui", "license": None}
    with gzip.open("searched.jsonl.gz", "wt") as out:
        out.write(json.dumps({"phrase": "chat ui", "at": today, "rows": [row]}) + "\n")
    asked = []

    def search(phrase, *_):
        asked.append(phrase)
        if phrase == "agent memory":
            return iter([{"unfinished": True}])
        return iter([repo("a/one", "An agent harness for LLM coding agents"), repo("a/two", "MCP server that starts an agent harness for AI"),
                     repo("a/three", "My homework: agent harness for the AI course project")])

    monkeypatch.setattr(build, "_search", search)
    found = {r[4]: r[0] for _, r in build.phrased(build.Known())}
    assert asked == ["agent harness", "agent memory"]
    assert found == {"a/one": "harness", "a/two": "mcp-servers", "u/ui": "ui"}
    with gzip.open("searched.jsonl.gz", "rt") as lines:
        assert {json.loads(x)["phrase"] for x in lines} == {"agent harness", "chat ui"}  # the unfinished one is asked for next time


def test_blocks_for_n8n(build, monkeypatch):
    some = [{"name": n, "ecosystem": "npm", "description": d, "registry_url": f"https://www.npmjs.com/package/{n}", "repository_url": r, "downloads": 900, "licenses": "MIT"} for n, d, r in (
        ("n8n-nodes-whats", "Sends and reads WhatsApp messages from n8n", "https://github.com/w/n8n-nodes-whats"), ("other", "Something without the word in its name", None), ("n8n-nodes-x", "short", None))]
    monkeypatch.setattr(build, "_ask", lambda url: {"packages": some})
    rows = [r for _, r in build.blocks(build.Known())]
    assert [(r[0], r[1], r[4], r[5]) for r in rows] == [("low-code", "ecosystems", "npm/n8n-nodes-whats", "w")]


def test_software_with_a_doi_needs_its_code(build, monkeypatch):
    def x(doi, title, link):
        return {"attributes": {"doi": doi, "titles": [{"title": title}], "descriptions": [{"description": "<p>A benchmark for large language models.</p>"}], "subjects": [{"subject": "Machine Learning"}],
                               "relatedIdentifiers": [{"relationType": "IsSupplementTo", "relatedIdentifier": link}] if link else [], "rightsList": [{"rightsIdentifier": "mit"}]}}

    pages = [{"data": [x("10.5281/zenodo.1", "o/bench: v1", "https://github.com/o/bench/tree/v1"), x("10.5281/zenodo.2", "o/bench: v2", "https://github.com/o/bench/tree/v2"), x("10.5281/zenodo.3", "A text", None)],
              "links": {"next": "more"}}, {}]
    monkeypatch.setattr(build, "_ask", lambda url: pages.pop(0))
    rows = [r for _, r in build.software(build.Known())]
    assert len(rows) == 1
    assert rows[0][1:6] == ("datacite", 0, "bench", "10.5281/zenodo.1", "o") and rows[0][7][:2] == ("https://doi.org/10.5281/zenodo.1", "https://github.com/o/bench")


def test_the_same_phrases_on_npm_and_gitlab(build, monkeypatch):
    monkeypatch.setattr(build.ecosystem, "phrases", lambda: iter([("memory", "agent memory")]))
    monkeypatch.setattr(build.time, "sleep", lambda _: None)

    def package(name, about, monthly=500):
        return {"package": {"name": name, "description": about, "links": {"repository": f"git+https://github.com/x/{name}.git"}, "license": "MIT"}, "downloads": {"monthly": monthly}}

    def ask(url):
        if "npmjs" in url:
            return {"objects": [package("agent-memory-kit", "Keeps what LLM agents learned"), package("unrelated", "Reads memory of an AI agent"), package("agent-memory-new", "Agent memory for LLMs, nobody uses it", 2)]}
        return [{"web_url": "https://gitlab.com/g/mem", "path_with_namespace": "g/mem", "description": "Agent memory for LLM assistants", "topics": [], "star_count": 4}, {"star_count": 0}]

    monkeypatch.setattr(build, "_ask", ask)
    rows = [r for _, r in build.elsewhere(build.Known())]
    assert {(r[0], r[1], r[4]) for r in rows} == {("memory", "npm-search", "npm/agent-memory-kit"), ("memory", "gitlab-search", "gitlab/g/mem")}
    monkeypatch.setattr(build, "_ask", lambda url: pytest.fail("asked again"))
    assert len(list(build.elsewhere(build.Known()))) == 2


def test_projects_that_use_a_screen(build, monkeypatch):
    def x(name, about, **more):
        return json.dumps({"full_name": name, "source_description": about, "github_topics": [], "archived": False, "fork": False, "private": False, **more})

    monkeypatch.setattr(build, "_get", lambda url: "\n".join([x("a/clicker", "A browser agent that clicks for you, with AI"), x("b/webmock", "Library for stubbing HTTP requests in Ruby"),
                                                              x("c/old", "Browser automation with an LLM agent", archived=True)]).encode())
    assert [(r[0], r[4]) for _, r in build.screens(build.Known())] == [("browsers", "a/clicker")]


def test_small_clouds_once(build, monkeypatch):
    monkeypatch.setattr(build, "_get", lambda url: b"provider,gpu,source_url,status\nRunPod,H100,https://r.io,current\nRunPod,H100,https://r.io,current\nOld,A100,https://o.io,stale\n")
    assert [r[3] for _, r in build.small_clouds(build.Known())] == ["H100 at RunPod"]


def test_machines_of_the_clouds_themselves(build, monkeypatch):
    def down():
        yield {"id": "a.1", "gpu": "H100", "count": 8, "cores": 96, "memory": "768 GB", "site": "https://a.b/"}
        raise OSError("down")

    monkeypatch.setattr(build, "CLOUDS", {"aws": ("Amazon", down), "azure": ("Azure", lambda: iter([{"id": "Standard_NC24ads_A100_v4", "gpu": "A100", "cores": "24", "site": "https://c.d/"}])),
                                          "akamai": ("Akamai", lambda: iter([{"id": "g1", "name": "RTX4000 Ada x1 Small", "gpu": "RTX4000 Ada", "count": 1, "site": "https://e.f/"}]))})
    rows = [r for _, r in build.machines(build.Known())]
    assert [r[3] for r in rows] == ["a.1 (H100) at Amazon", "NC24ads A100 v4 (A100) at Azure", "RTX4000 Ada x1 Small at Akamai"]  # what was read before a cloud failed is kept
    assert rows[0][6] == "Rent a machine at Amazon with 8 H100 GPUs, 96 processor cores and 768 GB of memory. Its name there is a.1."
    assert "one RTX4000 Ada GPU." in rows[2][6] and {r[0] for r in rows} == {"compute"}


def test_azure_names_its_chips(build, monkeypatch):
    names = ["Standard_NC24ads_A100_v4", "Standard_NC24ads_A100_v4", "Standard_NC16as_T4_v3", "Standard_NC128ds_xl_RTXPRO6000BSE_v6", "Standard_NC12_Promo", "Standard_NC6s_v3", "Standard_ND96isr_MI300X_v5"]
    pages = [{"Items": [{"armSkuName": n} for n in names], "NextPageLink": "https://prices.azure.com/api?$filter=a b&$skip=1000"}, {"Items": [], "NextPageLink": None}]
    asked = []
    monkeypatch.setattr(build, "_get", lambda url: asked.append(url) or json.dumps(pages.pop(0)).encode())
    assert [x["gpu"] for x in build._azure()] == ["A100", "T4", "RTX PRO 6000", "MI300X"]
    assert " " not in asked[1]


def test_whole_shops(build, monkeypatch):
    def x(ref, about, **more):
        return {"id": ref, "name": ref, "about": about, "rank": 1, **more}

    monkeypatch.setattr(build, "SHOPS", {
        "nuget": lambda: iter([x("Some.Llm", "Client for LLMs of many companies", code="https://github.com/a/some"), x("Shoes", "Sizes of shoes in every country"), x("Had.It", "Calls LLMs of many companies for you")]),
        "wordpress": lambda: iter([x("ai-chat", "Chat with an AI &amp; your posts", by='<a href="https://x.y">Ann</a>')]),
        "aur": lambda: (_ for _ in ()).throw(OSError("down"))})
    known = build.Known()
    known.ids.add("nuget|had.it")
    rows = {r[1]: r for _, r in build.shops(known)}
    assert set(rows) == {"nuget", "wordpress"}  # a shop that is down does not stop the others
    assert rows["nuget"][4] == "Some.Llm" and rows["nuget"][7][1] == "https://github.com/a/some"
    assert rows["wordpress"][5] == "Ann" and "&amp;" not in rows["wordpress"][6]
    assert not list(build.shops(known))


def test_pages_until_the_last(build, monkeypatch):
    asked = []
    monkeypatch.setattr(build.time, "sleep", lambda _: None)
    monkeypatch.setattr(build, "_ask", lambda url: asked.append(url) or {"rows": [1, 2] if len(asked) < 3 else [3]})
    assert list(build._pages("https://a.b/?skip={}", "rows", 2, 9)) == [1, 2, 1, 2, 3] and asked[-1].endswith("skip=4")
    asked.clear()
    assert len(list(build._pages("https://a.b/?page=", "rows", 2, 2))) == 4 and asked[-1].endswith("page=2")


def test_one_arch_package_for_each_program(build, monkeypatch):
    some = [{"Name": n, "Description": "Runs LLMs", "NumVotes": v, "Maintainer": m, "OutOfDate": o, "URL": None} for n, v, m, o in (
        ("runner-git", 9, "a", None), ("runner", 3, "a", None), ("old", 5, "a", 1), ("nobody", 5, None, None))]
    monkeypatch.setattr(build, "_get", lambda url: gzip.compress(json.dumps(some).encode()))
    assert [(r["id"], r["same"]) for r in build._arch()] == [("runner-git", "runner")]


def test_what_was_asked_for_meanwhile_is_used(build):
    from concurrent.futures import Future

    done: Future = Future()
    done.set_result({"agent memory": {"rows": []}})
    build.RUNNING["ask_github"] = done
    assert build._result(build.ask_github) == {"agent memory": {"rows": []}} and not build.RUNNING


def test_an_answer_cut_off_halfway_is_asked_for_again(build, monkeypatch):
    from http.client import IncompleteRead

    turns = [IncompleteRead(b"{"), Answer({"rows": [1]})]

    def urlopen(*_, **__):
        turn = turns.pop(0)
        if isinstance(turn, Exception):
            raise turn
        return turn

    monkeypatch.setattr("urllib.request.urlopen", urlopen)
    monkeypatch.setattr(build.time, "sleep", lambda _: None)
    assert build._ask("https://a.b") == {"rows": [1]}


def test_a_library_that_learns_is_not_a_paper(build, monkeypatch):
    about = "MAchine Learning for LanguagE Toolkit"
    monkeypatch.setattr(build, "SHOPS", {shop: lambda shop=shop: iter([{"id": shop, "name": shop, "about": f"{about} and {shop}", "rank": 1}]) for shop in ("conda-forge", "homebrew")})
    assert {r[1]: r[0] for _, r in build.shops(build.Known())} == {"conda-forge": "sdks", "homebrew": "tools"}


def test_every_shop_has_a_page_and_a_place(build):
    assert set(build.SHOPS) <= set(build.archive.SOURCES) and set(build.SHOPS) <= set(build.archive.PAGES)
    assert len(set(build.archive.SOURCES)) == len(build.archive.SOURCES)


def test_a_chip_is_not_a_protocol(build, monkeypatch):
    assert not build._of_ai("node-red-node-pi-mcp3008", "A node to read from the MCP3008 Analogue to Digital Converter")
    assert build._of_ai("node-red-contrib-llm", "Asks an LLM of your choice and hands on what it said")
