# Build log: T1, trustworthy blind test

## T1/1.1 — The text model is a method like any other (base 40c0715)

### Micro-plan

- `src/recommend.py`: `systems()` lists five methods, always. `MODEL`, `EMBEDDINGS`, `embedding_texts()`, `fingerprint()`, `check_vectors()` live here (embed.py imports from recommend, not the other way). `Catalogue.embedding` refuses a missing or unreadable file, other ids or order, other texts or model, unusable vectors.
- `src/embed.py`: `ask()` turns Ollama errors into messages; `embed()` checks each batch's count, one common length, finite and non-zero; `save()` writes vectors, ids, fingerprint; `main()`.
- Storage: `data/embeddings.npz` (numpy archive, no pickle): `vectors` float32, `ids`, `fingerprint` = SHA-256 of [model, the input texts].
- Tests: new `tests/test_embeddings.py`; `tests/test_engine.py` builds the pool with made-up vectors in `tmp_path`.
- Invariants: I3 (no pick of the four existing methods may change), I5 (no method dropped). Patterns: P4, P12, P2 (try a wrong file against each check), P11.
- §5 edge cases: model not installed, not running, short batch, wrong number of vectors, order of titles.
- §7: `!! CHANGES RESULTS`: a fifth method joins the pool. No score exists yet.
- Worked example: start vector (1,0); three others (10,10), (3,1), (1,0.1). Cosines 0.707, 0.949, 0.995, so the top two are the third then the second. Raw dot products (10, 3, 1) would give the first then the second, so the example catches a missing normalisation.

### Seen failing first (old `src/`, new `tests/test_embeddings.py`: 29 failed, 2 passed)

In a scratch copy with the fixture's patch made permissive (old code has no `EMBEDDINGS` to patch):
- `assert [four names] == [five names]`, "Right contains one more item: 'embedding'";
- missing file: `Failed: DID NOT RAISE <class 'ValueError'>`;
- `test_main_...` and the save tests: `embed` had no `save`/`main` (a missing function, not a behaviour; their behaviour is covered by the mutants below).

### Done

- Files: `src/recommend.py`, `src/embed.py`, `tests/test_embeddings.py` (new), `tests/test_engine.py`, `docs/IMPLEMENTATION.md`, `docs/RESULTS.md`, `dev/t1-blind-test/`.
- Also added `strict=False` to the `zip` in `chatbot_picks()` (an unchanged line of a changed file that the §11.6 lint flags); same behaviour.
- `/opt/anaconda3/bin/python -m pytest -q tests` → 40 passed, **1 failed, expected**: `test_committed_vectors_match_the_committed_catalogue` (`data/embeddings.npz can't be used: No such file`). It passes once the orchestrator adds the file.
- Lint (§11.6) on the changed Python: all checks passed.
- `/opt/anaconda3/bin/python dev/t1-blind-test/compare_picks.py` → 600 pick lists (50 starts, 4 methods, 3 media), ordered comparison with `40c0715:data/answer_key.json`: **0 differ**. Run before and after the change.
- `rate.html`, `data/answer_key.json` and every input in `data/` are untouched.

### Mutants (scratch copy, real-file test deselected): 11 of 11 caught

Fifth method dropped when its file is missing; ids/order not checked; fingerprint not checked; model left out of the fingerprint; zero/NaN allowed; batch count not checked; vector lengths not checked; no normalisation; story not cut at 4,000; saved as float64; file written before the checks.

Real-file test, on a copy: made-up vectors saved for the real catalogue → passed; after changing one story → failed.

### For later steps

- A rebuilt page will have a different pool **and a different order of starting titles** (one random stream shuffles both). Don't run `build_test.py` for the user before 1.3.
- Storage is `data/embeddings.npz`, not `.npy`. Old name still in docs a builder may not edit: DECISIONS D-10 ("Where") and PLAN 1.1 (goal).
- `data/embeddings.npz` is not git-ignored, so it can be committed.
- The Ollama request and reply shapes and the 404 for a missing model are fakes marked UNVERIFIED in the tests.

