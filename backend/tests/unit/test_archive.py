"""The read-only archive that carries on where the database ends."""

import os
from pathlib import Path

import pytest

from app.catalogue import archive


@pytest.fixture
def small(tmp_path, monkeypatch):
    rows = [
        ("agents", archive.OWN, 90, "Own Agent", "github|o/own", "o", "Books trips for you.", ("https://own.dev", "https://github.com/o/own", "github", "o/own", "MIT", "free")),
        ("mcp-servers", "mcptoplist", 12, "weather", "io.github.a/weather", "a", "MCP server listed on Glama.", ("a/weather",)),
        ("mcp-servers", "mcptoplist", 0, "site", "com.b/site", "com.b", "MCP server listed on the official MCP Registry.", ("",)),
        *(("skills", "gitskills", 50 - i, f"review-{i}", f"o/r/skills/review-{i}", "o", f"Reviews pull requests, part {i}.", ()) for i in range(40)),
        ("tools", "huggingface-spaces", 3, "Résumé Helper", "x/cv", "x", "Writes your cv.", ("mit",)),
    ]
    file = tmp_path / "archive.db"
    assert archive.write(file, rows + rows[:1], {"built": "today"}) == {"agents": 1, "mcp-servers": 2, "skills": 40, "tools": 1}
    monkeypatch.setenv("FYNDAGENT_ARCHIVE", str(file))
    archive.reset()
    yield file
    archive.reset()


def test_pages_go_on_after_the_database(small):
    def after(page, total, items):
        return archive.extend({"page": page, "per_page": 10, "total": total, "pages": 9, "items": items}, "skills", "", sort="relevance", narrowed=False)

    first = after(1, 7, [{}] * 7)
    assert (first["total"], first["pages"], len(first["items"])) == (47, 5, 10)
    assert [i["name"] for i in first["items"][7:]] == ["review-0", "review-1", "review-2"]
    assert after(2, 7, [])["items"][0]["name"] == "review-3" and len(after(5, 7, [])["items"]) == 7
    assert after(1, 25, [{}] * 10)["total"] == 65 and len(after(1, 25, [{}] * 10)["items"]) == 10
    kept = {"page": 1, "per_page": 10, "total": 7, "pages": 1, "items": []}
    assert archive.extend(dict(kept), "skills", "", sort="newest", narrowed=False) == kept
    assert archive.extend(dict(kept), "skills", "", sort="relevance", narrowed=True) == kept


def test_what_is_called_just_like_that_comes_first_and_once(small, monkeypatch):
    def ask(typed, page=1, items=(), text="review", sort="relevance"):
        mine = [{"slug": n, "name": n} for n in items]
        return archive.extend({"page": page, "per_page": 10, "total": len(mine), "pages": 1, "items": mine}, None, text, sort=sort, narrowed=False, typed=typed)

    names = [i["name"] for i in ask("Review 30", items=["reviewer", "review-30"], text="review 30")["items"]]
    assert names == ["review-30", "review-30", "reviewer"]  # the database's own of that name, the archive's, then the rest
    pages = [ask("review-20", page=n)["items"] for n in range(1, 5)]
    shown = [i["slug"] for p in pages for i in p]
    assert pages[0][0]["name"] == "review-20" and len(shown) == len(set(shown)) == 40
    assert ask("review-20", sort="popular")["items"][0]["name"] == "review-0"
    assert ask("the resume helper", text="resume helper")["items"][0]["name"] == "Résumé Helper"
    assert ask("Resume-Helper", text="nothing like it")["total"] == 1  # what was typed counts, not only what was understood
    assert archive.named("skills", "resume helper") == [] and archive.named(None, "--") == []
    monkeypatch.setattr(archive, "RARE", 0)
    archive.reset()
    assert ask("review-20")["items"][0]["name"] == "review-0"  # words that many listings share are a topic: the most used come first


