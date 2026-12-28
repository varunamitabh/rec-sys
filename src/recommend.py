"""The recommenders under test. Each returns ranked catalogue ids for one starting title and one medium."""
import json, re
from functools import cached_property
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

DATA = Path(__file__).resolve().parent.parent / "data"
MEDIA = ["movie", "tv", "book", "game"]
# How much each part of a theme profile counts. Set before looking at any output; not tuned.
WEIGHTS = {"themes": 0.45, "tones": 0.20, "worlds": 0.15, "shapes": 0.12, "scale": 0.08}
ORDER = [1.0, 0.85, 0.7, 0.55, 0.4]  # the first theme listed matters most
LINK_BONUS = 0.08  # same creator, or one directly inspired the other


class Catalogue:
    def __init__(self, rows):
        self.rows = rows
        self.ids = [r["id"] for r in rows]
        self.ix = {i: n for n, i in enumerate(self.ids)}
        self.medium = np.array([r["medium"] for r in rows])

    @classmethod
    def load(cls):
        return cls(json.loads((DATA / "catalogue.json").read_text()))

    # ---- facts ----
    def same_story(self, a, b):
        """Adaptation, shared franchise or shared universe: a different edition, not a discovery."""
        x, y = self.rows[a], self.rows[b]
        def keys(r):
            f = r["facts"]
            return {r["qid"], *f.get("franchise", []), *f.get("universe", []), *f.get("based_on", []), *f.get("series", [])}
        if keys(x) & keys(y):
            return True
        n = [re.sub(r"\W+", " ", r["title"].lower()).strip() for r in (x, y)]
        short, long = sorted(n, key=len)
        if len(short) >= 8 and long.startswith(short) and len(long) - len(short) == 1:  # Mahabharat / Mahabharata
            return True
        return n[0] == n[1] or (len(short) >= 5 and long.startswith(short + " "))

    def linked(self, a, b):
        x, y = self.rows[a]["facts"], self.rows[b]["facts"]
        direct = self.rows[b]["qid"] in x.get("inspired_by", []) or self.rows[a]["qid"] in y.get("inspired_by", [])
        return direct or bool(set(x.get("creator", [])) & set(y.get("creator", [])))

    # ---- scores ----
    @cached_property
    def profile_parts(self):
        out, n = {}, len(self.rows)
        for part in ["themes", "tones", "worlds", "shapes"]:
            words = sorted({w for r in self.rows for w in r["profile"][part]})
            M = np.zeros((n, len(words)))
            for i, r in enumerate(self.rows):
                for k, w in enumerate(r["profile"][part]):
                    M[i, words.index(w)] = ORDER[min(k, 4)]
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
                if self.linked(a, b):
                    S[a, b] += LINK_BONUS; S[b, a] += LINK_BONUS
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
        E = np.load(DATA / "embeddings.npy")
        if len(E) != len(self.rows):
            raise ValueError("data/embeddings.npy does not match the catalogue; rebuild it with src/embed.py")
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
        """Reason built only from tags and links both titles really have."""
        x, y = self.rows[self.ix[a]]["profile"], self.rows[self.ix[b]]["profile"]
        got = {p: [t for t in x[p] if t in y[p]] for p in ["themes", "tones", "worlds", "shapes"]}
        got["linked"] = self.linked(self.ix[a], self.ix[b])
        return got


def chatbot_picks(cat):
    out = {}
    for line in (DATA / "chatbot_picks.txt").read_text().splitlines():
        if line.startswith("#"):
            continue
        start, *cols = line.split("|")
        out[start] = {m: [f"{m}:{t.replace('§', ';')}" for t in c.split(";")] for m, c in zip(MEDIA, cols) if c}
    return out


def systems(cat):
    """name -> function(start, medium) -> two ids"""
    chat = chatbot_picks(cat)
    out = {"profile": lambda s, m: cat.rank("profile", s, m), "text": lambda s, m: cat.rank("text", s, m),
           "genre": lambda s, m: cat.rank("genre", s, m), "chatbot": lambda s, m: chat[s][m]}
    if (DATA / "embeddings.npy").exists():
        out["embedding"] = lambda s, m: cat.rank("embedding", s, m)
    return out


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
            print(f"  {p:58} {', '.join(w['themes'] + w['tones'] + w['worlds'])}")