```
REAL CHECK T1/1.1
PURPOSE: that Ollama's /api/embed takes this request and replies as the tests assume (UNVERIFIED), gives one usable vector for each of the 595 titles, and answers 404 for a model that isn't installed.
COMMAND (from the worktree root, Ollama running):
  ollama list
  /opt/anaconda3/bin/python src/embed.py; echo "exit $?"
  /opt/anaconda3/bin/python -c "import numpy as np; f = np.load('data/embeddings.npz'); v = f['vectors']; print(v.shape, v.dtype, len(np.unique(v, axis=0)), 'distinct')"
  /opt/anaconda3/bin/python -c "import sys; sys.path.insert(0, 'src'); import embed, recommend; recommend.MODEL = 'no-such-model'; embed.ask(['a'])"
  /opt/anaconda3/bin/python -m pytest -q tests
  /opt/anaconda3/bin/python dev/t1-blind-test/compare_picks.py
PASS IF: `ollama list` shows nomic-embed-text with id 0a109f422b47; embed.py exits 0 and saves 595 rows; float32, 595 distinct; the no-such-model line fails with "Ollama answered 404"; all tests pass; 0 pick lists differ.
FAIL IF: any of these differs. (If only the error code for a missing model differs, the message is still printed, but the fake in the tests must be corrected.)
```

## T1/1.4 — The catalogue describes the right works, with story text (base ec0b145)

### Second pass: micro-plan (the refinement of the section rule, user's yes 2026-12-27)

- `src/catalogue.py`: `STORY` (+ plurals, + a heading that is exactly "Overview" or "Series overview"), new `TUNE_OR_PARK` and `ELSEWHERE`, two lines in `story()`. `data/catalogue.json` rebuilt from the cache.
- Invariants: I3, I6, I8. Patterns: P2 (a pattern too loose or too tight), P3 (search the real headings in both directions), P11. §5: nested headings, lead-only page. §7: still `!! CHANGES RESULTS`.
- Judged on headings and text only. No pick list and no `data/answer_key.json`.
- Worked example: `==Music==`, `===Theme music===` with 3,579 characters: today it passes 300 and is the story; new: `Music` is about something else, so nothing under it counts and the start of the article stands in.

### Micro-plan

- `src/catalogue.py`: `story()` (every heading level, whole words, left-out subtrees), `plain()` (self-closing refs), `load_fixes()`, `type_problem()` with `KIND`/`REFUSE`, TV without P57, `save()` (swap in), `report()`, exit code.
- New data: `data/pages.json` (4 overrides), `data/type_exceptions.json` (20 ids: allowed types and a reason). `data/catalogue.json` rebuilt from the cache.
- Invariants: I3 (profiles, weights, chatbot picks untouched), I6, I8. Patterns: P1, P2, P3, P12.
- §5: wrong medium, lead-only page, nested headings, redirect of an override, unknown id.
- §7: `!! CHANGES RESULTS`.
- Worked example: `==Plot==\n` + 290 characters is 299, so the start of the article is used; 291 characters is 300 and is kept.

### Seen failing first (old `src/catalogue.py`, new `tests/test_catalogue.py`: 53 failed, 24 passed)

- nested plot: `assert (True and not True)`; `History` counted as "story" the same way.
- series/franchise/character rows: `assert [] == ['game:Odd One']`.
- TV directors: `assert ['Qdirector', 'Qmaker'] == ['Qmaker']`.
- self-closing ref: `assert '==Plot==' in 'Before.  End.'`.

### Done (first pass; the second pass is below)

- `/opt/anaconda3/bin/python -m pytest -q tests` → 117 passed, **1 failed, expected**: `test_committed_vectors_match_the_committed_catalogue` (texts changed). `data/embeddings.npz` untouched.
- Lint §11.6 on `src/catalogue.py`, `tests/test_catalogue.py`: all checks passed (fixed one old B905).
- `catalogue.py` run with `urllib.request.urlopen` replaced by a function that raises: exit 0, 595 titles, 0 problems, no cache file added; a second run gives the same bytes. Before any change, the old code rebuilt the old file byte for byte the same way.
- Mutants (scratch copy, `tests/test_catalogue.py`): 21 of 21 caught.
- No pick list or `data/answer_key.json` was looked at.

