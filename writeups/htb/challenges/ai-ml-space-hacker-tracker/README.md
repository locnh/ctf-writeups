---
title: ai-ml/space-hacker-tracker
platform: HTB
event: challenge
category: ai-ml
tags: [distance-matrix, multidimensional-scaling, linear-algebra, numpy, matplotlib]
status: solved
difficulty: 2
---

# ai-ml/space-hacker-tracker

**Flag:** `HTB{d1st4nt_REDACTED}`

**Difficulty:** 🌶️🌶️ (2/5)

**Solve script:** `artifacts/solve.py`, run as `python3 solve.py <distance_matrix.npy> [out.png]`. It needs numpy and matplotlib. The flag is read from the rendered image.

## Summary

The archive holds one file, `distance_matrix.npy`: a 1808×1808 symmetric matrix of pairwise distances with a zero diagonal. The scenario talks about "coordinates" and "tracking algorithms", which points to recovering point positions from distances.

The matrix is exactly Euclidean with rank 2. Classical multidimensional scaling (MDS) on the double-centred Gram matrix gives a 2D embedding that reproduces the distances to about 6e-11. Plotting the recovered points, with the y axis flipped, renders the flag as text.

## Attack chain

1. Load the matrix. It is symmetric, with zero diagonal and no off-diagonal zeros.
2. Double-centre it: `B = -1/2 · J · D² · J`, with `J = I - 11ᵀ/n`.
3. Eigendecompose `B`. The top two eigenvalues are about 8225 and 41.6, and the rest are numerically zero. So the points lie in a plane.
4. Use the top two eigenvectors, scaled by the square roots of their eigenvalues, as the 2D coordinates.
5. Plot the points with the y axis flipped. The text reads `HTB{d1st4nt_REDACTED}`.

## Code analysis

None (no source provided). The only input is the matrix. The solver's key step is the MDS on lines 26–30 of `artifacts/solve.py`:

```python
J = np.eye(n) - np.ones((n, n)) / n
B = -0.5 * J @ (D ** 2) @ J
w, v = np.linalg.eigh(B)
idx = np.argsort(w)[::-1][:2]
return v[:, idx] * np.sqrt(np.clip(w[idx], 0, None)), w
```

- A matrix of Euclidean distances is recovered exactly this way. Points that lie in a plane give a Gram matrix of rank 2, which is why the third eigenvalue is zero.
- The eigenvector signs are arbitrary, so the recovered layout can come out mirrored. The solver flips y for that reason, not because the data demands it.

## Steps

1. Run `python3 solve.py distance_matrix.npy plot.png`.
2. Open `plot.png` and read the text left to right.
3. The `_` at the bottom is an underscore that was flipped by the MDS sign. The `1` and `4` are leetspeak for `i` and `a`.

## Sample output

Output of the documented solve command, with the flag not shown in the output. The flag is in the image. Paste the real output from running it; do not write it by hand.

```
$ python3 solve.py distance_matrix.npy plot.png
points: 1808  rank-2 check: 3rd eigenvalue 5.88e-12  max reconstruction error 6.35e-11
plot written to plot.png; read the flag from the image
```

## Problems hit

- **The unflipped plot is hard to read.** With the MDS signs as they come out, the text is upside down. The `T` looks like `⊥`, and the letters are ambiguous. Flipping y fixed it.
- **Single-glyph template matching was unreliable.** I tried chamfer matching against DejaVu fonts. It scored the flipped glyphs about right but still confused `i`/`1`, `s`/`2` and `d`/`q` in the unflipped plot. The flipped plot is easier to read by eye than by matching.
- **macOS Vision OCR gave noise** on the rendered points.
- **The scenario's coordinates wording is a red herring.** It reads like a geolocation task, but the data is a distance matrix in a plane. There is no map or external lookup involved.

## Defense

- **Do not publish raw distance matrices of private data.** A distance matrix is enough to reconstruct the layout of the points, up to a rigid motion. If the points are sensitive, the distances are too.
- **Do not treat MDS output as final without a check.** Its signs and reflections are arbitrary. Check the reconstruction error before drawing conclusions from the layout.

## Lessons

- A distance matrix of rank 2 is a plane. Check the eigenvalues before running anything more complex.
- MDS signs are arbitrary. A mirrored or upside-down result is normal and is not a sign that the method is wrong.
- When a visual read is ambiguous, the flipped and unflipped renders are a cheap check, and more reliable than template matching on small glyph sets.
