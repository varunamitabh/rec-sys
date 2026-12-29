# Decision log

One entry per decision that is costly to reverse. Newest last.

Format: **D-nn — title** (date, who decided) · Decision · Alternatives · Why · Where it lives.

---

**D-01 — Prove quality before building an app** (2026-12-27, user)

- **Decision:** build a test on about 500 titles first. No app until it passes.
- **Alternatives:** start with a logging app; start with a graph neural network.
- **Why:** logging many media in one place is already solved by others. What isn't is recommendations people trust, so that is the risk to remove first.
- **Where:** DESIGN §4 and §7.

**D-02 — What a good match is, and what is covered** (2026-12-27, user)

- **Decision:** themes and mood first; "people who like this also like that" later. Mostly safe picks. Start from single logs, grow into a taste profile. Include anime, manga, and Indian and other non-English titles.
- **Alternatives:** behaviour data first (there are no users yet, and the datasets are restricted).
- **Where:** DESIGN §2; `data/*.txt`.

**D-03 — Open data only** (2026-12-27, user)

- **Decision:** only sources whose licence allows public reuse. In: Wikipedia, Wikidata, Open Library, TVmaze. Out: IGDB, Hardcover, RAWG, Trakt, Steam, TMDB, and scraping review sites.
- **Alternatives:** IGDB for games, which is free for non-commercial use and has richer game data.
- **Why:** the user's rule. It also means nothing breaks if a company changes its terms.
- **Cost:** no film posters, and less detail on games.
- **Where:** DESIGN §6; `src/catalogue.py`.

**D-04 — One fixed vocabulary for all media** (2026-12-27, orchestrator)

- **Decision:** describe every title with the same 42 themes, 16 tones, 21 worlds, 17 story shapes and a 1–4 scale. Rank each medium separately.
- **Alternatives:** free-form tags (two titles rarely use the same words); raw text (learns the medium more than the theme, R1); Wikidata facts only (never link *Game of Thrones* to *Red Dead Redemption 2*).
- **Why:** shared words are what make a show and a game comparable, and they give a reason that can be checked.
- **Where:** `data/vocabulary.json`, `src/recommend.py`.

**D-05 — Weights set by judgement and frozen** (2026-12-27, orchestrator)

- **Decision:** 45/20/15/12/8 for themes, tone, world, shape and scale, plus 0.08 for a direct link. Set before any output was seen, and not tuned since.
- **Alternatives:** tune them on the 50 starting titles, which would turn the test into the training set.
- **Affects:** if the test fails, new weights need new starting titles.
- **Where:** `WEIGHTS` and `LINK_BONUS` in `src/recommend.py`; I3.

**D-06 — Orchestrator, builder and reviewer** (2026-12-27, user)

