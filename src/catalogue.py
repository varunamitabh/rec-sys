"""Verify every title against Wikipedia + Wikidata and store text, facts and popularity.

Batched (50 titles per request) so it is quick and polite. Output: data/catalogue.json
"""
import hashlib, json, re, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
MEDIA = ["tv", "movie", "book", "game"]
UA = {"User-Agent": "cross-media-recommender-research/0.1"}
FACTS = {"P136": "genre", "P144": "based_on", "P8345": "franchise", "P1434": "universe",
         "P941": "inspired_by", "P179": "series", "P50": "creator", "P57": "creator", "P178": "creator", "P170": "creator"}
# Words expected in the Wikidata "instance of" labels for each medium
KIND = {"tv": r"television|media franchise|miniseries|anime|series|animated", "movie": r"film|movie",
        "book": r"novel|book|literary|poem|manga|comic|epic poem|play|trilogy|epic|written|story|collection|series", "game": r"game|expansion"}


CACHE = DATA / "cache"


def call(host, **p):
    """One request at a time, honouring Retry-After; responses are cached on disk."""
    # maxlag = back off when servers lag. Wikidata also counts its separate query service, so allow more there.
    p.update(format="json", formatversion=2, maxlag=60 if "wikidata" in host else 5)
    body = urllib.parse.urlencode(p).encode()
    f = CACHE / (hashlib.sha1(host.encode() + body).hexdigest() + ".json")
    if f.exists():
        return json.loads(f.read_text())
    req = urllib.request.Request(f"https://{host}/w/api.php", data=body, headers=UA)
    err = None
    for _ in range(4):
        wait = 5
        try:
            d = json.load(urllib.request.urlopen(req, timeout=25))
            if "error" not in d:
                CACHE.mkdir(exist_ok=True)
                f.write_text(json.dumps(d))
                time.sleep(0.5)
                return d
            err = d["error"].get("info")
        except urllib.error.HTTPError as e:
            err, wait = e, int(e.headers.get("Retry-After") or 5)
        except OSError as e:
            err = e
        print("  waiting", wait, "s:", err, file=sys.stderr, flush=True)
        time.sleep(wait + 1)
    raise RuntimeError(f"{host}: {err}")


def chunks(xs, n):
    return [xs[i:i + n] for i in range(0, len(xs), n)]


def plain(x):
    x = re.sub(r"(?s)<ref[^>/]*/>|<ref.*?</ref>|<!--.*?-->", " ", x)
    for _ in range(6):
        x = re.sub(r"\{\{[^{}]*\}\}", " ", x)
    x = re.sub(r"(?s)\{\|.*?\|\}", " ", x)
    x = re.sub(r"\[\[(?:File|Image|Category):[^\]]*\]\]", " ", x)
    x = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", x)
    return re.sub(r"'{2,}|<[^>]+>", "", x)


def story(x):
    keep = []
    for sec in re.split(r"\n(?===[^=])", x):
        h = re.match(r"==\s*([^=]+?)\s*==", sec)
        if h and re.search(r"plot|synopsis|premise|story|setting|theme|summary|characters|overview|analysis", h[1], re.I):
            keep.append(sec)
    s = "\n".join(keep)
    return s if len(s) >= 300 else x[:3000]


def load_profiles():
    vocab = json.loads((DATA / "vocabulary.json").read_text())
    rows, problems = [], []
    for m in MEDIA:
        for line in (DATA / f"{m}.txt").read_text().splitlines():
            parts = line.split("|")
            if len(parts) != 6:
                problems.append((line, "wrong field count")); continue
            prof = dict(zip(["themes", "tones", "worlds", "shapes"], [p.split(",") for p in parts[1:5]]))
            for k, vs in prof.items():
                problems += [(parts[0], f"unknown {k}: {v}") for v in vs if v not in vocab[k]]
            rows.append(dict(id=f"{m}:{parts[0]}", medium=m, wiki=parts[0], profile={**prof, "scale": int(parts[5])}))
    return rows, problems


