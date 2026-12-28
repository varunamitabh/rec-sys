# PROGRESS — where we are, and how to resume

**New session: read this, then [CLAUDE.md](CLAUDE.md), then [docs/ENGINEERING.md](docs/ENGINEERING.md) §11 and the step named under "Resume here".** The orchestrator updates this file after every checkpoint.

- **Phase:** 0, the quality test. No app yet (D-01).
- **Loop:** orchestrator (Opus 5.6) → `feature-builder` (Sonnet 5.6) → `reviewer` (Sonnet 5.6) PASS → commit.
- **Git:** local only, no remote. Work happens on task branches; merging into `main` needs the user's yes.

## Resume here

Setting up. Next: 0.2, the audit of the prototype.

## Log

| Date | What happened | Commit |
|---|---|---|
| 2026-12-27 | Research report delivered; Phase 0 chosen by the user | before history |
| 2026-12-27 | Prototype built: 595 titles, four methods, rating page, scorer, 10 tests. Not reviewed | `43da6c9` |
