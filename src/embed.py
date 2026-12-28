"""Optional rival: compare titles with an open embedding model running locally in Ollama.

Needs `ollama pull nomic-embed-text` once. Nothing leaves this computer.
"""
import json, urllib.request

import numpy as np

from recommend import DATA

MODEL = "nomic-embed-text"


def ask(texts):
    body = json.dumps({"model": MODEL, "input": texts, "truncate": True}).encode()
    req = urllib.request.Request("http://localhost:11434/api/embed", data=body, headers={"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=300))["embeddings"]


def embed(rows, size=16):
    texts = [f"clustering: {r['title']}. {r['story'][:4000]}" for r in rows]
    return np.array([v for i in range(0, len(texts), size) for v in ask(texts[i:i + size])])


if __name__ == "__main__":
    E = embed(json.loads((DATA / "catalogue.json").read_text()))
    np.save(DATA / "embeddings.npy", E)
    print("saved", E.shape)
