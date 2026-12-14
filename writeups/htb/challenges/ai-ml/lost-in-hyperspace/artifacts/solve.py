#!/usr/bin/env python3
"""Lost in Hyperspace (HTB AI/ML) - recover the flag from token embeddings.

The challenge ships src/token_embeddings.npz with two arrays:
  tokens      (110,)     one symbol per position
  embeddings  (110, 512) one vector per position

The vectors are not an ordering of the flag by themselves. The symbols are
scattered, but consecutive flag characters sit close together in the 512-d
space. This script:

  1. builds the pairwise Euclidean distance matrix,
  2. finds a short Hamiltonian path (nearest neighbour from every start,
     keep the shortest, then 2-opt until no swap shortens it),
  3. reads the path as text in both directions and prints the HTB{...} match.

Usage:
    python3 solve.py <token_embeddings.npz>

Needs only numpy. The file is loaded with allow_pickle=False.
"""
import re
import sys

import numpy as np

FLAG = re.compile(r"HTB\{[^}]*\}")


def nearest_neighbour_tour(D):
    n = len(D)
    best_len, best_path = None, None
    for start in range(n):
        path = [start]
        left = set(range(n)) - {start}
        while left:
            nxt = min(left, key=lambda j: D[path[-1], j])
            path.append(nxt)
            left.remove(nxt)
        length = sum(D[path[i], path[i + 1]] for i in range(n - 1))
        if best_len is None or length < best_len:
            best_len, best_path = length, path
    return best_path


def two_opt(path, D):
    n = len(path)
    improved = True
    while improved:
        improved = False
        for i in range(1, n - 2):
            for j in range(i + 1, n - 1):
                a, b, c, d = path[i - 1], path[i], path[j], path[j + 1]
                if D[a, c] + D[b, d] < D[a, b] + D[c, d] - 1e-12:
                    path[i:j + 1] = reversed(path[i:j + 1])
                    improved = True
    return path


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    z = np.load(sys.argv[1], allow_pickle=False)
    tokens = z["tokens"]
    E = z["embeddings"].astype(np.float64)

    D = np.sqrt(((E[:, None, :] - E[None, :, :]) ** 2).sum(-1))
    path = two_opt(nearest_neighbour_tour(D), D)
    text = "".join(tokens[path])

    for candidate in (text, text[::-1]):
        m = FLAG.search(candidate)
        if m:
            print(m.group(0))
            return
    sys.exit("no HTB{...} found in either direction")


if __name__ == "__main__":
    main()
