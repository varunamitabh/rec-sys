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
- [x] **0.2 Audit the prototype.** Done 2026-12-27: **FAIL, 13 findings** (RESULTS R5). None is about the blind page. They became steps 1.4 to 1.6 and additions to 1.1 to 1.3.

## T1: Make the blind test trustworthy — approved 2026-12-27 (user's answers: add the text model, pass rule, keep ratings)

Worktree `.worktrees/t1-blind-test`, branch `xm-t1-blind-test`. Order: 1.1, 1.4, 1.5, 1.7, then 1.2 beside 1.3a, then 1.3b, 1.6. The scale and descriptions in 1.8 and the approach in 1.7 were confirmed by the user on 2026-12-27. The size and cap of the bonus in 1.7 were confirmed the same day.

**Rule for 1.1, 1.2 and 1.3:** the picks of `profile`, `text`, `genre` and `chatbot` don't change, and the step proves it. Steps 1.4 and 1.5 do change picks, with the user's yes of 2026-12-27 (D-12). They are designed from the text and the facts **without looking at how the picks change**: nobody inspects picks to choose between two fixes.

- [R] **1.1 The text model is a method like any other.** Reviewer PASS and real check passed 2026-12-27, `ff142be` on the task branch.
  - *Goal:* the five methods are an explicit list. A missing or mismatched `data/embeddings.npz` stops the run with a message that says how to make it.
  - *Why:* today the method silently disappears if its file is missing (P4), so a verdict could be given against fewer rivals than the pass rule names.
  - *Approach:* `systems()` always returns all five. `embed.py` checks that it got one vector per title, all the same length, finite and not zero. It stores, beside the vectors, the title ids and a fingerprint of the text they were made from, and `Catalogue.embedding` refuses vectors whose ids, order or texts differ from the catalogue. Input text is as in D-10.
  - *Files:* `src/embed.py`, `src/recommend.py`, tests, IMPLEMENTATION.
  - *Edge cases:* file missing; right number of titles in the wrong order; text changed since; model not installed (Ollama answers 404) or not running; a short batch.
  - *Results:* `!! CHANGES RESULTS`: a fifth method.
  - *Real check (orchestrator):* run `embed.py` against the installed model; 595 vectors; the other four methods' picks are unchanged.

- [x] **1.2 The scorer applies the pass rule, and only the pass rule.** PASS 2026-12-28, `4d12985` on the task branch, on a focused review after two full ones that failed on the simulation and on tests.
  - *Goal:* `src/score.py` implements DESIGN §4 exactly, with D-08, D-09 and D-11.
  - *Why:* today it shows scores from the first title, gives a verdict from 10, counts half-finished titles, and doesn't mention "Don't know".
  - *Approach:* a title is usable when every pick on it has an answer and every method has at least one known pick. Under 30 usable: print how many are done, half-done, left out and unusable, and no scores. From 30: write the verdict to `data/verdict.json` with the date and the ratings file's fingerprint, unless one is already there. **The first verdict is final** (D-13): later runs show it first and label their own numbers "not the verdict". Print the mean per method with its interval, `profile` minus each rival with its interval, "Don't know" share per method, the left-out titles by name, and one verdict line for one of the four cases. The `chatbot` row is marked as information. Also print the `embedding` comparison without the titles that were already rated when it was added (from the ratings file; "none recorded" if absent), and only its count when fewer than 30 titles are left. An interval counts as above zero only beyond rounding error. Keep the simulation behind the minimum as `feasibility/power_simulation.py` (the original is in `dev/power_simulation.py`; move it and add what it assumes).
  - *Files:* `src/score.py`, tests, IMPLEMENTATION, RESULTS.
  - *Scale:* 0 to 3 (D-14, step 1.8). In an old file Great (2) becomes 3, Bad and Don't know carry over, and OK (1) counts as not answered, because it is asked again. The number of such answers is printed.
  - *Ratings file:* accepts both formats: the old one, `{start: {pick: value}}`, and the new one from 1.3, `{"version": 2, "ratings": {…}, "rated_before_text_model": [start ids]}`.
  - *Edge cases:* 29 and 30 usable titles; an interval that ends exactly at zero (not a pass); all differences equal; ratings for picks no longer on the page (ignored, counted); an unknown title id, or a value the file's own scale doesn't have (0 to 2 in an old file, 0 to 3 in a new one, or null), stops and is named.
  - *Also, from the review of 1.7 (tests only):* the skip of deprecated statements stays limited to writers and cast; a missing name in `why()` stops with an error and never shows a Q-number or drops the person; the command line separates several makers; `tests/test_catalogue.py` no longer calls the sitelinks reply UNVERIFIED.
  - *Results:* `!! CHANGES RESULTS`: the scoring rule. No score exists yet.

