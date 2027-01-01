"""Different wordings, and small typing slips, of the same wish must find the same things."""

import pytest

from app.catalogue.query import parse_query


@pytest.mark.parametrize("q", [
    "image generation models", "image generating models", "image genrating models", "image genrating modles", "models that generate images",
    "text to image model", "text-to-image models", "models for creating pictures", "picture generator model",
])
def test_every_wording_of_image_models(q):
    p = parse_query(q)
    assert (p.category, p.filters, p.text) == ("models", {"tasks": ["image-generation"]}, "")


@pytest.mark.parametrize("q,category,filters", [
    ("video generating models", "models", {"tasks": ["video-generation"]}),
    ("vedio generation models", "models", {"tasks": ["video-generation"]}),
    ("text to speech model", "models", {"tasks": ["tts"]}),
    ("speech recognition models", "models", {"tasks": ["stt"]}),
    ("image generation tools", "tools", {"functions": ["image"]}),
    ("text to speech", "voice", {}),
])
def test_other_wishes(q, category, filters):
    p = parse_query(q)
    assert (p.category, p.filters) == (category, filters)


def test_without_a_kind_the_words_search_everything():
    p = parse_query("image generator")
    assert (p.category, p.filters, p.text) == (None, {}, "image generator")


def test_a_job_without_a_kind_also_finds_what_does_it_under_another_name():
    assert parse_query("image generator").does == {"tasks": ["image-generation"], "subcategories": ["image-generation"]}
    assert parse_query("cat image generator").does == {}  # more words than the job itself: only the words count
    assert parse_query("speech to text").does["tasks"] == ["stt"] and parse_query("text to speech").does["tasks"] == ["tts"]


def test_accents_and_other_alphabets():
    assert parse_query("résumé").text == "resume" and parse_query("图像生成").text == "图像生成"
    assert parse_query("gmail connector").category == "mcp-servers"


@pytest.mark.parametrize("name", ["agenta", "langchain", "chroma", "claude", "cohere", "codex", "modal", "mastra"])
def test_product_names_are_left_alone(name):
    assert parse_query(name).text == name


@pytest.mark.parametrize("q,text", [
    ("logo prompt", "logo"), ("prompts for coding", "coding"), ("free image prompts", "image"), ("text to video prompts", "text video"), ("coding agent prompts", "coding agent"), ("prompts", ""),
])
def test_prompts_are_asked_for_by_what_they_are_about(q, text):
    p = parse_query(q)
    assert (p.category, p.filters, p.ranges, p.text) == ("prompts", {}, {}, text)
    assert parse_query("gpu 70b coding", "prompts").text == "gpu 70b coding"  # inside the section nothing is a filter


def test_a_prompt_as_part_of_something_else_is_no_prompt():
    assert parse_query("prompt injection scanner").category != "prompts"
    assert parse_query("prompt engineering tool").category != "prompts"
