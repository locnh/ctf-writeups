---
title: ai-ml/lost-in-hyperspace
platform: HTB
event: challenge
category: ai-ml
tags: [embeddings, pca, mds, distance-matrix, hamiltonian-path, numpy]
status: solved
difficulty: 3
---

# ai-ml/lost-in-hyperspace

**Flag:** `HTB{L0ST_REDACTED}`

**Difficulty:** 🌶️🌶️🌶️ (3/5)

**Solve script:** `artifacts/solve.py`, run as `python3 solve.py <token_embeddings.npz>`. It needs only numpy. The challenge archive has no endpoint, so the solve is fully offline.

## Summary

The archive holds one file, `src/token_embeddings.npz`, with two arrays:

- `tokens`: 110 symbols, 41 of them distinct (letters, digits, and `{ } _ ! # -`).
- `embeddings`: a 110 × 512 float64 matrix, one 512-d vector per symbol position.

The scenario says the cube is the shadow of a tesseract. That points at projection: a flat 2-D view of a higher-dimensional object loses information, so the view that looks natural is the wrong one. Projecting onto the top principal components and sorting by angle gives no readable text. Subtracting each token's mean vector also gives nothing.

What works is to treat the 110 vectors as points in 512-d space and read the sequence from distances instead of projections. Consecutive flag symbols are closer to each other than random pairs. A nearest-neighbour tour from every start, improved with 2-opt, recovers an ordering whose reversal ends in `HTB{L0ST_REDACTED}`.

## Attack chain

1. Load `tokens` and `embeddings`. Print the token string and check its shape and dtype.
2. Center the embeddings and take the SVD. The first two singular values dominate (about 75 and 69). The rest are near 6. Most of the variance lies on a plane, so the 3-D or 512-d geometry is the place to look for structure a 2-D plot hides.
3. Try the 2-D PCA angle sort and the per-token mean subtraction. Neither gives readable text, so the sequence is not encoded by angle around the main plane.
4. Build the full pairwise Euclidean distance matrix in 512-d. The mean consecutive distance along the recovered path is about 6.6, against a mean pairwise distance of about 14.3. The path is a real structure, not a random shuffle.
5. Run a nearest-neighbour tour from every start, keep the shortest, then improve it with 2-opt until no swap shortens it.
6. Read the path as text in both directions. The forward reading has no `HTB{`. The reversed reading has `HTB{L0ST_REDACTED}` as its last symbols, after a run of decoy symbols.

## Steps

1. Look at the raw data: `tokens` as a string, `n = 110`, `dim = 512`, and the number of distinct tokens.
2. Check the SVD of the centered embeddings. Confirm that the top two directions dominate.
3. Run the projection and token-identity checks. Record that they fail, so the path step is the justification.
4. Compute the 110 × 110 distance matrix in 512-d.
5. Find the path with nearest-neighbour from every start plus 2-opt. Keep the shortest result.
6. Reverse the path text and match `HTB\{[^}]*\}`. This prints the flag.

`artifacts/solve.py` runs steps 4 to 6 in one pass, with numpy only. It takes the `.npz` path as its one argument and loads it with `allow_pickle=False`.

## Sample output

Output of the documented solve command, with the flag masked. Paste the real output from running it; do not write it by hand.

```
$ python3 solve.py token_embeddings.npz
HTB{L0ST_REDACTED}
```

## Problems hit

- **The ordering is not the first thing to try.** The PCA angle sort and the per-token mean subtraction both looked promising because the scenario talks about projection. Neither gave readable text. The tour over the full distance matrix worked where the projections did not.
- **Only the reversed reading is the flag.** The recovered path reads forward as decoy symbols followed by the flag reversed. The solver checks both directions. Checking only the forward direction misses the answer.
- **Shell access to the archive was blocked at first.** Running analysis on the `.npz` from the working directory needed a permission rule. Scratch scripts under the private challenge directory were then allowed.
- **No server to confirm against.** The challenge has no endpoint, so the flag was not submitted. Confidence rests on the `HTB{...}` format and the readable leetspeak phrase. The recovered path also contains decoy symbols before the flag, so the flag is the tail of the path, not all of it.

## Defense

- **Dimensionality reduction is not a secrecy boundary.** A 2-D or PCA view of the data can hide a sequence, but the full distance matrix still exposes its local structure. Hiding data in a projection does not hide it from a distance-based attack.
- **Do not publish raw embeddings of secret-bearing data.** The whole flag is recoverable from the file alone. Neighbour relations in the vectors give the order away.
- **Check more than one metric.** The same data read by the wrong metric (angle, or per-class mean) gives noise. Read by consecutive-neighbour distance, it gives the sequence.

## Lessons

- A "shadow" or projection hint is a warning about the view, not a recipe. When the 2-D view is noise, use the full-dimensional distances.
- A good path has consecutive distances well below the mean pairwise distance. Use that gap to check that the ordering is real before reading text from it.
- Check both directions of a recovered sequence. The answer can be stored reversed.
- Treat a recovered flag as provisional when no server is available. The format and the readable phrase are the only checks.
