---
title: Saddle-to-saddle dynamics in deep linear MLPs vs linear ResNets
date: 2026-12-16
status: done   # dead end / promising / confusing / done
thread: saddle-to-saddle
ai: mostly
---

## Question
Do ResNets show saddle-to-saddle (one-mode-at-a-time) learning from small init, and how does depth change it? Baseline: a deep linear MLP student–teacher setup.

## Setup
A linear student learns a rank-4 linear teacher with singular values $s = (4, 2, 1, 0.5)$, starting from small init scale $\varepsilon$, with full-batch GD on the exact population loss. I compare three students: a deep linear MLP $W_L \cdots W_1$, a linear ResNet $\prod_l (I + U_l V_l)$, and a control $I + \sum_l U_l V_l$ (the ResNet's first-order expansion, with no composition).

## Result
![Plateau length vs init scale: power law for deep MLPs, log for ResNets (MLP ε = end-to-end gain, ResNet ε = per-branch gain).](mlp_vs_resnet.png)

- **Deep MLPs:** modes are learned strictly one at a time for $L \ge 2$, and plateaus grow like a power law, $\varepsilon^{-(L-2)/L}$.
- **ResNets:** also one mode at a time, but plateaus grow only like $\ln(1/\varepsilon)$ at every depth, and depth shortens them by about $\tfrac12 \ln L$.
- **The twist:** when the teacher's left and right singular vectors differ, only the first step stays sharp. Later modes are seeded early and stay smeared, even at $\varepsilon = 10^{-15}$. Why: once the first mode is learned, composing the blocks gives each later mode a head start proportional to the overlap $u_k \cdot v_1$, which is exactly zero for a symmetric teacher ($u_k = v_k$) but about $1/\sqrt{d}$ for a random one.

![Loss vs rescaled time 2t/ln(1/ε), ε = 1e-3 … 1e-15; rows = random / symmetric teacher, columns = product L = 4, product L = 16, control L = 16.](rescaled_staircases.png)

## Takeaway
- Deep MLPs: depth raises the saddle order, so plateaus scale like $\varepsilon^{-(L-2)/L}$. Init should be set by the end-to-end scale $\varepsilon$ (per-layer gain $\varepsilon^{1/L}$).
- ResNets: the skip caps the initial saddle at order 2 at every depth. Plateaus scale like $\ln(1/\varepsilon)$ and depth only shifts them by $-\tfrac12 \ln L$, so no depth-dependent init rescaling is needed.
- Composition breaks the later saddles when the teacher's left and right singular vectors differ. The block's skip forces input and output into the same basis, so cross terms seed later modes at an $\varepsilon$-independent level. That gives smeared steps that small $\varepsilon$ doesn't fix.

## Next
- Sweep teacher alignment between symmetric and random, and check that the seed size tracks the overlap $(u_k \cdot v_1)(v_k \cdot u_1)$.
- Nonlinear residual branches with a target that needs composition: does depth create new, later saddles?
- Explain why Gaussian init escapes as fast as aligned init in the deep MLP.

<details> Full details: setup, all plots, numbers, and how to rerun
### Setup
- Model:
  - MLP: deep linear W_L⋯W_1, d = 16, hidden width 32, L ∈ {1, 2, 3, 4, 6, 8}.
  - ResNet: P = ∏_l (I + α U_l V_l), U_l ∈ R^{16×32}, V_l ∈ R^{32×16}, L ∈ {1, 2, 4, 8, 16, 32}, α = 1.
  - Control: I + α Σ_l U_l V_l (the ResNet's first-order expansion, with the same params and init and no composition).
  - No nonlinearities, no normalization.
- Task / data:
  - Linear teacher, rank 4, s = (4, 2, 1, 0.5), random orthogonal bases (teacher seed 0).
  - MLP target T = Σ s_k u_k v_kᵀ. ResNet target T = I + Σ s_k u_k v_kᵀ (modes of T − I are learned).
  - Whitened Gaussian inputs, so the exact population loss ½‖P − T‖_F² is used; no samples.
  - Variant: symmetric teacher (u_k = v_k), same s.
- Init / optimizer / lr / steps:
  - Full-batch GD; time reported as t = step × lr.
  - Escape time t_k = first time σ_k(P) (ResNet: σ_k(P − I)) crosses s_k/2.
  - MLP init:
    - "gaussian": W_l ~ N(0, a²/fan_in), with a = ε^{1/L}, so the end-to-end gain is ε.
    - "aligned": balanced and teacher-aligned, P(0) = ε U Vᵀ; used for validation against the exact mode ODE du/dt = L(s − u)u^{2−2/L}.
  - MLP: ε ∈ {1e-1, 3e-2, 1e-2, 3e-3, 1e-3}; 3 seeds (gaussian), 1 seed (aligned).
  - MLP lr = 0.2 / (L · s_max^{2−2/L}): 0.2, 0.025, 0.0105, 0.00625, 0.00331, 0.00221 for L = 1, 2, 3, 4, 6, 8.
  - MLP steps (gaussian): 110 / 1.7k / 11k / 34k / 120k / 237k. MLP steps (aligned): 110 / 1.5k / 7.6k / 18k / 51k / 90k.
  - ResNet init: U, V ~ N(0, b²/fan_in) with b = √(ε/α), so each branch has gain ε.
  - ResNet sweep: ε ∈ {1e-1, …, 1e-6} (6 values, 3 seeds), lr = 0.0125, 4224 steps.
  - Small-ε ResNet sweep: ε ∈ {1e-3, 1e-6, 1e-9, 1e-12, 1e-15}, L ∈ {1, 4, 16}, 2 seeds, lr = 0.0125, 8369 steps, random and symmetric teacher.
  - float64, CPU.
- Code: `common.py`, `exp1_deep_linear.py`, `exp2_resnet.py`, `fig_losses.py`, `fig_rescaled.py` @ commit TODO: repo path + commit hash (code was not under git)
  - `python exp1_deep_linear.py --out results`
  - `python exp2_resnet.py --out results`
  - `python exp2_resnet.py --out results_tiny --eps 1e-3 1e-6 1e-9 1e-12 1e-15 --depths 1 4 16 --seeds 2 --show-eps 1e-9 --mlp-results none`
  - The same small-ε command with `--teacher sym --out results_tiny_sym`.
  - `python fig_losses.py`
  - `python fig_losses.py --eps 1e-6 --name fig4b_loss_staircases_eps1e-6.png`
  - `python fig_rescaled.py`

### Result

#### 1. Deep linear MLP (baseline)
- **Code check.** With aligned init, GD matches the exact mode ODE at every depth.

![Aligned init: singular values of P under GD (solid) vs exact mode ODE (dashed), ε = 1e-3.](mlp_validation.png)

- **Staircases.**
  - L = 1 has no plateaus.
  - L ≥ 2: modes are learned strictly in order, and the loss sits at the saddle levels ½Σ_{j>k} s_j².
  - The steps sharpen with depth, and the gradient norm dips on each plateau.

![Gaussian init, ε = 1e-3: loss with saddle levels (left) and gradient norm (right), all depths.](mlp_loss_gnorm.png)
![Gaussian init, ε = 1e-3: singular values of P vs time per depth; one mode at a time.](mlp_svals.png)

- **Plateau scaling.** Fitted slope of d log(s_k t_k) / d log ε:

  | L | GD aligned | GD gaussian | exact ODE | asymptotic |
  |---|---|---|---|---|
  | 2 | −0.23 | −0.21 | −0.22 | −0.22 (log) |
  | 3 | −0.43 | −0.42 | −0.43 | −0.33 |
  | 4 | −0.55 | −0.55 | −0.56 | −0.50 |
  | 6 | −0.70 | −0.67 | −0.70 | −0.67 |
  | 8 | −0.77 | −0.74 | −0.77 | −0.75 |

  The asymptotic column is −(L−2)/L as ε → 0. At ε ≥ 1e-3 the exact ODE fits better than the asymptotic exponent.
- **Unexplained.** Gaussian init escapes about as fast as aligned init at the same ε, even though its random overlap with each mode should be about ε/√d.

![Escape time × s_k vs ε per depth; aligned (with exact ODE, dashed) and gaussian init.](mlp_escape_scaling.png)

#### 2. Linear ResNet, ε ∈ [1e-6, 1e-1]
- **First-order picture.** ∂L/∂U_l = G_l V_lᵀ, so U = V = 0 is an order-2 saddle at every depth. To first order, the L branches form one two-layer net of width 32L.
- **α is a time rescaling.** At fixed per-branch gain ε, I + αUV = I + U′V′ with U′ = √α U, so only α = 1 was run.
- **Staircases.** Singular values of P − I rise one mode at a time at all L ≤ 32. They match the control closely.

<!-- restore when the file exists: ![Singular values of P − I vs time, α = 1, ε = 1e-3. Top: product ResNet; bottom: first-order control.](resnet_svals.png) -->

- **Log scaling.**
  - τ = s_k t_k grows like 0.46–0.51 · ln(1/ε) at every depth. The control gives 0.49–0.52, and the order-2 prediction is 0.5.
  - Depth shortens plateaus by about ½ ln L, because the initial overlap grows like Lε.
  - At ε = 1e-3, τ (product/control) is 3.82/3.82 at L = 1 and 2.02/2.02 at L = 32.

![Escape times vs ε (left) and vs depth (right); solid = product, dotted = control, dashed = ½ ln(1/ε) and −½ ln L.](resnet_escape_scaling.png)
![Plateau length vs init scale: power law for deep MLPs, log for ResNets (MLP ε = end-to-end gain, ResNet ε = per-branch gain).](mlp_vs_resnet.png)

- **Loss curves at ε = 1e-3 show shoulders, not steps.** This holds for the L = 2 MLP as well. At ε = 1e-6 the ResNet steps are clean.
- **Slow final convergence.** The product ResNet at L ≥ 2 converges slowly below loss ≈ 1e-2; the control converges fast.

![Loss vs time, ε = 1e-3: deep MLP, product ResNet, first-order control; dashed = saddle levels.](loss_staircases.png)
![Same as above, with the ResNet panels at ε = 1e-6 (MLP at ε = 1e-3).](loss_staircases_eps1e-6.png)

#### 3. Linear ResNet, ε down to 1e-15, random vs symmetric teacher
- **Prediction for an order-2 chain.** Plotted against τ = 2t/ln(1/ε), the loss should sharpen to steps at τ = 1/s_k as ε → 0.
- **Control (either teacher):** sharp staircase. Slope of τ vs ln(1/ε) = 0.506 at L = 1, 4, 16.
- **Product ResNet, symmetric teacher:** sharp staircase at L = 4 and 16. Slope = 0.506.
- **Product ResNet, random teacher:** only the first step sharpens.
  - Modes 2–4 escape earlier than 1/s_k, stay smeared, and drift toward the first step as ε → 0. There is a slow tail at the end.
  - Mean slope: 0.31 (L = 4) and 0.32 (L = 16).
  - L = 4, ε = 1e-15: mode 4 has s_k t_k ≈ 7.0 (product) vs ≈ 16.4 (control), mean of 2 seeds.
- **Mechanism (derived schematically, partly tested).**
  - With A_l ≈ α_l u₁v₁ᵀ, the product's gradient (I + A₂)ᵀ E V₁ᵀ contains α₂ √α₁ (s₁ − m₁) v₁.
  - Projected onto mode k, this gives da_k/dt = s_k b_k + (u_k·v₁) α₂ √α₁ (s₁ − m₁): a source term that doesn't depend on ε.
  - So later modes start from a seed δ_k ~ (u_k·v₁)² ~ 1/d instead of ε.
  - The source vanishes for u_k = v_k and for L = 1.
  - Predicted slope for mode 2: s₂/(2s₁) = 0.25. Measured (L = 4, ε = 1e-9 to 1e-15): 0.26. Mode 1: 0.51.

![Loss vs rescaled time 2t/ln(1/ε), ε = 1e-3 … 1e-15; rows = random / symmetric teacher, columns = product L = 4, product L = 16, control L = 16.](rescaled_staircases.png)
</details>

<!--
TODOs
1. Code: where the code will live (repo/path) and the commit hash; the code was run from a scratch folder, not a git repo.
-->
