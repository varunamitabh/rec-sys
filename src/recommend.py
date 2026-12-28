"""The recommenders under test. Each returns ranked catalogue ids for one starting title and one medium."""
import hashlib, json, re, zipfile
from functools import cached_property
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

from catalogue import credits

DATA = Path(__file__).resolve().parent.parent / "data"
MEDIA = ["movie", "tv", "book", "game"]
# How much each part of a theme profile counts. Set before looking at any output; not tuned.
WEIGHTS = {"themes": 0.45, "tones": 0.20, "worlds": 0.15, "shapes": 0.12, "scale": 0.08}
ORDER = [1.0, 0.85, 0.7, 0.55, 0.4]  # the first theme listed matters most
# Shared people (D-15): small, so that they can lift a thematic match but never replace one.
LINK_BONUS = 0.08  # once, for a shared maker or when one title directly inspired the other
CAST_BONUS, CAST_CAP = 0.02, 0.04  # for each shared performer, and at most
PEOPLE_CAP = 0.10  # makers and performers together
MODEL = "nomic-embed-text"  # D-10
EMBEDDINGS = DATA / "embeddings.npz"
# Wikidata files these under "series", but each is a list of unrelated films.
NOT_SERIES = {"Q26705935",   # BBC's 100 Greatest Films of the 21st Century
              "Q104830727"}  # Studio Ghibli feature films
REMAKE = f"Make it with `python src/embed.py` (needs Ollama running and `ollama pull {MODEL}`)."


def embedding_texts(rows):
    """What the text model reads for each title (D-10)."""
    return [f"clustering: {r['title']}. {r['story'][:4000]}" for r in rows]


def fingerprint(rows):
    """Changes when the model or anything it read changes, so old vectors are not used for new text."""
    return hashlib.sha256(json.dumps([MODEL, embedding_texts(rows)]).encode()).hexdigest()


def check_vectors(E, names):
    """One usable vector per title, or stop: a NaN or zero vector would rank titles arbitrarily without a word."""
    if E.ndim != 2 or len(E) != len(names):
        raise ValueError(f"expected {len(names)} vectors of one length, got an array of shape {E.shape}")
    size = np.linalg.norm(E, axis=1)
    bad = [names[i] for i in np.flatnonzero(~(np.isfinite(size) & (size > 0)))]
    if bad:
        raise ValueError(f"{len(bad)} vectors are zero or not finite, the first for {bad[0]!r}")


def words(title):
    return re.sub(r"\W+", " ", title.lower()).strip()


def load_same_story(ids):
    """data/same_story.json: what Wikidata misses, as groups. Every two titles of a group are one story."""
    path, known = DATA / "same_story.json", set(ids)

    def stop(why):
        raise ValueError(f"{path}: {why}")

    try:
        groups = json.loads(path.read_text())
    except json.JSONDecodeError as e:
        stop(e)
    if not isinstance(groups, list):
        stop(f"expected a list of groups, got {groups!r}")
    for g in groups:
        if not isinstance(g, dict) or set(g) - {"ids", "why"}:
            stop(f'a group is {{"ids": [...], "why": "..."}}, got {g!r}')
        got, why = g.get("ids"), g.get("why")
        if not (isinstance(got, list) and all(isinstance(i, str) for i in got) and len(set(got)) == len(got) >= 2):
            stop(f"a group needs two or more different ids, got {g!r}")
        if not (isinstance(why, str) and why.strip()):
            stop(f"a group needs a reason in why, got {g!r}")
        if unknown := [i for i in got if i not in known]:
            stop(f"not in the catalogue: {unknown}")
    return [g["ids"] for g in groups]


