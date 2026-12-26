"""The brief's claim about misheard names, and the check that measures it on Open Library."""

import importlib.util
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "checks" / "misheard_names_found.py"

spec = importlib.util.spec_from_file_location("misheard_names_found", SCRIPT)
assert spec and spec.loader
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)

BOOKS = [
    {"title": "Thinking, Fast and Slow", "author_name": ["Daniel Kahneman"]},
    {"title": "Moral Thinking Fast and Slow", "author_name": ["Hanno Sauer"]},
    {"title": "Sapiens", "author_name": ["Yuval Noah Harari"]},
    {"title": "Antifragile", "author_name": ["Nassim Nicholas Taleb"]},
    {"title": "The Black Swan", "author_name": ["Nassim Nicholas Taleb"]},
    {"title": "Untitled"},
]


def every_word_must_match(query):
    """Open Library's search as measured on 2026-12-26: one wrong word finds nothing."""

    def has(book, field, value):
        text = book.get("title", "") if field == "title" else " ".join(book.get("author_name", []))
        return set(check.words(value).split()) <= set(check.words(text).split())

    return [book for book in BOOKS if all(has(book, *asked) for asked in query.items())]


def test_the_brief_does_not_say_the_search_corrects_spelling():
    brief = (REPO_ROOT / "docs" / "brief.md").read_text(encoding="utf-8")
    assert check.claims(brief) == 0
    assert check.lookups_described(brief) == len(check.LOOKUPS)


def test_claims_and_lookups_are_read_across_line_breaks():
    assert check.claims("This also fixes\n   misspellings from auto-captions.") == 1
    assert check.claims("The search does not correct misspellings.") == 0
    assert check.lookups_described("the title and author\n   together, then the title alone") == 2


def test_every_misheard_book_is_found_by_the_three_lookups():
    assert check.books_found(every_word_must_match) == len(check.MISHEARD)


def test_a_misheard_name_finds_nothing_with_both_fields_together():
    assert every_word_must_match({"title": "sapiens", "author": "yuval harare"}) == []


@pytest.mark.parametrize(
    ("title", "author"),
    [("the black swon", "nassim talib"), ("sapiens", "becky albertalli")],
    ids=["both misheard", "another author's book"],
)
def test_no_close_match_is_no_book(title, author):
    assert check.find(title, author, every_word_must_match) is None


def test_main_prints_each_measure(tmp_path, capsys):
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "brief.md").write_text("It fixes misspellings.", encoding="utf-8")
    assert check.main([str(tmp_path)], search=lambda query: []) == 0
    assert capsys.readouterr().out.splitlines() == [
        "claims_search_corrects_spelling = 1",
        "lookups_described = 0",
        "misheard_books_found = 0",
    ]


def test_an_api_out_of_reach_is_an_error_not_a_count(monkeypatch):
    calls = []

    def refuse(url, timeout):
        calls.append(url)
        raise OSError("unreachable")

    monkeypatch.setattr(check.urllib.request, "urlopen", refuse)
    monkeypatch.setattr(check.time, "sleep", lambda seconds: None)
    with pytest.raises(OSError, match="unreachable"):
        check.open_library({"title": "sapiens"})
    assert len(calls) == check.TRIES
