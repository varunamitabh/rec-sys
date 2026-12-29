# Build log: T1, trustworthy blind test

## T1/1.1 — The text model is a method like any other (base 4885ecc)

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
- `/opt/anaconda3/bin/python dev/t1-blind-test/compare_picks.py` → 600 pick lists (50 starts, 4 methods, 3 media), ordered comparison with `4885ecc:data/answer_key.json`: **0 differ**. Run before and after the change.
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

## T1/1.4 — The catalogue describes the right works, with story text (base 5bf276b)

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

### Old against new (5bf276b, first pass)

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
- Rebuilt offline (`urlopen` raising): exit 0, 0 problems, second run same bytes, cache still 65 files. Same 595 ids in the same order as 5bf276b; `id`, `medium`, `wiki`, `title`, `profile`: 0 differ.
- Mutants (scratch copy): 19 of 19 caught (4 for (a), 7 for (b), 8 for (c)).
- Against the first pass: only `story` differs, on **66 rows**. Against 5bf276b: `story` 575, other fields as above (`facts` 89 rows).
- **Fallback rows: 46 -> 35** (24 at 5bf276b): tv 23, game 11, book 1. One row is new to the fallback: `tv:American Horror Story`, whose page has no summary heading by name. Twelve left it.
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

### Fixes after the review FAIL (base 5bf276b)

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
- Story texts against 5bf276b, recounted: 575 differ, 257 in words, 318 in whitespace only.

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

## T1/1.5 — the shared filter removes the same story, and only that (base 3668eae)

Micro-plan:

- `src/recommend.py`: `NOT_SERIES` (the two lists) left out of `same_story()`'s keys; name rule "starts with the other as whole words" becomes "the other is the whole title before the colon"; `load_same_story()` reads `data/same_story.json` in `Catalogue.load()`.
- `data/same_story.json`: one group; every two titles in a group are one story; groups don't chain.
- `tests/test_filter.py` (new). Leftovers: `KIND`/`REFUSE`, two catalogue tests, the embeddings test and note, IMPLEMENTATION and RESULTS wording.
- Invariants: I3 (rules chosen from titles and Wikidata facts only; `WEIGHTS`, `ORDER`, `LINK_BONUS` unchanged and now pinned), I5 (one filter for every method; a missing or bad list stops the run), I6. `catalogue.json` and `embeddings.npz` unchanged.
- Patterns: P2, P3 (all pairs over 595 titles listed before and after), P11.
- Edge cases (§5): punctuation and colons in titles; same name in two media; unknown id, missing reason, malformed group, missing file. Sizes, answers, browser, services: not touched.
- §7: `!! CHANGES RESULTS`.
- Worked example, by hand before the change: 390 pairs are joined now. 23 films share the BBC list (23·22/2 = 253 pairs), 5 share the Ghibli list (10 pairs), no pair is in both, and none of the 263 has another shared item. The name rule alone joins 7 pairs, of which 4 are wrong. The list adds 3. After: 390 − 263 − 4 + 3 = 126.

### Seen failing first

