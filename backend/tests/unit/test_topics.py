"""A topic of a section goes on in the archive with the words of that topic."""

from app.catalogue import archive, topics
from app.catalogue.taxonomy import BY_SLUG, _slug


def _ask(monkeypatch, tmp_path, subcategory=None, filters=None, text="", ranges=None, sort="relevance", names=()):
    rows = [("agents", "allagents", 9, "mailer", "a/mailer", "a", "Answers emails for you", ()),
            ("agents", "allagents", 8, "caller", "a/caller", "a", "Books tables on Slack", ()),
            ("agents", "allagents", 7, "surfer", "a/surfer", "a", "Clicks through a browser", ()),
            ("agents", "allagents", 6, "other", "a/other", "a", "Plays chess", ())]
    where = tmp_path / f"{len(list(tmp_path.iterdir()))}.db"
    archive.write(where, rows, {"built": "x"})
    file = archive.File(where)
    monkeypatch.setattr(archive, "_files", lambda: [file])
    monkeypatch.setattr(archive, "_fresh", lambda: None)
    monkeypatch.setattr(archive, "keep_fresh", lambda: None)
    mine = {"page": 1, "per_page": 10, "total": len(names), "pages": 1, "items": [{"slug": n, "name": n} for n in names],
            "query": {"category": "agents", "text": text, "filters": filters or {}, "ranges": ranges or {}}}
    return archive.go_on(mine, subcategory, sort, text)


def test_a_topic_goes_on_after_the_database(monkeypatch, tmp_path):
    found = _ask(monkeypatch, tmp_path, "communication", names=("mine",))
    assert [x["name"] for x in found["items"]] == ["mine", "mailer", "caller"]
    assert (found["total"], found["with_filters"]) == (3, 1)
    assert [x["name"] for x in _ask(monkeypatch, tmp_path, "communication", text="tables")["items"]] == ["caller"]


def test_kinds_of_agents_go_on_too(monkeypatch, tmp_path):
    assert [x["name"] for x in _ask(monkeypatch, tmp_path, filters={"agent_type": ["browser"]})["items"]] == ["surfer"]


def test_what_words_cannot_tell_stays_with_the_database(monkeypatch, tmp_path):
    for asked in ({"subcategory": "specialised"}, {"filters": {"memory": [True]}}, {"filters": {"agent_type": ["general"]}},
                  {"filters": {"agent_type": ["browser"], "memory": [True]}}, {"subcategory": "browser", "filters": {"language": ["python"]}},
                  {"subcategory": "browser", "ranges": {"stars": [1, None]}}):
        assert _ask(monkeypatch, tmp_path, names=("mine",), **asked)["total"] == 1, asked


def test_every_topic_with_words_is_a_topic_of_its_section():
    found_by_sources = {("agents", "communication")}  # not in the menu, but entries have it
    for category, words in topics.WORDS.items():
        known = {_slug(s) for s in BY_SLUG[category].subcategories}
        assert {t for t in words if (category, t) not in found_by_sources} <= known, category
        assert all(one.strip() for w in words.values() for one in w.split("|")), category
    assert set(topics.AGENT_TYPES.values()) <= set(topics.WORDS["agents"])
