#!/usr/bin/env python3
"""Space hacker tracker (HTB AI/ML) - recover 2D points from a distance matrix.

distance_matrix.npy holds pairwise distances between 1808 points. Its
double-centred Gram matrix has rank 2, so the points lie in a plane. Classical
MDS (top two eigenvectors) recovers the coordinates exactly. Plotted with the
y axis flipped, the points spell the flag as text, which is then read by eye.

Usage:
    python3 solve.py <distance_matrix.npy> [out.png]
Needs numpy and matplotlib.
"""
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def mds_2d(D):
    n = D.shape[0]
    J = np.eye(n) - np.ones((n, n)) / n
    B = -0.5 * J @ (D ** 2) @ J
    w, v = np.linalg.eigh(B)
    idx = np.argsort(w)[::-1][:2]
    return v[:, idx] * np.sqrt(np.clip(w[idx], 0, None)), w


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    out = sys.argv[2] if len(sys.argv) > 2 else "points.png"

    D = np.load(sys.argv[1])
    X, w = mds_2d(D)
    err = np.abs(np.sqrt(((X[:, None] - X[None]) ** 2).sum(-1)) - D).max()
    print(f"points: {len(X)}  rank-2 check: 3rd eigenvalue {w[np.argsort(w)[::-1][2]]:.2e}  "
          f"max reconstruction error {err:.2e}")

    # The MDS sign is arbitrary; flip y so the text reads upright.
    fig = plt.figure(figsize=(20, 3.2))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.scatter(X[:, 0], -X[:, 1], s=70, c="black", linewidths=0)
    ax.set_xlim(X[:, 0].min() - 0.05, X[:, 0].max() + 0.05)
    ax.set_ylim(-0.4, 0.4)
    ax.axis("off")
    fig.savefig(out, dpi=100, facecolor="white")
    print(f"plot written to {out}; read the flag from the image")


if __name__ == "__main__":
    main()
