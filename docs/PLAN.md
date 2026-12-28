# Plan: tasks, steps and checkpoints

Only steps marked **approved** may run. Rules: [ENGINEERING.md](ENGINEERING.md); the loop is §11.3.

`[ ]` open · `[x]` reviewer PASS and committed · `[R]` also confirmed by its real check.

Every step's checkpoint includes the full suite and the §11.6 lint, run from the worktree root:

```
/opt/anaconda3/bin/python -m pytest -q tests
```

---

## T0: Set up the way of working — approved 2026-12-27 (user's request)

- [x] **0.1 Documents, agents and version history.** Built by the orchestrator, because the loop didn't exist yet.
- [ ] **0.2 Audit the prototype.** It was written before the loop existed, so no reviewer has seen it. `reviewer` with `AUDIT` over the baseline commit. Findings become steps in T1.

## T1: Make the blind test trustworthy — approved 2026-12-27 (user's answers: add the text model, pass rule, keep ratings)

Worktree `.worktrees/t1-blind-test`, branch `xm-t1-blind-test`. Steps run in order.

**Rule for all of T1:** the picks of `profile`, `text`, `genre` and `chatbot` don't change. Every step proves it by comparing them with the baseline's `data/answer_key.json`. If a finding can only be fixed by changing a pick, it goes to the user.

- [ ] **1.1 The text model is a method like any other.**
  - *Goal:* the five methods are an explicit list. A missing or mismatched `data/embeddings.npy` stops the run with a message that says how to make it.
  - *Why:* today the method silently disappears if its file is missing (P4), so a verdict could be given against fewer rivals than the pass rule names.
  - *Approach:* `systems()` always returns all five. `embed.py` checks that it got one vector per title, all the same length, finite and not zero. It stores, beside the vectors, the title ids and a fingerprint of the text they were made from, and `Catalogue.embedding` refuses vectors whose ids, order or texts differ from the catalogue. Input text is as in D-10.
  - *Files:* `src/embed.py`, `src/recommend.py`, tests, IMPLEMENTATION.
  - *Edge cases:* file missing; right number of titles in the wrong order; text changed since; model not installed (Ollama answers 404) or not running; a short batch.
  - *Results:* `!! CHANGES RESULTS`: a fifth method.
  - *Real check (orchestrator):* run `embed.py` against the installed model; 595 vectors; the other four methods' picks are unchanged.

- [ ] **1.2 The scorer applies the pass rule, and only the pass rule.**
  - *Goal:* `src/score.py` implements DESIGN §4 exactly, with D-08, D-09 and D-11.
  - *Why:* today it shows scores from the first title, gives a verdict from 10, counts half-finished titles, and doesn't mention "Don't know".
  - *Approach:* a title is usable when every pick on it has an answer and every method has at least one known pick. Under 30 usable: print how many are done, half-done, left out and unusable, and no scores. From 30: mean per method with its interval, `profile` minus each rival with its interval, "Don't know" share per method, the left-out titles by name, and one verdict line for one of the four cases. The `chatbot` row is marked as information. Also print the `embedding` comparison without the titles that were already rated when it was added (from the ratings file; "none recorded" if absent).
  - *Files:* `src/score.py`, tests, IMPLEMENTATION, RESULTS.
  - *Ratings file:* accepts both formats: the old one, `{start: {pick: value}}`, and the new one from 1.3, `{"version": 2, "ratings": {…}, "rated_before_text_model": [start ids]}`.
  - *Edge cases:* 29 and 30 usable titles; an interval that ends exactly at zero (not a pass); all differences equal; ratings for picks no longer on the page (ignored, counted); an unknown title id or a value outside 0, 1, 2 and null (stops, naming it).
  - *Results:* `!! CHANGES RESULTS`: the scoring rule. No score exists yet.

- [ ] **1.3 The page keeps earlier answers when it is rebuilt.**
  - *Goal:* the user reloads the new page and every earlier answer is there.
  - *Why:* they have already rated some titles (I2).
  - *Approach:* the new page saves under a new key, `blind-ratings-v2`. On every load it copies in any answer in `blind-ratings-v1` that the new key lacks, and never writes to the old key. The first time, it records the titles that had any old answer as `rated_before_text_model`. It opens at the first title without a complete set of answers, and there is a way to jump to the next unfinished one. The order of starting titles no longer depends on how many picks each has, so a later rebuild doesn't reshuffle it. Text on the page says 30 is the minimum, and more is better. If storage is blocked, the page says so instead of losing answers silently. Saving exports the format in 1.2.
  - *Files:* `src/build_test.py`, `src/rate_template.html`, tests, IMPLEMENTATION, RESULTS.
  - *Edge cases:* first visit; only old answers; old and new; two tabs; old answers to picks no longer shown (kept, exported, not shown); corrupt storage (kept aside, not overwritten).
  - *Results:* `!! CHANGES RATINGS FORMAT`.
  - *Real check (orchestrator):* in a browser, on a copy whose storage keys are renamed for the test: put old-format answers in, load, and see them kept, the new picks blank, and the old key unchanged; then rate, save and score the file.

- [ ] **1.4 Fix what the audit found.** Filled in from 0.2.

**Gate T1:** every step has a PASS, both real checks pass, and a reviewer has audited the whole branch. Then the user says yes to the merge, which is what changes their `rate.html`. Before reloading it, they press **Save ratings** once, as a backup.

## T2: The verdict — approved as the purpose of Phase 0

- [ ] **2.1 The user rates.** At least 30 usable titles, more if they can. Nobody discusses picks with them (I1).
- [ ] **2.2 Score once.** `python src/score.py <file>`, by the rule in DESIGN §4. Record it in RESULTS, whatever it says.
- [ ] **2.3 Decide.** Works: plan Phase 1. Doesn't, or inconclusive: find out why before anything else. Any change to weights or profiles then needs new starting titles (D-05).

## Later (direction only, not approved)

Phases 1 to 5 in DESIGN §7. First question for Phase 1: which open model on this 8 GB Mac writes good enough profiles, fast enough? The 4B model tried on 2026-12-27 timed out at 55 seconds on one small profile.
