"""Measure for checks/misheard-names-found.toml: is the brief right about misheard names?

    misheard_names_found.py CHECKOUT

Prints:

- `claims_search_corrects_spelling`: sentences in `docs/brief.md` saying the search fixes
  misspellings;
- `lookups_described`: how many of the three lookups its Normalize step names;
- `misheard_books_found`: books in `MISHEARD` those lookups find on the live Open Library.

An API that cannot be reached is an error, not a count of 0. Stdlib only: `acceptance.py`
runs it with the machine's Python.
"""

from __future__ import annotations

import json
import re
import sys
import time
import urllib.parse
import urllib.request
from collections.abc import Callable
from difflib import SequenceMatcher
from pathlib import Path

API = "https://openlibrary.org/search.json"
TIMEOUT = 30
TRIES = 3
RETRY = 5
# How alike a result and what was heard must be, title and author each, to be the book.
CLOSE = 0.75

# (title heard, author heard, the book's title, its author's last name)
MISHEARD = (
    ("thinking fast and slow", "daniel kahnemann", "thinking fast and slow", "kahneman"),
    ("sapiens", "yuval harare", "sapiens", "harari"),
    ("antifragile", "nassim talib", "antifragile", "taleb"),
    ("the black swon", "nassim taleb", "the black swan", "taleb"),
)
CLAIM = re.compile(r"\b(?:fix|correct)(?:es|s)\s+(?:the\s+)?misspellings", re.IGNORECASE)
LOOKUPS = ("title and author together", "title alone", "author alone")

Search = Callable[[dict[str, str]], list[dict]]


def words(text: str) -> str:
    """`text` in lower case with punctuation and line breaks as single spaces."""
    return " ".join(re.findall(r"\w+", text.lower()))


def claims(brief: str) -> int:
    return len(CLAIM.findall(brief))


def lookups_described(brief: str) -> int:
    said = words(brief)
    return sum(lookup in said for lookup in LOOKUPS)


def alike(one: str, other: str) -> float:
    return SequenceMatcher(None, words(one), words(other)).ratio()


def closeness(result: dict, title: str, author: str) -> tuple[float, float]:
    """How alike `result` is to what was heard: its title, and its authors' last names."""
    last = words(author).split()[-1]
    names = [words(name).split() for name in result.get("author_name") or []]
    return (
        alike(result.get("title", ""), title),
        max((alike(name[-1], last) for name in names if name), default=0.0),
    )


def find(title: str, author: str, search: Search) -> dict | None:
    """The book the brief's lookups settle on: both, then title alone, then author alone."""
    for query in ({"title": title, "author": author}, {"title": title}, {"author": author}):
        scored = [(closeness(result, title, author), result) for result in search(query)]
        close = [(sum(score), result) for score, result in scored if min(score) >= CLOSE]
        if close:
            return max(close, key=lambda pair: pair[0])[1]
    return None


def books_found(search: Search) -> int:
    found = 0
    for title, author, right_title, right_author in MISHEARD:
        book = find(title, author, search)
        found += book is not None and closeness(book, right_title, right_author) == (1.0, 1.0)
    return found


def open_library(query: dict[str, str]) -> list[dict]:
    asked = urllib.parse.urlencode({**query, "fields": "title,author_name", "limit": "100"})
    for attempt in range(1, TRIES + 1):
        try:
            with urllib.request.urlopen(f"{API}?{asked}", timeout=TIMEOUT) as answer:
                return json.load(answer)["docs"]
        except (OSError, ValueError):
            if attempt == TRIES:
                raise
            time.sleep(RETRY)
    return []


def main(argv: list[str], search: Search = open_library) -> int:
    brief = (Path(argv[0]) / "docs" / "brief.md").read_text(encoding="utf-8")
    print(f"claims_search_corrects_spelling = {claims(brief)}")
    print(f"lookups_described = {lookups_described(brief)}")
    print(f"misheard_books_found = {books_found(search)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