class Catalogue:
    def __init__(self, rows, same=()):
        self.rows = rows
        self.ids = [r["id"] for r in rows]
        self.ix = {i: n for n, i in enumerate(self.ids)}
        self.medium = np.array([r["medium"] for r in rows])
        self.listed = [{self.ix[i] for i in group} for group in same]

    @classmethod
    def load(cls):
        rows = json.loads((DATA / "catalogue.json").read_text())
        return cls(rows, load_same_story([r["id"] for r in rows]))

    # ---- facts ----
    def same_story(self, a, b):
        """Adaptation, shared franchise or shared universe: a different edition, not a discovery."""
        x, y = self.rows[a], self.rows[b]
        def keys(r):
            f = r["facts"]
            return {r["qid"], *f.get("franchise", []), *f.get("universe", []), *f.get("based_on", []), *f.get("series", [])} - NOT_SERIES
        if keys(x) & keys(y) or any(a in group and b in group for group in self.listed):
            return True
        n = [words(r["title"]) for r in (x, y)]
        # A colon sets off a subtitle: "Spider-Man: Into the Spider-Verse" is a Spider-Man story. Words that merely
        # follow are a different title ("Gravity Falls" and "Gravity"). Very short titles coincide too easily.
        for other, r in ((n[0], y), (n[1], x)):
            main, colon, _ = r["title"].partition(":")
            if colon and len(other) >= 5 and words(main) == other:
                return True
        short, long = sorted(n, key=len)
        if len(short) >= 8 and long.startswith(short) and len(long) - len(short) == 1:  # Mahabharat / Mahabharata
            return True
        return n[0] == n[1]

    def shared(self, a, b):
        """(makers, performers) both titles have. A shared maker isn't counted again as a performer."""
        (made_a, cast_a), (made_b, cast_b) = credits(self.rows[a]["facts"]), credits(self.rows[b]["facts"])
        makers = made_a & made_b
        return makers, (cast_a & cast_b) - makers

    def inspired(self, a, b):
        x, y = self.rows[a]["facts"], self.rows[b]["facts"]
        return self.rows[b]["qid"] in x.get("inspired_by", []) or self.rows[a]["qid"] in y.get("inspired_by", [])

    def linked(self, a, b):
        """A shared maker, or one directly inspired the other."""
        return self.inspired(a, b) or bool(self.shared(a, b)[0])

    def bonus(self, a, b):
        cast = min(CAST_BONUS * len(self.shared(a, b)[1]), CAST_CAP)
        return min(LINK_BONUS * self.linked(a, b) + cast, PEOPLE_CAP)

    # ---- scores ----
    @cached_property
    def profile_parts(self):
        out, n = {}, len(self.rows)
        for part in ["themes", "tones", "worlds", "shapes"]:
            tags = sorted({w for r in self.rows for w in r["profile"][part]})
            M = np.zeros((n, len(tags)))
            for i, r in enumerate(self.rows):
                for k, w in enumerate(r["profile"][part]):
                    M[i, tags.index(w)] = ORDER[min(k, 4)]
            M *= np.log(n / (M > 0).sum(0)) + 0.5  # rare tags say more than common ones
            M /= np.linalg.norm(M, axis=1, keepdims=True)
            out[part] = M @ M.T
        s = np.array([r["profile"]["scale"] for r in self.rows])
        out["scale"] = 1 - np.abs(s[:, None] - s[None]) / 3
        return out

    @cached_property
    def profile(self):
        S = sum(w * self.profile_parts[p] for p, w in WEIGHTS.items())
        for a in range(len(self.rows)):
            for b in range(a):
                extra = self.bonus(a, b)
                S[a, b] += extra; S[b, a] += extra
        return S

    @cached_property
    def text(self):
        X = TfidfVectorizer(stop_words="english", sublinear_tf=True, min_df=2, max_df=0.4).fit_transform([r["story"] for r in self.rows])
        return (X @ X.T).toarray()

    @cached_property
    def genre(self):
        """Most famous titles sharing a genre: overlap first, then number of Wikipedia languages."""
        noise = r"\b(television|tv|series|film|films|video|game|games|novel|fiction|literature|program|anime|manga|and|manhwa)\b"
        G = [{w for g in r["genres"] for w in re.sub(noise, " ", g.lower()).split()} for r in self.rows]
        fame = np.array([r["sitelinks"] for r in self.rows]) / 1000
        return np.array([[min(len(x & y), 2) for y in G] for x in G]) + fame[None]

    @cached_property
    def embedding(self):
        try:
            with np.load(EMBEDDINGS) as f:
                E, ids, made_from = f["vectors"], f["ids"].tolist(), str(f["fingerprint"])
            if ids != self.ids:
                k = next((k for k, (a, b) in enumerate(zip(ids, self.ids, strict=False)) if a != b), min(len(ids), len(self.ids)))
                raise ValueError(f"titles or their order differ: the file has {len(ids)} ids, the catalogue {len(self.ids)}; "
                                 f"first difference at position {k}: {ids[k:k + 1]} against {self.ids[k:k + 1]}")
            if made_from != fingerprint(self.rows):
                raise ValueError("the titles' texts or the model changed since the vectors were made")
            check_vectors(E, self.ids)
        except (OSError, ValueError, KeyError, EOFError, zipfile.BadZipFile) as e:
            raise ValueError(f"{EMBEDDINGS} can't be used: {e}. {REMAKE}") from e
        E = E / np.linalg.norm(E, axis=1, keepdims=True)
        return E @ E.T

    def rank(self, system, start, medium, k=2):
        a, S = self.ix[start], getattr(self, system)
        picks = []
        for b in np.argsort(-S[a], kind="stable"):
            if b == a or self.medium[b] != medium or self.same_story(a, b):
                continue
            if any(self.same_story(b, p) for p in picks):  # one title per franchise
                continue
            picks.append(b)
            if len(picks) == k:
                break
        return [self.ids[p] for p in picks]

    def why(self, a, b):
        """Reason built only from tags, people and links both titles really have."""
        x, y = self.rows[self.ix[a]]["profile"], self.rows[self.ix[b]]["profile"]
        got = {p: [t for t in x[p] if t in y[p]] for p in ["themes", "tones", "worlds", "shapes"]}
        i, j = self.ix[a], self.ix[b]
        got["inspired"] = self.inspired(i, j)
        for role, ids in zip(("makers", "cast"), self.shared(i, j), strict=True):
            got[role] = sorted(self.rows[i]["names"][q] for q in ids)
        return got


