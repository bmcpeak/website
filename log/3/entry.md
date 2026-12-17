---
title: Does minibatch noise help grokking? Grokking time vs. batch size
date: 2026-12-17
status: done
thread: grokking
ai: mostly
---

## The question

One hypothesis: minibatch noise acts like diffusion, letting the model random-walk along iso-loss directions in weight space, and this might help it find the generalizing solution in grokking. If so, grokking should depend on batch size, and the delay between memorizing and generalizing should shrink as the noise grows.

## What we did

Multiplication mod 113 (inputs 1–112), 40% of pairs for training, a one-layer transformer (d_model 128, 4 heads, MLP width 512, no LayerNorm), AdamW (lr 1e-3, weight decay 1). The learning rate is fixed across batch sizes, so batch size changes only the variance of the gradient noise, and time is counted in optimizer steps. We ran 10 batch sizes from 8 to full batch (5,017) over 18 seeds. Within a seed, every batch size shares the same split and initialization. Memorization is train accuracy ≥ 99%, grokking is validation accuracy ≥ 99%, and runs are capped at 30k steps.

## What we saw

![Steps to memorize and to grok vs. batch size, 18 seeds](grok-vs-batch-size.png)

There are three regimes:

- **Batch ≤ 32:** no seed fits the training set within 30k steps. At 64, half the seeds don't.
- **128–512:** train and validation accuracy cross 99% almost together (median gap 150–250 steps). Time to generalize is shortest here: a median of 1,600 steps at 512.
- **≥ 1024:** classic grokking. At full batch the model memorizes in about 250 steps and generalizes at a median of 2,825, with a large spread across seeds (interquartile range 1,400–3,900).

![Share of the time to generalize spent already memorized, by batch size](grokking-delay-vs-batch-size.png)

## What we learned

Noise isn't needed for grokking, since it happens at full batch. The data also doesn't look like noise helping the model escape a memorized solution. At medium batch sizes, noise prevents memorization, so there's no memorized phase to diffuse out of. At 1024 the delay is shorter than at full batch, but mostly because memorization slows down (1,200 vs. 250 steps), not because generalization speeds up (2,175 vs. 2,825).

One caveat: under Adam, noise inflates the second-moment estimate and shrinks the effective step, so "more noise" and "smaller steps" are confounded here.

## Open threads

- If the dip is set by a noise temperature, the best batch size should move with the learning rate, roughly as lr² under Adam's square-root scaling rule. Rerun at lr 5e-4 and 2e-3.
- Remove the Adam confound: full batch with injected Gaussian noise of matched size.
- Compare weight-decay sensitivity at batch 256 and at full batch.
- In the 128–512 runs, do train and validation accuracy rise together, or is this compressed grokking? The saved training curves haven't been checked.
- Is the full-batch spread purely split and initialization, or is it partly floating-point nondeterminism amplified by loss spikes? Same-seed reruns haven't been done.

<!--
**TODOs**

1. Training curves for the 128–512 runs: simultaneous rise, or compressed grokking?
2. Same-seed full-batch reruns to check determinism.
-->