### Beyond the step's text (please check)

- `plain()`: a ref such as `<ref name="/Film" />` was not seen as self-closing and ate everything up to the next `</ref>`. 13 pages lost text; on `tv:The Mandalorian` a whole Themes section was gone. Fixed, because D-12 asks for clean story text.
- An exception allows only the types it lists; an unneeded one stops the run, as an unknown id does.

### Old against new (ec0b145, first pass)

- Same 595 ids in the same order; `id`, `medium`, `wiki`, `title`, `profile`: 0 differ.
- `page`, `qid`, `kinds`, `sitelinks`: the 4 overrides only. `genres`: 3. `chars`: 17. `story`: 575.
- `facts`: creator 88 rows (85 TV rows lose 271 ids, 20 TV rows now have none), series 4, franchise 1.
- Story length, median: 6,023 → 4,529. Under 600 characters: 5 → 12.
- *The Hobbit* now has Plot, Setting and Themes.

### Headings, all 595 pages (cleaned text, first pass)

- Kept: 1,489 sections, 563 names. Most: Plot 415, Synopsis 92, Themes 91, Setting 79, Premise 62, Plot summary 36, Story 24, Setting and characters 21, Themes and analysis 16.
- Left out inside a story section: 34 (Characters 30; Cast and characters, Characters and settings, Characters and locations, "Recurrence and cyclical history" 1 each).
- Not story: 11,270 sections, 2,590 names (mostly References, External links, Reception, Notes, Development, Production).
- Falls back to the start of the article: 46 rows (tv 32, game 11, book 3); 24 before. All 11 games have no story heading, only Gameplay. 7 TV rows have a story section under 300 characters. For many TV rows the first 3,000 characters include part of the cast list.

### Second pass: the refined rule (user's yes, 2026-12-27; PLAN 1.4, D-12)

The first pass found theme-park rides, a disclaimer and another show passing as story, and season summaries missed. The user approved (a), (b), (c) of PLAN 1.4. Built from headings and text only.

- (a) `TUNE_OR_PARK`: "theme song/music/tune/park(s)" never counts, also inside a story section.
- (b) plurals that mean the same (plots, synopses, storylines, settings, summaries), and a heading that is exactly "Overview" or "Series overview". The whole-heading condition keeps out "Overview and gameplay" (*Night in the Woods*; it has a Plot section) and "Season overview" (*Deep Space Nine*, about broadcast). "Stories" is left out: those headings list other works.
- (c) `ELSEWHERE`: production, development, creation, release, marketing, reception, controversies, music, cast, media, adaptations, spin-offs, continuation, comparison, downloadable content. It is applied only outside a story section, so "Premise and production" still counts and a plot's own "Release" part stays.

Seen failing first (new tests, first-pass code): 37 failed, 94 passed. Theme park: `assert '== Theme son...' == 'LLLL...'`; overviews, plurals and parents failed the same way, on text kept or lost.

Two older expectations changed with the approved rule: "Overview" no longer counts as a non-story heading, and "Characters and settings" (left out before) now counts through "settings", as "Setting and characters" always did. "Characters and locations" took its place in that test.

