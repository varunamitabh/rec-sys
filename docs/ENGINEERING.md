# Engineering practices

Read this before any feature, fix or data change. It ranks above habit and below the user's explicit instructions. If a rule here conflicts with what the user asks, ask them.

Adapted from the user's Red Queen project (2026-12-27). What changed and why is in D-06.

**Why it is strict.** The project's one important number is "are these picks better?", and it is easy to get a flattering answer by accident. It has already happened here in small ways:

- a book called *The White Tiger* matched a page listing animals, and *The Lightning Thief* matched the film;
- an adaptation (*Mahabharata* → *Mahabharat*) got through the "same story" filter with every test passing;
- a chat reply described some picks of the method under test before the user had finished rating blind;
- the page promised that 15 rated titles was "a useful amount", when at 15 the test would miss most real differences.

---

## 1. Principles

1. **Start from what must be true.** What is the smallest change that fully solves this, and how will I *prove* it does?
2. **Simple first.** A function before a class, a dict before a framework. Add an abstraction only when a second real caller exists today.
3. **Minimal and complete.** Nothing speculative, but edge cases, error paths and tests are never optional.
4. **Honest measurement over a better number.** Never make a result look better by tuning on it, dropping awkward cases quietly, or changing what counts.

## 2. Workflow: plan, approve, execute

**2.1 Plan.** Before any code, each step in PLAN.md states its goal, approach, files, edge cases, checkpoint, and effect on results.

**2.2 Approve.** The user's yes is needed for:

- a new task or phase, or a change to an approved one;
- anything that changes the pass rule, the methods' picks, the weights, the profiles, the starting titles or what a rating means;
- any download, install, new dependency or new data source;
- merging into `main`, and pushing anywhere.

Trivial doc edits by the orchestrator need no approval.

**2.3 Each builder executes one step at a time.** Failing test first, then the least code that passes, then the checkpoint, then re-read the diff. Never start the next step while this one is red. If a checkpoint fails twice for an unclear reason, stop and find the cause.

## 3. Evidence and invariants

### 3.1 Three kinds of evidence

| Tier | What it is | Who runs it | What it can prove |
|---|---|---|---|
| **L** | `pytest`, offline, seconds | Builder, then reviewer | Logic, formats, statistics, error handling |
| **R** | A real run: network, local model, or the page in a real browser | Orchestrator | That Wikipedia, Ollama and the browser behave as the tests assume |
| **H** | The user's blind ratings | Only the user | Whether the picks are good |

A claim about a real service or browser is **unverified** until a Tier R run confirms it. **No test, agent or model can stand in for Tier H.** Nobody but the user judges whether picks are good, and "the picks look sensible" is never evidence.

Tier L, from the root of the checkout under test:

```
/opt/anaconda3/bin/python -m pytest -q tests
```

Scripts find their data relative to their own file, and tests import from the `src/` beside them, so a worktree tests its own code. Check it once per session: `python -c "import sys; sys.path.insert(0,'src'); import recommend; print(recommend.__file__, recommend.DATA)"` must print paths inside the worktree.

### 3.2 Rules for tests

- **See it fail first,** on the behaviour and not on an import error. A test never seen failing proves nothing. If a test was written after the code, show it failing against a deliberately wrong version (a *mutant*) in a scratch copy.
- **Name the bug it catches.** If you can't, delete it.
- **Work out expected values by hand,** never by copying the code's output.
- **Say where a fake's behaviour comes from** (docs, a cached response), or mark it `UNVERIFIED` and list it in PROGRESS.
- **Forbidden:** always-true assertions; loosened tolerances; skipped tests; network access; writing to real files in `data/`, to `rate.html` or to browser storage (use `tmp_path`).
- **Fixed seeds.** The whole suite stays under a minute.

### 3.3 Invariants (every diff is checked against these)

- **I1 The user rates blind.** `rate.html` holds no method names, scores or order that hints at a method. No doc outside `data/`, commit message, reply or agent report to the user links a pick to a method before their ratings are scored.
- **I2 The user's ratings are never lost.** No code deletes or overwrites earlier answers: not the browser key `blind-ratings-v1`, not a `ratings*.json`. A new page must carry old answers over. Browser checks run on a copy with a different storage key. `rate.html` in the main checkout changes only through an approved merge.
- **I3 Frozen before scored.** Weights, profiles, the starting titles, `chatbot_picks.txt` and the pass rule (DESIGN §4) don't change because of any output or rating. A real defect in them goes to the user first.
- **I4 Open data only** (D-03). Every source has a licence that allows public reuse, is listed in DESIGN §6, and is credited. The project calls no company's AI service.
- **I5 Every method competes on equal terms.** Same catalogue, same filter, two picks per medium. The set of methods is explicit: a missing input stops the run and never quietly drops a method.
- **I6 Nothing disappears quietly.** Unfinished titles, "Don't know" answers, left-out titles and failed lookups are counted and printed.
- **I7 Reasons are true.** An explanation uses only tags and links that both titles have.
- **I8 Every title is verified.** One real Wikidata item of the right medium, no duplicates, and `catalogue.json` in step with the profile files.
- **I9 Every score carries its number of titles and an interval.** Under the minimum in DESIGN §4, no score is shown.
- **I10 Origins are labelled.** Anything written by a model (the profiles, the chatbot picks) says so wherever it is described.