def test_a_card_at_a_cloud_shows_its_machines_first(tmp_path, monkeypatch):
    def machine(name, by, n):
        return ("compute", "fastgpu", 0, name, str(n), by, f"Rent a machine at {by}.", ("https://a.b/", None, None, "usage-based"))

    rows = [machine("A100 80GB at Google Cloud", "Google Cloud", 1), machine("H100 at Google Cloud", "Google Cloud", 2), machine("p4d.24xlarge (A100) at Amazon", "Amazon", 3), machine("RTX 4090 at RunPod", "RunPod", 4),
            ("compute", "fastgpu", 0, "Google A100 notes", "5", "x", "Notes about the A100 of Google.", ("https://a.b/", None, None, "free"))]
    archive.write(tmp_path / "a.db", rows, {"built": "today"})
    monkeypatch.setenv("FYNDAGENT_ARCHIVE", str(tmp_path / "a.db"))
    archive.reset()
    ask = lambda q, kind=None: [x["name"] for x in archive.rented(kind, q)]  # noqa: E731
    assert ask("google cloud a100") == ask("GCP A100 price") == ask("rent an a100 on google", "compute") == ["A100 80GB at Google Cloud"]
    assert ask("aws a100") == ["p4d.24xlarge (A100) at Amazon"] and ask("runpod rtx4090") == ["RTX 4090 at RunPod"]
    assert ask("google cloud gpu") == ["A100 80GB at Google Cloud", "H100 at Google Cloud"]
    assert ask("a100") == ask("llama a100") == ask("google cloud") == ask("google a100", "models") == []
    page = archive.extend({"page": 1, "per_page": 10, "total": 1, "pages": 1, "items": [{"slug": "g", "name": "Google Ads"}]}, None, "google cloud a100", sort="relevance", narrowed=False)
    assert [x["name"] for x in page["items"]] == ["A100 80GB at Google Cloud", "Google Ads"]
    archive.reset()


def test_words_find_entries_of_every_kind(small):
    assert archive.page(None, "resume", 0, 5)[1][0]["website_url"] == "https://huggingface.co/spaces/x/cv"
    assert archive.page("skills", "reviewing pull request", 38, 5)[0] == 40 and len(archive.page("skills", "review", 38, 5)[1]) == 2
    assert archive.page("agents", "review", 0, 5) == (0, []) and archive.page(None, "", 0, 5) == (0, [])
    assert archive.page(None, '") OR "', 0, 5) == (0, [])


def test_entries_link_to_where_they_live(small):
    skill, server, site, mine = (archive.page(k, w, 0, 1)[1][0] for k, w in (("skills", ""), ("mcp-servers", "weather"), ("mcp-servers", "site"), ("agents", "")))
    assert skill["website_url"] == "https://github.com/o/r/tree/HEAD/skills/review-0" and skill["repo_url"] == "https://github.com/o/r"
    assert server["repo_url"] == "https://github.com/a/weather" and server["attributes"] == {"github_stars": 12}
    assert site["website_url"] == "https://registry.modelcontextprotocol.io/?q=com.b/site" and "repo_url" not in site
    assert (mine["source"], mine["source_id"], mine["license"]) == ("github", "o/own", "MIT")
    full = archive.detail(skill["slug"])
    assert full["name"] == "review-0" and full["sources"][0]["source_id"] == "o/r/skills/review-0" and len(full["alternatives"]) <= 6
    assert archive.detail("nothing--000000000000") is None and archive.detail("plain-slug") is None


class _NoRows:
    """A database that has none of the listings asked for."""

    async def execute(self, *_):
        return self

    scalars = lambda self: self  # noqa: E731
    all = lambda self: []  # noqa: E731
    scalar_one_or_none = lambda self: None  # noqa: E731


async def test_a_listing_that_only_the_archive_has_can_be_opened_and_compared(small):
    from fastapi import HTTPException

    from app.api.v1 import catalogue as api
    from app.catalogue import extras

    slugs = [archive.page("skills", "", at, 1)[1][0]["slug"] for at in (0, 1)]
    assert (await api.get_resource(slugs[0], _NoRows()))["name"] == "review-0"
    both = await extras.compare(_NoRows(), [*slugs, "nothing--000000000000"])
    assert [r["slug"] for r in both["resources"]] == slugs and both["missing"] == ["nothing--000000000000"]
    assert next(r for r in both["rows"] if r["key"] == "pricing")["values"] == ["free", "free"]
    assert (await api.security_report(slugs[0], _NoRows()))["checked"] == 0
    with pytest.raises(HTTPException):
        await api.get_resource("nothing--000000000000", _NoRows())


async def test_a_listing_that_was_taken_down_does_not_come_back_from_the_archive(small):
    from fastapi import HTTPException

    from app.api.v1 import catalogue as api

    class Hidden(_NoRows):
        scalar_one_or_none = lambda self: archive.Entry(hidden=True)  # noqa: E731

    slug = archive.page("skills", "", 0, 1)[1][0]["slug"]
    with pytest.raises(HTTPException):
        await api.security_report(slug, Hidden())
    assert await _opened(api, slug, Hidden()) == 404


