# Results log

Newest last. Each entry says what was run, what it showed, and what it does **not** show. Until the user's ratings are scored, nothing here may link a pick to a method (I1).

---

## R1 — 2026-12-27 — Does plain text comparison work across media?

- **Run:** `feasibility/text_similarity_test.py`: 60 famous titles, 15 per medium, word overlap on Wikipedia text.
- **Result:** share of each title's top five matches that stay in its own medium. No bias would give 24%.

| Text used | Same medium |
|---|---|
| Whole article | 72% |
| Plot and theme sections | 52% |
| Same, names removed | 56% |

- **Means:** raw text mostly recognises the medium. Led to separate rankings per medium and to theme profiles (D-04).
- **Doesn't show:** how a modern text model does. 60 titles is small, and two books had little or no text.

## R2 — 2026-12-27 — Is the catalogue sound?

- **Run:** `src/catalogue.py`, before version history began.
- **Result:** 595 titles (165 films, 139 TV, 156 books, 135 games), 0 problems on the last run. The first full run reported 12 problems: names that led to the wrong page, short articles, one type too narrowly defined, and two false duplicates caused by the missing pages.
- **Changed to get there:** eight titles were renamed; the type check for TV now accepts "media franchise"; the minimum article length went from 2,500 to 2,000 characters, which let in one 2,035-character article.
- **Doesn't show:** that every profile is right. Nobody has checked the 595 profiles against a source.

## R3 — 2026-12-27 — Do the methods actually differ?

- **Run:** picks of the first four methods for all 50 starting titles, 300 picks each.

| | `text` | `genre` | `chatbot` |
|---|---|---|---|
| `profile` | 9% | 5% | 35% |
| `text` | | 6% | 14% |
| `genre` | | | 9% |

- **Means:** they differ enough to compare. `profile` and `chatbot` share a third of their picks, which fits their common origin (D-07).
- **Variety:** different titles picked, out of 300: `profile` 218, `chatbot` 218, `text` 169, `genre` 85 (recounted by the audit; first logged as 219 and 170, from a run just before the last filter fix).
- **Doesn't show:** which is better.

## R4 — 2026-12-27 — How many titles must be rated?

- **Run:** a one-off simulation, not kept in the repo; 400 made-up tests per cell. It assumes six picks per method and title, rating noise of 0.7, and a method-by-title variation of 0.3. These are guesses, not measurements.
- **Result:** how often the pass rule (beat all three) is met.

| Usable titles | No real advantage | 0.3 better | 0.4 better | 0.5 better |
|---|---|---|---|---|
| 15 | 0.5% | 26% | 46% | 70% |
| 25 | 0.7% | 40% | 72% | 93% |
| 35 | 0.3% | 60% | 93% | 98% |
| 48 | 0% | 80% | 99% | 100% |

- **Means:** false passes are rare. Below about 30 titles, "inconclusive" is the likely answer even if theme matching is better. Led to the minimum in D-08.

## R5 — 2026-12-27 — Audit of the prototype (T0/0.2)

- **Run:** `reviewer` over commit `9f0132e` and the first docs (`4885ecc`). Verdict **FAIL**.
- **Sound:** the page gives no clue about methods; the pick files rebuild exactly; all chatbot picks exist; the counts in R2 and overlaps in R3 are right.
- **Wrong:**
  - the story text of about 100 titles is mostly not story (106 rows by the orchestrator's recount, 80 by the reviewer's stricter one);
  - four titles point to a series or character page, two of them starting titles;
  - the filter joined unrelated films through a "100 greatest films" list, and missed *The Lord of the Rings* film and *The Hobbit*;
  - TV episode directors counted as shared creators;
  - `catalogue.py` reported success despite problems;
  - **15 of 18 deliberately broken versions passed the tests**, so the tests were weak.
- **Means:** nothing measured so far is a result about quality. R3 describes the old picks and is replaced after PLAN 1.6.
- **What followed:** D-12, D-13, PLAN 1.4 to 1.6.

## R6 — 2026-12-27 — First ratings received (counts only, not scored)

- **Input:** the user's file, kept as `ratings-2026-12-27.json` in the repo folder. It is git-ignored and must not be edited. Made with the old page, before D-12 and D-14.
- **Counts:** 14 starting titles, 273 answers: 37 Great, 76 OK, 52 Bad, 108 Don't know (40%). Don't know by medium: books 60%, games 57%, TV 25%, films 13%.
- **Under today's rule,** 11 of the 14 would be usable: one isn't finished, one is left out by D-09, and one has a method with no known pick. At that rate, 30 usable titles means rating about 38 of the 50.
- **No method was scored,** and none may be until the rule's conditions are met (I1, I3). The session of 2026-12-27 has seen these answers. They must not influence any fix.