def cached():
    """Everything already downloaded: page name map, pages, entities, labels."""
    names, pages, ents, labels = {}, {}, {}, {}
    for f in sorted(CACHE.glob("*.json")):
        d = json.loads(f.read_text())
        q = d.get("query", {})
        names.update({x["from"]: x["to"] for x in q.get("normalized", []) + q.get("redirects", [])})
        pages.update({x["title"]: x for x in q.get("pages", [])})
        for k, e in d.get("entities", {}).items():
            if "claims" in e: ents[k] = e
            if "labels" in e: labels[k] = e["labels"].get("en", {}).get("value", k)
    return names, pages, ents, labels


def resolve(t, names):
    seen = set()
    while t in names and t not in seen:
        seen.add(t); t = names[t]
    return t


def claim_ids(e, p):
    return [c["mainsnak"]["datavalue"]["value"]["id"] for c in e.get("claims", {}).get(p, [])
            if isinstance(c["mainsnak"].get("datavalue", {}).get("value"), dict) and "id" in c["mainsnak"]["datavalue"]["value"]]


def main():
    rows, problems = load_profiles()
    names, pages, ents, labels = cached()
    for c in chunks([r["wiki"] for r in rows if resolve(r["wiki"], names) not in pages], 50):
        call("en.wikipedia.org", action="query", prop="revisions|pageprops", rvprop="content", rvslots="main", redirects=1, titles="|".join(c))
    names, pages, ents, labels = cached()
    text = {}
    for r in rows:
        u = resolve(r["wiki"], names); p = pages.get(u, {}); pp = p.get("pageprops", {})
        text[r["wiki"]] = (u, pp.get("wikibase_item"), "disambiguation" in pp,
                           p.get("revisions", [{}])[0].get("slots", {}).get("main", {}).get("content", ""))
    for c in chunks(sorted({v[1] for v in text.values() if v[1] and v[1] not in ents}), 50):
        call("www.wikidata.org", action="wbgetentities", ids="|".join(c), props="claims|sitelinks")
    ents = cached()[2]
    need = {i for v in text.values() if v[1] for p in ("P136", "P31") for i in claim_ids(ents[v[1]], p)}
    for c in chunks(sorted(need - set(labels)), 50):  # the other facts are compared by ID, so need no names
        call("www.wikidata.org", action="wbgetentities", ids="|".join(c), props="labels", languages="en")
    labels = cached()[3]
    for r in rows:
        page, q, disamb, raw = text[r["wiki"]]
        e = ents.get(q, {})
        full = plain(raw)
        kinds = [labels[i] for i in claim_ids(e, "P31")]
        r.update(page=page, qid=q, kinds=kinds, sitelinks=len(e.get("sitelinks", {})), story=story(full), chars=len(full),
                 title=re.sub(r"\s*\((?:[^()]*(?:series|film|novel|book|game|story|miniseries)[^()]*)\)$", "", r["wiki"]), facts={})
        for p, n in FACTS.items():
            r["facts"].setdefault(n, []).extend(claim_ids(e, p))
        r["genres"] = [labels[i] for i in r["facts"]["genre"]]
        if not q or disamb or not raw: problems.append((r["id"], f"no usable page -> {page}"))
        elif not re.search(KIND[r["medium"]], " ".join(kinds), re.I): problems.append((r["id"], f"wrong type {kinds[:3]} -> {page}"))
        elif len(full) < 2000: problems.append((r["id"], f"short text {len(full)}"))
    seen = {}
    for r in rows:
        if r["qid"] in seen: problems.append((r["id"], f"duplicate of {seen[r['qid']]}"))
        seen[r["qid"]] = r["id"]
    (DATA / "catalogue.json").write_text(json.dumps(rows, ensure_ascii=False))
    print({m: sum(r["medium"] == m for r in rows) for m in MEDIA}, "total", len(rows), "| problems", len(problems))
    for p in problems: print("  ", p)
    return problems


if __name__ == "__main__":
    main()
