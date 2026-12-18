---
title: BPS instantons and saddle-to-saddle dynamics
date: 2026-12-18
status: done
thread: saddle-to-saddle
ai: none
---

## Idea

In certain regimes, networks learn by what is called *saddle-to-saddle* dynamics. In this scenario, training proceeds by long plateaus near a critical point of the loss, punctuated by relatively rapid transitions to a new saddle and a corresponding sharp loss drop. This is reminiscent of instantons in quantum mechanics, which are classical solutions of the Euclidean action connecting distinct vacua. It turns out this can be made precise, as we shall discuss below.

![A gradient-flow trajectory from one saddle of the loss to another.](trajectory.jpg)

The idea is the following: we consider a classical theory with action

$$
S = \int dt \left[\frac{1}{2} \dot \theta^2 + \frac{1}{2} | \nabla L |^2 \right] \, ,
$$

where $L$ is the loss. Now, the regular equations are second order:

$$
\ddot \theta_i = \partial_i \partial_j L \, \partial_j L \, .
$$

But now let's use the Bogomolnyi trick:

$$
\begin{aligned}
S &= \int dt \left[\frac{1}{2} |\dot \theta + \nabla L |^2 - \dot \theta \cdot \nabla L \right] \\
&= \int dt \left[\frac{1}{2} |\dot \theta + \nabla L |^2 - \frac{d L}{d t} \right] \, .
\end{aligned}
$$

If the trajectory connects point $\theta_A$ to $\theta_B$, then this is

$$
S = L_A - L_B + \frac{1}{2} \int dt \, |\dot \theta + \nabla L |^2 \, .
$$

Since the integral is a square, we have an inequality

$$
S \geq L_A - L_B \, ,
$$

with equality when $\dot \theta = - \nabla L$, which is just gradient flow!

Consider solutions that go to critical points as $t \to \pm \infty$. Solutions saturating this bound are called BPS instantons. They satisfy first-order equations because of SUSY: the action we started with is (the bosonic part of) a SUSY QM theory.

*Aside:* more generally, instantons are finite-action solutions of the Euclidean theory which connect two vacua, and not necessarily the same as the BPS solutions. In physics, instantons give classical contributions to the Euclidean path integral, which can be analytically continued to Lorentzian signature to find tunnelling rates. This will not be relevant here though.

## The role of fermions

Consider the full action of SUSY QM, including fermions:

$$
S = \int dt \left[\frac{1}{2} \dot \theta^2 + \frac{1}{2} | \nabla L |^2 + \bar \psi_i \left( \delta_{ij} \frac{d}{dt} + H_{ij} \right) \psi_j \right] \, ,
$$

where $H$ is the Hessian. Then the fermion EOM are

$$
\dot \psi_i = - H(\theta)_{ij} \psi_j \, .
$$

Now consider a network trained at a slightly different initialization, $\theta' = \theta + \delta \theta$. Then the gradient flow equations of the two networks are

$$
\begin{aligned}
\dot \theta &= - \nabla L(\theta) \, ,\\
\dot \theta + \delta \dot \theta &= - \nabla L(\theta + \delta \theta) \, .
\end{aligned}
$$

Subtracting these, we get

$$
\delta \dot \theta = - H(\theta) \, \delta \theta \, .
$$

So we find that the fermionic EOM are the same as the equations governing a small perturbation to the network!

### Fermions in training

Let's go a little further to see why we might be interested in anticommuting variables. Suppose I have two different perturbations, $u$ and $v$, to my initial $\theta$. Both are small. I want to understand how the different directions change. A simple way to do this is to look at what happens to the oriented area spanned by the two directions,

$$
A_{ij} = u_i v_j - u_j v_i \, .
$$

In 2d only $A_{12} = -A_{21}$ are non-zero and given by

$$
A_{12} = \det \begin{pmatrix} u_1 & v_1 \\ u_2 & v_2 \end{pmatrix} .
$$

More generally, $A$ is a wedge product $A = u \wedge v$. The equations of motion work out to

$$
\dot A_{ij} = -H_{ik} A_{kj} - H_{jk} A_{ik} \, .
$$

The same story can be worked out for oriented 3-volumes, 4-volumes, etc. For instance, if we take

$$
\Omega = u \wedge v \wedge w
$$

then we get

$$
\dot \Omega_{ijk} = - H_{il} \Omega_{ljk} - H_{jl} \Omega_{ilk} - H_{kl} \Omega_{ijl} \, .
$$

**Fermions.** Now the idea is that the matrix $A$ obeys the same EOM as the product $\psi_i \psi_j$. And both are antisymmetric. We can make the identification explicit using Grassmann constants $\alpha$ and $\beta$,

$$
\psi_i = \alpha u_i + \beta v_i \, .
$$

As a result, we find

$$
\psi_i \psi_j = \alpha \beta (u_i v_j - u_j v_i) = \alpha \beta A_{ij} \, .
$$

![Two small perturbations $u$ and $v$, and the area they span, carried along the trajectory.](tangent-vectors.jpg)

### What happens near a saddle?

Consider what happens near a *non-degenerate* critical point. Choose coordinates where

$$
H = \text{diag}(\lambda_1, \ldots, \lambda_N) \, .
$$

Then near this point, the fermion EOMs are trivial:

$$
\dot \psi_i = - \lambda_i \psi_i \quad \implies \quad \psi_i(t) \simeq e^{-\lambda_i t} \psi_i(0) \, .
$$

So we have that stable directions correspond to positive eigenvalues, and unstable ones to negative eigenvalues. The number of negative eigenvalues at the critical point is the Morse index.

One interpretation of the Morse index is in terms of the fastest growing product. The products of fermions grow like

$$
\psi_1 \cdots \psi_n (t) = e^{-(\lambda_1 + \cdots + \lambda_n)t} \, \psi_1 \cdots \psi_n (0) \, .
$$

All of the modes with negative eigenvalues are growing in time. Anti-commutativity means that we can't take any fermion more than once. The product that grows fastest in time is the product of every mode with negative eigenvalue. The order (or fermion number) of this product is the Morse index.

### Zero modes

There's a nice connection between the discussions on instantons and the one on fermions. Suppose that we have a family of instanton solutions parameterized by a number $a$,

$$
\dot \theta(t, a) = - \nabla L(\theta(t, a)) \, .
$$

If we differentiate with respect to $a$ we find

$$
\left( \frac{d}{dt} + H \right) \frac{ \partial \theta}{\partial a} = 0 \, .
$$

This is the fermion equation of motion! This means that every collective coordinate (a parameter characterizing the space of instanton solutions) gives rise to a fermion zero mode. This makes sense in light of the fact that we identified fermions as small perturbations to the location in weight space $\theta$.

An example of a zero mode which is universal is time translation. If we start with an instanton solution $\theta(t)$, then $\theta(t - t_0)$ will always be a solution. Start with $\theta(t, t_0) = \theta(t - t_0)$ and differentiate with respect to $t_0$. We find

$$
\delta \theta \propto \dot \theta \, .
$$

![Shifting training by $\delta t$: the loss curves $L(t)$ and $L(t - \delta t)$, and their difference.](time-shift.jpg)

The interpretation, in terms of training dynamics, is that if we perturb the network a bit *in the direction of the gradient* then it won't change anything about what it learns: it will just learn everything with a slight time shift.
