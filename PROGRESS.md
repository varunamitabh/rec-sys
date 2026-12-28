# PROGRESS — where we are, and how to resume

**New session: read this, then [CLAUDE.md](CLAUDE.md), then [docs/ENGINEERING.md](docs/ENGINEERING.md) §11 and the PLAN step named below.** The orchestrator updates this file after every checkpoint.

- **Phase:** 0, the quality test. No app yet (D-01).
- **Loop:** orchestrator (Opus 5.6) → `feature-builder` (Sonnet 5.6) → `reviewer` (Sonnet 5.6) PASS → commit.
- **Git:** remote `origin` is set, nothing pushed yet (Q5). Work happens on task branches; merging into `main` needs the user's yes.

## Resume here (state on 2026-12-27, end of the first session)

Nothing is running and nothing is uncommitted. The user asked for no new work in that session.

1. **Ask the user the questions below.** Q1 to Q3 block steps 1.7 and 1.8; the others don't.
2. **Recreate the worktree** from the task branch, and copy the cache if it exists:
   ```
   git worktree add ".worktrees/t1-blind-test" xm-t1-blind-test
   cp -Rc data/cache ".worktrees/t1-blind-test/data/cache"
   ```
   The branch was cut before the latest docs, so merge `main` into it first. Checked: only `docs/IMPLEMENTATION.md` and `docs/RESULTS.md` conflict, both text. Keep the branch's description of the text model in IMPLEMENTATION, and keep both sides' entries in RESULTS. Have the 1.4 builder resolve them.
3. **Build step 1.4** (clean story text, four right pages). It is approved and needs no answers. Its pages are already in the cache, so the builder can work offline.
4. Then 1.5 → 1.7 → 1.2 with 1.3 (including 1.8) → 1.6 → audit of the branch → the user's yes to merge → the user rates.

## Where T1 stands

| Step | What | State |
|---|---|---|
| 0.2 | Audit of the prototype | Done: FAIL, 13 findings (RESULTS R5) |
| 1.1 | Text model as an explicit fifth method | **Done**, `8cebefd` on `xm-t1-blind-test`, PASS, real check passed |
| 1.4 | Story text and right pages | Approved, not started |
| 1.5 | "Same story" filter | Approved, not started |
| 1.7 | People as a signal | Approach approved; Q3b open |
| 1.2 | Scorer follows the pass rule | Approved, not started |
| 1.3 | Page keeps earlier answers | Approved, not started |
| 1.8 | Finer rating scale, descriptions | Approved; built in 1.2 and 1.3 |
| 1.6 | Rebuild once, and freeze | After all of the above |

## Questions for the user

Answered on 2026-12-27: the scale, the saved answers and the descriptions (D-14), and people as a small capped bonus (D-15).

- **Q3b Size of the people bonus.** The approach is settled; the number and its cap need a yes before 1.7 is built (ENGINEERING §2.2).
- **Q5 GitHub.** The user gave the repo: `https://github.com/varunamitabh/rec-sys.git` (set as `origin`, **nothing pushed yet**). On 2026-12-27 it was empty and **public**. **User's yes:** once 1.4 is committed, remove the Claude co-author lines and replace the email with a GitHub no-reply address in all commits (keep a local backup, update commit ids in the docs), then push both branches to the public repo.

## Watch out for

- **The user is rating blind (I1).** Don't tell them which method made a pick.
- **Their ratings:** `ratings-2026-12-27.json` in this folder (git-ignored, a copy of the file in Downloads) and the browser storage behind the old `rate.html`. Never edit either (I2). The first session saw the answers; don't open them to guide a fix. The user was asked to pause rating until the new page.
- **`main` still has the old four-method page and scorer.** Don't run `src/build_test.py` or `src/score.py` there.
- **`data/embeddings.npz` on the branch is made from the old story text.** Step 1.6 makes it again: about 3.5 minutes, with Ollama running and `nomic-embed-text` installed (274 MB, approved).
- **Rating effort:** at the current rate, 30 usable titles means rating about 38 of 50 (RESULTS R6).
- **Agents:** both are listed by name in the app. If not, see the fallback in ENGINEERING §11.1.
- **Small leftovers from the 1.1 review** (not blocking): mixed text lengths in `test_embeddings_keep_catalogue_order_and_batches`; the "UNVERIFIED" note in `tests/test_embeddings.py` is out of date, because the real check confirmed the reply format and the 404; the 1.1 entry in RESULTS lacks its command and commit; in 1.6, also check that vector *k* belongs to text *k*. Give the first three to the 1.5 builder.

## If the folder was moved

- Paths in the docs are relative, so they still hold. Check that `git log` works and that `data/cache/` came along. It is only a cache: without it, `src/catalogue.py` downloads everything again, slowly.
- **Reloading `rate.html` from a new place may show no answers,** because some browsers store them per file path. The saved file is the backup.

## Before the first push to GitHub

- Only with the user's yes, and private unless they say otherwise.
- **Commits carry the user's real email address.** For a public repo, switch to a GitHub "noreply" address and rewrite the few local commits first.
- Ratings files and the cache are git-ignored and stay local.
- `data/answer_key.json` shows who picked what: the user shouldn't browse `data/` on GitHub before the verdict.
- The Wikipedia text in `data/catalogue.json` may be public with credit (README has it). The project's own code has no licence file yet.
- The GitHub command-line tool isn't installed on this Mac. An empty repo made on github.com plus `git remote add` and `git push` is enough.

## Log

| Date | What happened | Commit |
|---|---|---|
| 2026-12-27 | Research report delivered; Phase 0 chosen by the user | before history |
| 2026-12-27 | Prototype built: 595 titles, four methods, rating page, scorer, 10 tests | `43da6c9` |
| 2026-12-27 | Docs, agents and rules set up (T0/0.1) | `40c0715` |
| 2026-12-27 | Prototype audited: FAIL. User chose to fix the inputs once (D-12) | `3e7f3fa` |
| 2026-12-27 | T1/1.1 built, reviewed (PASS) and checked with the real model | `8cebefd` (branch) |
| 2026-12-27 | User sent 14 rated titles, asked for a finer scale and for actors and directors to count | this commit |
