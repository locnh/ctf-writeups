---
title: ai-ml/like-a-glove
platform: HTB
event: challenge
category: ai-ml
tags: [word-embeddings, glove, word-analogy, nlp, python]
status: solved
difficulty: 2
---

# ai-ml/like-a-glove

**Flag:** `htb{h4rm0n1ou5_REDACTED}`

**Difficulty:** 🌶️🌶️ (2/5)

**Solve script:** `artifacts/solve.py`, run as `python3 solve.py` from `artifacts/`. It reads `chal.txt` and downloads the model (~110 MB) to `~/.cache/glove-twitter-25` on first run.

## Summary

The challenge ships one file, `chal.txt`, with 84 lines of the form `Like A is to B, C is to ?`. The scenario names the embedding model, `glove-twitter-25`, and says the flag is ASCII and starts with `htb{`.

Each line is a word analogy. The answer `D` completes `A : B :: C : D` in the model's vector space. The right operation is to build the target `V(B) - V(A) + V(C)` from the raw (unnormalized) vectors and take the vocabulary word whose unit vector has the highest cosine similarity to it. The answer for each line is the first candidate whose NFKC form is pure ASCII. The answers concatenate into a leetspeak sentence:

`harmonious hymn of high dimensional sublime symphony of numerical nuance in tremendous tapestry of textual transformation`

## Attack chain

1. Read `chal.txt` and split each line into `A`, `B`, `C`.
2. Look up the three vectors in glove-twitter-25.
3. Build the raw target `T = V(B) - V(A) + V(C)`.
4. Rank the vocabulary by cosine similarity to `T` (unit vocabulary vectors dotted with the raw `T`), excluding `A`, `B`, `C`.
5. Take the first answer that is pure ASCII after NFKC. Fullwidth digits and punctuation become ASCII this way; Japanese and Arabic answers are skipped.
6. Concatenate the answers. The first two are `htb` and `{`, which confirms the method, and the last is `}`.

## Code analysis

None (no source provided). The archive contains only `chal.txt`; there is no server or contract code.

The data is the interesting part. Every line is an analogy prompt, and the answers are the model's nearest neighbours to the analogy target. The scenario's warning that "the kinds of meaning that a model uses may not match ours" means the answers look odd to a human but are what the vectors give.

## Steps

1. Download `glove-twitter-25` (the `gensim-data` release is the standard copy).
2. For each line in `chal.txt`, compute `T = V(B) - V(A) + V(C)`.
3. Score each vocabulary word by `cos(unit(word), T)`, excluding the three inputs.
4. Pick the first score-ordered answer whose `NFKC` form is ASCII.
5. Join the answers.

`artifacts/solve.py` runs steps 1 to 5 with numpy, so it does not need gensim.

## Sample output

Output of the documented solve command, with the flag masked. Paste the real output from running it; do not write it by hand.

```
$ python3 solve.py
htb{h4rm0n1ou5_REDACTED}
```

## Problems hit

- **gensim did not install.** It failed to build wheels on the available Python versions (3.14 and 3.15). Loading the vectors from the text file with numpy gives the same result, so the solver uses numpy only.
- **Cosine on the normalized target gave noise.** gensim's `most_similar` normalizes the target vector. That produced `htb{eme10dara0n1ou(****mrn_...`, which is not a flag. Dotting the unit vocabulary vectors against the *raw* target produced `htb{h4rm0n1ou5_REDACTED...`, which is coherent. The exact normalization matters.
- **Some top answers are not ASCII.** Fullwidth digits (`１０`, `４`), Japanese words and Arabic words appear near the top. NFKC turns the fullwidth forms into ASCII; the rest are skipped by taking the first ASCII candidate.
- **Near-ties at the end.** The last line's top answer is `hugs` by a small margin over `}`. The flag structure (it must close) plus the coherence of the sentence confirm `}` is the intended answer. The final check is whether the joined answers read as a sentence.

## Defense

- **Treat embeddings as public.** A published embedding model can be used to invert or recover whatever was encoded with it. Encoding a secret as an analogy is not protection.
- **Pin the exact preprocessing.** The answer depends on normalization (raw versus unit target), NFKC, and the candidate filter. A reference implementation must document and pin all of them, or two solvers get different strings.
- **Do not ship secrets in a downloadable artifact.** Here the secret is the flag itself, recovered entirely offline from `chal.txt`.

## Lessons

- Read the scenario for parameters: model name, flag alphabet, and prefix. They decide the method and the filtering.
- The analogy target must use the same normalization as the reference. A unit-normalized target and a raw target rank differently.
- Near-ties are resolved by global structure. When a single answer is ambiguous, the surrounding sentence is the check.
- Fullwidth and compatibility characters are a common trap in NLP challenges. NFKC plus an ASCII filter handles them.
