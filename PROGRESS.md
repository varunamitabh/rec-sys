# PROGRESS — where we are, and how to resume

**New session: read this, then [CLAUDE.md](CLAUDE.md), then [docs/ENGINEERING.md](docs/ENGINEERING.md) §11 and the PLAN step named below.** The orchestrator updates this file after every checkpoint.

- **Phase:** 0, the quality test. No app yet (D-01).
- **Loop:** orchestrator (Opus 5.6) → `feature-builder` (Sonnet 5.6) → `reviewer` (Sonnet 5.6) PASS → commit.
- **Git:** public repo `https://github.com/varunamitabh/rec-sys.git` (`origin`), with `main` and `xm-t1-blind-test`. Further pushes need the user's yes. Work happens on task branches; merging into `main` needs the user's yes.

## Resume here (state on 2026-12-28, fourth session)

**T1 is merged into `main`** with the user's yes (2026-12-28; local only, not pushed). The branch audit passed, and all 1,305 tests pass on `main`. Now T2:

1. **The user opens `rate.html`** in the browser they rated in and checks that their earlier answers are there. If they aren't, stop: nothing is lost (the old key is never written, and there is a saved file). Not confirmed yet.
2. **The user rates** at least 30 usable titles, about 38 of the 50 at their current rate, and presses **Save ratings** at the end.
3. **Score once** (PLAN 2.2), with the newest saved file, only when the user says they are finished. The first verdict is final.

The picks, weights and page are frozen from here (I3): a change to any of them needs new starting titles or the user's decision. Don't run `src/build_test.py`.

## Where T1 stands

| Step | What | State |
|---|---|---|
| 0.2 | Audit of the prototype | Done: FAIL, 13 findings (RESULTS R5) |
| 1.1 | Text model as an explicit fifth method | **Done**, `ff142be` on `xm-t1-blind-test`, PASS, real check passed |
| 1.4 | Story text and right pages | **Done**, `fbf980d` on `xm-t1-blind-test`, PASS on the second review, real check passed |
| 1.5 | "Same story" filter | **Done**, `24e9fda` on `xm-t1-blind-test`; PASS on a focused review after three full ones |
| 1.7 | People as a signal | **Done**, `f4e91c9` on `xm-t1-blind-test`, PASS on the first review, real check passed |
| 1.2 | Scorer follows the pass rule | **Done**, `4d12985` on `xm-t1-blind-test`; PASS on a focused review after two full ones |
| 1.3a | Descriptions | **Done**, `8d2aa6e`, merged into `xm-t1-blind-test`; PASS on a focused review after two full ones |
| 1.3b | Page keeps earlier answers | **Done**, `f5e994f`; PASS on the second review, real check passed |
| 1.8 | Finer rating scale, descriptions | **Done** in 1.2, 1.3a and 1.3b |
| 1.6 | Rebuild once, and freeze | **Done**, `06b1228`; branch audit PASS, merged into `main` |

## Questions for the user

Answered on 2026-12-27: the scale, the saved answers and the descriptions (D-14), and people as a small capped bonus (D-15).

Answered in the third session: the size of the people bonus (D-15), where descriptions come from (D-17), and the end product, a platform with user profiles (D-16).

The 30-title minimum was confirmed for the new scale on 2026-12-28 (D-08). The user first saw figures that were too optimistic, then the corrected ones (25% to 46% for a 0.3-point advantage, 63% to 89% for 0.45); 30 stands unless they change it. Nothing is open for T1. For Phase 2, not now: how people sign in, where their data lives, and who pays for hosting.

## Watch out for

- **The user is rating blind (I1).** Don't tell them which method made a pick.
- **Their ratings:** `ratings-2026-12-27.json` in this folder (git-ignored, a copy of the file in Downloads) and the browser storage behind the old `rate.html`. Never edit either (I2). The first session saw the answers; don't open them to guide a fix. When the user said they had backed up (2026-12-28), the only saved files found on this Mac were these two from 2026-12-27; the old answers also stay in the browser.
- **The first verdict is permanent.** The new scorer writes `data/verdict.json` the first time it sees 30 usable titles. Any test or browser check of scoring runs in a scratch copy, never in a checkout. Don't git-ignore that file.
- **UNVERIFIED in a real browser:** full storage (assumption A2 in `tests/page_stand_in.js`). Blocked storage was seen to work (RESULTS R8).
- **What the user will notice on the new page:** a new title order, OK answers blank, about 24 picks per title.
- **Descriptions:** 504 of 595 have a premise sentence. About 17 of the rest have a clear one the rule misses (*Fargo* is one). Known limits are in `dev/t1-descriptions/BUILD_LOG.md` on the branch. Run `src/describe.py` again after any change to the catalogue's pages.
- **`main` now has the real page and scorer.** Don't run `src/build_test.py` at all, or `src/score.py` before the user has finished rating.
- **`data/embeddings.npz` matches the clean story text** (about 2 minutes to make). Any change to a title or its story means running `src/embed.py` again, with Ollama running.
- **Rating effort:** at the current rate, 30 usable titles means rating about 38 of 50 (RESULTS R6).
- **Weak tests are what fails reviews here.** All four full-review FAILs in 1.4 and 1.5 were for tests that a broken version would pass, never for wrong behaviour. Ask the builder from the start to break every line it adds or changes, one at a time, and to use realistic test data (real method names, texts longer than the 3,000-character fallback).
- **Agents:** both are listed by name in the app. If not, see the fallback in ENGINEERING §11.1.
- **Per-method counts of the rebuild** are in `data/rebuild_counts.md`. Never quote them to the user before the verdict (I1). The research report in the repo folder (line 105) also ties some title pairs to an early method.
- **The task worktrees and branches are still there.** `main` has everything in them, including the 78 cache files. Remove them only on the user's yes.
- **Before any push:** older commits, now also in `main`'s history, hold a local folder path in the build log. Removing it from history needs a rewrite, and the user's yes.
- **Leftovers** (not blocking): no test ties the committed `rate.html` to `data/answer_key.json` (they agreed at the audit); no test notices if a `same_story.json` group only joins across media.
- **Debatable pairs, left alone:** still joined: *Daredevil* / *Black Panther*, *Excalibur* / *The Once and Future King*, the *Iliad* / *Odyssey*. Still apart: *The Way of Kings* / *Mistborn*, *Ico* / *Shadow of the Colossus* / *The Last Guardian*. The user has been told and hasn't asked for a change.
- **Known limits of the story text:** some writing about the making of a work remains; *Fargo* keeps its "true story" disclaimer; most of *The First Law*'s text is about the later stand-alone books. No rule is written for one title.
- **UNVERIFIED test fake:** a page with no Wikidata item in `tests/test_catalogue.py`; no cached page lacks one.

