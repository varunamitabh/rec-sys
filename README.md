# Cross-media recommender

Log one title and get films, TV, books and games that share its themes and mood, with a reason you can check. A personal, non-commercial portfolio project built on open data.

**Status:** testing whether theme matching beats simpler methods, before any app is built.

## Take the blind test

1. Open `rate.html` in a browser and rate the picks. You aren't told which method chose what.
2. Finish as many of the 50 starting titles as you can. **30 is the minimum for a verdict, and more is better.** Answers save themselves.
3. Press **Save ratings**, then run `python src/score.py ~/Downloads/ratings.json`.

To stay blind, don't open anything in `data/`, and don't run `src/recommend.py` on a starting title until you've finished.

## Documentation

| Read | For |
|---|---|
| [PROGRESS.md](PROGRESS.md) | Where things stand; start here to resume |
| [docs/DESIGN.md](docs/DESIGN.md) | What this is and why, and the pass rule |
| [docs/IMPLEMENTATION.md](docs/IMPLEMENTATION.md) | How the code works |
| [docs/PLAN.md](docs/PLAN.md) | Tasks and steps |
| [docs/DECISIONS.md](docs/DECISIONS.md) | Why this and not that |
| [docs/RESULTS.md](docs/RESULTS.md) | What each run showed |
| [docs/ENGINEERING.md](docs/ENGINEERING.md) | Working rules |

## Known limits

- The theme profiles and the "chatbot" picks were written by Claude from general knowledge, not taken from a source text.
- The titles were chosen by hand and lean towards famous ones.
- One person's ratings show what works for that person.

## Setup

Python 3.10+, numpy, scikit-learn, pytest. The text-model method also needs [Ollama](https://ollama.com) with `nomic-embed-text`.

```
python -m pytest -q tests
python src/recommend.py severance
```

## Data credits

- Plot text in `data/catalogue.json` comes from [Wikipedia](https://en.wikipedia.org) contributors under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), shortened to the sections about the story, or to the start of the article. Each entry's `page` field names its article.
- Facts and identifiers come from [Wikidata](https://www.wikidata.org), CC0.