- Full suite: 171 passed, **1 failed, expected** (`test_committed_vectors_match_the_committed_catalogue`); `data/embeddings.npz` untouched. Lint §11.6: all checks passed.
- Rebuilt offline (`urlopen` raising): exit 0, 0 problems, second run same bytes, cache still 65 files. Same 595 ids in the same order as ec0b145; `id`, `medium`, `wiki`, `title`, `profile`: 0 differ.
- Mutants (scratch copy): 19 of 19 caught (4 for (a), 7 for (b), 8 for (c)).
- Against the first pass: only `story` differs, on **66 rows**. Against ec0b145: `story` 575, other fields as above (`facts` 89 rows).
- **Fallback rows: 46 -> 35** (24 at ec0b145): tv 23, game 11, book 1. One row is new to the fallback: `tv:American Horror Story`, whose page has no summary heading by name. Twelve left it.
- Median story length 4,529, under 600 characters 12 (both as in the first pass).
- *The Walking Dead*, *Lost*, *Fargo*, *The Office*: now the season summaries.

### Writing about the making that is still in story text

Two rough measures, both on rows that don't fall back:

- A word pattern (showrunner, creator, producer, screenwriter, interview, inspired by, during production or writing, first published, and the like): **101 rows** (113 after the first pass). It also hits critics who quote an author, and misses prose without these words. The first pass's "45 rows" was counted another way; don't compare them.
- A kept story heading that names the making (influences, inspiration, development, publication, filming, production): 11 rows (17 after the first pass). Four of them are "Themes and influences". The clearest case of making-of text is `tv:Black Mirror`: "Development and writing" (4,801 characters) sits inside "Premise and production", which counts.

### Open (reported, not changed)

1. (c) removes some real story text that pages file under production or creation: the premise on `tv:Mad Men`; themes on `movie:Minority Report (film)`, `movie:Swades`, `tv:Deadwood (TV series)` and `book:The Lord of the Rings`; setting on `book:The Hobbit` and `tv:Adventure Time`. Each of these rows keeps other story sections (none falls back). This is the approved rule as written.
2. `game:Dishonored` loses the plots of its two add-ons ("Downloadable content"). The base game's plot and setting stay.
3. `tv:Fargo (TV series)` still has "This is a true story" (the on-screen disclaimer, 882 characters) beside five season summaries.
4. `tv:The Office (American TV series)`: the lines under "Season synopses" are about running time; its subsections are the summaries.
5. Six TV rows now hold the line "Overview" or "Series overview" with nothing under it (the table is removed when cleaning).

The other (c) removals are about the making, the reception, theme tunes, adaptations or other works.

### Type exceptions worth a second look

- `tv:Code Geass`: the article opens as the anime series, but its Wikidata item is only "media franchise".
- `book:The First Law`: the article covers the trilogy and the later stand-alone books.

### For later steps

- Run `src/embed.py` before the review (below).
- `same_story` and `linked` now see the new facts; 1.5 works from this catalogue.
- `data/catalogue.json` is the second-pass build: run `src/embed.py` on this one.
- The cleaner still loses 2 headings in all 595 pages (one inside a template, one right after a comment on its line); neither is a story section.

```
REAL CHECK T1/1.4
PURPOSE: data/embeddings.npz still holds vectors of the old story text; only the local model can remake them.
COMMAND (from the worktree root, Ollama running):
  /opt/anaconda3/bin/python src/embed.py; echo "exit $?"
  /opt/anaconda3/bin/python -m pytest -q tests
  git status --short data
PASS IF: embed.py exits 0 and saves (595, 768); all 172 tests pass; data/embeddings.npz shows as modified and data/catalogue.json is not changed by these commands.
FAIL IF: any of these differs.
```

**RESULT (run by the orchestrator, 2026-12-27; recorded here as reported):** PASS. `src/embed.py` exit 0, (595, 768) saved; 172 tests passed; six sampled titles re-embedded singly each best matched their own row.

### Fixes after the review FAIL (base ec0b145)

Micro-plan:

- `tests/test_catalogue.py`: `article()` gets a lead longer than the 3,000-character fallback, which covers every `story()` test at once; four cross-medium refused cases; two exception cases; the source of the fake's reply shapes.
- `src/catalogue.py`: `type_problem()` only. `data/type_exceptions.json`: one reason. RESULTS, IMPLEMENTATION.
- Invariants: I8, and no change to `data/catalogue.json` (the vectors were remade from it). Patterns: P2.
- Worked example: allow `novel series`, types `novel series` + `human`: the other type is `human`, which isn't a book, so wrong type.

