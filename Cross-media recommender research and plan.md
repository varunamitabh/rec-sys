# Cross-media recommender: research and build plan

*Researched 27 December 2026. Policies and prices are as published that day. This is a reading of the terms, not legal advice.*

## Decisions made on 27 December 2026

These override anything below that disagrees.

- **Purpose:** a non-commercial portfolio project.
- **Data:** only sources whose licence allows public reuse. Wikidata, Wikipedia, Open Library and TVmaze stay. IGDB, Hardcover, RAWG, Trakt, Steam and TMDB are out, and review sites are not scraped.
- **Matching:** themes and mood first; "people who like this also like that" later, once there are users.
- **Picks:** mostly safe. Start from individual logs, then grow into a taste profile.
- **Scope:** anime, manga, and Indian and other non-English titles are included.
- **No paid AI service in the product.** New titles would need an open model run locally, so the tagging prices in section 4 no longer apply.

## Short answer

The idea is feasible for one person, with two changes to the original plan:

1. **Don't scrape Letterboxd, Serializd, Goodreads or Backloggd.** Build the catalogue from open data, and let users bring their own history through export files.
2. **Don't start with a graph neural network.** Start with a shared "theme profile" for every title, plus a small graph of factual links. The published evidence and my own test both point this way.

The hard part is not logging or the graph. It is deciding what makes a TV show and a game "similar", and proving that your answer beats asking a chatbot.

## 1. What you can and can't get from each platform