---

## Changes to what the numbers mean

- `!! CHANGES RESULTS` (2026-12-27, T1/1.1): the text-model method is now always one of five methods, so a newly built rating page holds its picks too. The picks of the other four are unchanged (all 600 lists compared with the baseline's answer key). R3 covers the first four only. No score existed before this change. Command: `/opt/anaconda3/bin/python dev/t1-blind-test/compare_picks.py`, on base commit `4885ecc`, committed as `ff142be`; it compares with that baseline, so it gives this result only at that commit.
- `!! CHANGES RESULTS` (2026-12-27, T1/1.4): `data/catalogue.json` rebuilt from the cache with `/opt/anaconda3/bin/python src/catalogue.py` (step T1/1.4, on base commit `5bf276b`): 595 titles, the same ids and titles as before. 4 titles now point to the single work; 575 stored story texts differ, 257 of them in their words and 318 only in whitespace (new section rule as refined the same day, and a reference tag that had been swallowing text on 13 pages); 35 rows fall back to the start of the article (24 before); episode directors are no longer creators, which changes 85 TV rows. Picks made from the old catalogue, including R1 to R3, are not comparable with picks made from this one. How many picks change has not been looked at (PLAN 1.6). `data/embeddings.npz` was remade from this catalogue: `/opt/anaconda3/bin/python src/embed.py`, run by the orchestrator on 2026-12-27, exit 0, (595, 768) saved, 172 tests passed, and six sampled titles re-embedded one at a time each best matched their own row. That checks the file against the catalogue, not the quality of any pick. The two story counts come from `/opt/anaconda3/bin/python -c "import json, subprocess; old = {r['id']: r['story'] for r in json.loads(subprocess.check_output(['git', 'show', '5bf276b:data/catalogue.json']))}; new = {r['id']: r['story'] for r in json.load(open('data/catalogue.json'))}; print(sum(old[i].split() != new[i].split() for i in new), sum(old[i] != new[i] and old[i].split() == new[i].split() for i in new))"`.
- `!! CHANGES RESULTS` (2026-12-27, T1/1.5, on base commit `3668eae`): the "same story" filter changed, so picks made with the old filter, including R3, are not comparable with picks made now. Over the 595 titles it joined 390 pairs and now joins 126: 263 pairs that shared only a list of films are gone, 4 that only started with the same words are gone, and 3 are new from `data/same_story.json`. Command: `/opt/anaconda3/bin/python dev/t1-blind-test/list_pairs.py` (titles and Wikidata facts only; no method is run). How many picks change has not been looked at (PLAN 1.6). `data/catalogue.json` and `data/embeddings.npz` are unchanged, and weights are unchanged.
- `!! CHANGES RESULTS` (2026-12-27, T1/1.7, on base commit `8b4914e`): `profile` now counts shared people: screenwriters count as makers, and shared performers add up to 0.04, with 0.10 the most in total (D-15; before, only a shared creator or a direct inspiration, 0.08). Picks of `profile` made before the rebuild, including R3, are not comparable with picks made after it. The other methods, the weights and the "same story" filter are unchanged, and how many picks change has not been looked at (PLAN 1.6). `data/catalogue.json` is rebuilt by `/opt/anaconda3/bin/python src/catalogue.py`, on 2026-12-28, with this step's code on base commit `8b4914e`; exit 0, 0 problems. The first real run, on 2026-12-27, stopped at one person with no usable label and wrote nothing, which led to the third source of names. Over the pairs that are not the same story, from facts only (`/opt/anaconda3/bin/python dev/t1-blind-test/count_people.py`): pairs 176589; share a maker 269; inspired with no shared maker 5; share a performer 628; at the performer cap of 0.04 38; at the total cap of 0.10 38 (8 over it before capping); any bonus 864. Titles with a cast list: 349 of 595. Names fetched: 570, of which 21 from the "mul" label and 1 from an English Wikipedia title.
- `!! CHANGES RATINGS FORMAT` (2026-12-28, T1/1.3b, on base commit `813fc0d`): the rating page keeps answers under `blind-ratings-v2`, on the 0 to 3 scale, and **Save ratings** now writes `{"version": 2, "ratings": {…}, "rated_before_text_model": […]}`. An old answer still loads: the new page copies Great (as 3), Bad and "Don't know" out of `blind-ratings-v1`, which it never writes to, and leaves "OK" to be asked again. An old ratings file still scores as before (`src/score.py` is unchanged by this step): Great counts 3, "OK" as not answered.
- `!! CHANGES RESULTS` (2026-12-28, T1/1.3b, same commit): every pick and starting title is now shown with a short description, and the scale has five answers. Answers carried over were given from the title alone, on the old scale; new ones are given with the description in view. The scorer counts both alike. So the "Don't know" share of R6 isn't comparable with what comes after. The starting titles also come in another order. No score existed before this change; picks, weights and the pass rule are unchanged by it.

## R7 — 2026-12-28 — How many titles must be rated, on the 0 to 3 scale?

!! CHANGES RESULTS: the scoring rule and scale (PLAN 1.2). Scores are now on 0 to 3; an old file's "OK" answers count as not answered; only titles with every pick answered count; no score is shown under 30. No score had been computed, so no earlier number is replaced. R4's table is for the 0 to 2 scale, and this one replaces it as the basis for the minimum.

- **Run:** `/opt/anaconda3/bin/python feasibility/power_simulation.py`, on 2026-12-28, on the change after `1cd36e2`; 4,000 made-up tests per cell, seed 0, 5,000 resamples per test. It calls the scorer's own `judge()`. About 2 minutes with 4 processes on a machine that was also doing other work.
- **Assumes:** rounded and clipped 0 to 3 ratings; six picks per method and title, in two cases: every pick known, and each pick "Don't know" with a 40% chance, independently of its quality, method and medium. A title's score for a method is the mean of its known picks, as in the scorer, and a method with none has its six drawn again, so every simulated title is usable. Also: three equally good rivals; methods' picks independent; title difficulty 0.35 and a rival's level 0.7, both scaled by 1.5; the two old noise guesses (0.7 per rating, 0.3 method by title) once scaled by 1.5 and once unscaled. These are guesses, not measurements. The one number from real answers is the 40%, which is R6's count of "Don't know" (108 of 273) and not a score.
- **An "advantage"** is the difference in the average rating, after rounding and clipping. It means the same with and without "Don't know", because which picks are unknown doesn't depend on their rating. R4 gave the shift before rounding, which makes a smaller difference in the ratings, so its columns aren't comparable with these.
- **Result:** how often the pass rule (beat all three) is met. "No advantage" is how often it passes by luck when the three rivals are equally good; "Means" has a worse case.

Noise scaled by 1.5: 1.05 per rating, 0.45 method by title; a rival averages 1.15. 0% "Don't know". 4000 made-up tests per cell, seed 0.

| Usable titles | No advantage | 0.3 better | 0.45 better | 0.6 better | 0.75 better |
|---|---|---|---|---|---|
| 15 | 0.2% | 16.3% | 46.6% | 78.3% | 95.3% |
| 25 | 0.3% | 31.0% | 73.7% | 96.4% | 99.8% |
| 30 | 0.2% | 38.8% | 83.8% | 98.9% | 100.0% |
| 35 | 0.1% | 47.3% | 90.2% | 99.6% | 100.0% |
| 48 | 0.3% | 65.8% | 97.6% | 99.9% | 100.0% |

Noise unscaled: 0.7 per rating, 0.3 method by title; a rival averages 1.10. 0% "Don't know". 4000 made-up tests per cell, seed 0.

| Usable titles | No advantage | 0.3 better | 0.45 better | 0.6 better | 0.75 better |
|---|---|---|---|---|---|
| 15 | 0.3% | 32.4% | 73.4% | 95.5% | 99.8% |
| 25 | 0.2% | 56.0% | 94.7% | 99.9% | 100.0% |
| 30 | 0.3% | 66.5% | 97.9% | 100.0% | 100.0% |
| 35 | 0.2% | 75.9% | 98.8% | 100.0% | 100.0% |
| 48 | 0.2% | 90.5% | 100.0% | 100.0% | 100.0% |

Noise scaled by 1.5: 1.05 per rating, 0.45 method by title; a rival averages 1.15. 40% "Don't know". 4000 made-up tests per cell, seed 0.

| Usable titles | No advantage | 0.3 better | 0.45 better | 0.6 better | 0.75 better |
|---|---|---|---|---|---|
| 15 | 0.4% | 10.8% | 29.3% | 57.3% | 81.5% |
| 25 | 0.1% | 19.2% | 52.1% | 83.7% | 97.2% |
| 30 | 0.2% | 24.6% | 63.2% | 91.2% | 98.9% |
| 35 | 0.2% | 29.9% | 70.7% | 95.4% | 99.8% |
| 48 | 0.2% | 43.7% | 87.6% | 99.1% | 100.0% |

Noise unscaled: 0.7 per rating, 0.3 method by title; a rival averages 1.10. 40% "Don't know". 4000 made-up tests per cell, seed 0.

| Usable titles | No advantage | 0.3 better | 0.45 better | 0.6 better | 0.75 better |
|---|---|---|---|---|---|
| 15 | 0.3% | 19.0% | 52.1% | 82.6% | 96.2% |
| 25 | 0.2% | 37.1% | 80.3% | 97.6% | 99.8% |
| 30 | 0.2% | 45.9% | 88.6% | 99.2% | 100.0% |
| 35 | 0.1% | 53.1% | 93.2% | 99.8% | 100.0% |
| 48 | 0.1% | 72.1% | 98.6% | 100.0% | 100.0% |

- **Means, under these assumptions:** when `profile` is no better than three equally good rivals, a false pass is rare (at most 0.4% in any cell). It is likelier when `profile` only ties with one rival and is well ahead of the other two, by 0.45 to 1.0 of a rating point, because the pass then hangs on the one tie: at 30 usable titles with 40% "Don't know" it passes 3.0% to 3.4% of the time, about 1 time in 30 (with a lead of only 0.3, 2.4% to 3.1%). With 40% "Don't know", about the share in the answers so far, and 30 usable titles, an advantage of 0.45 of a rating point is found 63.2% to 88.6% of the time and one of 0.3 only 24.6% to 45.9%, so at 0.3 "inconclusive" is more likely than a pass even though theme matching is better. With every pick known the figures would be 83.8% to 97.9% and 38.8% to 66.5%. At 48 usable titles with 40% "Don't know" they are 87.6% to 98.6% and 43.7% to 72.1%. How the figures for a tie were got, on 2026-12-28, on the change after `1cd36e2`: a throwaway script copied `differences()` and changed only `levels`, to `level_for(a)` for `profile` and `embedding` and `level_for(0)` (a rival's level) for `text` and `genre`, with a = 0.3, 0.45, 0.6, 0.75 and 1.0; `known_picks()`, `title_scores()` and `score.judge()` were the project's own; both noise guesses, 20,000 made-up tests per cell in batches of 500, each cell's generator seeded as in `rate()`. With all three rivals at their usual level the copy gives the table's 63.2% and 88.6% exactly (4,000 tests, a = 0.45).
- **Doesn't show:** what the user's noise or share of "Don't know" will be; the descriptions to come (D-17) may change the share. It also doesn't model that books and games have far higher shares than films (R6: books 60%, games 57%, TV 25%, films 13%), that methods may differ in their share, that "Don't know" may be related to quality, or that methods share some picks. It counts usable titles, which takes rating more than that many.
- **Not changed:** the minimum of 30 (DESIGN §4, D-08). The user decides after seeing this.

## R8 — 2026-12-28 — The rebuild before the freeze (T1/1.6), and the new page in a browser

`!! CHANGES RESULTS`: the page and `data/answer_key.json` are now made by all five methods from the corrected inputs. Picks from before (R1 to R3) are not comparable with these.

- **Run,** on `2f26b35`, in this order: `/opt/anaconda3/bin/python src/catalogue.py` (595 titles, 0 problems, nothing downloaded), `src/describe.py` (504 with a premise sentence, 91 with the first sentence only, 0 problems), `src/embed.py` (595 vectors of 768 numbers, model `0a109f422b47`), `src/build_test.py`. The first three gave the same catalogue, descriptions and vectors as the files already there (byte for byte; for the vectors, a cosine of 1.0 on every row).
- **Vector *k* belongs to text *k*:** 24 titles spread over the catalogue, embedded again one at a time, each best matched their own row.
- **The page:** 50 starting titles, the same ones as before; 1,203 picks to rate (999 before), of which 877 were already on the old page. No method name and no answer key in its source.
- **Picks that changed since the old page:** counted per method, never by pick. The counts are in `data/rebuild_counts.md`, because beside the blank picks on already-rated titles they could hint at who chose what (I1). Not to be opened before the verdict.
- **Suite:** 1,305 passed after the rebuild.

**Real check of T1/1.3b,** on `f5e994f`, in the desktop app's built-in browser (Chromium), on a throwaway copy with renamed storage keys and made-up answers. The user's browser and ratings were not touched.

- Passed: old answers on the new page at the same path (Great, Bad and Don't know kept, OK blank, both titles recorded as rated before, the old key's bytes unchanged); a description under every pick of all 50 titles, none with markup; a changed answer after a reload; two tabs, each keeping the other's answers, with the later click winning; unreadable text in the new key (kept aside, warning shown, the old answers back); the exported text read by the scorer ("No scores: under 30 usable starting titles."); at 360 px no sideways scrolling on any title, and every link and button in view above the footer when focused, in both directions, with the warning showing; dark and light.
- Blocked storage, seen by accident in a frame that has none: the warning shows and answers are kept while the page is open.
- **Not checked in a browser:** full storage (tests only); the download itself, because the exported text was captured instead, to keep a second ratings file out of the user's Downloads folder (the old page saves the same way, and that worked for them); the article links beyond their addresses. That the user's own answers appear after the merge can't be shown beforehand.