async def _opened(api, slug, db):
    from fastapi import HTTPException

    api_get, api.service.get_resource = api.service.get_resource, _nothing
    try:
        await api.get_resource(slug, db)
    except HTTPException as exc:
        return exc.status_code
    finally:
        api.service.get_resource = api_get


async def _nothing(*_):
    return None


def test_plugins_link_to_their_own_repository_or_their_marketplace(tmp_path, monkeypatch):
    archive.write(tmp_path / "p.db", [("plugins", "plugins-atlas", 5, "lint", "o/market#lint", "Ann", "Checks your code.", ("ann/lint",)),
                                      ("plugins", "plugins-atlas", 0, "tidy", "o/market#tidy", "o", "Tidies your code.", ("",))], {})
    monkeypatch.setenv("FYNDAGENT_ARCHIVE", str(tmp_path / "p.db"))
    archive.reset()
    lint, tidy = archive.page("plugins", "", 0, 5)[1]
    assert lint["website_url"] == "https://github.com/ann/lint" and lint["source_url"] == "https://github.com/o/market"
    assert tidy["repo_url"] == "https://github.com/o/market" and "#" not in tidy["website_url"]


def test_collections_with_pages_of_their_own_link_to_both(tmp_path, monkeypatch):
    archive.write(tmp_path / "c.db", [
        ("agents", "allagents", 0, "Finder", "finder", "finder.dev", "Finds an office near you.", ("https://finder.dev/", None, None, "usage-based")),
        ("rag", "github-index", 40, "pocket", "ann/pocket", "ann", "Retrieval in one file.", (None, "https://github.com/ann/pocket", "mit", None)),
        ("tools", "tooldirectory", 0, "Scribe", "scribe", "scribe.ai", "Writes your notes.", ("https://scribe.ai/", None, None, "paid"))], {})
    monkeypatch.setenv("FYNDAGENT_ARCHIVE", str(tmp_path / "c.db"))
    archive.reset()
    agent, repo, tool = (archive.page(k, "", 0, 1)[1][0] for k in ("agents", "rag", "tools"))
    assert (agent["website_url"], agent["source_url"], agent["pricing"]) == ("https://finder.dev/", "https://allagents.app/agent/finder", "usage-based")
    assert repo["website_url"] == repo["source_url"] == "https://github.com/ann/pocket" and (repo["attributes"], repo["pricing"]) == ({"github_stars": 40}, "free")
    assert (tool["source_url"], tool["pricing"], tool["repo_url"]) == ("https://tooldirectory.ai/tools/scribe", "paid", None)


def test_the_local_api_leaves_out_what_it_holds(small):
    archive.leave_out_own()
    assert archive.counts() == {"mcp-servers": 2, "skills": 40, "tools": 1} and archive.page("agents", "", 0, 5) == (0, [])


def test_without_the_file_nothing_changes(tmp_path, monkeypatch):
    monkeypatch.setenv("FYNDAGENT_ARCHIVE", str(tmp_path / "none.db"))
    archive.reset()
    assert archive.counts() == {} and archive.page("skills", "", 0, 5) == (0, []) and archive.get("a--000000000000") is None


@pytest.mark.skipif("FYNDAGENT_BUILT_ARCHIVE" not in os.environ, reason="only where the archive is built")
def test_the_built_archive_is_whole(monkeypatch):
    monkeypatch.setenv("FYNDAGENT_ARCHIVE", os.environ["FYNDAGENT_BUILT_ARCHIVE"])
    archive.reset()
    n = archive.counts()
    assert n["skills"] > 1_000_000 and n["mcp-servers"] > 100_000 and n["tools"] > 50_000 and n["models"] > 300_000 and n["datasets"] > 150_000 and n["research"] > 10_000 and n["plugins"] > 30_000
    assert Path(os.environ["FYNDAGENT_BUILT_ARCHIVE"]).stat().st_size < 1_500_000_000
    assert archive.page("skills", "pull request", 0, 24)[0] > 1000 and len(list(archive.entries(archive.page("mcp-servers", "", 5000, 24)[1]))) == 24


def test_keys_in_descriptions_are_not_repeated():
    key = "AIza" + "Sy4x" * 9
    assert archive.tidy(f"My flow {key} works") == "My flow … works"
    assert archive.tidy("the task-based sk-learn-compatible-transformers-package") == "the task-based sk-learn-compatible-transformers-package"