| Platform | Official access | What that means for you |
|---|---|---|
| Letterboxd | API by request only. It is [not granting access](https://letterboxd.com/api-beta/) for recommendation projects, LLM use, or private/personal projects. Its [terms](https://letterboxd.com/legal/terms-of-use/) ban scrapers and using the service to build a competing business. | Users can export their own data and upload it. Profiles also have an RSS feed. |
| Goodreads | [No new API keys since December 2020](https://www.goodreads.com/topic/show/21788520-api-deprecation). | Users can [export a CSV from the desktop site](https://pickupreader.com/blog/how-to-export-goodreads-library-2026) (third-party guide). |
| Serializd | I found no official API or export, only [an unofficial client](https://pkg.go.dev/github.com/Skyth3r/unserializd). Its terms page was behind a bot check, so **I could not read them**. | Manual logging, or import from Trakt. |
| Backloggd (the games one) | No API or export found. CSV export and Steam import are still [open roadmap items](https://backloggd.com/roadmap/). | Manual logging, or Steam import. |

A demand signal: "Game Recommendations" is the second most-voted item on Backloggd's roadmap, at about 18,000 votes.

## 2. Where the catalogue should come from

| Source | Covers | Terms | Verdict |
|---|---|---|---|
| Wikidata | All four media, plus IDs that link the sites together | Open (CC0) | **Backbone** |
| Wikipedia | Plot and theme text for all four | CC BY-SA, attribution needed | **Main text source** |
| [TVmaze](https://www.tvmaze.com/api) | TV | CC BY-SA, any purpose with credit; at least 20 calls per 10 s | **Use** |
| [Open Library](https://openlibrary.org/developers/api) | Books | Free monthly dumps; API not for bulk use | **Use the dumps** (works file is 4.1 GB compressed) |
| [IGDB](https://api-docs.igdb.com/) | Games | Free for non-commercial use, 4 requests/s, local storage encouraged; commercial use needs a partnership | **Use** |
| [Hardcover](https://docs.hardcover.app/api/getting-started/) | Books | Beta; 5,000 requests/day free; no use of other users' data | Optional |
| [RAWG](https://rawg.io/apidocs) | Games | Free tier 20,000 requests/month with backlinks; its page contradicts itself on commercial use | Backup |
| [**TMDB**](https://www.themoviedb.org/api-terms-of-use) | Movies, TV | **Bars use "in connection with" ML or AI applications**, and caching beyond 6 months | **Avoid unless TMDB agrees in writing** |

TMDB is the trap. Nearly every tutorial starts there, and a recommender built on embeddings plausibly falls under that clause. The cost of avoiding it is movie posters: the other sources provide covers for TV, books and games, but I found no equally easy open source for film posters.

### I checked that Wikidata can carry this

Items carrying each site's ID today:

| ID | Items |
|---|---|
| TMDB movie | 297,240 |
| Letterboxd | 274,289 |
| Open Library | 505,691 |
| Goodreads work | 77,268 |
| IGDB | 157,327 |
| TVmaze | 40,604 |

So an uploaded export can be matched to your catalogue without calling the original site.

It also holds real relationship edges: "based on" (94,434 items), "media franchise" (89,427), "fictional universe" (27,646) and "inspired by" (7,557). *The Lord of the Rings*, for example, links straight to the *Shadow of Mordor* games.

Two limits:

- *Game of Thrones* and *Red Dead Redemption 2* **share no value** in the 11 properties I checked. Facts alone will never produce your own example.
- When I tested it, the live query service was limiting requests to one a minute because of an outage. Import the data; never query it live.

## 3. What already exists

| Product | Media | Notes |
|---|---|---|
| [TasteDive](https://tastedive.com/read/api) / [Qloo](https://qloo.com/products/api) | All four and more | The incumbent. TasteDive's API is now "legacy"; Qloo is enterprise-priced |
| [Interestnaut](https://apps.apple.com/us/app/interestnaut/id6752676816) | All four, plus music and podcasts | **Closest to your idea.** Very early: 3 App Store ratings |
| [Likewise](https://apps.apple.com/app/id1264195462) | Movies, TV, books, podcasts | No games |
| [Wiki Rec](https://github.com/kz4killua/wikirec) | All four, plus music | Open source; Wikipedia text embeddings. A good baseline to beat |
| [Ryot](https://github.com/IgnisDa/ryot), [Yamtrack](https://github.com/FuzzyGrim/Yamtrack), [NeoDB](https://github.com/neodb-social/neodb) | All four | Strong trackers; recommendations are not their focus |

Logging everything in one place is solved, and "cross-media recommendations" is no longer unique. The open gap is **quality plus a believable reason**: "because both follow loyal men inside a collapsing order", not "because you liked fantasy".

## 4. How to build the recommender

### What the research says

- **Meaning-based text embeddings do most of the work.** A [December 2026 study](https://arxiv.org/abs/2612.09812) found they gave 7.9 to 10.4 points of Recall@10 over a standard baseline, while cross-domain training on top added little that could be detected.
- **Summarise into neutral themes before comparing.** [LIPA](https://consensus.app/papers/details/w:8730888a-7778-4e77-a3d4-703129e69286/?utm_source=claude_desktop) turned reviews into short theme profiles first and improved movie-to-book ranking by about 20–23% over raw text.
- **It can work with no shared users.** [SPHERE](https://consensus.app/papers/details/w:2d5d7e98-d0cc-4300-926a-01a7c12a955c/?utm_source=claude_desktop) showed gains across Amazon Books, Goodreads and Steam with none.
- **Linked data helps new users** when it [connects items across domains](https://consensus.app/papers/details/w:4e615d33-fc8a-4771-8313-9ab46c896c3d/?utm_source=claude_desktop).
- **Don't let an LLM pick freely.** LLM rankers can be [biased towards popular titles](https://arxiv.org/abs/2305.08845), and a [2026 benchmark](https://arxiv.org/abs/2606.29947) found finding candidates is the bottleneck, with LLM re-ranking often making results worse.

### What my test showed

I compared 60 well-known titles (15 per medium) using Wikipedia text and basic word matching.

| Text used | Top-5 matches in the same medium (24% = no bias) |
|---|---|
| Whole article | 72% |
| Plot and theme sections only | 52% |
| Plot and theme, names removed | 56% |

- **Some matches were very good:** *Red Dead Redemption 2* → *Lonesome Dove*, *Blood Meridian*; *Neuromancer* → *The Matrix*, *Cyberpunk 2077*.
- **Some were poor:** *Game of Thrones* → *Pride and Prejudice*.
- **Your example failed:** with plot text, neither *RDR2* nor *GTA V* reached the top four games for *Game of Thrones*.

Word matching is a deliberately weak method, 60 titles is small, and two books had little or no text. Treat this as a check on direction only. It does show that raw text mostly learns "this is a video game", so each medium must be ranked separately, on themes.

### Recommended design

**One profile per title**, on a fixed vocabulary shared by all media:

- *Themes*: power struggle, revenge, found family, decline of an era
- *Tone*: bleak, playful, tense
- *World*: medieval fantasy, frontier, cyberpunk
- *Story shape*: ensemble politics, lone journey, mystery
- *Scale and pace*

An LLM fills it in once per title, offline, quoting the source text it relied on.

**A graph with typed edges:**

| Edge | Source |
|---|---|
| Adaptation, franchise, shared universe, same creator | Wikidata |
| Shared theme / tone / world | The profiles |
| Readers moved between these articles | [Wikipedia clickstream](https://dumps.wikimedia.org/other/clickstream/readme.html) (CC0, monthly) |
| Liked by the same people | Your own users, later |

**Four steps per recommendation:**

1. Gather candidates from profiles, text embeddings and graph neighbours.
2. Rank each medium separately.
3. Damp popularity, cap franchise repeats, and mix safe picks with surprising ones.
4. Explain using only the shared themes and edges actually found.

**Stack:** Python, PostgreSQL with pgvector, and a simple web front end. Store edges in an ordinary table; a dedicated graph database adds work without benefit at this size.

**Tagging cost** for 20,000 titles, assuming 4,000 tokens in and 600 out each, at [batch prices](https://platform.claude.com/docs/en/about-claude/pricing): about $7 with Claude Haiku 5.5, $140 with Sonnet 5.6, or $280 with Opus 5.6. Try the cheapest on 100 titles before choosing.

## 5. How you will know it works

Write 50 starting titles and hand-pick good and bad matches for each. Compare blind against four rivals: most popular in genre, plain text embeddings, Wiki Rec, and simply asking a chatbot.

**If it doesn't beat the chatbot on your own blind ratings, fix the engine before building an app around it.**

Datasets for later offline checks:

- [Amazon Reviews 2023](https://amazon-reviews-2023.github.io/): Books, Movies & TV and Video Games with user IDs. I found no stated licence.
- [Expanded Tag Genomes](https://github.com/Bionic1251/Expanded-Tag-Genomes): books and movies scored on tags. Non-commercial only.
- [MovieLens](https://grouplens.org/datasets/movielens/) (non-commercial without permission) and [UCSD Goodreads](https://cseweb.ucsd.edu/~jmcauley/datasets/goodreads.html) (academic use only).

## 6. Build order

| Phase | Build | Move on when |
|---|---|---|
| 0. Prove it | About 500 titles, profiles, the 50-title test; no app | It beats the rivals blind |
| 1. Catalogue | About 20,000 titles, matched IDs, stored edges | Spot checks of matches come out clean |
| 2. Usable app | Search, log, rate, recommendations with reasons, thumbs up/down | You use it yourself |
| 3. Import | Letterboxd and Goodreads files, then Trakt and Steam | A real export matches well |
| 4. Learning | Taste profile from many logs, then "liked by the same people" | Enough users exist |
| 5. Optional | Graph neural network, social features | Phase 4 has stopped improving |

## 7. Main risks

| Risk | Response |
|---|---|
| Generic or obvious picks | Popularity damping, franchise cap, blind test |
| Invented reasons | Explanations limited to stored evidence |
| Obscure titles have little text | Show lower confidence; start with well-documented titles |
| Going commercial later | IGDB needs a partnership, and the research datasets drop out |
| Same title, different work (*Dune* the book and film) | Match on IDs, then title + year + creator |

## Not verified

- Serializd's terms, and whether Serializd or Backloggd offer private or undocumented exports.
- Trakt's current limits. [Secondary reports](https://troypoint.com/trakt-limits-users-to-one-connection/) say free accounts can connect only one third-party app.
- Match quality with modern embeddings or LLM-written profiles. That is what Phase 0 tests.

The test script is in `feasibility/text_similarity_test.py`.
