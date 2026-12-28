"""Pool every system's picks, shuffle them, and write the blind rating page.

rate.html holds only titles. Which system chose what is kept in data/answer_key.json.
"""
import json, random
from pathlib import Path

from recommend import DATA, MEDIA, Catalogue, chatbot_picks, systems

ROOT = DATA.parent


def build(cat, seed=7):
    rng, sys_, key, screens = random.Random(seed), systems(cat), {}, []
    for start in chatbot_picks(cat):
        r = cat.rows[cat.ix[start]]
        key[start] = {name: {m: f(start, m) for m in MEDIA if m != r["medium"]} for name, f in sys_.items()}
        groups = []
        for m in MEDIA:
            if m == r["medium"]:
                continue
            pool = sorted({p for name in key[start] for p in key[start][name][m]})
            rng.shuffle(pool)
            groups.append(dict(medium=m, items=[dict(id=p, title=cat.rows[cat.ix[p]]["title"],
                               page=cat.rows[cat.ix[p]]["page"]) for p in pool]))
        screens.append(dict(id=start, title=r["title"], medium=r["medium"], groups=groups))
    rng.shuffle(screens)
    return screens, key


def main():
    cat = Catalogue.load()
    screens, key = build(cat)
    (DATA / "answer_key.json").write_text(json.dumps(key, ensure_ascii=False, indent=1))
    page = (ROOT / "src" / "rate_template.html").read_text()
    blob = json.dumps(screens, ensure_ascii=False).replace("</", "<\\/")
    (ROOT / "rate.html").write_text(page.replace("/*SCREENS*/[]", blob))
    n = [sum(len(g["items"]) for g in s["groups"]) for s in screens]
    print(len(screens), "starting titles;", sum(n), "ratings in total;", round(sum(n) / len(n), 1), "per title; systems:", list(next(iter(key.values()))))


if __name__ == "__main__":
    main()
