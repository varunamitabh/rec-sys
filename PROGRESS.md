# PROGRESS — where we are, and how to resume

**New session: read this, then [CLAUDE.md](CLAUDE.md), then [docs/ENGINEERING.md](docs/ENGINEERING.md) §11 and the PLAN step named below.** The orchestrator updates this file after every checkpoint.

- **Phase:** 0, the quality test. No app yet (D-01).
- **Loop:** orchestrator (Opus 5.6) → `feature-builder` (Sonnet 5.6) → `reviewer` (Sonnet 5.6) PASS → commit.
- **Git:** public repo `https://github.com/varunamitabh/rec-sys.git` (`origin`), with `main` and `xm-t1-blind-test`. Further pushes need the user's yes. Work happens on task branches; merging into `main` needs the user's yes.

## Resume here (state on 2026-12-27, end of the second session)

**Step 1.5 is built but not committed: three reviews returned FAIL, each for missing tests, none for the filter's behaviour. The user decides what next.** The work is uncommitted in the worktree; don't delete it. State: 390 → 126 joined pairs, 322 tests pass. Still open from the third review:

- *Blocker:* no test shows that the filter treats every method alike (I5). Run one test over `profile`, `text`, `genre` and `embedding` through `systems()`, with a repeat of the start's story and two titles of one franchise.
- *Fix with it:* IMPLEMENTATION and the build log say numbered sequels are joined only through Wikidata, but the one-letter rule also joins *Final Fantasy VI/VII* and *Crusader Kings II/III*; `test_the_name_rule` only compares TV with books; the plural "episodes" test can go.

Once it passes: commit, then push both branches (the user asked for that).

1. **Check the worktree** `.worktrees/t1-blind-test` exists. If not, recreate it and copy the cache:
   ```
   git worktree add ".worktrees/t1-blind-test" xm-t1-blind-test
   cp -Rc data/cache ".worktrees/t1-blind-test/data/cache"
   ```
2. **Merge `main` into the task branch** for the latest docs.
3. **Build step 1.5** (the "same story" filter), with the leftovers listed below.
4. **Ask Q3b** before 1.7.
5. Then 1.7 → 1.2 with 1.3 (including 1.8) → 1.6 → audit of the branch → the user's yes to merge → the user rates.

## Where T1 stands

| Step | What | State |
|---|---|---|
| 0.2 | Audit of the prototype | Done: FAIL, 13 findings (RESULTS R5) |
| 1.1 | Text model as an explicit fifth method | **Done**, `ff142be` on `xm-t1-blind-test`, PASS, real check passed |
| 1.4 | Story text and right pages | **Done**, `fbf980d` on `xm-t1-blind-test`, PASS on the second review, real check passed |
| 1.5 | "Same story" filter | Built, uncommitted; third review FAIL (one missing test) |
| 1.7 | People as a signal | Approach approved; Q3b open |
| 1.2 | Scorer follows the pass rule | Approved, not started |
| 1.3 | Page keeps earlier answers | Approved, not started |
| 1.8 | Finer rating scale, descriptions | Approved; built in 1.2 and 1.3 |
| 1.6 | Rebuild once, and freeze | After all of the above |

## Questions for the user

Answered on 2026-12-27: the scale, the saved answers and the descriptions (D-14), and people as a small capped bonus (D-15).

- **Q3b Size of the people bonus.** The approach is settled; the number and its cap need a yes before 1.7 is built (ENGINEERING §2.2).

## Watch out for

- **The user is rating blind (I1).** Don't tell them which method made a pick.
- **Their ratings:** `ratings-2026-12-27.json` in this folder (git-ignored, a copy of the file in Downloads) and the browser storage behind the old `rate.html`. Never edit either (I2). The first session saw the answers; don't open them to guide a fix. The user was asked to pause rating until the new page.
- **`main` still has the old four-method page and scorer.** Don't run `src/build_test.py` or `src/score.py` there.
- **`data/embeddings.npz` on the branch matches the clean story text** (made 2026-12-27, about 2 minutes). Any change to a title or its story means running `src/embed.py` again, with Ollama running.
- **Rating effort:** at the current rate, 30 usable titles means rating about 38 of 50 (RESULTS R6).
- **Agents:** both are listed by name in the app. If not, see the fallback in ENGINEERING §11.1.
- **Small leftovers from the 1.1 review** (not blocking): mixed text lengths in `test_embeddings_keep_catalogue_order_and_batches`; the "UNVERIFIED" note in `tests/test_embeddings.py` is out of date, because the real check confirmed the reply format and the 404; the 1.1 entry in RESULTS lacks its command and commit; in 1.6, also check that vector *k* belongs to text *k*. Give the first three to the 1.5 builder.
- **Small leftovers from the 1.4 review** (not blocking), also for the 1.5 builder: `KIND` would accept a TV episode or a "video game developer/genre/console" (no such title now); IMPLEMENTATION's "names no series" isn't true for TV; no test notices if problems stop being printed, or if the `character list` pattern goes.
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
