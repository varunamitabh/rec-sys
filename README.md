# Cross-media recommender

**The goal:** a platform where you make a profile, log what you have watched, read or played, and get recommendations based on it.

- **One profile for everything:** films, TV and anime, books and manga, and games.
- **Recommendations from what you just logged,** in all four media. Log a show and get books and games that share its themes and mood, not only more shows.
- **A reason you can check** with every recommendation.
- **Later,** recommendations from your whole history, and from people with similar taste.

It is a non-commercial portfolio project built on open data.

**Where it is now:** there is no platform to use yet. This repository holds the recommendation engine and a blind test that asks whether it beats simpler methods. If it does, the platform gets built around it. The steps are in [docs/DESIGN.md](docs/DESIGN.md#7-phases).

## Take the blind test

This page is a test of the engine, not the product.

1. Open `rate.html` in a browser and rate the picks. You aren't told which method chose what.
2. Finish as many of the 50 starting titles as you can. **30 is the minimum for a verdict, and more is better.** Answers save themselves.
3. When you are done rating, press **Save ratings**, then run `python src/score.py` with the file it just saved. If your Downloads folder already holds an older `ratings.json`, the new one has another name, such as `ratings (1).json`: use the newest. **The first verdict is final:** it is given the first time you score 30 usable titles or more, and rating more afterwards doesn't replace it.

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

Python 3.10+, numpy, scikit-learn, pytest. The tests of the rating page also need [Node](https://nodejs.org). The text-model method also needs [Ollama](https://ollama.com) with `nomic-embed-text`.

```
python -m pytest -q tests
python src/recommend.py severance
```

## Data credits

- Plot text in `data/catalogue.json` comes from [Wikipedia](https://en.wikipedia.org) contributors under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), shortened to the sections about the story, or to the start of the article. Each entry's `page` field names its article.
- The short descriptions in `data/descriptions.json` are one or two sentences from the introductions of the same Wikipedia articles, also CC BY-SA 4.0. Bracketed pronunciations and foreign names are removed.
- Facts and identifiers come from [Wikidata](https://www.wikidata.org), CC0.
