#!/usr/bin/env python3
"""Like a Glove (HTB AI/ML) - decode the metaphors with glove-twitter-25.

Each line is "A is to B, C is to ?". The answer D completes the analogy in the
model's vector space. The metric that yields the flag is the cosine similarity
between each vocabulary unit vector and the *raw* target V(B) - V(A) + V(C).
The first answer whose NFKC form is pure ASCII is kept; the answers concatenate
to the flag.

Usage:
    python3 solve.py [chal.txt]

The model (~110 MB) is downloaded to ~/.cache/glove-twitter-25 on first run.
"""
import gzip
import os
import re
import sys
import unicodedata
import urllib.request
import numpy as np

MODEL_URL = ("https://github.com/RaRe-Technologies/gensim-data/releases/download/"
             "glove-twitter-25/glove-twitter-25.gz")
CACHE = os.path.expanduser("~/.cache/glove-twitter-25/glove-twitter-25.gz")
LINE = re.compile(r"^Like (.+) is to (.+), (.+) is to\?$")


def load_model(path):
    words, vecs = [], []
    with gzip.open(path, "rt", encoding="utf8") as f:
        for line in f:
            parts = line.rstrip().split(" ")
            if len(parts) != 26:
                continue
            words.append(parts[0])
            vecs.append(parts[1:])
    import numpy as np
    V = np.array(vecs, dtype=np.float32)
    norms = np.linalg.norm(V, axis=1, keepdims=True)
    norms[norms == 0] = 1
    return words, V, V / norms, {w: i for i, w in enumerate(words)}


def main():
    chal = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "chal.txt")
    if not os.path.exists(CACHE):
        os.makedirs(os.path.dirname(CACHE), exist_ok=True)
        print("downloading glove-twitter-25 ...", file=sys.stderr)
        urllib.request.urlretrieve(MODEL_URL, CACHE)

    words, V, U, idx = load_model(CACHE)
    print(f"vocab {len(words)}", file=sys.stderr)

    out = []
    for raw in open(chal, encoding="utf8"):
        m = LINE.match(raw.strip())
        if not m:
            continue
        a, b, c = m.groups()
        ka, kb, kc = idx[a], idx[b], idx[c]
        sims = U @ (V[kb] - V[ka] + V[kc])
        for k in (ka, kb, kc):
            sims[k] = -np.inf
        for i in np.argsort(-sims):
            nk = unicodedata.normalize("NFKC", words[i])
            if nk and all(ord(ch) < 128 for ch in nk):
                out.append(nk)
                break

    print("".join(out))


if __name__ == "__main__":
    main()
