# Book Scout: project brief

## Purpose

Videos such as interviews, podcasts and reading vlogs often recommend books in passing.
Book Scout finds those recommendations. You paste video or playlist links into a web
dashboard, and it returns a table of the books and authors mentioned, with a timestamped
link to the moment each one comes up.

## Scope

**In**
- Dashboard: a box for links (single videos, several videos, or a playlist), a run
  button, live progress for each video, and a results table.
- Results table columns: title, author, the videos that mention it, a timestamped link for
  each mention, recommendation strength (endorsed / mentioned / criticized), confidence,
  and a short supporting quote.
- An aggregate view: the books mentioned across all processed videos, ranked by number of
  mentions and by strength.
- CSV export of either view.

**Out (for now)**
- Video platforms other than the one that hosts the links.
- Audio transcription (Whisper and similar) for videos with no captions. Those videos are
  reported as skipped.
- User accounts. This is a single-user, local tool.

## Pipeline

1. **Resolve links**: turn each link into video IDs. A playlist expands to its videos.
2. **Fetch the transcript** with `youtube-transcript-api`, which gives timestamped
   segments. `yt-dlp` caption download is the fallback. Transcripts are cached in Postgres
   by video ID.
3. **Extract**: send the transcript, in chunks if it is long, to the Claude API with a
   structured-output (JSON schema) request. Each item returned has title, author, quote,
   start time, strength and confidence.
4. **Normalize**: match each title and author against the Open Library search API to get
   the canonical title, author and work ID. The search usually returns
   nothing when a word is misspelled, as auto-captions often do to names, so look up the
   title and author together, then the title alone, then the author alone, and keep the
   result closest to what was heard. An item with no close match, such as one with both title and author
   misheard, is kept and flagged as unverified.
5. **Store**: write mentions to Postgres, keyed by video ID and work, so a video is never
   processed twice and the aggregates can be queried.

## Key decisions

- **An LLM extracts the mentions, not regex or NER.** Speakers refer to books loosely
  ("that Kahneman one", "his stuff on antifragility"), so pattern matching misses most of
  them.
- **Open Library is used for normalization**: it is free, needs no API key, and covers
  most of what a speaker would recommend.
- **Postgres caches transcripts and results**: running the same videos again costs
  nothing, and mentions can be aggregated across videos.
- **Requests run from the user's own connection**: the transcript endpoints rate-limit
  cloud IPs, so the service is meant to run locally in Docker.
- **Secrets**: the Claude API key goes in `.env`, which is never committed.

## Open questions

- Which Claude model gives the best cost and recall for extraction? Measure it on a small
  labelled set of transcripts.
- How long should a chunk be, and how much should chunks overlap, for long (2–3 h)
  transcripts?
- Should a run process videos in the background (a job queue), or is in-process async
  enough for a few dozen videos?

## First milestones

1. Transcript fetcher and cache, with tests that use recorded fixtures.
2. Extraction prompt and schema, plus a small evaluation set of hand-labelled transcripts.
3. Open Library normalizer.
4. API endpoints: submit links, poll progress, list results, export CSV.
5. Dashboard UI: link input, progress, results table, aggregate view.