- [x] **1.3a A short description for every title.** PASS 2026-12-28, `8d2aa6e` on `xm-t1-descriptions`, merged into the task branch; a focused review after two full ones. (split from 1.3 on 2026-12-28 so that it can be built beside 1.2; the source is approved, D-17)
  - *Goal:* `data/descriptions.json` maps each of the 595 ids to its description: the first sentence of the Wikipedia introduction, plus the first later sentence of the introduction about the premise, if there is one.
  - *Approach:* a new `src/describe.py` reads the pages already in `data/cache/`, through the catalogue's own page names, so `data/pages.json` applies. One rule for every title, judged by the text alone and never by who picked what. Nothing is fetched. A title without a usable first sentence is a problem: it is named, the script exits non-zero and the old file stays. It prints how many titles have a premise sentence and how many have only the first.
  - *Edge cases:* sentences about reception, awards, sales or the making that contain a premise word (not a premise); abbreviations, initials, titles ending in "!" or "?" and decimals (not a sentence end); pronunciation and foreign names in brackets; words lost with a template; a very short introduction; non-Latin letters.
  - *Files:* `src/describe.py`, `data/descriptions.json`, `tests/test_describe.py`, its own build log `dev/t1-descriptions/BUILD_LOG.md`. No existing file changes. Its section in IMPLEMENTATION is written in 1.3b, because 1.2 is editing that file.
  - *Results:* none by itself. Showing it changes what the user sees, and gets its label in 1.3b.

- [R] **1.3b The page keeps earlier answers when it is rebuilt.** PASS on the second review and real check passed 2026-12-28, `f5e994f` on the task branch (RESULTS R8). (after 1.2 and 1.3a; the text below was step 1.3) It also shows the descriptions of 1.3a, credits Wikipedia, and uses the scale of 1.8.
  - *Goal:* the user reloads the new page and every earlier answer is there.
  - *Why:* they have already rated some titles (I2).
  - *Approach:* the new page saves under a new key, `blind-ratings-v2`. On every load it copies in any answer in `blind-ratings-v1` that the new key lacks, and never writes to the old key. The first time, it records the titles that had any old answer as `rated_before_text_model`. It opens at the first title without a complete set of answers, and there is a way to jump to the next unfinished one. The order of starting titles no longer depends on how many picks each has, so a later rebuild doesn't reshuffle it. Text on the page says 30 is the minimum, and more is better. If storage is blocked, the page says so instead of losing answers silently. Saving exports the format in 1.2.
  - *Conversion (D-14):* a copied Great (2) becomes 3; Bad and Don't know carry over; an old OK (1) is never copied, because 1 now means Similar.
  - *Export:* exactly the fields `version`, `ratings` and `rated_before_text_model`; the scorer stops on any other.
  - *Descriptions:* the page is built from `data/descriptions.json`, and a title without one stops the build. The page credits Wikipedia (CC BY-SA 4.0) and says the text is shortened.
  - *From the review of 1.3a:* its text for IMPLEMENTATION must say that the cut before another work allows only up to four plain words before "sequel", "adaptation" and the like. *From the review of 1.2:* the test of the unknown field also covers a file that has a valid `rated_before_text_model`.
  - *Files:* `src/build_test.py`, `src/rate_template.html`, tests, IMPLEMENTATION, RESULTS.
  - *Edge cases:* first visit; only old answers; old and new; two tabs; old answers to picks no longer shown (kept, exported, not shown); corrupt storage (kept aside, not overwritten).
  - *Results:* `!! CHANGES RATINGS FORMAT`.
  - *Real check (orchestrator):* in a browser, on a copy whose storage keys are renamed for the test: put old-format answers in, load, and see them kept, the new picks blank, and the old key unchanged; then rate, save and score the file.

