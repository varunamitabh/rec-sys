"""Pool every system's picks, shuffle them, and write the blind rating page.

rate.html holds titles and their descriptions. Which system chose what is kept in data/answer_key.json.
"""
import json, random, sys

from recommend import DATA, MEDIA, Catalogue, chatbot_picks, systems

ROOT = DATA.parent


def build(cat, about, seed=7):
    """(the page's screens, the answer key). `about` is id -> description; every title shown needs one."""
    rng, sys_, key, screens, missing = random.Random(seed), systems(cat), {}, [], []

    def shown(i):
        r = cat.rows[cat.ix[i]]
        if not about.get(i):
            missing.append(i)
        return dict(id=i, title=r["title"], page=r["page"], about=about.get(i))

    starts = list(chatbot_picks(cat))
    rng.shuffle(starts)  # before any pool, so that the order can't depend on how many picks a title has
    for start in starts:
        medium = cat.rows[cat.ix[start]]["medium"]
        key[start] = {name: {m: f(start, m) for m in MEDIA if m != medium} for name, f in sys_.items()}
        groups = []
        for m in MEDIA:
            if m == medium:
                continue
            pool = sorted({p for name in key[start] for p in key[start][name][m]})
            rng.shuffle(pool)
            groups.append(dict(medium=m, items=[shown(p) for p in pool]))
        screens.append(dict(shown(start), medium=medium, groups=groups))
    if missing:
        sys.exit(f"data/descriptions.json has no description for: {', '.join(sorted(set(missing)))}")
    return screens, key


def main():
    cat = Catalogue.load()
    screens, key = build(cat, json.loads((DATA / "descriptions.json").read_text(encoding="utf-8")))
    (DATA / "answer_key.json").write_text(json.dumps(key, ensure_ascii=False, indent=1))
    page = (ROOT / "src" / "rate_template.html").read_text(encoding="utf-8")
    blob = json.dumps(screens, ensure_ascii=False).replace("<", "\\u003c")  # no text can open or close a tag
    (ROOT / "rate.html").write_text(page.replace("/*SCREENS*/[]", blob), encoding="utf-8")
    n = [sum(len(g["items"]) for g in s["groups"]) for s in screens]
    print(len(screens), "starting titles;", sum(n), "ratings in total;", round(sum(n) / len(n), 1), "per title; systems:", list(next(iter(key.values()))))


if __name__ == "__main__":
    main()
