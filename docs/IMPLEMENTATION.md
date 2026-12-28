# Implementation: how the code works today

Describes the code as it is, not as planned. The builder updates it in the same step as the code (ENGINEERING §9). *Why* it is this way: [DESIGN.md](DESIGN.md) and [DECISIONS.md](DECISIONS.md).

## The pipeline

```
data/{tv,movie,book,game}.txt   hand-listed titles + theme profiles
data/vocabulary.json            the allowed tags
        │
        ▼  src/catalogue.py     checks each title against Wikipedia and Wikidata (network, cached)
data/catalogue.json             595 verified titles: profile, text, facts, popularity
        │
        ▼  src/recommend.py     the methods; each ranks one medium for one starting title
        │      ▲ data/chatbot_picks.txt   (fixed picks, not computed)
        │      ▲ data/embeddings.npz      (from src/embed.py, local model)
        ▼  src/build_test.py    pools and shuffles the picks
rate.html                       the blind rating page      data/answer_key.json   who picked what
        │
        ▼  the user rates and presses Save
ratings.json  ──►  src/score.py ──►  the verdict
```

## Files

| File | Does | Network |
|---|---|---|
| `src/catalogue.py` | Reads the profile files, checks tags, finds each page and its Wikidata entry, checks type, length and duplicates, writes `catalogue.json` | Yes, cached in `data/cache/` |
| `src/recommend.py` | `Catalogue` holds the score tables and `rank()`, `same_story()`, `linked()`, `why()`. `systems()` lists the methods | No |
| `src/embed.py` | Turns each title's text into numbers with a local Ollama model | Local only |
| `src/build_test.py` | Writes `rate.html` and `data/answer_key.json` | No |
| `src/rate_template.html` | The rating page, before titles are filled in | No |
| `src/score.py` | Compares methods from a saved ratings file | No |
| `tests/` | pytest, offline | No |
| `feasibility/text_similarity_test.py` | The first 60-title experiment (RESULTS R1). Kept as a record, not part of the pipeline | Yes |

## Catalogue

**Profile files.** One title per line: `Wikipedia title|themes|tones|worlds|shapes|scale`. Tags are comma-separated, and for themes the order matters. Manga is in `book.txt`; anime is in `tv.txt` or `movie.txt`.

**A title's id** is `medium:Wikipedia title as written in the file`, for example `movie:Dune (2021 film)`. Ratings are stored under these ids, so **renaming a line orphans its ratings**.

**Requests** go out one at a time, 50 titles each, and wait as long as the server asks. Every response is saved in `data/cache/` (about 130 MB, not in git), so a rerun fetches only what is missing.

**Checks.** The page exists and isn't a disambiguation page; Wikidata's "instance of" fits the medium; the cleaned article has at least 2,000 characters; no two titles are the same Wikidata item.

**A row in `catalogue.json`:** `id, medium, wiki, profile, page, qid, kinds, sitelinks, story, chars, title, facts, genres`. `story` is the plot, setting and theme sections, or the first 3,000 characters if those are shorter than 300. `sitelinks` counts Wikipedia languages and stands in for fame.

## Methods (`src/recommend.py`)

- **`profile`:** each part (themes, tones, worlds, shapes) becomes a vector. Earlier themes weigh more (1, 0.85, 0.7, 0.55, 0.4) and rare tags weigh more. Parts are compared by cosine and added up with `WEIGHTS`; `LINK_BONUS` (0.08) is added for a shared creator or a direct "inspired by".
- **`text`:** TF-IDF on `story`, cosine.
- **`genre`:** number of shared genre words, at most 2, then fame.
- **`embedding`:** cosine between the vectors in `data/embeddings.npz`. Included only if that file exists.
- **`chatbot`:** read from `data/chatbot_picks.txt`. `§` in that file stands for a `;` inside a title.

**Shared filter, in `rank()`:** skips the starting title, other media, anything that is the same story as the start, and anything that is the same story as a pick already made.

**`same_story()`** is true when two titles share a franchise, universe, series or source in Wikidata, or when their names match after cleaning (equal, one starts with the other as whole words, or they differ by one trailing letter).

## Rating page

`rate.html` is one self-contained file. Answers are kept in the browser under the key `blind-ratings-v1` as `{R: {start id: {pick id: 2 | 1 | 0 | null}}, i: position}`; `null` is "Don't know". **Save ratings** downloads `R` as `ratings.json`.

## Scoring

Per starting title, a method's score is the mean rating of its picks, without "Don't know". Only titles where every method has a score count. The `profile` minus rival difference is averaged over titles, with an interval from 5,000 resamples of the titles.

This does not yet follow the pass rule in DESIGN §4. PLAN step 1.2 changes it.

## Run it

Python 3.12 at `/opt/anaconda3/bin/python`, with numpy, scikit-learn and pytest.

```
python -m pytest -q tests        # offline, seconds
python src/recommend.py severance  # picks for one title; spoils the blind test for starting titles
python src/catalogue.py          # network; only what the cache lacks
```

Don't run `src/build_test.py` in the main checkout while the user is rating (I2).
