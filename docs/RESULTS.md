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
- **Variety:** different titles picked, out of 300: `profile` 219, `chatbot` 218, `text` 170, `genre` 85.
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

---

## Changes to what the numbers mean

- `!! CHANGES RESULTS` (2026-12-27, T1/1.1): the text-model method is now always one of five methods, so a newly built rating page holds its picks too. The picks of the other four are unchanged (all 600 lists compared with the baseline's answer key). R3 covers the first four only. No score existed before this change.