## If the folder was moved

- **Copy the hidden folders too.** The first move left out `.git` and `.claude`; they were restored from the first session's workspace.
- Paths in the docs are relative, so they still hold. Check that `git log` works and that `data/cache/` came along. It is only a cache: without it, `src/catalogue.py` downloads everything again, slowly.
- **Reloading `rate.html` from a new place may show no answers,** because some browsers store them per file path. The saved file is the backup.

## GitHub

- **The repo is public.** `data/answer_key.json` shows who picked what: the user shouldn't browse `data/` there before the verdict.
- Before the first push the history was rewritten with the user's yes: no Claude co-author lines, and a GitHub no-reply address in place of the real email. This repo's git config uses that address too. **Commit ids from before 2026-12-27's rewrite no longer exist here**; the old history is in `rec-sys-history-backup-2026-12-27.bundle` in the home folder, which must stay private.
- Ratings files and the cache are git-ignored and stay local.
- The Wikipedia text in `data/catalogue.json` may be public with credit (README has it). The project's own code has no licence file yet.

## Log

| Date | What happened | Commit |
|---|---|---|
| 2026-12-27 | Research report delivered; Phase 0 chosen by the user | before history |
| 2026-12-27 | Prototype built: 595 titles, four methods, rating page, scorer, 10 tests | `9f0132e` |
| 2026-12-27 | Docs, agents and rules set up (T0/0.1) | `4885ecc` |
| 2026-12-27 | Prototype audited: FAIL. User chose to fix the inputs once (D-12) | `984c771` |
| 2026-12-27 | T1/1.1 built, reviewed (PASS) and checked with the real model | `ff142be` (branch) |
| 2026-12-27 | User sent 14 rated titles, asked for a finer scale and for actors and directors to count | `2ee62c4` |
| 2026-12-27 | Lost git history restored; user settled the scale, saved answers, descriptions and people bonus | `4b69ec1` |
| 2026-12-27 | T1/1.4 built, story rule refined with the user's yes, reviewed (FAIL, then PASS), vectors remade | `fbf980d` (branch) |
| 2026-12-27 | History cleaned and first push to GitHub | this commit |
| 2026-12-27 | T1/1.5 built and reviewed (three FAILs for missing tests, then PASS); same-story pairs 390 → 126 | `24e9fda` (branch) |
| 2026-12-27 | User described the end product (a platform with profiles), and settled the people bonus and descriptions | this commit |
| 2026-12-28 | T1/1.7 built and reviewed (PASS). The user was told that names can also come from an English Wikipedia title, added after the first real run stopped at one unnamed actor | `f4e91c9` (branch) |
| 2026-12-28 | T1/1.2 built and sent for review; simulation redone for the 0 to 3 scale (R7); the user kept 30 as the minimum | this commit |
| 2026-12-28 | First review of T1/1.2: FAIL, one blocker in the simulation, none in the scorer. Stopped there at the user's request | this commit |
| 2026-12-28 | User allowed two builders and one reviewer at once (D-18); step 1.3 split | `5179074` |
| 2026-12-28 | T1/1.3a built and reviewed (two FAILs, then PASS on a focused review) | `8d2aa6e` (branch) |
| 2026-12-28 | T1/1.2 closed: "Don't know" added to the simulation, interval pinned (second FAIL, then PASS on a focused review) | `4d12985` (branch) |
| 2026-12-28 | T1/1.3b built (interrupted once by a usage limit), reviewed (FAIL, then PASS) and checked in a browser | `f5e994f` (branch) |
| 2026-12-28 | T1/1.6: catalogue, descriptions, vectors and page rebuilt; 1,203 picks to rate | `06b1228` (branch) |
| 2026-12-28 | Audit of the whole T1 branch: PASS. Waiting for the user's yes to merge | this commit |
| 2026-12-28 | T1 merged into `main` with the user's yes; 1,305 tests pass there. T2 starts: the user rates | this commit |