- [R] **1.4 The catalogue describes the right works, with story text.** (D-12) Second review PASS and real check passed 2026-12-27, `fbf980d` on the task branch.
  - *Goal:* every row is a single work of its medium, and `story` is about the story.
  - *Why:* 106 rows are mostly history, cast or analysis, because "story" also matches "Hi**story**" and "characters" takes cast lists. *The Hobbit* has no plot at all, because its plot is a subsection. That weakens `text` and `embedding`, the rivals `profile` has to beat. *The Last of Us*, *Life Is Strange* and *Dark Souls* point to the series, and *Elric of Melniboné* to the character.
  - *Approach:*
    - `story()` splits at every heading level and matches whole words: plot, synopsis, premise, story, storyline, setting, theme(s), summary. A matching section brings its own subsections. Cast, character lists, history, reception and episode lists are left out, also when they sit inside a matching section. If less than 300 characters are left, use the start of the article, as now. Judge the rule by section names and text only.
    - *Refined with the user's yes, 2026-12-27,* because the rule above gave *The Walking Dead* theme-park rides and *American Horror Story* a note on another show: (a) headings about theme songs, music, tunes or parks don't count; (b) overview, series overview, season synopses and storylines do; (c) a story heading doesn't count when it sits under a section about something other than the work's story, such as production, development, release, reception, spin-offs or other media.
    - `plain()` no longer loses text after a self-closing reference with a "/" in its name (13 pages).
    - A new `data/pages.json` maps an id to the page to use when that differs. **Ids don't change**, so ratings survive: the three games → `… (video game)`, Elric → `Elric of Melniboné (novel)`.
    - Type checks refuse a series, franchise or character where a single work is meant, and TV or film types for books. Exceptions are listed by id with a reason (some books are really series, such as *Silo*).
    - For TV, episode directors are no longer "creators".
    - With any problem, the script exits non-zero and leaves the old `catalogue.json` alone.
  - *Files:* `src/catalogue.py`, `data/pages.json`, `data/catalogue.json` (rebuilt from the cache), tests, IMPLEMENTATION, RESULTS.
  - *Edge cases:* a title in the wrong medium; a page with only a lead; nested headings; a heading such as "Themes and analysis" (kept) or "Production history" (not); an override for an unknown id (stops).
  - *Results:* `!! CHANGES RESULTS`.

