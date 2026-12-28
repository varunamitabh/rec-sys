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