New `tests/test_filter.py` against the old `src/`: 27 failed, 28 passed. Key lines: `assert [('movie:No C...`, ...] == []` (lists), `assert not True` (the four named pairs), `assert True == False` ("Harbour Lights" and the like), `assert False` (the film with the three), `DID NOT RAISE` (bad or missing list). Type check, old `src/catalogue.py`: 6 failed, `assert ([] == ['tv:Odd One'])` and the same for four game types. The rest passed at once because the behaviour was already right; each has a mutant below.

### Done

- Files: `src/recommend.py`, `src/catalogue.py` (one pattern each in `KIND` and `REFUSE`), `data/same_story.json` (new), `tests/test_filter.py` (new), `tests/test_catalogue.py`, `tests/test_engine.py` (mixed lengths), `tests/test_embeddings.py` (the note), IMPLEMENTATION, RESULTS, `dev/t1-blind-test/list_pairs.py` (new).
- **Joins are whole groups:** every two titles of a group are one story, and groups don't chain. The step's three pairs are the only new ones this gives, because Wikidata already joins those three with each other. *The Lord of the Rings* book and the film are still joined by the name rule alone.
- **Name rule,** by name alone on the 595 titles: 51 pairs before, 35 now, none gained. 16 lost: the 4 wrong ones, and 12 that Wikidata still joins (numbered sequels such as *The Last of Us Part II*; *Akira* with "Akira (manga)", whose "(manga)" stays in the title). Limits: a "(manga)" namesake is now joined only through Wikidata; so is a numbered sequel, unless its number follows a colon ("Name: Part Two") or adds one letter to the end (on the catalogue, the name rule joins two such pairs: *Final Fantasy VI*/*VII*, *Crusader Kings II*/*III*); an unrelated "Name: Subtitle" with a name of 5 or more characters would still be joined (none in the catalogue).
- `/opt/anaconda3/bin/python -m pytest -q tests` -> 242 passed. Lint §11.6 on the changed Python: all checks passed. (`src/build_test.py`, not touched, has an unused import for the step that next edits it.)
- `data/catalogue.json` (`270a28607c11`) and `data/embeddings.npz` (`bef8bb92c5fc`) unchanged. Offline rebuild in a scratch copy with the new type check (`urlopen` raising, old file removed): exit 0, 595 titles, 0 problems, the same bytes.
- No pick list, `data/answer_key.json` or ratings file was opened or printed. No REAL CHECK: nothing here depends on a service or browser.

### Mutants (scratch copy): 29 of 29 caught

Lists not ignored; a listed film matching nothing; the old prefix rule; no subtitle rule; subtitle rule for any length; subtitles matched too; no one-letter rule; the list ignored; groups chaining; only the first title of a group joined; unknown id, missing reason, bad ids, extra key or missing file accepted; no one-per-franchise; `linked()` one way only; creator ignored; fixed picks filtered; pool in method order, shuffled and not; a weight, the order factors or the bonus changed; problems not printed; `character list` pattern removed; TV episode accepted; game developer accepted; texts batched by length (the old version of that test missed this by construction).

### Near-misses seen and left alone (not named by the step; for the orchestrator)

Still joined, by the rule as written (shared universe, franchise or source):

- `tv:Daredevil (TV series)` / `movie:Black Panther (film)` (Q642878, Marvel Cinematic Universe).
- `movie:The Dark Knight` / `game:Batman: Arkham City` (Q2695156); `game:Control (video game)` / `game:Alan Wake 2` (Q119846985); `game:Portal 2` / `game:Half-Life 2` (Q18822315); `game:Total War: Shogun 2` / `game:Total War: Warhammer II` (Q380346).
- `movie:Excalibur (film)` / `book:The Once and Future King`: two retellings of one source (Q1136104).
- `book:Iliad` / `book:Odyssey`: Wikidata "series" Q578605, Epic Cycle. Two works, not a list.

Not joined, and arguably one universe (my general knowledge, not a catalogue fact):

- `book:The Way of Kings` / `book:Mistborn: The Final Empire` (same creator Q457608; series items Q7766706 against Q268100, Q18535364).
- `game:Ico` / `game:Shadow of the Colossus` / `game:The Last Guardian` (shared creator Q2524011, no shared series or universe).

Also: one TV row has type "television series season", which `KIND` accepts; only episodes were named.

### Every joined pair (`python dev/t1-blind-test/list_pairs.py --all`)

Gone: the 253 pairs among the 23 films of BBC's list and the 10 among the 5 Studio Ghibli films (both sets are written out in `tests/test_filter.py`; none of those pairs shared anything else), and the four below. Every pair joined before and not listed as gone is under "now", with the same reason as before.

```
titles 595 | joined before 390 | after 126 | no longer 267 (263 by a list) | new 3
gone: tv:Gravity Falls || movie:Gravity (2013 film) || name rule
gone: tv:Kingdom (South Korean TV series) || movie:Kingdom of Heaven (film) || name rule
gone: tv:Kingdom (South Korean TV series) || game:Kingdom Come: Deliverance || name rule
gone: movie:Seven Samurai || movie:Seven (1995 film) || name rule
new:  tv:The Lord of the Rings: The Rings of Power || movie:The Lord of the Rings: The Fellowship of the Ring || same_story.json
new:  movie:The Lord of the Rings: The Fellowship of the Ring || book:The Hobbit || same_story.json
new:  movie:The Lord of the Rings: The Fellowship of the Ring || book:The Silmarillion || same_story.json
now:  tv:Game of Thrones || tv:House of the Dragon || Q17164884[franchise/franchise] Q2461698[universe/universe]
now:  tv:Game of Thrones || book:A Game of Thrones || Q17164884[franchise/franchise] Q2461698[universe/universe] Q45875[based_on/series]
now:  tv:House of the Dragon || book:A Game of Thrones || Q17164884[franchise/franchise] Q2461698[universe/universe]
now:  tv:The Witcher (TV series) || book:The Last Wish (book) || Q11835640[based_on/series] Q142592704[franchise/franchise] Q1989642[universe/universe]
now:  tv:The Witcher (TV series) || book:Blood of Elves || Q11835640[based_on/series] Q142592704[franchise/franchise] Q1989642[universe/universe]
now:  tv:The Witcher (TV series) || game:The Witcher 3: Wild Hunt || Q11835640[based_on/based_on] Q142592704[franchise/franchise] Q1989642[universe/universe]
now:  tv:The Lord of the Rings: The Rings of Power || movie:The Lord of the Rings: The Fellowship of the Ring || same_story.json
now:  tv:The Lord of the Rings: The Rings of Power || book:The Lord of the Rings || Q142330074[franchise/franchise] Q15228[based_on/itself]
now:  tv:The Lord of the Rings: The Rings of Power || book:The Hobbit || Q142330074[franchise/franchise]
now:  tv:The Lord of the Rings: The Rings of Power || book:The Silmarillion || Q142330074[franchise/franchise]
now:  tv:The Last Kingdom (TV series) || book:The Saxon Stories || Q7762369[based_on/itself]
now:  tv:Black Sails (TV series) || book:Treasure Island || Q185118[based_on/itself]
now:  tv:Shōgun (2024 TV series) || book:Shōgun (novel) || Q124024285[universe/universe] Q1336124[based_on/itself]
now:  tv:Breaking Bad || tv:Better Call Saul || Q1079[itself/based_on] Q113461786[franchise/franchise] Q113650881[universe/universe]
now:  tv:Fargo (TV series) || movie:Fargo (1996 film) || Q222720[based_on/itself] Q28146474[universe/universe]
now:  tv:Sherlock (TV series) || book:The Hound of the Baskervilles || Q2316684[based_on/series]
now:  tv:Hannibal (TV series) || movie:The Silence of the Lambs (film) || Q16153451[franchise/franchise]
now:  tv:Yellowstone (American TV series) || tv:1883 (TV series) || Q136297400[franchise/franchise] Q47452423[itself/based_on]
now:  tv:Altered Carbon (TV series) || book:Altered Carbon || Q1170644[based_on/itself]
now:  tv:Silo (TV series) || book:Silo (series) || Q19319226[based_on/itself]
now:  tv:Daredevil (TV series) || movie:Black Panther (film) || Q642878[franchise+universe/franchise+universe+series]
now:  tv:The Expanse (TV series) || book:Leviathan Wakes || Q19610143[based_on/series]
now:  tv:Star Trek: The Next Generation || tv:Star Trek: Deep Space Nine || Q1077[based_on/based_on] Q1092[franchise/franchise] Q18043309[universe/universe]
now:  tv:Firefly (TV series) || movie:Serenity (2005 film) || Q17376102[universe/universe] Q5451845[franchise/franchise]
now:  tv:The Mandalorian || tv:Andor (TV series) || Q19786052[universe/universe] Q462[franchise+based_on/franchise+based_on]
now:  tv:The Mandalorian || movie:Star Wars (film) || Q19786052[universe/universe] Q462[franchise+based_on/franchise]
now:  tv:The Mandalorian || movie:The Empire Strikes Back || Q19786052[universe/universe] Q462[franchise+based_on/franchise]
now:  tv:The Mandalorian || game:Star Wars: Knights of the Old Republic (video game) || Q462[franchise+based_on/franchise]
now:  tv:Andor (TV series) || movie:Star Wars (film) || Q19786052[universe/universe] Q462[franchise+based_on/franchise]
now:  tv:Andor (TV series) || movie:The Empire Strikes Back || Q19786052[universe/universe] Q462[franchise+based_on/franchise]
now:  tv:Andor (TV series) || game:Star Wars: Knights of the Old Republic (video game) || Q462[franchise+based_on/franchise]
now:  tv:Foundation (TV series) || book:Foundation (Isaac Asimov novel) || Q1564644[based_on/series]
now:  tv:Ghost in the Shell: Stand Alone Complex || movie:Ghost in the Shell (1995 film) || Q69297552[universe/universe] Q92582[based_on/based_on]
now:  tv:Castlevania (TV series) || game:Castlevania: Symphony of the Night || Q139388161[franchise/franchise] Q2515184[based_on/series]
now:  tv:The Walking Dead (TV series) || game:The Walking Dead (video game) || Q3177580[franchise/franchise] Q340181[based_on/based_on]
now:  tv:The Last of Us (TV series) || game:The Last of Us || Q1986744[based_on/itself] Q28062624[franchise/franchise+series] Q64418453[universe/universe]
now:  tv:The Last of Us (TV series) || game:The Last of Us Part II || Q28062624[franchise/franchise+series] Q64418453[universe/universe]
now:  tv:Station Eleven (miniseries) || book:Station Eleven || Q20645702[based_on/itself]
now:  tv:The Handmaid's Tale (TV series) || book:The Handmaid's Tale || Q1541914[based_on/itself]
now:  tv:The Man in the High Castle (TV series) || book:The Man in the High Castle || Q749783[based_on/itself]
now:  tv:Good Omens (TV series) || book:Good Omens || Q1052459[based_on/itself]
now:  tv:American Gods (TV series) || book:American Gods || Q430514[based_on/itself]
now:  tv:Pride and Prejudice (1995 TV series) || movie:Pride & Prejudice (2005 film) || Q170583[based_on/based_on]
now:  tv:Pride and Prejudice (1995 TV series) || book:Pride and Prejudice || Q170583[based_on/itself]
now:  tv:Normal People (TV series) || book:Normal People || Q55360383[based_on/itself]
now:  tv:Sacred Games (TV series) || book:Sacred Games (novel) || Q2210960[based_on/itself]
now:  tv:Mahabharat (1988 TV series) || book:Mahabharata || name rule
now:  movie:The Lord of the Rings: The Fellowship of the Ring || book:The Lord of the Rings || name rule
now:  movie:The Lord of the Rings: The Fellowship of the Ring || book:The Hobbit || same_story.json
now:  movie:The Lord of the Rings: The Fellowship of the Ring || book:The Silmarillion || same_story.json
now:  movie:Dune (2021 film) || book:Dune (novel) || Q18011049[franchise/franchise] Q190192[based_on/itself]
now:  movie:The Godfather || movie:The Godfather Part II || Q142574466[franchise/franchise] Q243556[based_on/based_on] Q3225260[series/series]
now:  movie:The Godfather || book:The Godfather (novel) || Q142574466[franchise/franchise] Q243556[based_on/itself]
now:  movie:The Godfather Part II || book:The Godfather (novel) || Q142574466[franchise/franchise] Q243556[based_on/itself]
now:  movie:No Country for Old Men || book:No Country for Old Men (novel) || Q611689[based_on/itself]
now:  movie:True Grit (2010 film) || book:True Grit (novel) || Q1276950[based_on/itself]
now:  movie:Excalibur (film) || book:The Once and Future King || Q1136104[based_on/based_on]
now:  movie:Blade Runner || movie:Blade Runner 2049 || Q48724847[franchise/franchise]
now:  movie:Blade Runner || book:Do Androids Dream of Electric Sheep? || Q48724847[franchise/franchise] Q605249[based_on/itself]
now:  movie:Blade Runner 2049 || book:Do Androids Dream of Electric Sheep? || Q48724847[franchise/franchise]
now:  movie:Akira (1988 film) || book:Akira (manga) || Q91486[based_on/itself]
now:  movie:The Terminator || movie:Terminator 2: Judgment Day || Q124044064[universe/universe] Q620588[franchise/franchise] Q98063049[series/series]
now:  movie:The Martian (film) || book:The Martian (Weir novel) || Q124083179[universe/universe] Q17111624[based_on/itself]
now:  movie:Alien (film) || movie:Aliens (film) || Q143039478[series/series] Q1990792[franchise/franchise] Q26996109[universe/universe]
now:  movie:Alien (film) || game:Alien: Isolation || Q26996109[universe/universe]
now:  movie:Aliens (film) || game:Alien: Isolation || Q26996109[universe/universe]
now:  movie:Star Wars (film) || movie:The Empire Strikes Back || Q19786052[universe/universe] Q22092344[series/series] Q25540859[series/series] Q462[franchise/franchise]
now:  movie:Star Wars (film) || game:Star Wars: Knights of the Old Republic (video game) || Q462[franchise/franchise]
now:  movie:The Empire Strikes Back || game:Star Wars: Knights of the Old Republic (video game) || Q462[franchise/franchise]
now:  movie:Mad Max: Fury Road || movie:Mad Max 2 || Q3275141[franchise+series/franchise+series]
now:  movie:The Road (2009 film) || book:The Road || Q1140295[based_on/itself]
now:  movie:Spider-Man: Into the Spider-Verse || game:Spider-Man (2018 video game) || name rule
now:  movie:The Dark Knight || game:Batman: Arkham City || Q2695156[based_on/based_on]
now:  movie:The Shining (film) || book:The Shining (novel) || Q470937[based_on/itself]
now:  movie:Annihilation (film) || book:Annihilation (VanderMeer novel) || Q16961640[based_on/itself]
now:  movie:Bram Stoker's Dracula (1992 film) || book:Dracula || Q41542[based_on/itself]
now:  movie:Master and Commander: The Far Side of the World || book:Master and Commander || Q923416[based_on/itself]
now:  movie:Apocalypse Now || book:Heart of Darkness || Q129778[based_on/itself]
now:  movie:Pride & Prejudice (2005 film) || book:Pride and Prejudice || Q170583[based_on/itself]
now:  book:The Lord of the Rings || book:The Hobbit || Q142330074[franchise/franchise] Q81738[universe/universe]
now:  book:The Lord of the Rings || book:The Silmarillion || Q142330074[franchise/franchise] Q81738[universe/universe]
now:  book:The Hobbit || book:The Silmarillion || Q142330074[franchise/franchise] Q81738[universe/universe]
now:  book:The Last Wish (book) || book:Blood of Elves || Q11835640[series/series] Q142592704[franchise/franchise] Q1989642[universe/universe]
now:  book:The Last Wish (book) || game:The Witcher 3: Wild Hunt || Q11835640[series/based_on] Q142592704[franchise/franchise] Q1989642[universe/universe]
now:  book:Blood of Elves || game:The Witcher 3: Wild Hunt || Q11835640[series/based_on] Q142592704[franchise/franchise] Q1989642[universe/universe]
now:  book:The Song of Achilles || book:Iliad || Q8275[based_on/itself]
now:  book:Iliad || book:Odyssey || Q578605[series/series]
now:  book:Metro 2033 (novel) || game:Metro Exodus || Q1925693[universe+series/universe] Q916423[itself/based_on]
now:  game:Red Dead Redemption 2 || game:Red Dead Redemption || Q116151681[universe/universe] Q3422689[series/series]
now:  game:Grand Theft Auto V || game:Grand Theft Auto IV || Q132730[series/series] Q2803119[universe/universe]
now:  game:Grand Theft Auto V || game:Grand Theft Auto: San Andreas || Q132730[series/series]
now:  game:Grand Theft Auto IV || game:Grand Theft Auto: San Andreas || Q132730[series/series]
now:  game:The Elder Scrolls V: Skyrim || game:The Elder Scrolls III: Morrowind || Q106608779[franchise/franchise] Q111194616[universe/universe] Q466530[series/series]
now:  game:Baldur's Gate 3 || game:Baldur's Gate II: Shadows of Amn || Q2640148[series/series]
now:  game:Dragon Age: Origins || game:Dragon Age: Inquisition || Q1766436[series/series]
now:  game:Crusader Kings III || game:Crusader Kings II || Q140610423[universe/universe] Q99535472[series/series]
now:  game:Total War: Shogun 2 || game:Total War: Warhammer II || Q380346[series/series]
now:  game:Final Fantasy Tactics || game:Final Fantasy XVI || Q12391356[franchise/franchise]
now:  game:Final Fantasy Tactics || game:Final Fantasy VII || Q12391356[franchise/franchise] Q99415917[universe/universe]
now:  game:Final Fantasy Tactics || game:Final Fantasy VI || Q12391356[franchise/franchise] Q99415917[universe/universe]
now:  game:Final Fantasy Tactics || game:Final Fantasy X || Q12391356[franchise/franchise] Q99415917[universe/universe]
now:  game:Final Fantasy XVI || game:Final Fantasy VII || Q12391356[franchise/franchise] Q99416119[series/series]
now:  game:Final Fantasy XVI || game:Final Fantasy VI || Q12391356[franchise/franchise] Q99416119[series/series]
now:  game:Final Fantasy XVI || game:Final Fantasy X || Q12391356[franchise/franchise] Q99416119[series/series]
now:  game:Final Fantasy VII || game:Final Fantasy VI || Q12391356[franchise/franchise] Q99415917[universe/universe] Q99416119[series/series]
now:  game:Final Fantasy VII || game:Final Fantasy X || Q12391356[franchise/franchise] Q99415917[universe/universe] Q99416119[series/series]
now:  game:Final Fantasy VI || game:Final Fantasy X || Q12391356[franchise/franchise] Q99415917[universe/universe] Q99416119[series/series]
now:  game:Persona 5 || game:Persona 4 || Q1083352[series/series] Q116773825[universe/universe] Q116778533[franchise/franchise]
now:  game:The Legend of Zelda: Breath of the Wild || game:The Legend of Zelda: Ocarina of Time || Q12393[series/series] Q126726085[franchise/franchise] Q1399781[universe/universe]
now:  game:The Legend of Zelda: Breath of the Wild || game:The Legend of Zelda: Majora's Mask || Q12393[series/series] Q126726085[franchise/franchise] Q1399781[universe/universe]
now:  game:The Legend of Zelda: Ocarina of Time || game:The Legend of Zelda: Majora's Mask || Q12393[series/series] Q126726085[franchise/franchise] Q1399781[universe/universe]
now:  game:God of War (2018 video game) || game:God of War Ragnarök || Q390137[series/series] Q99399853[universe/universe]
now:  game:God of War (2018 video game) || game:God of War II || Q390137[series/series] Q99399853[universe/universe]
now:  game:God of War Ragnarök || game:God of War II || Q390137[series/series] Q99399853[universe/universe]
now:  game:Assassin's Creed II || game:Assassin's Creed IV: Black Flag || Q110915046[franchise/franchise] Q420292[series/series] Q96308158[universe/universe]
now:  game:Assassin's Creed II || game:Assassin's Creed Valhalla || Q110915046[franchise/franchise] Q420292[series/series] Q96308158[universe/universe]
now:  game:Assassin's Creed IV: Black Flag || game:Assassin's Creed Valhalla || Q110915046[franchise/franchise] Q420292[series/series] Q96308158[universe/universe]
now:  game:Uncharted 2: Among Thieves || game:Uncharted 4: A Thief's End || Q1064135[series/series] Q122264888[universe/universe]
now:  game:Deus Ex (video game) || game:Deus Ex: Human Revolution || Q746459[series/series]
now:  game:Portal 2 || game:Half-Life 2 || Q18822315[universe/universe]
now:  game:BioShock || game:BioShock Infinite || Q4914658[series/series]
now:  game:Control (video game) || game:Alan Wake 2 || Q119846985[universe/universe]
now:  game:Resident Evil 4 || game:Resident Evil 2 (2019 video game) || Q109303478[series/series] Q17520607[universe/universe] Q220260[franchise/franchise]
now:  game:Mass Effect 2 || game:Mass Effect (video game) || Q3551236[universe/universe] Q953242[franchise+series/franchise+series]
now:  game:The Last of Us || game:The Last of Us Part II || Q28062624[franchise+series/franchise+series] Q64418453[universe/universe]
now:  game:Fallout: New Vegas || game:Fallout 3 || Q111195255[universe/universe] Q167835[series/series]
```

### Fixes after the review FAIL (base 3668eae; tests and docs only, `src/` unchanged)

Micro-plan: `tests/test_filter.py` (page and method names, name-rule boundaries, a hand-worked score table), then every other test added in this step; IMPLEMENTATION and the note in `tests/test_embeddings.py`. Invariants: I1, I3. Patterns: P2. §5: punctuation, titles. §7: no effect. Worked example: Alder and Birch hold six themes in reverse order: cosine 2.25/2.835 = 50/63, times 0.45 = 5/14.

- **Page (I1).** The fake methods carry the five real names, checked against `systems()`. Each takes each of five disjoint pairs of made-up titles in turn, so the page moves if any one is put first or last. A second comparison pools the same six titles with other ones chosen by three methods, so ordering by how many chose a title, or showing that number, fails too.
- **Name rule.** 7 and 8 characters for the trailing letter, 4 and 5 before a colon, 1 and 2 extra letters, each in both argument orders; also which part of the title counts.
- **Scores.** A made-up four-title table worked by hand in the test's docstring; each weight joins its own pair. How rare a tag is (the IDF factor, not one of the frozen numbers, unchanged by this step) is made to cancel, so no test here covers it.
- **Other tests of this step, strengthened:** one per franchise against any earlier pick; fixed picks also repeat the start; a shared franchise is not `linked()`; bad lists (ids as an object, a bad second group, `{}` as the file, the "reason" message); two more accepted game types; two problems that must both be printed.
- **Docs.** IMPLEMENTATION: a "television series season" passes the TV check (one row). The embeddings note cites PROGRESS.md: the 1.1 entry here has no recorded result.

The new tests pass on the current code, so they were seen failing against mutants (scratch copy): 66 of 66 caught. Each of the five methods first and last, before and after the shuffle (20); most-chosen first, vote count and method names on the page; extra letters `== 0`, `== 2`, `<= 2`, `>= 1`; trailing-letter minimum 1, 7, 9 and on the longer title; colon minimum 1, 4, 6, 7; six other ways to misread a title and two ways to skip cleaning it; `WEIGHTS` ignored, each weight ignored, two swapped; `ORDER` ignored, reversed, sixth tag dropped; `LINK_BONUS` ignored, one way only, on the diagonal; franchise dedupe against only the first or last pick; fixed picks filtered; franchise counted as linked; three looser list checks; two narrower game patterns; only the first problem printed.

- **Equivalent, so not catchable:** extra letters `<= 1` (a difference of 0 with the same start is an equal title), and dropping `colon and` (without a colon the main title is the whole title, which equality already joins).

`/opt/anaconda3/bin/python -m pytest -q tests` -> 261 passed (replaces the 242 above; the 29 mutants above are apart from these). Lint §11.6 on the changed Python: all checks passed. `data/catalogue.json` (`270a28607c11`) and `data/embeddings.npz` (`bef8bb92c5fc`) unchanged.

### Fixes after the second review FAIL (base 3668eae; tests, plus one local renamed)

Micro-plan:

- `tests/test_filter.py`: shared items in every pair of the four fields and as the other title's own item, both orders; a control pair; `linked()` with a second value; `rank()` medium, start, count and ties; an unknown id first, middle, last and in a second group. `tests/test_catalogue.py`: `type_problem()` word boundaries and each "... series" alternative.
- `src/recommend.py`: the local `words` in `profile_parts` renamed `tags`, nothing else.
- Invariants: I3 (no weight, rule or data change), I5, I8. Patterns: P2, P3. §5: punctuation, non-Latin letters, ties, repeatability. §7: no effect.
- Worked example: `franchise: [Q-a, Q1, Q-c]` against `based_on: [Q-b, Q1, Q-d]`, titles *Alder* and *Birch*: one story, by `Q1` alone.

Seen failing: these tests pass on the current code, so each was checked against the mutants below in scratch copies. Against the 261 tests of the last entry, 58 of the 214 mutants of the first run survived (among them `-> *[]` for `franchise`, `universe` and `based_on`, and dropping `qid`, the reviewer's blocker). With the new tests only equivalent ones survived. The 16 field-name mutants were added after and were all caught.

**230 mutants: 219 caught, 9 equivalent, 2 survive** (the two `REFUSE tv` ones marked `**` below; see the third review's entry). `*` marks one of the 58 that passed the 261 tests. "Caught by" is the first test that failed (`pytest -x`).

| Where | Mutant | Caught by |
|---|---|---|
| NOT_SERIES | `"Q26705935",` → `"Q0",`; `"Q104830727"}` → `"Q0"}` | `test_films_that_only_share_a_list_are_different_stories` |
| words | `r"\W+", "` → `r"\W", "` *; `", " ", title` → `", "", title` *; `", title.lower()).strip(` → `", title).strip(`; `lower()).strip()` → `lower())`; `sub(r"\W+",` → `sub(r"[^a-z0-9]+",` *; `sub(r"\W+",` → `sub(r"[\W\d]+",` * | `test_the_name_rule` |
| load | `/ "same_story.json",` → `/ "same.json",`; `- {"ids", "why"}:` → `- {"why"}:`; `{"ids", "why"}:` → `{"ids"}:`; `(g) - {"ids` → `(g) & {"ids`; `len(set(got)) == len(got) >= 2` → `len(set(got)) == len(got) == 2`; `if i not in known]` → `if i in known]` | `test_all_five_methods_are_listed_without_the_file` |
| load | `set(ids)` → `set(ids[1:])`; `len(set(got)) == len(got) >= 2` → `len(set(got)) == len(got) >= 3`; `in groups]` → `in groups[:1]]` | `test_every_two_titles_of_a_group_are_joined_and_groups_do_not_chain` |
| load | `raise ValueError(f"{path}: {why}")` → `raise ValueError(f"{why}")`; `raise ValueError(f"{path}: {why}")` → `return None`; `json.JSONDecodeError as e: stop(e)` → `json.JSONDecodeError: groups = []`; `except json.JSONDecodeError as e` → `except KeyError as e`; `if not isinstance(groups, list):` → `if False:`; `(groups, list):` → `(groups, (list, dict)):`; `dict) or set(g` → `dict) and set(g`; `if not isinstance(g, dict) or set(g)` → `if set(g)` *; `, dict) or set(g) - {"ids", "why"}:` → `, dict):`; `(g, dict) or` → `(g, (dict, list)) or` *; `"why"}:` → `"why", "also"}:`; `("why")` → `("why", "w")`; `isinstance(got, list) and` → (removed); `isinstance(got, list) and` → `isinstance(got, (list, dict)) and`; `isinstance(got, list) and` → `isinstance(got, (list, str)) and` *; `all(isinstance(i, str) for i in got) and` → (removed); `all(isinstance(i` → `any(isinstance(i`; `len(set(got)) == len(got) >= 2` → `len(got) >= 2`; `len(set(got)) == len(got) >= 2` → `len(set(got)) >= 2` *; `len(set(got)) == len(got) >= 2` → `len(set(got)) == len(got) >= 1`; `len(set(got)) == len(got) >= 2` → `len(set(got)) == len(got)`; `if not (isinstance(why, str) and why.strip()):` → `if not why.strip():`; `if not (isinstance(why, str) and why.strip()):` → `if not isinstance(why, str):`; `and why.strip()):` → `and why):`; `str) and why.strip` → `str) or why.strip`; `if not (isinstance(why, str) and why.strip()):` → `if False:`; `in got if i` → `in got[:1] if i`; `in got if i` → `in got[1:] if i` *; `in got if i` → `in got[:-1] if i`; `in got if i` → `in got[-1:] if i` *; `in got if i` → `in got[::2] if i`; `in got if i` → `in got[:2] if i` *; `:= [i for i in got if i not in known]:` → `:= []:` | `test_a_bad_list_stops_the_run_and_names_the_fault` |
| load | `in groups]` → `in groups[1:]]`; `"ids"] for g` → `"ids"][:2] for g`; `return [g["ids"] for g in groups]` → `return []` | `test_the_fellowship_film_is_middle_earth` |
| init | `in group} for` → `in group[:2]} for`; `cls(rows, load_same_story([r["id"] for r in rows]))` → `cls(rows)` | `test_the_fellowship_film_is_middle_earth` |
| init | `group in same]` → `group in list(same)[:1]]`; `] for i in group} for group in same]` → `] for group in same for i in group}]` | `test_every_two_titles_of_a_group_are_joined_and_groups_do_not_chain` |
| same_story | `self.rows[b]` → `self.rows[a]`; `keys(x) & keys(y)` → `keys(x) \| keys(y)`; `any(a in` → `all(a in` | `test_saved_vectors_rank_by_angle` |
| keys | `r["qid"],` → (removed) * | `test_a_title_that_another_title_names_is_the_same_story` |
| keys | `*f.get("franchise", [])` → `*[]` *; `*f.get("franchise", [])` → `*f.get("franchise", [])[:1]` *; `*f.get("franchise", [])` → `*f.get("franchise", [])[-1:]` *; `*f.get("universe", [])` → `*[]` *; `*f.get("universe", [])` → `*f.get("universe", [])[:1]` *; `*f.get("universe", [])` → `*f.get("universe", [])[-1:]` *; `*f.get("based_on", [])` → `*[]` *; `*f.get("based_on", [])` → `*f.get("based_on", [])[:1]` *; `*f.get("based_on", [])` → `*f.get("based_on", [])[-1:]` *; `*f.get("series", [])` → `*f.get("series", [])[-1:]` *; `return {r["qid"], *f.get("franchise", []), *f.get("universe", []), *f.get("based_on", []), *f.get("series", [])} - NOT_SERIES` → `return {(k, q) for k in ["franchise", "universe", "based_on", "series"] for q in f.get(k, []) if q not in NOT_SERIES} \| {r["qid"]}` * | `test_a_shared_item_joins_two_titles_whichever_field_holds_it` |
| keys | `*f.get("series", [])` → `*[]`; `*f.get("series", [])` → `*f.get("series", [])[:1]` | `test_a_list_does_not_hide_a_real_link` |
| keys | `- NOT_SERIES` → (removed); `[])} -` → `[]), *f.get("creator", [])} -` | `test_films_that_only_share_a_list_are_different_stories` |
| keys | `), *f.get("series", [])} - NOT_SERIES` → `), *(set(f.get("series", [])) - NOT_SERIES)}` * | `test_a_list_is_not_a_story_under_any_field` |
| keys | `[])} -` → `[]), *f.get("genre", [])} -`; `[])} -` → `[]), *f.get("inspired_by", [])} -` | `test_every_system_gives_two_valid_picks` |
| same_story | `keys(x) & keys(y)` → `keys(x) == keys(y)`; `keys(x) & keys(y)` → `keys(x) <= keys(y)`; `keys(x) & keys(y)` → `False`; `keys(x) & keys(y)` → `keys(x) & {y['qid']}`; `keys(x) & keys(y)` → `{x['qid']} & keys(y)`; `or any(` → `and any(`; `return True` → `return False` | `test_same_story_catches_adaptations_but_not_strangers` |
| same_story | `keys(x) & keys(y)` → `len(keys(x) & keys(y)) > 1` | `test_a_list_does_not_hide_a_real_link` |
| same_story | `in group and b in` → `in group or b in`; `any(a in group and b in` → `any(b in` | `test_every_system_gives_two_valid_picks` |
| same_story | `in group and b in group for group` → `in group for group` | `test_every_two_titles_of_a_group_are_joined_and_groups_do_not_chain` |
| same_story | `any(a in group and b in group for group in self.listed)` → `False` | `test_the_fellowship_film_is_middle_earth` |
| name | `(x, y)]` → `(x, x)]`; `return n[0] == n[1]` → `return n[0] != n[1]` | `test_saved_vectors_rank_by_angle` |
| name | `= [words(r["title"]) for` → `= [r["title"].lower() for`; `y), (n[1], x)):` → `y),):`; `((n[0], y), (n[1], x)):` → `((n[1], x),):`; `0], y), (n[1], x)):` → `0], x), (n[1], y)):`; `r["title"].partition(":")` → `r["title"].partition("-")`; `len(other) >= 5` → `len(other) == 5`; `words(main) == other` → `main.lower() == other`; `return True` → `return False` | `test_names_alone_still_join_these` |
| name | `r["title"].partition(":")` → `r["title"].rpartition(":")`; `r["title"].partition(":")` → `r["title"].partition(": ")` *; `len(other) >= 5` → `len(other) >= 4`; `len(other) >= 5` → `len(other) >= 6`; `len(other) >= 5` → `len(other) > 5`; `len(other) >= 5` → `True`; `len(other) >= 5` → `len(r["title"]) >= 5`; `len(other) >= 5` → `len(main) >= 5` *; `words(main) == other` → `other.startswith(words(main))`; `words(main) == other` → `words(main).endswith(other)`; `return n[0] == n[1]` → `return False` | `test_the_name_rule` |
| name | `r["title"].partition(":")` → `r["title"].partition(" ")`; `words(main) == other` → `other in words(main)`; `words(main) == other` → `words(main).startswith(other)` | `test_a_title_that_only_starts_with_another_title_is_not_the_same_story` |
| name | `colon and len` → `colon or len`; `and words(main)` → `or words(main)`; `words(main) == other` → `words(main) != other` | `test_every_system_gives_two_valid_picks` |
| name | `sorted(n, key=len)` → `sorted(n, key=len, reverse=True)`; `sorted(n, key=len)` → `n`; `return n[0] == n[1]` → `return n[0] in n[1]` | `test_same_story_catches_adaptations_but_not_strangers` |
| trailing | `len(short) >= 8` → `len(short) >= 7`; `len(short) >= 8` → `len(short) >= 9`; `len(short) >= 8` → `len(short) > 8`; `len(short) >= 8` → `len(long) >= 8`; `len(short) >= 8` → `True`; `long.startswith(short)` → `short in long`; `len(long) - len(short) == 1` → `len(long) - len(short) <= 2`; `len(long) - len(short) == 1` → `len(long) - len(short) >= 1`; `len(long) - len(short) == 1` → `True` | `test_the_name_rule` |
| trailing | `len(short) >= 8` → `len(short) == 8`; `long.startswith(short)` → `long.endswith(short)`; `len(long) - len(short) == 1` → `len(long) - len(short) == 2`; `len(long) - len(short) == 1` → `len(long) - len(short) == 0`; `return True` → `return False` | `test_same_story_catches_adaptations_but_not_strangers` |
| trailing | `long.startswith(short)` → `True`; `>= 8 and long` → `>= 8 or long`; `(short) and len` → `(short) or len` | `test_every_system_gives_two_valid_picks` |
| linked | `self.rows[b]["qid"] in x.get("inspired_by", []) or` → (removed); `or self.rows[a]["qid"] in y.get("inspired_by", [])` → (removed); `or` → `and`; `x.get("inspired_by", [])` → `x.get("inspired_by", [])[:1]` *; `x.get("inspired_by", [])` → `x.get("based_on", [])`; `y.get("inspired_by", [])` → `y.get("inspired_by", [])[:1]` *; `y.get("inspired_by", [])` → `y.get("based_on", [])`; `self.rows[b]["qid"]` → `self.rows[a]["qid"]`; `self.rows[a]["qid"]` → `self.rows[b]["qid"]`; `return direct or bool(set(` → `return bool(set(`; `x.get("creator", [])` → `x.get("creator", [])[:1]`; `y.get("creator", [])` → `y.get("creator", [])[:1]`; `&` → `\|`; `&` → `<=` | `test_linked` |
| linked | `return direct or bool(set` → `return direct and bool(set`; `return direct or bool(set(x.get("creator", [])) & set(y.get("creator", [])))` → `return direct`; `x.get("creator", [])` → `x.get("franchise", [])`; `y.get("creator", [])` → `y.get("franchise", [])`; `&` → `==` | `test_a_shared_studio_links_two_games_but_does_not_make_them_one_story` |
| rank | `or self.medium[b] != medium or self.same_story(a,` → `or self.same_story(a,`; `!= medium or self.same_story(a, b):` → `!= medium:`; `= a or self.medium` → `= a and self.medium`; `= medium or self.same_story` → `= medium and self.same_story` | `test_every_system_gives_two_valid_picks` |
| rank | `[b] != medium` → `[b] == medium`; `if any(self.same_story` → `if all(self.same_story`; `if len(picks) == k:` → `if len(picks) == k + 1:`; `if len(picks) == k:` → `if len(picks) == k - 1:`; `if len(picks) == k:` → `if False:`; `break` → `continue`; `medium, k=2):` → `medium, k=3):`; `medium, k=2):` → `medium, k=1):`; `np.argsort(-S[a]` → `np.argsort(S[a]`; `in picks]` → `in picks[::-1]]` | `test_saved_vectors_rank_by_angle` |
| rank | `if any(self.same_story(b, p) for p in picks):` → `if False:`; `in picks):` → `in picks[:1]):`; `in picks):` → `in picks[-1:]):`; `self.same_story(b, p)` → `self.same_story(a, p)` | `test_one_title_per_franchise` |
| rank | `np.argsort(-S[a], kind="stable")` → `np.argsort(-S[a])` * | `test_equal_scores_are_picked_in_catalogue_order` |
| KIND game | `\bvideo game$\|\bexpansion` → `\bvideo game\b\|\bexpansion`; `\bvideo game$\|\bexpansion` → `\bvideo game\|\bexpansion` | `test_a_series_franchise_character_or_wrong_medium_is_refused` |
| KIND game | `: r"\bvideo game$\|` → `: r"video game$\|` *; `r"\bvideo game$\|\bexpansion` → `r"\bgame$\|\bexpansion` *; `game$\|\bexpansion pack\b` → `game$\|expansion pack\b` *; `\bexpansion pack\b"}` → `\bexpansion pack"}` *; `game$\|\bexpansion pack\b"}` → `game$\|\bpack\b"}` *; `$\|\bexpansion pack\b"}` → `$\|\bexpansion\b"}` * | `test_a_game_type_needs_video_game_or_expansion_pack_as_whole_words` |
| KIND game | `: r"\bvideo game$\|` → `: r"^video game$\|`; `bvideo game$\|\bexpansion pack\b"}` → `bvideo game$"}` | `test_single_works_are_accepted` |
| KIND game | `r"\bvideo game$\|\bexpansion pack\` → `r"\bexpansion pack\` | `test_an_override_changes_the_page_but_not_the_id_or_title` |
| KIND game | `\bexpansion pack\b"}` → `\bexpansion pack$"}` * | `test_an_expansion_pack_need_not_end_the_type` |
| REFUSE tv | `MANY + r"\|` → `r"`; `\bepisode\b\|` → (removed); `(film\|` → `(` | `test_a_series_franchise_character_or_wrong_medium_is_refused` |
| REFUSE tv | `\bepisode\b` → `episode\b` *; `\bepisode\b` → `\bepisod` *; `series",` → `",` * | `test_a_tv_type_that_only_looks_like_a_refused_one_is_let_through` |
| REFUSE tv | `\bepisode\b` → `\bepisode` **; `\bepisode\b` → `\bepisodes?\b` ** | none: survives |
| REFUSE tv | `\|video game\|` → `\|` *; `\|book\|` → `\|` *; `\|novel\|` → `\|` *; `\|manga\|` → `\|` *; `\|comics?\|` → `\|` *; `\|comics?\|` → `\|comics\|` *; `\|comics?\|` → `\|comic\|` *; `\|literary)` → `)` * | `test_a_tv_type_that_also_names_a_series_of_something_else_or_an_episode_is_refused` |
| REFUSE tv | `(film\|video game\|book\|novel\|manga\|comics?\|literary) series` → `series` | `test_single_works_are_accepted` |
| field | `(r["title"])` → `(r["page"])`; `r["title"].partition(":")` → `r["page"].partition(":")`; `r["qid"]` → `r["page"]`; `, same=()):` → `, same=None):` | `test_saved_vectors_rank_by_angle` |
| field | `(r["title"])` → `(r["id"])` | `test_same_story_catches_adaptations_but_not_strangers` |
| field | `r["title"].partition(":")` → `r["id"].partition(":")` | `test_names_alone_still_join_these` |
| field | `r["qid"]` → `r["id"]` | `test_a_title_that_another_title_names_is_the_same_story` |
| field | `self.rows[b]["qid"]` → `self.rows[b]["page"]`; `self.rows[b]["qid"]` → `self.rows[b]["id"]`; `self.rows[a]["qid"]` → `self.rows[a]["page"]`; `self.rows[a]["qid"]` → `self.rows[a]["id"]` | `test_linked` |
| field | `isinstance(i, str)` → `isinstance(i, (str, int))`; `isinstance(why, str)` → `isinstance(why, (str, int))` | `test_a_bad_list_stops_the_run_and_names_the_fault` |
| field | `g.get("why")` → `g.get("reason")`; `g.get("ids")` → `g.get("why")`; `[g["ids"] for` → `[g["why"] for` | `test_all_five_methods_are_listed_without_the_file` |

| Where | Mutant | Equivalent because |
|---|---|---|
| load | `("ids"), g` → `("ids", []), g` * | a missing `ids` read as `[]` fails the two-ids check, with the same message |
| name | `colon and len` → `len` * | without a colon the main title is the whole title, which the last line (equality) joins anyway |
| name | `len(other) >= 5` → `len(words(main)) >= 5` * | the same line requires `words(main) == other`, so both lengths are one number |
| name | `sorted(n, key=len)` → `sorted(n)` * | if one string starts the other, alphabetical and length order agree; if not, `startswith` fails both ways |
| trailing | `len(long) - len(short) == 1` → `len(long) - len(short) <= 1` * | a difference of 0 with the same start is an equal title, which the last line joins anyway |
| trailing | `len(long) - len(short) == 1` → `len(long) - len(short) < 2` * | a difference of 0 with the same start is an equal title, which the last line joins anyway |
| rank | `if b == a or self.medium[` → `if self.medium[` * | `same_story(a, a)` is always true (own item, own name), so `b == a` is skipped either way |
| rank | `self.same_story(a, b):` → `self.same_story(b, a):` * | `same_story` is symmetric |
| rank | `if len(picks) == k:` → `if len(picks) >= k:` * | picks grow one at a time, so for every `k >= 1` (every caller) both stop at the same pick |

Checks: `/opt/anaconda3/bin/python -m pytest -q tests` -> 322 passed (replaces the 261 above). Lint §11.6 on the changed Python: all checks passed. The `profile`, `text`, `genre` and `embedding` score tables have the same SHA-256 before and after the rename; joined pairs 126 (`list_pairs.py`). `data/catalogue.json` (`270a28607c11`) and `data/embeddings.npz` (`bef8bb92c5fc`) unchanged. No method's picks were looked at.

Behaviour the new tests now pin, which no step named: a "list" item doesn't join under any of the four fields.

### Fixes after the third review (base 3668eae; tests and docs only, `src/` unchanged)

Micro-plan:

- `tests/test_filter.py`: one test over `profile`, `text`, `genre` and `embedding` through `systems()`, with a made-up score table; `test_the_name_rule` also within one medium. `tests/test_catalogue.py`: drop the plural "episodes" case. IMPLEMENTATION and "Limits" above: the sentence on numbered sequels.
- Invariants: I5 (one filter for every method), I1 and I3 (made-up titles, no real pick looked at). Patterns: P2, P11. §5: punctuation and colons in titles; same and different media. §7: no effect.
- Worked example: scores 9, 8, 7, 6, 5 for *Again* (the start's series), *Saga One* and *Saga Two* (one series), *Alone*, *Spare*. Skip *Again*, take *Saga One*, skip *Saga Two*, take *Alone*.

Seen failing (the new tests pass on the current code, so against mutants in a scratch copy):

| Mutant | Caught by | Key line |
|---|---|---|
| one-per-franchise only for `profile` | `test_every_computed_method_goes_through_the_shared_filter` (text, genre, embedding) | `['book:Saga One', 'book:Saga Two'] == ['book:Saga One', 'book:Alone']` |
| start filter skipped, for each of the four methods in turn (4) | the same test, that method | `['book:Again', 'book:Saga One'] == ...` |
| one-per-franchise skipped, for each of the four methods in turn (4) | the same test, that method | `['book:Saga One', 'book:Saga Two'] == ...` |
| `embedding` given its own unfiltered path in `systems()` | the same test, embedding | `['book:Again', 'book:Saga One'] == ...` |
| whole name rule, subtitle rule, one-letter rule, equal names: each only across media (4) | `test_the_name_rule[one medium-...]` | `assert False == True` |

14 of 14 caught. The reviewer's mutants "one-per-franchise only for `profile`" and "start filter skipped for `embedding`" were also run against the whole suite: both caught.

- **Plural "episodes".** With that case gone, nothing pins the end of the word in `\bepisode\b`: `\bepisode` and `\bepisodes?\b` survive (`episode\b` and `\bepisod` are still caught). No step asked for that behaviour.
- **Sequels.** Checked by running the name rule alone (facts removed, every item different) on all 595 titles: 35 pairs, of which the numbered sequels are the two named above. Titles only; no method run.

`/opt/anaconda3/bin/python -m pytest -q tests` -> 353 passed (replaces the 322 above: 4 new cases, 28 more name-rule cases, 1 dropped). Lint §11.6 on the changed Python: all checks passed. `list_pairs.py`: 126 joined pairs. `data/catalogue.json` (`270a28607c11`) and `data/embeddings.npz` (`bef8bb92c5fc`) unchanged.

## T1/1.7 — People as a signal (base 8b4914e)

### Micro-plan

- `src/catalogue.py`: `FACTS` gains `P58: writer` (every medium). New fact `cast`: the first `CAST_LISTED` = 10 different people of P161 then P725, in Wikidata's order. `credits(facts)` -> (makers, performers), the one place that says who is which. `shared_people(rows)`: everyone with the same kind of credit on two or more titles. `people_names(ids)`: one new request, `props=labels, languages=en|mul`, 50 at a time, read from `call()`'s reply. A shared person with neither label goes into `problems`. Names are stored per row (`names: {id: name}`) in `catalogue.json`, so they are swapped in with the facts or not at all. Existing requests are untouched.
- `src/recommend.py`: `shared()`, `inspired()`, `linked()` (now from those two), `bonus()`; `profile` adds `bonus`; `why()` returns `inspired`, `makers`, `cast` in place of `linked`; the command line prints them. `LINK_BONUS` stays 0.08; new `CAST_BONUS` 0.02, `CAST_CAP` 0.04, `PEOPLE_CAP` 0.10 (PLAN 1.7, approved).
- Decision inside the step: `deprecated` statements (Wikidata's mark for "wrong") are skipped for writers and cast, so no reason rests on one (I7). The cache has 7 such P58 and 4 such P161 claims on catalogue items. `creator` is read as before.
- Invariants: I3 (`WEIGHTS`, `ORDER`, `LINK_BONUS`, other methods unchanged), I5, I6 (a missing name is reported), I7, I8. Patterns: P11, P12, P13 (batched, cached).
- §5: empty cast, one title, non-Latin names (json, `ensure_ascii=False`), order of sets, partly filled cache, missing label.
- §7: `!! CHANGES RESULTS`: `profile` changes.
- Worked example: two titles share a director and three of their listed performers. 0.08 + min(3 x 0.02, 0.04) = 0.12, capped at 0.10. If the director also acts in both and one other performer is shared: 0.08 + 0.02 = 0.10; with no other performer: 0.08.

### Seen failing first (old `src/`, new tests: 40 failed, 362 passed)

- bonus: `assert 0.0 == 0.08 ± 1.0e-12` (writers), `assert 0.0 == 0.02` (a performer), `assert 0.08000000000000007 == 0.1` (maker and performers);
- reasons: `KeyError: 'inspired'`; command line: the line with "made by: Hale; performing in both: Cole, Dunn" not in the output;
- catalogue: `KeyError: 'cast'`, `KeyError: 'writer'`, `KeyError: 'names'`, `assert [] == [['Qactor', 'Qscribe', 'Qstudio']]`, `assert [] == ['Q102']` (missing name).

One fault was mine, in the test: it checked symmetry by swapping the facts, which also swapped which title had which Wikidata id. It now reverses the row order.

### Done

- Files: `src/catalogue.py`, `src/recommend.py`, `tests/test_people.py` (new), `tests/test_catalogue.py` (the made-up folder now answers the names request), `tests/test_filter.py` (the three new constants pinned), `dev/t1-blind-test/count_people.py` (new), `docs/IMPLEMENTATION.md`, `docs/RESULTS.md`.
- `/opt/anaconda3/bin/python -m pytest -q tests` -> one test fails, expected until the real run: `test_the_committed_catalogue_has_the_people_and_a_name_for_everyone_a_reason_can_name` (the committed `catalogue.json` has no `writer`, `cast` or `names`). Every other test passes.
- Lint §11.6 on the changed Python: all checks passed.
- **Offline dry run** (scratch clone of `src/`, `data/` and the cache; `urlopen` blocked; stand-in names "N <id>"; `catalogue.main()`): 0 problems; ids, titles and stories equal to the committed file, and so is every other field except `writer`, `cast` and `names`; 570 ids in 12 name requests; no other request was needed. On that file the whole suite passed (403 tests), `profile` took 0.9 s, and `count_people.py` gave: pairs 176589, share a maker 269, inspired with no shared maker 5, share a performer 628, performer cap 38, total cap 38, over it before capping 8, any bonus 864, titles with a cast list 349. This is facts only; no method was ranked. It is not the real run: the names were made up.
- The names are stored in the rows of `catalogue.json`, not in a second file: one swap keeps facts and names in step.
- `data/`, `rate.html` and the existing requests are untouched.
- **Mutants** (four scratch copies, whole suite without the committed-catalogue test): 80 of 80 caught. Frozen and new constants one step either way; cast limit 9 and 11, the two lists swapped or one dropped, duplicates using places, cast re-ordered or uncapped; deprecated kept, preferred dropped, `creator` filtered; writers dropped or filed as creators; TV writers excluded; shared-people threshold 0 and 2, kinds merged or one dropped; names: en and mul swapped or either dropped, a Q-number fallback, batches of 49 and 51, unsorted ids, problem not reported, names stored on the wrong rows or unsorted; intersections made unions, cross-role counted, a shared maker counted again, inspiration one way; each cap removed; the bonus on one side or the diagonal only; `why()` roles swapped, unsorted or unshared names; each part of the command line.
- The pair counts above were recomputed in whole hundredths from the raw facts, without `shared()` or `bonus()`: the same seven numbers.

### For the orchestrator

- Confirmed by the orchestrator: `deprecated` writer and cast statements are skipped; `creator` is read as before, so one deprecated P170 claim in the cache still counts there. DESIGN §3 and §6 and PLAN 1.7 are updated by the orchestrator.
- Until `catalogue.py` has written the new file, `python src/recommend.py` would use no writers or cast, and stops with a `KeyError` on `names` for a pick that shares a maker.

```
REAL CHECK T1/1.7
PURPOSE: the sitelinks request against the real Wikidata; the rebuilt catalogue; the counts.
COMMAND: cd "/Users/amitabh/rec-sys/.worktrees/t1-blind-test"
  /opt/anaconda3/bin/python src/catalogue.py                 # network: one sitelinks request; the 12 name replies are cached
  /opt/anaconda3/bin/python -c "import json, subprocess; old = json.loads(subprocess.check_output(['git', 'show', '8b4914e:data/catalogue.json'])); new = json.load(open('data/catalogue.json')); key = lambda rows: [(r['id'], r['title'], r['story']) for r in rows]; rest = lambda rows: [({k: v for k, v in r.items() if k not in ('names', 'facts')}, {k: v for k, v in r['facts'].items() if k not in ('writer', 'cast')}) for r in rows]; print(len(new), 'ids, titles, stories same:', key(old) == key(new), '| all else same but writer, cast, names:', rest(old) == rest(new))"
  /opt/anaconda3/bin/python dev/t1-blind-test/count_people.py   # for the gaps in RESULTS.md
  /opt/anaconda3/bin/python -c "import json, pathlib; print(sum('mul' in e.get('labels', {}) and 'en' not in e['labels'] for f in pathlib.Path('data/cache').glob('*.json') for e in json.loads(f.read_text()).get('entities', {}).values()), 'names came from a mul label')"
  /opt/anaconda3/bin/python -m pytest -q tests
PASS IF: catalogue.py exits 0 with "total 595 | problems 0"; "595 ids, titles, stories same: True | all else same but writer, cast, names same: True"; the suite passes, including the committed-catalogue and committed-vectors tests (no `embed.py` run needed).
FAIL IF: any problem is listed (a person with no name: look the id up; its replies stay cached until those files are deleted), a comparison says False, or a test fails.
```

### After the first real run: a third source of names (base 8b4914e)

The orchestrator's run of `catalogue.py` exited 1 with one problem, Q3521977, which has no `en` or `mul` label, and wrote nothing. 21 names came from `mul`, so that label shape is confirmed. PLAN 1.7 now names a third source.

Micro-plan:

- `src/catalogue.py`, `people_names()`: after the unchanged label requests, ids still without a name go into `wbgetentities` with `props=sitelinks`, `sitefilter=enwiki`, 50 at a time; the name is the article title without one closing " (...)". The problem message names all three sources.
- Invariants: I7 (a real name), I6 and P12 (still nothing written without one), P13 (cached; no request when none is missing). §5: empty title, title that is only a bracket, reply without the id. §7: none beyond the line already in RESULTS.
- Worked example: "Some One (actor) (born 1950)" -> "Some One (actor)"; "(Only)" stays, having no space before it.
- `cached()`: a reply to a sitelinks-only request has no `claims` or `labels`, so it is taken for neither.

Seen failing first (15 new or tightened tests): the unnamed person was reported as a problem (`assert [('Q103', "no...")] == []`), and the old message lacked "no English Wikipedia article". "Nothing is looked up when every label is there" passed beforehand, as it must; the mutants "ask for everyone" and "always ask at least one" fail it or its neighbours.

Verified:

- `pytest -q tests` -> 416 passed, 1 failed (the committed-catalogue test, until the rerun). Lint §11.6 clean.
- Mutants of the new lines: 31 of 31 caught.
- Offline, on a scratch clone with the real cache (the 12 name replies included) and `urlopen` replaced: the only request was `sitelinks` for Q3521977, answered with the title the orchestrator reported; 0 problems; a second run made no request; 570 names; ids, titles, stories and all but `writer`, `cast`, `names` unchanged; all 417 tests passed on that file; `count_people.py` gave the same numbers as before.
- UNVERIFIED until the rerun: the real reply to a sitelinks-only request.

## T1/1.2 — The scorer applies the pass rule (base 1cd36e2)

### Micro-plan

- `src/score.py`, rewritten: the frozen rule as constants; `interval()`, `side()`, `judge()` (cases 2 to 4, over any batch, so the simulation uses the same code); `read_ratings()` (both formats, the `version` field decides); `by_state()` (usable, half-done, unusable, not started, left out, ignored); `read_verdict()` and `create()` (a temporary file, then a hard link, which never replaces a file); `main(args, data)`, so that tests give their own data folder. `per_title`, `compare`, `report`, `MIN_TITLES` go; their three tests in `tests/test_engine.py` go with them.
- `feasibility/power_simulation.py`: moved from `dev/`, calls `score.judge`.
- Tests only, from the 1.7 review: `tests/test_people.py`, `tests/test_catalogue.py`.
- Invariants: I1 (under 30, counts only: the test compares the whole output), I2 (ratings only read), I3 (rule pinned), I5 (the answer key must have all five methods), I6, I9. Patterns: P4, P7, P8, P9, P11, P12.
- §5: no ratings; all "Don't know"; half-finished; vanished picks; every difference equal; order of titles; old format.
- §7: `!! CHANGES RESULTS`: the scoring rule and scale. No score exists yet.
- Worked example: 30 usable titles, `profile`'s picks all rated 2, each rival's 1: every difference is +1, every interval +1 to +1, case 2. With 29, no number.
- Read as written: "every method" in "every method has at least one known pick" includes `chatbot`. Not specified, and without effect on the verdict: the "Don't know" share is over all finished titles (usable and unusable), since unusable ones are where unjudged picks would hide.

### Done

- Files: `src/score.py` (rewritten), `feasibility/power_simulation.py` (moved from `dev/` with plain `mv`, not staged), `tests/test_score.py` and `tests/test_power.py` (new), `tests/test_engine.py` (the three old scorer tests removed), `tests/test_people.py`, `tests/test_catalogue.py` (the fake's docstring), `docs/IMPLEMENTATION.md`, `docs/RESULTS.md` (R7 and `!! CHANGES RESULTS`). README's scoring line is still right and is unchanged.
- **Seen failing first:** all 151 first tests failed with no new code; with the old scorer behind the new entry point (scratch copy) on behaviour, e.g. `assert 'Starting tit...ar difference' == 'No scores: u...ked again): 2'` and `DID NOT RAISE <class 'SystemExit'>`. The simulation's tests failed only on missing names (the old script had no functions); the mutants show them failing on behaviour. The tests for the 1.7 review describe existing behaviour and are shown by mutants.
- `pytest -q tests` -> 594 passed (17 s). Lint §11.6 on the changed Python: all checks passed. `python feasibility/power_simulation.py` -> 47 s, 4 processes.
- Once, in scratch: 10 rounds of 4 scorer processes at once on a made-up 30-title folder: one saved verdict each time, all four printed it, no temporary file left.
- **Mutants** (scratch copies, 4 at a time): 184, all caught in the end: scorer 136, simulation 38, the 1.7 items 10. Four scorer mutants survived first and each got a test: a D-09 title left out only when complete; the interval's ends printed the wrong way round; the headings counting unusable titles; the earlier-titles comparison using `text` (the test had given `text` and `embedding` the same ratings).
- Equivalent, not run: cases 2 and 3 in the other order (they cannot both hold); no `flush` before `fsync` (durability only). The simulation's `__main__` block is checked only by the real run.

### For the orchestrator and later steps

- **`data/verdict.json` should not be git-ignored:** committing it keeps the first verdict when a worktree is removed and shows any later edit. It holds a date, a hash, a count, the case and the verdict line, no pick and no rating. `.gitignore` is unchanged.
- **Never try `score.py` on a made-up file with 30 or more usable titles in a real checkout:** that saves the verdict for good. 1.3's browser check has to score in a scratch copy (or stay under 30).
- The new format's optional field is `rated_before_text_model`; unknown extra top-level fields are ignored.
- DESIGN §4 "Why 30" still quotes R4; R7 has the new table. The minimum is unchanged, for the user to decide.
- **Not checked by anyone:** the real ratings file and the real answer key were not opened. The old format is the template's export, `{start: {pick: value}}`, and catalogue ids are the same as in the first commit. Today's answer key in the main checkout has no `embedding`, so the new scorer stops on it until 1.6 rebuilds it.

## T1/1.2, after the first review (FAIL; base 1cd36e2, the first build still uncommitted)

### Micro-plan

- `feasibility/power_simulation.py` (the blocker): `UNKNOWN = (0, 0.4)`; `known_picks()` hides each pick with that chance and redraws the six of a method and title until one is left (every simulated title is usable); `title_scores()` is the scorer's mean, `np.mean(judged(...))`: the known picks of all three media together. At 0 nothing extra is drawn, so R7's published figures stay. `rate()`, `table()` and the docstring follow. R7 gets the new tables.
- `src/score.py`: (4) a `verdict.json` that exists and can't be opened stops with a message naming it (today: a traceback); (5) the "asked again" count takes only OKs on picks shown on titles that count, and OKs on left-out titles get their own line (vanished picks are already in "ignored"); (6) the `chatbot` "Don't know" row is marked.
- Tests only: (2) side word of the comparison without earlier titles; (3) `P31` keeps deprecated statements. (7) `data/*.tmp` in `.gitignore`, not `verdict.json`.
- Invariants: I1 (no method beside a pick), I3 (rule, seeds and 0% tables unchanged), I6 (5), I9. Patterns: P9 (the blocker), P7 (share shown), P11 (docstring, R7, IMPLEMENTATION), P2 (weak tests).
- §5: all six of a method unknown (redrawn in the simulation; unusable in the scorer); unreadable and half-written verdict; old-format OKs in every place they can be; seeds.
- §7: the scorer's output gains a line and a mark; no scoring number changes. R7 gains tables. No ratings format change.
- Worked example: a method's six picks rated 3, ?, ?, 1, ?, 0 score 4/3, not 4/6. At 40% the chance all six are unknown is 0.4^6 = 0.0041, so the share unknown among kept titles is 1 - 3.6 / 0.995904 / 6 = 39.75%. At 90%: one known pick in 6 x 0.1 x 0.9^5 / (1 - 0.9^6) = 75.6% of titles.

### Done

- Files: `feasibility/power_simulation.py` (40% "Don't know" beside 0%), `src/score.py` (items 4, 5, 6), `.gitignore` (`data/*.tmp`), `tests/test_power.py`, `tests/test_score.py`, `tests/test_people.py`, `docs/RESULTS.md` (R7), `docs/IMPLEMENTATION.md`, this log.
- **Seen failing first:** asked-again count, chatbot mark, git-ignore: `10 failed, 239 passed` with the new tests and the old code; the unreadable verdict raised `IsADirectoryError` / `PermissionError` instead of stopping with a message (invalid and incomplete JSON already stopped properly). Simulation, with the new names as stubs that ignored "Don't know": `8 failed, 13 passed`, e.g. `assert array([1.66666667]) == approx([1.333...])`, `assert 6 == 1`, `assert 0.844 < (0.844 - 0.1)`. The side-word and `P31` tests, and those added after the code, each fail against the fault they name (scratch copies, `pytest -k`).
- `/opt/anaconda3/bin/python -m pytest -q tests` -> 622 passed (22 s). `ruff check --isolated --target-version py310 --select E9,F,B,BLE,S110` on the changed Python: all checks passed.
- `/opt/anaconda3/bin/python feasibility/power_simulation.py` -> the tables now in R7; 1 min 53 s with 4 processes, with other work on the machine (load average 6 to 15; about 330 s of user CPU). Most of the time goes on the percentile in `score.interval()`, which was not changed for speed. The 0% rows are identical to the published ones; a second run with one BLAS thread per process gave identical output and no speed-up. At 30 titles with 40%: 0.3 points 24.6% and 45.9%, 0.45 points 63.2% and 88.6% (the reviewer's own simulation: 26% and 45%, and 63%).
- **Mutants** (scratch copies, 4 at a time). Automatic, every statement, comparison, constant, condition and keyword of `src/score.py` (633) and `feasibility/power_simulation.py` (259), after checking that the unchanged file written the same way passes:
  - score: 598 killed, 35 survived. Four were real gaps and now have tests (a saved case-3 verdict was never read back, so `(2, 3, 4)` could lose the 3 either way; the blank line before the comparison without earlier titles, on both paths). The other 31 change nothing that matters: the wording around the values in messages, `indent`, `encoding`, `strict=`, `flush`, `return False` to `None`, `reshape(-2, ...)`, `if first is None` (a second save is refused anyway), `<` for `<=` and a larger `ROUNDING` still far below any real mean, the text of the `AGAIN` marker, `asarray(float)` on arrays that already work.
  - simulation: 233 killed, 3 hung the tests (also caught), 23 survived. Two were real (the blank lines around each table, now tested). The other 21: the `__main__` block (only the real run checks it), the `sys.path` line (the tests set the path too), bisection bounds and step counts, `strict=`, `<` for `<=`.
  - By hand, 41, all killed: 19 on the handling of "Don't know" (filled in instead of redrawn, counted as 0, mean of the medium means, one draw shared by methods or tests, tied to quality, seed changed, heading), 16 on the scorer changes (including the reviewer's side-word one), `P31` skipping deprecated statements, 5 on `.gitignore`.
- No `data/verdict.json` and no `data/*.tmp` in either checkout; `src/score.py` was run only through tests and scratch copies. No ratings file was opened. `src/recommend.py`, weights, picks, `data/*.txt` and the pass rule are unchanged.

### For the orchestrator

- R7 is ready for DESIGN §4 and D-08: the provisional figures there can be replaced by its 40% tables.
- The output now has a second "OK" line for old files (those on the titles of D-09) and marks the chatbot's "Don't know" row.
- `README.md` not touched (finding g).

## T1/1.2, after the second review (base 1cd36e2, still uncommitted; a focused review)

### Micro-plan

- `src/score.py`: (1) the two percentiles become the constant `PERCENTILES`, used by `interval()`; (3) `read_ratings()` stops on a top-level field of a version-2 file other than `version`, `ratings`, `rated_before_text_model`; (4) `read_verdict()` takes a missing file for missing only if it is not a link. No number changes.
- Tests in `tests/test_score.py`: the constant pinned; `interval()` checked on a replaced resampling whose percentiles are exact by hand; unknown fields; a dangling link.
- `docs/RESULTS.md` R7 (2): "a false pass is rare" holds only for three equally good rivals. Reproduce with the project's code from a scratch script.
- Invariants and patterns: I3 (the rule is pinned, not changed), I6 (a misspelt field or a lost verdict must not pass quietly), I9; P2 (a test too loose to fail), P11.
- §5: a new file without the optional field; a missing verdict, a dangling link, a link to a good file; seeds.
- §7: none of the numbers move; no ratings format change (the page of 1.3b must export only the three fields).
- Worked example: resample i of 5,000 has mean i, so the p-th percentile is 4999 * p / 100: 124.975 at 2.5 and 4874.025 at 97.5; at 2, 3, 97 and 98 it would be 99.98, 149.97, 4849.03 and 4899.02.

### Done: exactly what changed (for the focused reviewer)

- `src/score.py`, four places: the constant `PERCENTILES = (2.5, 97.5)`; `interval()` passes it to `np.percentile`; three lines in `read_ratings()` stop on an unknown top-level field of a version-2 file and name it; in `read_verdict()` the two `except` clauses are one, and `FileNotFoundError` means "no verdict" only if the path is not a link.
- `tests/test_score.py`: one assert in the pass-rule test (the constant); new `test_the_ends_of_the_interval_are_the_2_5th_and_97_5th_percentiles` with the fake generator `Counted`; new `test_a_field_the_new_format_does_not_have_stops_and_is_named` (3 cases); "a link to nothing" added to the unopenable-verdict test (2 cases).
- `docs/IMPLEMENTATION.md`: three sentences (unknown field, `PERCENTILES`, link to nothing). `docs/RESULTS.md` R7: the "Result" line, and in "Means" the false-pass sentence, plus how its figures were got at the end of that bullet. No table and no other number changed.
- Seen failing first: with `PERCENTILES` added but not yet used and nothing else changed, `6 failed, 170 passed`: the interval test (its second half), `DID NOT RAISE` for the three fields and the two dangling links.
- Suite, one process per test file, 3 at once: 628 passed (catalogue 169, filter 143, embeddings 31, engine 8, people 79, power 22, score 176). Lint on `src/score.py`, `tests/test_score.py`: all checks passed.
- Mutants of the changed lines, on `tests/test_score.py`: 35, all caught. The constant at 2.0, 3.0, 97.0, 98.0, 2.4, 2.6, 97.4, 97.6 (one end at a time) fails both the pin and the new interval test; the same literals written back into `interval()`, which leaves the constant alone, fail the new interval test only.
- R7 reproduction (scratch script, not kept; 20,000 made-up tests per cell, 30 titles, 40%): `profile` tied with `embedding` and a = 0.3, 0.45, 0.6, 0.75, 1.0 ahead of the other two passes 2.37 / 3.30 / 3.26 / 3.03 / 3.42% (noise scaled by 1.5) and 3.10 / 3.44 / 3.35 / 3.28 / 3.04% (unscaled).
- `src/score.py` was run only through tests and scratch copies; no ratings file of the user's was opened.

## T1/1.3b — The page keeps earlier answers when it is rebuilt (base 813fc0d)

### Micro-plan (written before the code)

- `src/rate_template.html`, script only plus a little CSS: keys from one prefix; `load()` (parse one key, keep unreadable text aside); `sync()` = read the new key and the old key afresh, layer old < memory < new key < clicks not yet written, write only if different; a click is put in `pending` and `sync()` does the rest (this is the two-tab merge: a stale tab never writes back a value it only remembers); open at the first unfinished title; "Next unfinished" button; five answers; descriptions; credit; export of three fields.
- `src/build_test.py`: `build(cat, about, seed=7)` adds `about` to every title shown, stops naming those without one; the starting titles are shuffled first, before any pool, so their order doesn't depend on pick counts; `<` escaped in the data; unused `Path` import goes.
- `tests/test_page.py` + `tests/page_stand_in.js` (hand-written DOM and localStorage, run by Node, D-19); callers of `build()` in `test_engine.py`, `test_filter.py`, `test_embeddings.py`; one case in `test_score.py`.
- At risk: I2/P6 (the old key is never written; an unreadable new key is never overwritten before a copy of it exists), I1/P5 (no method, no "new" wording), I7 n/a, P2 (tests too loose), P11 (IMPLEMENTATION). I3: no pick, weight, filter or data change.
- §5 Browser: first visit; only old; old and new; two tabs; blocked; full; corrupt and wrong shapes in each key; vanished picks; reload changes nothing. §7: `!! CHANGES RATINGS FORMAT`.
- `rated_before_text_model`: recorded on the first load that finds any old answer, then never changed. A first visit without old answers records nothing (the export says `[]`), so old answers that turn up later (an old tab still open) are still recorded: those titles were rated on a page without the text model's picks.
- Worked example: old `{"R":{"movie:A":{"book:X":2,"game:Y":1,"tv:Z":null,"book:W":0},"tv:B":{"book:X":1}},"i":1}`, new key absent → new `{"ratings":{"movie:A":{"book:X":3,"tv:Z":null,"book:W":0}},"rated_before_text_model":["movie:A","tv:B"]}`; `game:Y` and `tv:B`'s pick show as unanswered; the old key's bytes are the same.

### Done

Files: `src/build_test.py`, `src/rate_template.html`, `tests/test_page.py` and `tests/page_stand_in.js` (new), `tests/test_engine.py`, `tests/test_filter.py`, `tests/test_embeddings.py`, `tests/test_score.py`, `docs/IMPLEMENTATION.md`, `docs/RESULTS.md`, this log.

**Why two other test files changed.** `build()` now takes the descriptions, `build(cat, about, seed=7)`, so that a test can give its own and a missing one stops it. `tests/test_embeddings.py` and `tests/test_filter.py` call `build()` directly, so their calls pass one more argument (`{}` where the run stops at the missing vectors first; made-up text for the made-up rows). Nothing they assert changed. `tests/test_engine.py` does the same, and its blindness check now leaves out the description text only (Wikipedia may say "genre") and pins the keys of every screen, group and item.

**Decisions.**

- *Old answers* are never written over or removed; `blind-ratings-v1` is only read. No position is stored: the page opens at the first unfinished title.
- *Two tabs:* merge at save time, no storage listener. A click goes into `pending` and `sync()` reads both keys afresh, so a tab never writes back a value it only remembers. A tab shows the other's answers after its next click, move or Save. The later click on one pick wins only if each could be stored when it was made; a click that had to wait follows the rule in the next entry (fixes after the first review).
- *`rated_before_text_model`:* recorded at the first load that finds any old answer (OK counts), never changed. A first visit without old answers records nothing. Had it recorded `[]`, titles rated later on an earlier page still open would count as rated blind. The error left is the safe one: a title rated first on the new page and later on the old one is excluded from the second comparison.
- *A late old key:* an old answer that `v2` lacks is copied at the next `sync()`. An old answer *changed* after it was copied stays as first copied (the new key wins).
- *Damaged values* go aside under `<key>-damaged-N`, each different text once. If the new key's text can't be copied, it isn't written over.
- *Unreadable old key:* the file then says `rated_before_text_model: []` although answers may exist; the page says something couldn't be read, and the old key is still there.
- *Dead code removed after the mutants:* initial values that were overwritten before use, a sticky `||` on the damaged flag, and a clamp on the title number that disabled buttons made unreachable.
- Order: the starting titles are shuffled before any pool; `Path` import gone; `<` escaped in the page's data.

**Seen failing first.** The first 94 page tests against the old template and builder: `90 failed, 4 passed`. Key lines: `['set', 'blind-ratings-v1']` where no write to the old key was expected; `assert 'could not be read' in ''`; `DID NOT RAISE <class 'SystemExit'>`; `['Harbour Lights', '... 0 finished'] == ['Salt & Iron', '... 1 finished']`; a different title order with other pick counts. Tests added afterwards are shown failing by the mutants below. The new `test_score.py` case describes behaviour from 1.2 and passes without a change to `score.py`.

**Checks.**

- Suite, one process per test file, 4 at once: catalogue 169, describe 522, embeddings 31, engine 8, filter 143, page 105, people 79, power 22, score 178: **1,257 passed**.
- `ruff check --isolated --target-version py310 --select E9,F,B,BLE,S110` on the changed Python: all checks passed.
- Mutants, one at a time in copies under the scratch folder. Page script and markup: 173. The first full run left 16; they led to the dead code above and to tests for a list in place of the answers, a copy already kept aside, what a tab remembers when storage is spoiled or stops answering, the jump after the other tab finished, and the words on each screen. One is left: the initial `hidden` attribute of the warning line, which only matters before the script runs. Builder: 29, of which 1 led to a test (the answer key is written) and 1 is equivalent (shuffling the sorted list of titles in place of the file's order).
- **Not covered by any test: the CSS** (the footer is now `sticky`, not `fixed`; description, warning and button layout; `scroll-padding-bottom`). The stand-in has no layout. The REAL CHECK looks.
- One-off, in scratch: the script of the main checkout's `rate.html` equals the old template, data aside. That script, run on made-up titles, wrote `{R, i}`; the new page read it (Great, Bad and Don't know kept, OK blank, both titles recorded), left the bytes as they were, and `score.py`'s reader took both files. All 411 ids on the old page are in the branch's catalogue and have a description.
- One-off, in scratch: the REAL CHECK's copy built from the real data: 50 starting titles, 1,203 picks, none without a description; old-format answers carried over in the stand-in; the old key unchanged; the export scored as under 30. Counts only were printed, and the copy was deleted.

**What the stand-in assumes about browsers** (A1 to A6 in `tests/page_stand_in.js`): a missing key reads as null and values are strings; blocked storage throws on access or read and full storage on write; two tabs of one file share storage and see each other's writes at once; `append()` of a string is text, never HTML; disabled buttons ignore clicks; `click()` on a detached `download` link saves the file. It also has no layout, focus or `storage` event. None of this is proven for any real browser.

**REAL CHECK T1/1.3b**

PURPOSE: that a real browser does what the stand-in assumes (A1 and A3 to A6; not A2), that the old page's answers reach the new page, and that the layout works. It can't prove that the user's own answers will be visible after the merge: that depends on the same browser and file path, so the Gate's backup (Save ratings on the old page first) still matters.

COMMAND, part 1: make a copy whose pages can't touch the real keys (from the main checkout, after the step is committed; offline, nothing in a checkout changes):

```
W="$PWD/.worktrees/t1-blind-test"; D="$(mktemp -d)/check"; mkdir -p "$D/data"
cp -R "$W/src" "$D/src"; find "$W/data" -maxdepth 1 -type f -exec cp {} "$D/data/" \;
/opt/anaconda3/bin/python -B "$D/src/build_test.py"
sed "s/PREFIX='blind-ratings'/PREFIX='check-ratings'/" "$D/rate.html" > "$D/new.html"
sed "s/KEY='blind-ratings-v1'/KEY='check-ratings-v1'/" rate.html > "$D/rate.html"     # the old page, renamed
grep -c blind-ratings "$D/rate.html" "$D/new.html"; echo "$D"
```

**Open nothing unless both counts are 0.** Otherwise delete the two pages: clicking in one would write the user's real storage. Don't open `$D/data/answer_key.json`. In the browser console, only ever name `check-` keys, and never call `localStorage.clear()` or fill the storage: every local page may share it with the real answers.

COMMAND, part 2, in the browser the user rates in:

The old page is at `$D/rate.html`, and step 3 puts the new one at that same path, as the merge will.

1. Open `$D/rate.html`. On the first title click Great, OK, Bad and Don't know on four picks; press Next and click OK on one pick. Note which.
2. In the console: `localStorage.setItem('check-ratings-copy', localStorage.getItem('check-ratings-v1'))`.
3. In the terminal: `cp "$D/new.html" "$D/rate.html"`. Reload the tab. Go to those two titles (the order has changed).
4. In the console: `localStorage.getItem('check-ratings-v1') === localStorage.getItem('check-ratings-copy')`.
5. Change the carried Great to Bad, answer a few blank picks, reload.
6. Open `$D/rate.html` in a second tab. In tab 1 change one answer; in tab 2, without reloading, answer a different pick. Reload both.
7. Press **Save ratings**. In the terminal, `ls -lT ~/Downloads/ratings*.json` lists names and times only (use the folder the browser saves to; the new file may be named `ratings (1).json`). For the one with the time of the press, `grep -c '"version": 2' "<that file>"` prints a count. **Move it only if the time fits and the count is 1:** `mv "<that file>" "$D/check.json"`. Don't open or move any other ratings file. Then run `/opt/anaconda3/bin/python "$D/src/score.py" "$D/check.json"` and `/opt/anaconda3/bin/python -c 'import json,sys; print(json.load(open(sys.argv[1], encoding="utf-8"))["rated_before_text_model"])' "$D/check.json"`.
8. In the console: `localStorage.setItem('check-ratings-v2', 'junk')`, reload.
9. With the warning of step 8 still showing, narrow the window to a phone's width (about 360 px), switch dark mode, and move through a title with Tab and Enter, forwards and back. Click a few title links and look at the credit line.
10. Clean up: `Object.keys(localStorage).filter(k => k.startsWith('check-')).forEach(k => localStorage.removeItem(k))`, then delete `$D` and nothing else: `echo "$D"` must end in `/check`, and `find "$D" -name 'ratings*.json'` must print nothing (no ratings file of the user's is inside), before `rm -r "$D"`.

PASS IF: (3) Great, Bad and Don't know are pressed, the OKs are blank, the note about the scale shows, every pick has a description, and no warning shows; (4) `true`; (5) every answer is there and the changed one is Bad; (6) both tabs' answers are there; (7) the scorer prints "No scores: under 30 usable starting titles." and no error about the file, and the printed `rated_before_text_model` lists exactly the two titles rated in step 1, no more and no fewer; (8) a warning that something couldn't be read, the answers of step 1 still shown (Great again, not the Bad of step 5, since only the old key is left), and `localStorage.getItem('check-ratings-v2-damaged-1')` is `'junk'`; (9) no sideways scrolling, five buttons usable, each focused button comes into view above the footer, warning and all, links open the right articles.

FAIL IF: any answer is missing or changed, `check-ratings-v1` differs, a second tab wipes an answer, the download doesn't happen, or a description shows markup.

Not in this check: blocked or full storage in a real browser (both would affect the real keys' storage too); it stays an assumption (A2). So what the page does with a click that has to wait is shown by the Node tests only.

## T1/1.3b — Fixes after the first review (base 813fc0d, on the uncommitted step)

### Micro-plan (written before the code)

- `src/rate_template.html`: an unsaved click becomes `{v, seen}`, `seen` being what storage held for that pick when it was made (the new key, or the converted old answer where the new key has none; `undefined` is "nothing", `null` is "Don't know"). `sync()` drops it if the new key has come to hold something else for that pick, and else applies it. `last` keeps what the last successful read or write found, for clicks made while storage can't be read. CSS: the warning is capped in height and the scroll padding allows for it.
- At risk: I2/P6 (a later answer written over; a click dropped without the page showing what is stored), P2 (null against "not stored"), P11 (statements of "the later click wins").
- §5 Browser: two tabs, full, blocked from opening, blocked part-way, old storage format. §7: no new format change; no number moves.
- Worked example: stored x = 3 (Great). Tab A, full: click Bad, so pending x = {v:0, seen:3}; v2 still 3. Room. Tab B clicks Similar: v2 x = 1. A presses Next: stored 1 is not seen 3, so the click is dropped and A holds 1. Before the fix A wrote 0.
- Blocked at the click: `seen` = `last`. The click never goes over an answer the tab had not read. If it never read anything, the click only fills a pick that has nothing in the new key.

### Done: exactly what changed (for the next reviewer)

- **The rule (blocker 1).** A click that could not be stored is dropped if `blind-ratings-v2` has since come to hold, for that pick, something other than what was stored at the click; the page then shows the stored answer. `seen` is `v2`'s value, else the old one converted, so copying an old answer is no change; `undefined` (nothing) and `null` ("Don't know") differ. A pick `v2` no longer has drops nothing.
- **Blocked at the click.** `seen` is what this tab last read or wrote (`last`). Chosen over "the click always wins", which is the defect again, and over "the click only fills a blank", which would drop it even when nobody else touched the pick. The price: it is dropped if the other tab changed the pick before the click and this tab had not read that. A tab that never read storage compares with nothing.
- **Limits of the rule.** Two tabs that both wait on one pick: the one that stores first stays, which may be the earlier click. The same answer given again in the other tab, or changed and changed back, looks like no change, so the waiting click goes over it. Telling these apart needs a time or counter in the stored data, which would be a format change.
- A dropped click has no message of its own. Its title shows the stored answer whenever it is on screen; a Next or jump may have moved off it.
- `src/rate_template.html`: `last`; in `sync()` the loop over `pending` in place of the fourth layer, and `last=R` after a write; a click is stored as `{v}`; the comment above `sync()`; CSS: `#warn` capped at `20vh` with its own scroll, `scroll-padding-bottom:calc(20vh + 180px)` (nit 6).
- `tests/test_page.py`: 15 new tests (48 cases); one renamed to say "while storage works"; unused `sitelinks` gone from `row()` (blocker 4). `tests/page_stand_in.js`: A2 marked UNVERIFIED (blocker 3). `docs/IMPLEMENTATION.md`: the two-tab statements and the new bullet (blocker 2). The REAL CHECK above: A2 excluded from its purpose, `rated_before_text_model` in PASS IF, the download confirmed before it is moved, step 10 deletes only `$D`, step 9 with a warning showing (nits 5 and 6).
- Seen failing first: the first 45 new cases against the unfixed page: `26 failed, 124 passed` (`assert ['Bad'] == ['Similar']`; both tabs' clicks fought; the CSS). The lost-answer test against a first version of the fix: `assert ['Great'] == ['Bad']`. Every new test fails under at least one mutant.
- Mutants of the changed script and CSS lines, one at a time in scratch copies, `tests/test_page.py`: 31, all caught (four survived the first run and led to the two tests of dropped and stored clicks and to the old key in the lost-answer test).
- Checks: suite, one process per file, 4 at once: **1,305 passed** (page 153, the other files as above). Lint on the step's changed Python: all checks passed.
- §7: no format change beyond the step's own (`pending` is in memory only) and no number moves.