- [x] **1.5 The shared filter removes the same story, and only that.** (D-12) PASS 2026-12-27, `24e9fda` on the task branch. Three full reviews failed on missing tests; the user then chose a focused review of the last fixes.
  - *Goal:* no unrelated pair is treated as one story, and known misses are closed.
  - *Approach:* ignore two Wikidata "series" that are really lists: `Q26705935` (BBC's 100 Greatest Films) and `Q104830727` (Studio Ghibli feature films). The name rule no longer joins *Gravity Falls* and *Gravity*, *Kingdom* and *Kingdom of Heaven* or *Kingdom Come: Deliverance*, or *Seven Samurai* and *Seven*. A short list in `data/same_story.json`, with reasons, joins what Wikidata misses: the *Fellowship of the Ring* film with *The Hobbit*, *The Silmarillion* and *The Rings of Power*.
  - *Left alone on purpose:* loose inspirations are discoveries, not repeats (*Spec Ops: The Line* and *Heart of Darkness*; *S.T.A.L.K.E.R.* and *Roadside Picnic*; different Dracula stories). Game studios still count as a shared creator. The chatbot's fixed picks don't pass the one-per-franchise rule (DESIGN §4).
  - *Tests:* the ones the audit's surviving mutants call for: one title per franchise, the name rule both ways, `linked()` both ways, items on the page in an order that doesn't depend on the method, and the frozen weights.
  - *Files:* `src/recommend.py`, `data/same_story.json`, tests, IMPLEMENTATION, RESULTS.
  - *Results:* `!! CHANGES RESULTS`.

- [R] **1.7 People as a signal: cast, directors, writers.** PASS on the first review and real check passed 2026-12-28, `f4e91c9` on the task branch. (requested by the user 2026-12-27, D-15; approach, size and cap **approved** 2026-12-27)
  - *Goal:* two titles that share people can score higher, and the reason names them.
  - *Must come before 1.6.* After the freeze, a change to `profile` needs new starting titles (I3).
  - *What exists today:* a shared director, author or studio already adds 0.08. Actors aren't used.
  - *Data:* Wikidata, CC0, already in the local cache: cast for 154 of 165 films and 121 of 139 shows, voice actors for 42 of 135 games. Books only have authors. So actors mostly help between films and shows. Names for the reasons still have to be fetched (orchestrator, one batched run).
  - *Approach:* one small bonus inside `profile`, capped so it can lift a thematic match but never replace one. Set before looking at any pick, from counts of links only (RESULTS gets them in this step):
    - **Makers:** 0.08, once, when the two share a maker or one directly inspired the other. Makers are today's creators (authors, creators, studios, directors except for TV) plus screenwriters (P58).
    - **Cast:** 0.02 for each shared performer, at most 0.04. A title's cast is the first 10 different people in its cast list (P161) followed by its voice cast (P725). The rest is ignored: with whole lists one title links to 83 others, and about 1,830 pairs share someone.
    - **Together:** at most 0.10.
    - Only the same kind of credit counts: someone who acted in one title and directed the other adds nothing. Someone who is a shared maker isn't counted again as cast.
    - The reason names the shared people and says whether they made it or perform in it. Names come from Wikidata labels, English first, then its "mul" (all languages) label, then the title of the English Wikipedia article Wikidata links to, without a final bracket such as "(actor)". The third was added after the first real run, which stopped at one actor with about 50 labels and no English one. A person with none of the three is a problem that stops the run, not a bare Q-number in a reason.
  - *Wrong entries:* writer and cast statements that Wikidata itself marks as deprecated are skipped.
  - *Limit:* Wikidata's cast lists carry almost no billing numbers, so "first 10" is the order in which they are listed there. That usually follows billing, but this is unverified.
  - *Edge cases:* long TV cast lists with guest actors link almost everything; prolific voice actors do the same for games and anime; a person who both acts and directs.
  - *Files:* `src/catalogue.py`, `src/recommend.py`, tests, IMPLEMENTATION, RESULTS. *Results:* `!! CHANGES RESULTS`.

- [x] **1.8 A finer rating scale.** Done in 1.2, 1.3a and 1.3b. (requested by the user 2026-12-27, D-14; **approved** 2026-12-27). Built as part of 1.2 and 1.3, not as a separate build.
  - *Scale:* **Great** (3), would recommend it at once; **Good** (2), clearly shares something that matters; **Similar** (1), some overlap, wouldn't recommend it for that; **Bad** (0), not a match; **Don't know**.
  - *Conversion of the 273 saved answers:* Great, Bad and Don't know carry over and can be changed. The 76 "OK" answers are asked again, because OK could mean Good or Similar. The old file is never changed (I2).
  - *Descriptions:* (source **approved** 2026-12-27, D-17) the first sentence of the Wikipedia introduction, plus the first later sentence of it about the premise if there is one, under each pick, by the same rule for every pick, so that titles the user hasn't seen can still be judged. 40% of the answers so far are "Don't know" (books 60%, games 57%).
  - *Follows from it:* redo the simulation behind the 30-title minimum for a 0–3 scale, and update DESIGN §4 (D-08) with the user's yes. The form of the pass rule stays.

- [x] **1.6 Rebuild once, and freeze.** Done 2026-12-28, `06b1228` on the task branch (RESULTS R8). (orchestrator, Tier R)
  - (`embed.py` is also run at the end of 1.4, so the suite stays green.) Run `catalogue.py`, `describe.py` and `embed.py` for real, then `build_test.py`, in the worktree. `descriptions.json` must be the one `describe.py` makes: no test compares its text with the pages. Record in RESULTS how many picks changed per method, as counts only. Remaining lint findings in `src/` are fixed by the step that touches the file.

**Gate T1: passed, merged into `main` 2026-12-28.** Every step has a PASS, both real checks pass, and a reviewer has audited the whole branch. Then the user says yes to the merge, which is what changes their `rate.html`. Before reloading it, they press **Save ratings** once, as a backup.

## T2: The verdict — approved as the purpose of Phase 0

- [ ] **2.1 The user rates.** At least 30 usable titles, more if they can. Nobody discusses picks with them (I1).
- [ ] **2.2 Score once.** `python src/score.py <file>`, by the rule in DESIGN §4. Record it in RESULTS, whatever it says.
- [ ] **2.3 Decide.** Works: plan Phase 1. Doesn't, or inconclusive: find out why before anything else. Any change to weights or profiles then needs new starting titles (D-05).

## Later (direction only, not approved)

Phases 1 to 5 in DESIGN §7. First question for Phase 1: which open model on this 8 GB Mac writes good enough profiles, fast enough? The 4B model tried on 2026-12-27 timed out at 55 seconds on one small profile.