- **Decision:** Opus 5.6 orchestrates and researches; Sonnet 5.6 `feature-builder` and `reviewer` agents build and check. Rules adapted from the Red Queen project.
- **What was kept:** the step loop, test-first work, mutants, invariants, failure patterns, decision and build logs, worktrees, short agent replies.
- **What changed, and why:**
  - the two evidence tiers became three (tests, real runs, the user's ratings), because here the final judge is a person and not a simulator;
  - cluster checks became real checks run by the orchestrator, because everything runs on this Mac;
  - the sealed exam became the blind test: I1 to I3 play the same part;
  - the invariants and failure patterns were rewritten from what went wrong in *this* project;
  - the import trap doesn't apply, because nothing is installed as a package.
- **Where:** `CLAUDE.md`, ENGINEERING §11, `.claude/agents/`.

**D-07 — Theme profiles written by Claude, for this test only** (2026-12-27, user)

- **Decision:** keep the profiles Claude wrote from general knowledge for all 595 titles. Before any app, an open model running locally must reproduce them well enough.
- **Alternatives:** have a local model write them now (the 4-billion-parameter model on this Mac timed out after 55 seconds on one small profile); keep Claude's for good.
- **Why:** if good profiles don't work, weaker ones won't either, so this tests the idea at its best.
- **Limits:** a pass says the *idea* works, not that the open version does.
- **Where:** `data/*.txt`; DESIGN §4 and the Phase 1 gate.

**D-08 — The pass rule** (2026-12-27; what counts as a pass was chosen by the user, the thresholds by the orchestrator; fixed before any score was seen)

- **Decision:** `profile` must beat `text`, `genre` and `embedding`, each with a 95% interval entirely above zero, on at least 30 usable starting titles. The chatbot's picks are shown with no pass mark. Full rule: DESIGN §4.
- **Alternatives:** must also beat the chatbot (both draw on Claude's knowledge); an average of at least OK (says nothing about being better than simple methods); 10 or 15 titles as the minimum.
- **Why 30:** at 15 titles the rule would find a real 0.3-point advantage 26% of the time, at 35 about 60%, at 48 about 80% (R4).
- **Confirmed for the 0 to 3 scale** (2026-12-28, user): 30 stays. At 30 titles a 0.45-point advantage is found 84% to 98% of the time, a 0.3-point one 39% to 67% (R7). Those figures assume no "Don't know" answers. The review found this after the user had decided: at the 40% share seen so far, the chances are 63% to 89% (0.45 points) and 25% to 46% (0.3 points). The user was shown these on 2026-12-28, and 30 stands unless they change it.
- **Limits:** the user had already started rating, but no score had been computed.
- **Where:** `src/score.py` (PLAN 1.2).

**D-09 — Two starting titles don't count** (2026-12-27, orchestrator)

- **Decision:** `tv:Game of Thrones` and `game:Stardew Valley` are left out of the verdict and named in the output.
- **Alternatives:** keep them (their picks had been shown); drop their ratings (nothing the user rated is deleted, I2).
- **Why:** the reply that delivered the rating page described some of `profile`'s picks for these two.
- **Limits:** four other starting titles' picks were printed in command output during development, which the app lets the user expand. They still count, because no message showed them.
- **Where:** `src/score.py` (PLAN 1.2).

**D-10 — nomic-embed-text as the modern rival** (2026-12-27, user approved the download)

- **Decision:** add `nomic-embed-text` (274 MB, Apache 2.0, Ollama id `0a109f422b47`) as a method. Input is the title plus the first 4,000 characters of the plot text, with the model's `clustering:` prefix.
- **Alternatives:** no modern rival; `all-minilm` (smaller, reads much less text).
- **Why:** beating word overlap proves little. This is what a sensible developer would try first.
- **Where:** `src/embed.py`, `data/embeddings.npz`.

**D-11 — Adding a method after rating began** (2026-12-27, user chose to keep their ratings)

- **Decision:** the new page keeps every earlier answer and asks only about new picks. It records which titles were already rated, and the scorer also prints the `embedding` comparison without them.
- **Alternatives:** start over; leave the text model out.
- **Why:** on an already-rated title, the unanswered picks can only have come from the added method, so those picks aren't fully blind. Printing both numbers shows whether that mattered.
- **Where:** `src/rate_template.html`, `src/score.py` (PLAN 1.2 and 1.3).

**D-12 — Fix the inputs once, after rating began** (2026-12-27, user)

- **Decision:** clean the story text, correct four wrong pages, and correct the "same story" and "creator" facts. Then rebuild the page once and freeze it. Earlier answers are kept; new picks will appear.
- **Alternatives:** correct only the four pages; change nothing and list the flaws as limits.
- **Why:** the audit showed that the text given to the rivals was often not about the story. Beating handicapped rivals would prove nothing. Doing it now costs some extra rating; doing it later would cost the whole test.
- **Guard:** the fixes are chosen from the text and the facts, never by looking at which picks they produce.
- **Limits:** on titles rated before the rebuild, the new picks come mostly from `text` and `embedding`, so they aren't fully blind there (D-11).
- **Refined** (2026-12-27, user): the rule for story sections also looks at what a heading sits under, and refuses theme songs and theme parks. Chosen from headings and text only.
- **Where:** PLAN 1.4 to 1.6.

**D-13 — The first verdict is final** (2026-12-27, orchestrator)

- **Decision:** the scorer saves the first verdict it gives. Later runs show it and mark their own numbers as "not the verdict".
- **Alternatives:** a fixed number of titles (the user may not know enough of them); trust (easy to fool ourselves).
- **Why:** scoring, rating a little more and scoring again until it passes would make a pass meaningless.
- **Where:** `src/score.py` (PLAN 1.2), `data/verdict.json`.

**D-14 — A finer rating scale** (2026-12-27, user; wording, conversion and descriptions confirmed the same day)

- **Decision:** replace Great / OK / Bad with **Great** (3, would recommend it at once), **Good** (2, clearly shares something that matters), **Similar** (1, some overlap, wouldn't recommend it for that) and **Bad** (0, not a match), plus **Don't know**.
- **Saved answers:** Great, Bad and Don't know carry over. The 76 "OK" answers are asked again, because OK could mean Good or Similar. The saved file is never changed.
- **Descriptions:** every pick gets a one-line description of the same kind, so unseen titles can be judged and the line hints at no method.
- **Why:** in the user's words, the three ratings "don't purely justify the similarity between titles". "OK" mixed two different things: a decent recommendation, and a mere resemblance.
- **Alternatives:** keep three levels; two separate questions per pick, similarity and recommendation (doubles the work).
- **Affects:** what a rating means, the page, the scorer, the 14 titles already rated, and the simulation behind D-08. Done before any score was computed.
- **Where:** PLAN 1.8, built in 1.2 and 1.3.

**D-15 — Shared people count towards a match** (2026-12-27, user; method and size confirmed the same day)

- **Decision:** similarity may also come from shared actors, directors and writers, beside themes. It is a small, capped bonus inside `profile`, added before the freeze: it can lift a thematic match but never replace one.
- **Size:** 0.08 for a shared maker (director, writer, author, creator, studio) or a direct inspiration; 0.02 per shared performer, at most 0.04, counting only the first 10 cast listed; 0.10 at most in total. Offered beside a stronger version (cap 0.15) and one without actors. No pick was looked at.
- **Alternatives:** test it as a sixth method (shows whether it helps by itself, but means more picks to rate); leave it for after Phase 0.
- **Why now or later matters:** once the page is frozen, changing `profile` needs new starting titles (I3).
- **Limits:** books have no cast and most games list none, so it mainly helps between films and shows.
- **Where:** PLAN 1.7.

**D-16 — The end product is a platform with user profiles** (2026-12-27, user)

- **Decision:** people make their own profile, log what they watched, read or played, and get further recommendations from what they just logged. Written into Phase 2, which so far said only "usable app".
- **Alternatives:** a single-user tool.
- **Affects:** Phase 2 has to plan accounts, sign-in, private data and hosting. None of that is decided or approved. Phase 0, its pass rule and the order in D-01 don't change.
- **Where:** DESIGN §1, §2 and §7; README.

**D-17 — Descriptions come from the Wikipedia introduction** (2026-12-27, user)

- **Decision:** each pick shows the opening sentence of its Wikipedia introduction, plus the first later sentence about the premise when there is one.
- **Alternatives:** the opening sentence only (little about the story); Wikidata's description (shorter still, and a new download).
- **Why:** already downloaded, CC BY-SA, and says enough to judge many unseen titles. A rough word search found a premise sentence for 539 of 595 titles; some of those hits were really about reception, so the rule needs tests against that.
- **Guard:** one rule for every title, judged by the text alone. The page credits Wikipedia.
- **Where:** PLAN 1.3 and 1.8.

**D-18 — Two builders and one reviewer at once** (2026-12-28, user)

- **Decision:** at most three agents run together, two building and one reviewing. The rules are in ENGINEERING §11.3.
- **Alternatives:** one step at a time per task, as before.
- **Also decided the same day:** after the second FAIL of steps 1.2 and 1.3a, the user chose a focused review of each last fix, as in 1.5. The audit of the whole branch covers both again.
- **Where:** ENGINEERING §2.3 and §11.3.

**D-19 — The tests may use Node** (2026-12-28, user)

- **Decision:** tests of the rating page run its real JavaScript with the Node already installed on the user's Mac. Nothing is downloaded, no npm package is used, and the page itself doesn't need it.
- **Alternatives:** a browser check by hand only, which protects nothing after the next change.
- **Why:** the page handles the user's saved answers (I2), and a returning visit with old answers has to be tested (P6).
- **Limits:** whoever runs the tests needs Node. Without it they fail with a message and are not skipped. A real browser is still checked by hand.
- **Where:** PLAN 1.3b; README, Setup.