**Exception rule.** An item with only listed types is vouched for by the exception (Code Geass, The First Law, the manga). If it has any other type, one of those must pass `KIND`; a listed type no longer counts as evidence (2001 keeps `film`; The Lord of the Rings and The Once and Future King keep `literary work`). It fails loudly in one case no current title has: a refused type beside only harmless types that don't fit the medium can't be excused, since an exception may list only refused types.

**Seen failing first** (the new `human` case, old `src/`): `assert ([] == ['book:Long Saga'])`, 1 failed, 131 passed.

**Checks.**

- `/opt/anaconda3/bin/python -m pytest -q tests` -> 181 passed, none expected to fail (177 before the tests of the next section).
- Lint §11.6 on `src/catalogue.py`, `tests/test_catalogue.py`: all checks passed.
- `data/catalogue.json` SHA-256 `270a28607c1177711fc397434357c454e15ccc25aeadfa36c4eabbf2d6e5224b` before and after. Offline rebuild in a scratch copy (`urlopen` raising, old file removed first): exit 0, 595 titles, 0 problems, the same bytes, cache still 65 files. `data/embeddings.npz` SHA-256 `bef8bb92c5fc7d68b6049e5369ea5a815dc4e05158cd9937d40878ee0b529d3c`, untouched.
- Story texts against ec0b145, recounted: 575 differ, 257 in words, 318 in whitespace only.

**Mutants** (scratch copy, `tests/test_catalogue.py`):

- Caught: `STORY` matching nothing (every `story()` test that expects kept text fails); `episodes` and `gameplay` added to `ELSEWHERE`; `KIND` set to "." for each of the four media; the exception skipping the medium check; a listed type counting toward the medium; a sole listed type refused.
- **Not catchable:** `synopsis`, `premise` or `setting` added to `ELSEWHERE`. `ELSEWHERE` is only tried on a heading with no story word, and these are story words, so the mutant changes no behaviour (also 0 of 595 stories differ). The changes that would matter are caught for all three: the word moved from `STORY` to `ELSEWHERE`, and the word added with `ELSEWHERE` tried first.

**Found while checking:** removing `or disamb` from `main()` passed the whole file (§6 P1). Closed below.

### The checks that stop a run (§6 P1; asked by the orchestrator; tests only)

Plan: through `main()` with made-up pages; add a test only where a check had none that isolates it. `src/catalogue.py` unchanged. §5: disambiguation page, missing item, short article. §7: no effect.

Against the earlier tests, removing `not q`, `disamb` or `not raw` passed; so did moving the minimum to 1,999 or 2,001 and counting raw text. Removing the 2,000 minimum or the duplicate check was already caught (`[short]`, `[duplicate]`), and a missing page was already covered (`[missing]`), so those got no copy.

Added:

- A disambiguation page, and a page with no item, each with good type and text: refused as "no usable page", old file kept. The disambiguation shape is as in data/cache/. **UNVERIFIED:** the shape of a page with no item (none in the cache).
- 1,999 cleaned characters refused and 2,000 accepted, with markup that would lift the raw text over the minimum.

The tests pass on the current code, so they were seen failing against mutants:

- `disamb` removed: caught. No other check stops such a page.
- `not q` removed: caught, but only by the message. The run is still refused, because an empty type list is a wrong type (or, with an exception, one that isn't needed). Outcome-equivalent.
- `not raw` removed: **not catchable by outcome.** No text means 0 characters, so the length check always refuses the page ("short text 0"). No test added.
- 2,000 minimum removed, 1,999, 2,001, raw length, duplicate check removed: caught.

`/opt/anaconda3/bin/python -m pytest -q tests` -> 181 passed. Lint §11.6 on `tests/test_catalogue.py`, `src/catalogue.py`: all checks passed. `data/catalogue.json` and `data/embeddings.npz`: same SHA-256 as above.
