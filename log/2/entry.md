---
title: Can task structure alone produce staged learning? Modular arithmetic beyond small init
date: 2026-12-16
status: promising
thread: saddle-to-saddle
ai: mostly
---

## The question
At small init, networks often learn in stages: plateaus near saddles, each ended by a sharp drop as a new feature is learned. That timescale separation comes from expanding around a tiny init. We wanted a task where it comes from the task itself, so staging would survive at ordinary or large init.

## What we did
- **First idea:** mix a+b mod p and a·b mod p in one training set (an op token picks which), hoping addition is learned first.
- **Second idea:** mix sums of different length mod 23, (a+b) vs (c+d+e); unused input slots get random numbers. Fresh samples every step, so nothing can be memorized.
- **Model:** one-hidden-layer ReLU MLP on learned embeddings, no biases, plain SGD, no weight decay. The knob is a multiplier on every initial weight.

Code and raw run data: [download (zip)](modarith_code.zip). It includes the training script, the figure script, and the JSON logs for every run shown here.

## What we saw
+ vs × gives no staging. With one prime, both are learned in lockstep. With many primes, a+b pulls ahead, but a·b tracks a random lookup table almost exactly: it's memorized, not learned as an algorithm.

![+ vs ×: lockstep with one prime, and a·b indistinguishable from a random table across 14 primes](modarith-plus-vs-times.png)

The arity task stages cleanly. At init ×1, a+b leaves chance around step 200; c+d+e sits at chance until about step 1,500, then drops sharply. ×0.3 looks the same, shifted later. At ×2, a+b still comes first, but c+d+e hovers just above chance rather than on a flat plateau.

![(a+b) vs (c+d+e) mod 23 at three init scales: two plateaus at ×0.3 and ×1, less clean at ×2](modarith-arity-plateaus.png)

## What we learned
- With learned embeddings and one prime, × is just + relabeled (via the discrete log), so nothing favors learning either first. Random p breaks the symmetry the wrong way: × shares no structure across primes, so it's memorized. + vs × is out.
- The number of inputs that must be combined is a difficulty no relabeling removes: any two of c, d, e say nothing about c+d+e. This is the modular analogue of a higher leap / information exponent, and it stages at standard init.
- Whether plateaus stay saddles at large init is open. In a related run, (a+b) vs (a+b+c), the Hessian had a negative eigenvalue on the plateau. But the fully lazy limit has no saddles at all, and ×2 may be heading there. All runs are single-seed; the ×2 learning rate wasn't tuned.

## Open threads
- Init sweep from 0.1 to 3 over several seeds, with Hessian checks: does plateau length stop depending on init while the plateau stays a saddle?
- Arity 4 and 5: how plateau length scales with arity and p.

<!--
TODOs
- `TODO:` if you've run `run_sweep.sh` since, its results should replace the ×2 caveat above.
-->
