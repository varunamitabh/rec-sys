"""Make data/embeddings.npz, which the `embedding` method ranks with, using a local Ollama model.

Needs `ollama pull nomic-embed-text` once, and Ollama running. Nothing leaves this computer.
"""
import json, urllib.error, urllib.request

import numpy as np

import recommend
from recommend import DATA

URL = "http://localhost:11434/api/embed"


def ask(texts):
    body = json.dumps({"model": recommend.MODEL, "input": texts, "truncate": True}).encode()
    req = urllib.request.Request(URL, data=body, headers={"Content-Type": "application/json"})
    try:
        reply = json.load(urllib.request.urlopen(req, timeout=300))
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"Ollama answered {e.code}: {e.read().decode(errors='replace')}. "
                           f"If the model isn't installed: ollama pull {recommend.MODEL}") from e
    except OSError as e:
        raise RuntimeError(f"Can't reach Ollama at {URL} ({e}). Start the Ollama app or run `ollama serve`.") from e
    if "embeddings" not in reply:
        raise RuntimeError(f"Ollama sent no vectors: {str(reply)[:200]}")
    return reply["embeddings"]


def embed(rows, size=16):
    """One float32 vector per row, in the rows' order."""
    texts, vectors = recommend.embedding_texts(rows), []
    for i in range(0, len(texts), size):
        batch = texts[i:i + size]
        got = ask(batch)
        if len(got) != len(batch):  # a short batch would shift every later vector onto the wrong title
            raise ValueError(f"Ollama sent {len(got)} vectors for {len(batch)} titles, from position {i}")
        vectors += got
    names = [r["title"] for r in rows]
    odd = [n for n, v in zip(names, vectors, strict=True) if len(v) != len(vectors[0])]
    if odd:
        raise ValueError(f"the vector for {odd[0]!r} is not as long as the one for {names[0]!r}")
    E = np.array(vectors, dtype=np.float32)
    recommend.check_vectors(E, names)
    return E


def save(rows, vectors):
    """Vectors, title ids and a fingerprint of the input text in one archive, so a stale file is caught."""
    np.savez(recommend.EMBEDDINGS, vectors=vectors, ids=[r["id"] for r in rows],
             fingerprint=recommend.fingerprint(rows))


def main():
    rows = json.loads((DATA / "catalogue.json").read_text())
    E = embed(rows)
    save(rows, E)
    print("saved", E.shape, "to", recommend.EMBEDDINGS)


if __name__ == "__main__":
    main()
