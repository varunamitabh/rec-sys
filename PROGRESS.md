# PROGRESS — where we are, and how to resume

**New session: read this, then [CLAUDE.md](CLAUDE.md), then [docs/ENGINEERING.md](docs/ENGINEERING.md) §11 and the PLAN step named below.** The orchestrator updates this file after every checkpoint.

- **Phase:** 0, the quality test. No app yet (D-01).
- **Loop:** orchestrator (Opus 5.6) → `feature-builder` (Sonnet 5.6) → `reviewer` (Sonnet 5.6) PASS → commit.
- **Git:** public repo `https://github.com/varunamitabh/rec-sys.git` (`origin`), with `main` and `xm-t1-blind-test`. Further pushes need the user's yes. Work happens on task branches; merging into `main` needs the user's yes.

## Resume here (state on 2026-12-28, end of the third session)

**Fourth session, in progress:** two builders at once, by the user's new rule (ENGINEERING §11.3). One fixes the findings of 1.2 below, in `.worktrees/t1-blind-test`. The other builds 1.3a (descriptions), in `.worktrees/t1-descriptions` on branch `xm-t1-descriptions`. Both worktrees hold uncommitted work: check them before anything else. The README note (finding g) is the orchestrator's.

Step 1.7 is finished. Step **1.2** (the scorer) is built, 594 tests pass, but its **first review was a FAIL** with one blocker. It is uncommitted in `.worktrees/t1-blind-test`, on base commit `1cd36e2`: don't discard those files. Nothing is running. The user asked for no new work in the third session, so the fix hasn't been started.

1. **Check the worktree** `.worktrees/t1-blind-test` exists. If not, recreate it and copy the cache:
   ```
   git worktree add ".worktrees/t1-blind-test" xm-t1-blind-test
   cp -Rc data/cache ".worktrees/t1-blind-test/data/cache"
   ```
2. **Fix and close step 1.2:** a fresh `feature-builder` with the findings below, then a fresh `reviewer`. On PASS, commit it. A second FAIL goes to the user.
3. **Merge `main` into the task branch** for the latest docs.
4. **Build 1.3** (approved, with the descriptions and scale of 1.8). The minimum stays at 30.
5. Then 1.6 → audit of the branch → the user's yes to merge → the user rates.

### Findings of the first review of 1.2

The reviewer found no defect in the scorer's logic: its own scoring and resampling agreed, and eight runs at once saved one verdict.

- **BLOCKER, `docs/RESULTS.md` R7 and `feasibility/power_simulation.py`:** the chances assume every pick is known, but 40% of the user's answers so far are "Don't know" (R6). Add that case to the simulation and state it in R7's "Means". The reviewer's own figures at 40% and 30 titles: a 0.45-point advantage is found about 63% of the time (R7: 83.8%), a 0.3-point one about 26% and 45% for the two noise guesses (R7: 38.8% and 66.5%). The new descriptions may lower the share. Then replace the provisional figures in DESIGN §4 and D-08, and show the user.
- **Tests to add:** (a) the comparison without earlier-rated titles must check its side word (`tests/test_score.py:477`; a mutant at `src/score.py:158` passes); (b) reading `P31` must not skip deprecated statements (`src/catalogue.py:267`); (c) a `verdict.json` that can't be read.
- **Small:** (d) the "asked again" count includes OKs on left-out titles and on picks no longer shown (`src/score.py:232`); (e) IMPLEMENTATION says every chatbot row is marked, but its "Don't know" row isn't; (f) a killed run can leave `data/*.tmp`, which isn't git-ignored; (g) the README should say that the first verdict is final.
- **For 1.3:** an old "OK" (1) must never be copied into the new format, where 1 means Similar.

## Where T1 stands

| Step | What | State |
|---|---|---|
| 0.2 | Audit of the prototype | Done: FAIL, 13 findings (RESULTS R5) |
| 1.1 | Text model as an explicit fifth method | **Done**, `ff142be` on `xm-t1-blind-test`, PASS, real check passed |
| 1.4 | Story text and right pages | **Done**, `fbf980d` on `xm-t1-blind-test`, PASS on the second review, real check passed |
| 1.5 | "Same story" filter | **Done**, `24e9fda` on `xm-t1-blind-test`; PASS on a focused review after three full ones |
| 1.7 | People as a signal | **Done**, `f4e91c9` on `xm-t1-blind-test`, PASS on the first review, real check passed |
| 1.2 | Scorer follows the pass rule | Built, uncommitted; first review FAIL (one blocker, in the simulation) |
| 1.3a | Descriptions | Being built, on `xm-t1-descriptions` |
| 1.3b | Page keeps earlier answers | Approved, after 1.2 and 1.3a |
| 1.8 | Finer rating scale, descriptions | Approved; built in 1.2 and 1.3 |
| 1.6 | Rebuild once, and freeze | After all of the above |

## Questions for the user

Answered on 2026-12-27: the scale, the saved answers and the descriptions (D-14), and people as a small capped bonus (D-15).

Answered in the third session: the size of the people bonus (D-15), where descriptions come from (D-17), and the end product, a platform with user profiles (D-16).

The 30-title minimum was confirmed for the new scale on 2026-12-28 (D-08). The user saw figures that were too optimistic and was then told; 30 stands unless they change it. Nothing is open for T1. For Phase 2, not now: how people sign in, where their data lives, and who pays for hosting.

## Watch out for

- **The user is rating blind (I1).** Don't tell them which method made a pick.
- **Their ratings:** `ratings-2026-12-27.json` in this folder (git-ignored, a copy of the file in Downloads) and the browser storage behind the old `rate.html`. Never edit either (I2). The first session saw the answers; don't open them to guide a fix. The user was asked to pause rating until the new page.
- **The first verdict is permanent.** The new scorer writes `data/verdict.json` the first time it sees 30 usable titles. Any test or browser check of scoring runs in a scratch copy, never in a checkout. Don't git-ignore that file.
- **The new scorer stops on the answer key in the repo until 1.6,** because that key has no `embedding` picks yet.
- **Descriptions for 1.3:** a plain word search for premise sentences also catches sentences about reception and awards, so the rule needs tests against those.
- **`main` still has the old four-method page and scorer.** Don't run `src/build_test.py` or `src/score.py` there.
- **`data/embeddings.npz` on the branch matches the clean story text** (made 2026-12-27, about 2 minutes). Any change to a title or its story means running `src/embed.py` again, with Ollama running.
- **Rating effort:** at the current rate, 30 usable titles means rating about 38 of 50 (RESULTS R6).
- **Weak tests are what fails reviews here.** All four full-review FAILs in 1.4 and 1.5 were for tests that a broken version would pass, never for wrong behaviour. Ask the builder from the start to break every line it adds or changes, one at a time, and to use realistic test data (real method names, texts longer than the 3,000-character fallback).
- **Agents:** both are listed by name in the app. If not, see the fallback in ENGINEERING §11.1.
- **Leftovers** (not blocking): in 1.6, check that vector *k* belongs to text *k*; no test notices if a `same_story.json` group only joins across media; `src/build_test.py` has an unused import, for 1.3; the audit of the whole branch should look at 1.5 again, because its last review was a focused one.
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
