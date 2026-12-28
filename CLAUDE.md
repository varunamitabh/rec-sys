# Project instructions (cross-media recommender)

**New session? Read [PROGRESS.md](PROGRESS.md) first.** It says where work stopped and what to do next.

Before any feature, fix or data change, read and follow [docs/ENGINEERING.md](docs/ENGINEERING.md). Its invariants (§3.3) and failure patterns (§6) apply to every diff.

Work follows the loop in ENGINEERING §11:

1. an **orchestrator** session on Opus 5.6 plans, researches, keeps the docs and commits. It never edits code or tests;
2. the `feature-builder` agent (Sonnet 5.6) builds one step, tests first;
3. the `reviewer` agent (Sonnet 5.6) must return PASS;
4. the orchestrator commits a checkpoint and updates PROGRESS.md.

Documents:

- Where things stand, next steps, open questions: [PROGRESS.md](PROGRESS.md)
- What we are building and why: [docs/DESIGN.md](docs/DESIGN.md)
- How the code works today, and where: [docs/IMPLEMENTATION.md](docs/IMPLEMENTATION.md)
- Tasks, steps and checkpoints: [docs/PLAN.md](docs/PLAN.md)
- Decisions, with alternatives and reasons: [docs/DECISIONS.md](docs/DECISIONS.md)
- Runs and what they showed: [docs/RESULTS.md](docs/RESULTS.md)

Hard limits:

- **The user is rating blind.** Never tell them, or write in any doc except `data/`, which method made which pick until their ratings are scored (I1).
- **Never touch the user's ratings**: not the browser storage behind `rate.html`, not a saved `ratings*.json` (I2).
- Never tune weights, profiles or picks to make a result look better (I3).
- Open or openly licensed data only. No company APIs, no scraping of review sites, no AI service called by the project (I4).
- Never download or install anything without the user's yes. Never push to a remote, and merge into `main` only on their yes.
- The repo path may contain spaces. Quote every path.