## 4. Code rules

- **Delete, don't comment out.**
- **Pure Python with numpy and scikit-learn.** A new dependency needs a DECISIONS entry and the user's yes.
- **Fail loudly.** No bare `except`, no `except Exception: pass`, no default that hides a missing value. Name the bad value in the message. A script that finds problems exits non-zero.
- **Be polite to public services.** One request at a time, batched, cached, honouring Retry-After. Never go around a rate limit or a bot check.
- **Quote paths.** The repo path may contain spaces.
- **Say why in comments, not what.** History belongs in the logs.

## 5. Edge cases (cover each that applies, or say why not)

- **Sizes:** no ratings, one title, all titles, a method with no known picks on a title.
- **Answers:** all "Don't know"; half-finished titles; a rated pick that no method makes any more; ties; every difference equal.
- **Titles:** same name in two media; punctuation such as `Steins;Gate`; non-Latin letters; redirects; disambiguation pages; very short articles.
- **Browser:** first visit, returning visit, old storage format, storage blocked, two tabs open.
- **Services:** 429, timeout, partly filled cache, empty reply, model not installed, wrong number of vectors.
- **Repeatability:** seeds, and the order of sets and dicts.

## 6. Failure patterns (mandatory review list)

| # | Pattern | How it happened, or nearly did | Check |
|---|---|---|---|
| P1 | Wrong page behind a right-looking name | *The White Tiger*, *The Lightning Thief* | Type, disambiguation and duplicate checks stay on and are tested |
| P2 | A check too loose to fail | The type pattern for books accepts any "series" or "story" | Try a wrong input against every check |
| P3 | A filter that misses a case silently | *Mahabharata* → *Mahabharat*, found by looking and not by a test | Search the real catalogue for near-misses, in both directions |
| P4 | A method that vanishes | `embedding` is dropped without a word if its file is missing | I5: explicit list, loud failure |
| P5 | Breaking the blind | A chat reply named picks; the README's example command printed one title's picks | I1 |
| P6 | Losing the user's work | Rebuilding the page while ratings exist | I2, with a test that starts from old storage |
| P7 | Looking good by being obscure | "Don't know" is left out of averages | Show its share per method |
| P8 | Stopping when it looks good | Scores visible after 10 titles | I9, one verdict |
| P9 | Too few cases to tell | "15 is a useful amount" | State what size of difference the test can see |
| P10 | One source judged against itself | Profiles and chatbot picks both come from Claude | Never call that comparison a win over "AI" |
| P11 | Stale docs | A comment, doc or flag that describes old behaviour | Grep every name you change, docs included |
| P12 | Success reported after a failure | `catalogue.py` prints problems, writes the file anyway and exits 0 | Exit codes tested |
| P13 | A slow or throttled service taken for a broken one | Wikipedia 429s, Wikidata lag | Wait and resume from the cache; don't loop |

## 7. Results

- Every number goes in RESULTS.md with its command, commit, date and number of cases.
- A change to picks, weights, profiles, catalogue, filter, rating scale or scoring gets a `!! CHANGES RESULTS` line naming what is no longer comparable.
- A change to the ratings file or browser storage gets a `!! CHANGES RATINGS FORMAT` line, and old ratings must still load.

## 8. Review

After each step and before its commit, the `reviewer` agent audits the diff ([../.claude/agents/reviewer.md](../.claude/agents/reviewer.md)). A builder never reviews its own work. Every BLOCKER is fixed before the commit; NITS are listed and may stay.

## 9. Where things are written down

| Question | File | Who writes it |
|---|---|---|
| What and why, overall | DESIGN.md | Orchestrator |
| How and where, in the code | IMPLEMENTATION.md | Builder, in the same step |
| What next, and how we'll know it's done | PLAN.md | Orchestrator |
| Why this and not that | DECISIONS.md | Orchestrator |
| What a run showed | RESULTS.md | Builder for code changes, orchestrator for runs |
| Where we stopped | PROGRESS.md | Orchestrator, after every checkpoint |
| What was tried while building | `dev/<task>/BUILD_LOG.md` | Builder |