def test_papers_and_offers_link_to_where_they_live(tmp_path, monkeypatch):
    rows = [
        ("compute", "united-compute", 0, "H100 at Lium", "lium/h100", "Lium", "Rent the NVIDIA H100 at Lium.", ("https://lium.io", None, None, "usage-based")),
        ("mcp-servers", "mcp-health", 0, "polls", "ac.x/polls", "ac.x", "MCP server at x.ac. It answers with 3 tools.", ()),
        ("research", "arxiv", 7, "A paper", "2411.10010", "Ann B and others", "We show things.", (None, "https://github.com/a/b", "CC BY 4.0", "free")),
        ("research", "paperswithcode", 0, "Another", "another", "Ann B", "We show more.", ("https://aclanthology.org/x", None, None, "free")),
        ("plugins", "pi-plugins", 900, "pi-notes", "@ann/pi-notes", "ann", "Keeps notes in the terminal.", ("https://www.npmjs.com/package/@ann/pi-notes", "https://github.com/ann/pi", None, "free")),
        ("ui", "openalex", 0, "An article", "10.1145/3641289", None, "We review things.", (None, None, None, "free")),
        ("rag", "aclanthology", 0, "A talk", "2023.acl-long.42", "Ann B", "We translate things.", (None, None, None, "free")),
        ("tools", "presentofai", 0, "Palisade", "spotlight/palisade.run", "palisade.run", "Sells things.", ("https://palisade.run", None, None, None)),
    ]
    file = tmp_path / "archive.db"
    archive.write(file, rows, {"built": "today"})
    monkeypatch.setenv("FYNDAGENT_ARCHIVE", str(file))
    archive.reset()
    paper, other = archive.page("research", "", 0, 5)[1]
    assert (paper["website_url"], paper["repo_url"], paper["popularity"]) == ("https://arxiv.org/abs/2411.10010", "https://github.com/a/b", 7)
    assert "github_stars" not in paper["attributes"]  # likes are not stars
    assert other["website_url"] == "https://aclanthology.org/x" and other["source_url"].startswith("https://huggingface.co/datasets/pwc-archive")
    assert archive.page("mcp-servers", "", 0, 1)[1][0]["website_url"] == "https://registry.modelcontextprotocol.io/?q=ac.x/polls"
    assert archive.page("compute", "", 0, 1)[1][0]["pricing"] == "usage-based"
    assert archive.page("tools", "", 0, 1)[1][0]["source_url"] == "https://presentofai.com/spotlight/palisade.run"
    assert archive.page("ui", "", 0, 1)[1][0]["website_url"] == "https://doi.org/10.1145/3641289"
    assert archive.page("rag", "", 0, 1)[1][0]["website_url"] == "https://aclanthology.org/2023.acl-long.42/"
    pi = archive.page("plugins", "", 0, 1)[1][0]
    assert pi["source_url"] == "https://pi.dev/packages/@ann/pi-notes" and pi["attributes"] == {}  # downloads are no stars
    assert len(list(archive.entries(archive.page("research", "", 0, 5)[1]))) == 2
    archive.reset()


def test_newer_collections_link_to_the_page_of_each_entry():
    from app.catalogue.archive import SEP, SOURCES, _record, pack

    def made(kind, source, ref, *more, count=0):
        return _record((0, 1, SOURCES.index(source), count, pack("A name", ref, "maker", "What it does", *more)), kind)

    assert SEP and SOURCES.index("fastgpu") == 27  # files hold the place in the list, so nothing may move
    package = made("sdks", "pypi-packages", "openai", None, "https://github.com/openai/openai-python", "Apache-2.0", "free", count=9)
    assert package["source_url"] == "https://pypi.org/project/openai/"
    assert package["popularity"] == 9 and not package["attributes"]  # downloads are not stars
    assert made("research", "openreview", "x-1", None, None, None, "free")["website_url"] == "https://openreview.net/forum?id=x-1"
    assert made("skills", "skills-sh", "a/b/c", None, "https://github.com/a/b", None, "free")["source_url"] == "https://skills.sh/a/b/c"
    assert made("mcp-servers", "tanod", "io.a/b")["website_url"].endswith("?q=io.a/b")
    assert made("research", "papercli", "https://aclanthology.org/x/", "https://aclanthology.org/x/", None, None, "free")["website_url"] == "https://aclanthology.org/x/"
    assert made("mcp-servers", "neuronto", "a.b/c", "https://mcp.b.a")["website_url"] == "https://mcp.b.a"
    assert made("skills", "agentskillshub", "o/r", None, "https://github.com/o/r")["repo_url"] == "https://github.com/o/r"


