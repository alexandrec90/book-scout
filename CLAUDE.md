# Book Scout

Extract book and author recommendations from video transcripts, with a web dashboard

## Tech Stack

| Layer | Choice |
| --- | --- |
| Language | Python 3.12 |
| Database | PostgreSQL |
| ORM / Migrations | SQLAlchemy 2 (async) + Alembic |
| Container | Docker + Docker Compose |
| Front-end | React (TSX) + Vite |
| Tests | pytest |
| Lint | ruff |

## Parallel worktrees and the dev server

Two agent sessions run at once, each in its own worktree, each running `npm run dev`.
`frontend/src/worktreePort.ts` derives a port offset from the checkout's own directory
name, so the static checkout keeps the conventional port and a worktree gets its own with
nothing configured — the only thing that works across every way a worktree is cut
(`claude --worktree`, `codex --worktree`, devkit's task, and Remote Control), because
most of them run no project code at the time. Wire it into `vite.config.ts` as that
file's docstring shows, and keep `strictPort: true`: the offset is a hash, and without
it a collision slides the second server onto a port nobody asked for and serves the
wrong branch's app.

**The file is devkit's, not this project's.** It is vendored by `sync-devkit.py` and
drift-checked like every other harness file: it arrives on the first
`python scripts/sync-devkit.py --pull` after `.devkit.toml` says `[frontend] enabled =
true`, at that section's `src`. Edit it in devkit and pull; a local edit is reported as
drift by the PR gate.

## Environment Variables

See `.env.example` for every variable. `.env` is gitignored and holds this
checkout's ports and credentials.

## Tooling

> Everything in this section needs the local Docker Desktop daemon. If it isn't
> running, make the code change and defer container/stack verification until it is
> (or to CI). Run `docker ps` first — an `npipe`/daemon error means Desktop is stopped.

### Scripts and the vendored harness

Both are covered by **`.claude/rules/engineering.md`** — script conventions (pure
importable functions, stdlib-only hooks, tests in the same change), the failure-artifact
rule, and how the `.devkit.toml` seam works. That file is vendored from
[devkit](https://github.com/alexandrec90/devkit) and drift-gated, so it is the
authority; this file does not repeat it.

### Scripts devkit dispatches

devkit runs this project's scripts in two ways: its dispatcher,
`devkit_project.py --project <this project> <action>`, and its scheduled jobs (the
test tiers, `scripts/e2e.py`, `scripts/deploy.py`). The contract they rely on is
`scripts/run-tests.py`, `scripts/lint-all.py` and `scripts/sync-codex-context.py` at
those paths, accepting their usual arguments; `devkit_project.py --check` reports a
checkout that has stopped satisfying it. A one-off task is a script under `scripts/`,
never an editor task file.

What the dispatcher starts, like `scripts/deploy.py` under the scheduler, is
`python <script>` under the machine's `python`, not this project's `.venv`, with no
console. Such a script imports only the standard library
until it has handed itself to the `.venv`, as `scripts/run-tests.py` does, and it
cannot rely on Ctrl+C: one that serves until stopped has to watch for its parent going.

### Failure artifacts (fix from a file, not from the terminal)

Any task or script whose failures an agent is expected to act on must persist the
failure to a **parseable artifact file** under `logs/`. Never rely on streamed
terminal output — it scrolls away and buries the signal. Keep the terminal to a
status line plus the artifact path; put everything needed to diagnose in the file.
Write the artifact on failure too, not just success, and overwrite per run.

### Docker subprocess calls

- **`docker compose exec` must use `-T`** — without it a pseudo-TTY is allocated and
  the subprocess handle can outlive the command, leaving the caller hung.

## Testing

**`.claude/rules/engineering.md`** is the authority: tests ship in the same commit,
every testable unit of logic is covered, regression test first, targeted runs locally
and full runs in CI.

Add this project's specifics *below* — fixtures, isolation rules, markers, what to mock
and where — but do not restate the policy above. It is vendored and drift-gated; a copy
here is a fork that will disagree with it the first time either is edited.

## Guardrails

Baseline guardrails — including the instruction-file feedback loop (**never silently
work around a bad instruction**) — are in `.claude/rules/engineering.md`. Rules for
writing skills and rules themselves are in `.claude/rules/authoring.md`. Cross-reference
this project's own scoped rules here, one line each.