## 10. A step is done when

- [ ] it was approved where §2.2 says so;
- [ ] its tests were seen failing for the right reason, and pass now;
- [ ] §5 and §6 were checked;
- [ ] any Tier R check has been run, or is listed as not run;
- [ ] the reviewer returned PASS;
- [ ] IMPLEMENTATION, RESULTS, PLAN and PROGRESS are up to date;
- [ ] the report says what was verified, how, and what was not.

## 11. Orchestration

### 11.1 Roles

| Role | Model | Does | Never does |
|---|---|---|---|
| Orchestrator (the main session) | Opus 5.6 | Plans, researches, talks to the user, keeps docs, runs Tier R checks, commits | Edits code, tests or profiles |
| Research helper (`general-purpose` agent, `model: opus`) | Opus 5.6 | Answers one research question with sources, when it would fill the orchestrator's context | Edits files |
| `feature-builder` | Sonnet 5.6 | Builds one step | Commits, reviews, starts the next step |
| `reviewer` | Sonnet 5.6 | Audits one diff | Edits files |

The agent files pin the exact model id. Don't pass a `model` when starting `feature-builder` or `reviewer`: it would override the pin.

**If the app says an agent type isn't found** (it happened on 2026-12-27, in the session that created the files), start a `general-purpose` agent with `model: sonnet` and `effort: high`, and make its first instruction to read the agent file and follow it as its own. The tool limits are then a promise and not enforced, so check `git status` in both checkouts afterwards. Later the same day the app listed both agents by name, so try the names first.

### 11.2 Layout

- **Main checkout:** the folder holding this repo, branch `main`. It has the only current copy of the docs, and the `rate.html` the user is using.
- **Task worktree:** `git worktree add ".worktrees/<task>" -b xm-<task> main`, from the main checkout. `.worktrees/` is git-ignored. If the repo folder is moved, run `git worktree repair`.
- **The cache isn't in git.** A step that needs `data/cache/` gets a copy from the orchestrator: `cp -Rc data/cache ".worktrees/<task>/data/cache"`.

### 11.3 The loop

1. At most three agents at once: two `feature-builder`s and one `reviewer` (user's rule, 2026-12-28). It is a maximum, not a target.
   - Two steps, of one task or of two, may be built at the same time only if they edit no file in common and neither needs the other's result. Each gets its own worktree and branch. A doc that both would change is written by the later step, and the PLAN says so.
   - The reviewer audits one finished step at a time, in a worktree where nothing is being built. It may run while builders work elsewhere. A second finished step waits its turn.
   - A step built on its own branch is merged into the task branch after its PASS and commit, and the full suite is run again there.
2. Start `feature-builder` with: the main checkout's path, the worktree's path, the base commit, the step's text, and the doc sections it must meet.
3. On `DONE`, start `reviewer` with the same. `NEEDS_USER` and `BLOCKED` go to the user.
4. On `FAIL`, start a fresh builder with the exact blockers, then a fresh reviewer. After a second `FAIL` on the same step, stop and ask the user.
5. On `PASS`, commit in the worktree as `<task>/<step>: <summary>`. Commit messages are one or two short lines saying what changed, and never name Claude as co-author or contributor (user's rule). Then update PROGRESS, PLAN and DECISIONS on `main` and commit those by name.
6. Run the step's Tier R check and record it. A mismatch is a new defect.
7. Merge into `main` only on the user's yes, after every step has passed and a reviewer has audited the whole branch.
8. **Audit:** to check commits no reviewer has seen, start `reviewer` with `AUDIT` and the range.

### 11.4 Keeping context small

- Agents answer in at most 15 lines, with no file contents or logs.
- The orchestrator reads docs, `git log` and `git diff --stat`. For anything inside the code it asks an agent, or reads the few lines a decision depends on.
- At about 60% of its context, a builder writes a HANDOFF section in its build log and stops, and a reviewer returns INCOMPLETE. The orchestrator updates PROGRESS.md and asks the user to start a new session with "Resume from PROGRESS.md".

### 11.5 Tier R check block

A step that depends on a real service or browser ends with this, in the build log:

```
REAL CHECK <task>/<step>
PURPOSE: <what the tests could not prove>
COMMAND: <exact command or browser steps>
PASS IF: <what confirms it>
FAIL IF: <what refutes it>
```

### 11.6 Lint

On changed Python: `ruff check --isolated --target-version py310 --select E9,F,B,BLE,S110 <files>` reports nothing. No reformatting of code that wasn't changed.