def test_a_kind_can_have_its_own_vocabulary(tmp_path, monkeypatch):
    rows = [*(("skills", "gitskills", 0, f"review-{i}", f"o/r/skills/review-{i}", "o", f"Reviews the frobnication of module {i} before it ships to customers.", ()) for i in range(300)),
            ("tools", "huggingface-spaces", 3, "Résumé Helper", "x/cv", "x", "Writes your cv.", ("mit",))]
    words = {"skills": archive.vocabulary(rows[:300])}
    assert 1000 < len(words["skills"]) <= 32000
    file = tmp_path / "archive.db"
    archive.write(file, rows, {"built": "today"}, words=words)
    monkeypatch.setenv("FYNDAGENT_ARCHIVE", str(file))
    archive.reset()
    skill, tool = archive.page("skills", "", 7, 1)[1][0], archive.page("tools", "", 0, 1)[1][0]  # one kind with, one without
    assert (skill["name"], skill["summary"]) == ("review-7", "Reviews the frobnication of module 7 before it ships to customers.")
    assert (tool["name"], tool["license"]) == ("Résumé Helper", "mit")
    assert archive.get(skill["slug"])["name"] == "review-7" and archive.page("skills", "frobnication", 0, 2)[0] == 300
    row = rows[7]
    assert len(archive.pack(row[3], row[4], row[5], row[6], words=words["skills"])) < 0.7 * len(archive.pack(row[3], row[4], row[5], row[6]))
    archive.reset()


def test_files_from_before_the_vocabularies_still_open(small):
    import sqlite3

    db = sqlite3.connect(small)
    db.execute("DROP TABLE vocabulary")
    db.commit()
    db.close()
    archive.reset()
    assert archive.page("skills", "", 0, 1)[1][0]["name"] == "review-0"


def test_every_entry_says_something_about_its_price():
    from app.catalogue.archive import SOURCES, _record, pack

    for number, source in enumerate(SOURCES):
        ref = "owner/market#plugin" if source == "plugins-atlas" else "owner/name/folder"
        assert _record((0, 1, number, 3, pack("A name", ref, "maker", "What it does")), "skills")["pricing"], source


def test_a_prompt_comes_whole_with_its_author_and_its_topic(tmp_path, monkeypatch):
    text = "Draw a fox.\n\nKeep it {{STYLE}}."
    rows = [("prompts", "gpt-image-cases", 0, "Fox", "7", "@maker", "Image prompt. A fox in any style.", ("https://x.com/maker/status/1", None, "MIT", "free", text)),
            ("prompts", "instructa", 0, "Image upload", "8", "Kevin", "Coding prompt. Upload an image with React.", ("https://a.b/", None, "MIT", "free", "Write it."))]
    archive.write(tmp_path / "a.db", rows, {"built": "today"}, words={"prompts": archive.vocabulary(rows)})
    monkeypatch.setenv("FYNDAGENT_ARCHIVE", str(tmp_path / "a.db"))
    archive.reset()
    asked = {"category": "prompts", "text": "", "filters": {}, "ranges": {}}
    ask = lambda text="", sub=None: [x["name"] for x in archive.go_on({"page": 1, "per_page": 10, "total": 0, "pages": 1, "items": [], "query": {**asked, "text": text}}, sub, "newest")["items"]]  # noqa: E731
    assert ask() == ["Fox", "Image upload"] == ask("image") and ask(sub="image") == ["Fox"] and ask("react", "coding") == ["Image upload"] and ask("react", "image") == []
    _, (found, _) = archive.page("prompts", "", 0, 2)
    said = archive.detail(found["slug"])
    assert said["prompt"] == text and (said["publisher"], said["license"], said["website_url"]) == ("@maker", "MIT", "https://x.com/maker/status/1")
    assert said["source_url"] == "https://github.com/freestylefly/awesome-gpt-image-2" and "prompt" not in archive.page("prompts", "fox", 0, 1)[1][0].get("summary", "")[20:]
    archive.reset()


def test_a_kind_that_came_later_does_not_move_the_others():
    """Files hold the place in this list, and there are files from before."""
    assert archive.KINDS[:30] == tuple(sorted(archive.KINDS[:30])) and archive.KINDS[30:] == ("prompts",)