def chatbot_picks(cat):
    out = {}
    for line in (DATA / "chatbot_picks.txt").read_text().splitlines():
        if line.startswith("#"):
            continue
        start, *cols = line.split("|")
        out[start] = {m: [f"{m}:{t.replace('§', ';')}" for t in c.split(";")] for m, c in zip(MEDIA, cols, strict=False) if c}
    return out


def systems(cat):
    """name -> function(start, medium) -> two ids. Always all five: a missing input stops the run (I5)."""
    chat = chatbot_picks(cat)
    return {"profile": lambda s, m: cat.rank("profile", s, m), "text": lambda s, m: cat.rank("text", s, m),
            "genre": lambda s, m: cat.rank("genre", s, m), "chatbot": lambda s, m: chat[s][m],
            "embedding": lambda s, m: cat.rank("embedding", s, m)}


if __name__ == "__main__":
    import sys
    cat = Catalogue.load()
    q = " ".join(sys.argv[1:]).lower()
    hits = [i for i in cat.ids if q and q in i.lower()]
    if not hits:
        sys.exit("usage: python src/recommend.py <part of a title in the catalogue>")
    print("Because you logged", hits[0])
    for m in MEDIA:
        for p in cat.rank("profile", hits[0], m, 3):
            w = cat.why(hits[0], p)
            said = [", ".join(w["themes"] + w["tones"] + w["worlds"]),
                    "one directly inspired the other" if w["inspired"] else "",
                    "made by: " + ", ".join(w["makers"]) if w["makers"] else "",
                    "performing in both: " + ", ".join(w["cast"]) if w["cast"] else ""]
            print(f"  {p:58} {'; '.join(filter(None, said))}")
