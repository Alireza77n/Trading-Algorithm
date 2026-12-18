# Order fills, probability calibration and quote optimization

[MM_algo1v2](../../mm_algo1v2.py) assigns a probability to each candidate and **chooses prices**. Actual executions require a matching rule or exchange reports. The historical replay and its calibration were performed separately. The distinction matters because a price forecast, a simulated fill and a confirmed execution answer different questions.

| Question | Quantity | Where it is determined |
|---|---|---|
| Did any units execute? | Binary label Y | Execution records or an explicit replay rule |
| How many units executed? | Filled quantity F | Allocation of available volume |
| How probable is a fill before quoting? | Conditional probability p | `FillModel.probability` and `Algo1Strategy.fill_probability` |
| How fast does that probability decay? | Intensity λ and distance decay κ | Table regression or an external statistical fit |
| Which prices should we submit? | Bid B and ask A | `Algo1Strategy.evaluate`, followed by retention checks |

## Reading order

1. [Define the event and the execution clock](#1-the-event-and-the-execution-clock)
2. [Derive the probability from the arrival process](#2-from-arrivals-to-a-fill-probability)
3. [Read the empirical table and account for queue depth](#3-table-lookup-and-queue-adjustment)
4. [Estimate the two parameters from table probabilities](#4-regression-in-the-repository)
5. [Derive the historical likelihood and its optimizer](#5-likelihood-calibration-in-the-historical-study)
6. [Reconstruct a simulated fill from trades](#6-quantity-allocation-in-the-persistent-order-replay)
7. [Prove the price selection rule](#7-optimization-over-candidate-prices)
8. [Validate the model and its assumptions](#8-validation-and-identification)

## 1. The event and the execution clock

Fix a decision time t, side s, limit P, submitted size Q positive, and horizon τ positive. Condition on the book, inventory and other information available at t. Define the execution policy π to include latency, priority, queue treatment, cancellations, amendments, participation and the handling of partial fills. The policy is part of the definition of a fill.

For the specified order let ΔFⱼ be the units attributed to market event j. Let F(h) be cumulative filled quantity up to elapsed time h. Define the first execution time T relative to the decision, with infinite T if the order never fills. Use a half-open observation window to prevent counting an event in adjacent rounds.

<!-- equation fill-events
\begin{aligned}
F(h)&=\sum_{j:\,t\le t_j<t+h}\Delta F_j,\qquad 0\le F(h)\le Q,\\
T&=\inf\{t_j-t:\Delta F_j>0\},\\
Y_{\rm any}&=\mathbf 1\{F(\tau)>0\}=\mathbf 1\{T<\tau\},\\
Y_{\rm full}&=\mathbf 1\{F(\tau)=Q\},\qquad Z=F(\tau)/Q.
\end{aligned}
-->
![Events](../../figures/equations/fill-events.svg)

Write p for the conditional probability of an **any-fill event** given the decision state and policy. A probability estimated from a price crossing alone targets a different event. The following bounds hold path by path and hence also in conditional expectation.

<!-- equation fill-volume-bounds
\begin{aligned}
Y_{\rm full}\le Z\le Y_{\rm any}
\quad\Longrightarrow\quad
\Pr(Y_{\rm full}=1)\le\mathbb E[Z]\le p .
\end{aligned}
-->
![Volume bounds](../../figures/equations/fill-volume-bounds.svg)

**Proof.** With no execution all three terms vanish. With a partial execution the middle term is strictly between zero and one. At completion all three equal one. This also explains why multiplying Q by an any-fill probability generally overstates expected filled quantity. The exact factorization for positive p is

<!-- equation fill-quantity-mean
\mathbb E[F(\tau)] = p\,\mathbb E[F(\tau)\mid Y_{\rm any}=1].
-->
![Quantity mean](../../figures/equations/fill-quantity-mean.svg)

### The distance convention

In the standalone strategy, c is the inventory-adjusted centre, M the midpoint, χ the skew parameter and x normalized inventory. Candidate distances use the final tick-aligned prices after anchoring and clipping.

<!-- equation fill-centre-distance
c=M[1-\chi(2x-1)],\qquad
d_b=\frac{c-B}{c},\qquad d_a=\frac{A-c}{c}.
-->
![Centre distance](../../figures/equations/fill-centre-distance.svg)

The formula path floors negative distances at zero. The table path receives the original distance and returns the first usable bucket at or below its lower boundary. The separate historical calibration below uses distance from the best same-side price. A change of origin changes the meaning of the fitted coefficients. In particular, the touch-based estimates cannot be substituted into the centre-based model without checking calibration.

## 2. From arrivals to a fill probability

Let the conditional rate of the first qualifying opportunity for a still-live order be ν. For a short interval of length Δ, conditional on survival, suppose the probability of one opportunity is νΔ plus a remainder of smaller order, and the probability of multiple opportunities is of smaller order. The survival function S satisfies

<!-- equation fill-survival
\begin{aligned}
S(h+\Delta)&=S(h)[1-\nu(h)\Delta+o(\Delta)],\\
S'(h)&=-\nu(h)S(h),\qquad S(0)=1,\\
S(\tau)&=\exp\left(-\int_0^\tau \nu(v)\,dv\right).
\end{aligned}
-->
![Survival](../../figures/equations/fill-survival.svg)

**Proof.** Subtract S(h), divide by Δ and take the limit. Integrate the resulting logarithmic derivative. With continuous event times the inclusion of an endpoint has zero probability. The replay uses explicit timestamps and therefore needs the boundary convention in section 1.

For a fixed distance d, assume a time-homogeneous Poisson process with rate ν(d) = λ exp(−κd). The exponential dependence on distance is a modeling assumption. It does not follow from the Poisson law. Put u = λτ and μ = u exp(−κd). The count in the horizon has a Poisson distribution with mean μ. The survival calculation and the count calculation agree.

<!-- equation fill-poisson-probability
\begin{aligned}
\Pr(N_\tau=k\mid d)&=e^{-\mu}\frac{\mu^k}{k!},\\
p(d)&=1-\Pr(N_\tau=0\mid d)\\
&=\boxed{1-\exp[-u\exp(-\kappa d)]}.
\end{aligned}
-->
![Fill probability is one minus the probability of zero qualifying arrivals](../../figures/equations/fill-poisson-probability.svg)

An opportunity represents a fill only if the event definition already includes the applicable matching and volume conditions. This is the assumption behind `formula_probability`. For finite inputs the implementation floors d, κ and u at zero and bounds the result to the unit interval. `fill_lambda_tau` stores u directly. The strategy does not multiply it by an external review interval on each call.

### What the parameters identify

| Quantity | Units | Interpretation |
|---|---|---|
| λ | inverse time | Opportunity rate at the distance origin |
| τ | time | Forecast horizon using the same clock as λ |
| u = λτ | dimensionless | Expected opportunity count at zero distance |
| κ | inverse relative distance | Rate of decay of intensity with distance |

At the origin p(0) = 1 − exp(−u). Moving outward by δ multiplies intensity by exp(−κδ). The half-intensity distance is log(2)/κ when κ is positive. Halving intensity need not halve fill probability. Differentiation for nonnegative distances gives

<!-- equation fill-sensitivity
\begin{aligned}
\partial_d p&=-\kappa\mu e^{-\mu},&
\partial_u p&=e^{-\kappa d}e^{-\mu},\\
\partial_\kappa p&=-d\mu e^{-\mu},&
\partial_d^2p&=\kappa^2\mu e^{-\mu}(1-\mu).
\end{aligned}
-->
![Sensitivity](../../figures/equations/fill-sensitivity.svg)

The curve decreases strictly for positive κ and u. At large distances, p approaches μ to first order. Near saturation the gradient is small, so nearly certain fills provide limited information about changes in log intensity. In particular zero-distance observations carry no direct information about κ.

With a single unknown horizon only the product u is identifiable. The transformation (λ, τ) ↦ (cλ, τ/c) leaves every probability unchanged for any positive c. With a known horizon and unchanged intensity, the exact conversion to a new horizon is

<!-- equation fill-horizon-scaling
p(d,\tau')=1-[1-p(d,\tau)]^{\tau'/\tau}.
-->
![Horizon scaling](../../figures/equations/fill-horizon-scaling.svg)

This identity requires a constant rate and the same event definition throughout. It does not license a rescaling across different queue policies or repricing rules.

## 3. Table lookup and queue adjustment

### Estimating a bucket probability

For n comparable order opportunities and y any-fill labels in a fixed side and distance bucket, a common Bernoulli probability has the following likelihood under conditional independence.

<!-- equation fill-bucket-likelihood
\ell(p)=y\log p+(n-y)\log(1-p),\qquad
\ell'(p)=\frac{y-np}{p(1-p)}.
-->
![Bucket likelihood](../../figures/equations/fill-bucket-likelihood.svg)

For an interior solution, the derivative changes from positive to negative at y/n. The maximum is at zero when y = 0 and at one when y = n. Thus the empirical proportion is the maximum likelihood estimate for this bucket. A bucket with no observations has no such estimate. This derivation is one way to construct the input table. `FillTable.from_document` loads supplied probabilities and counts. It does not reconstruct the labels or impose a smoothing estimator.

### What the code reads

`FillModel.probability` reloads the configured table when its file changes. The default file name is `fill_table_<pair>.json` with a lowercase pair. A table must be enabled and loaded. With a positive maximum age it needs a valid timestamp within that age. A nonpositive maximum age disables the age check. Verify the instrument, policy and horizon when preparing the input. Lookup does not enforce agreement between the stored horizon and the order lifetime.

`FillTable.lookup` first filters the sorted buckets by `fill_table_min_samples` **for the requested side**. It then uses the surviving neighbours. If none survive, the caller uses the formula. A single surviving bucket gives its own probability at all distances. Beyond the usable range, the nearest endpoint is held constant. For distinct bracketing centres,

<!-- equation fill-interpolation
w=\frac{d-d_i}{d_{i+1}-d_i},\qquad
p_{\rm table}(d)=(1-w)p_i+wp_{i+1}.
-->
![Interpolation](../../figures/equations/fill-interpolation.svg)

The interpolant stays in the unit interval because it is a convex combination. It preserves monotonicity only if the retained bucket probabilities are ordered in that direction. There is no global monotonicity constraint on the empirical table.

### Visible volume ahead

For an anchored candidate the code sums displayed units on better levels than its anchor. For a synthetic candidate it sums all inspected levels on that side. The clipping branch can reset this value to zero. Call this proxy V. Let H denote `fill_queue_volume_ref` in the same quantity units. After either probability source, `Algo1Strategy.fill_probability` computes

<!-- equation fill-queue-adjustment
p_{\rm used}=\operatorname{clip}_{[0,1]}(p_{\rm base}g(V)),
\qquad g(V)=
\begin{cases}
\exp(-V/H) & V>0,\ H>0,\\
1 & \text{otherwise}.
\end{cases}
-->
![Queue adjustment](../../figures/equations/fill-queue-adjustment.svg)

This is a multiplicative adjustment to a probability. Thinning a Poisson intensity would instead give 1 − exp(−μg). Concavity of x ↦ 1 − exp(−x) and its value at zero imply

<!-- equation fill-queue-concavity
g(1-e^{-\mu})\le 1-e^{-g\mu},\qquad 0\le g\le1.
-->
![Queue concavity](../../figures/equations/fill-queue-concavity.svg)

H is an input. Neither the table regression nor the historical two-parameter fit estimates H. Applying this additional adjustment to a probability already conditioned on the same queue information can count the queue effect twice. Visible depth alone does not establish exact time priority.

## 4. Regression in the repository

`FillTable.fit_intensity` estimates an intensity curve **from the table**. `FillModel.intensity` exposes the result for a fresh table. This diagnostic is separate from direct table interpolation. Neither method overwrites `fill_kappa` or `fill_lambda_tau`. If the strategy falls back to the formula, it uses the configured values.

### Linearization and normal equations

Assume a positive known table horizon τ. For each eligible bucket-side observation i with an interior probability,

<!-- equation fill-log-intensity
\begin{aligned}
1-p_i&=\exp[-\lambda\tau e^{-\kappa d_i}],\\
z_i&=\log\left(\frac{-\log(1-p_i)}{\tau}\right)
=\log\lambda-\kappa d_i.
\end{aligned}
-->
![Log intensity](../../figures/equations/fill-log-intensity.svg)

Write a = log λ and b = −κ. The method minimizes the sum of squared residuals in transformed probability space. Both bid and ask bucket observations enter the same regression. Counts determine inclusion and do not multiply the weights.

<!-- equation fill-normal-equations
\begin{aligned}
S(a,b)&=\sum_i(z_i-a-bd_i)^2,\\
\partial_a S&=-2\sum_i(z_i-a-bd_i),\\
\partial_b S&=-2\sum_i d_i(z_i-a-bd_i).
\end{aligned}
-->
![Normal equations](../../figures/equations/fill-normal-equations.svg)

The first normal equation sets the intercept to the mean transformed response minus the slope times the mean distance. Substitution in the second gives

<!-- equation fill-ols-solution
\begin{aligned}
S_{dd}&=\sum_i(d_i-\bar d)^2,\quad
S_{dz}=\sum_i(d_i-\bar d)(z_i-\bar z),\\
\widehat b&=S_{dz}/S_{dd},\quad
\widehat a=\bar z-\widehat b\bar d,\\
\widehat\kappa&=-\widehat b,\quad
\widehat\lambda=e^{\widehat a},\quad
\widehat u=\tau e^{\widehat a}.
\end{aligned}
-->
![Least squares estimates of the arrival rate and distance decay](../../figures/equations/fill-ols-solution.svg)

**Uniqueness.** For any nonzero vector v the Hessian quadratic form is twice the sum of squared linear predictions.

<!-- equation fill-ols-uniqueness
v^\top\nabla^2 S\,v=2\sum_i(v_0+v_1d_i)^2.
-->
![Ols uniqueness](../../figures/equations/fill-ols-uniqueness.svg)

Two distinct eligible distances prevent a nonzero affine function from vanishing everywhere. The form is then positive and the stationary point is the unique least-squares minimum.

The routine excludes boundary probabilities and bucket sides below the sample threshold. It returns `None` for a nonpositive horizon, insufficient eligible distances, zero distance variation, or a nonfinite or nonpositive fitted κ. A rejected slope does not trigger a constrained refit. The returned `lambda` is a rate. Multiplying by the target horizon is necessary to obtain the fallback product u.

### Why this fit can differ from a likelihood fit

The transformation becomes sensitive near the probability boundaries. With independent Bernoulli observations within a bucket and an interior true probability, first-order propagation of sampling error gives

<!-- equation fill-transformed-variance
\begin{aligned}
z'(p)&=\frac{1}{(1-p)[-\log(1-p)]},\\
\operatorname{Var}(\widehat z)
&\approx \frac{p}{n(1-p)[-\log(1-p)]^2}.
\end{aligned}
-->
![Transformed variance](../../figures/equations/fill-transformed-variance.svg)

Different bucket sizes and probabilities therefore produce different transformed variances. Unweighted least squares can assign the same influence to bucket sides with very different precision. The external likelihood fit below keeps the counts and includes buckets with zero or all successes.

## 5. Likelihood calibration in the historical study

This section documents the external Mofid replay used in the study. Its calibration scripts and market data are outside this repository. The settings below specify the measurement procedure and distinguish it from the standalone defaults.

### Constructing the response

The study trained separately by symbol on the first ten sessions, with the following twelve sessions reserved for comparison. Each eligible ten-second training round used the available book, generated candidates around the midpoint, kept candidates within the daily band and pooled the bid and ask observations for fitting. The distance origin for this fit was the best price on the candidate's own side.

<!-- equation fill-touch-distance
d_b^{\rm touch}=\max\left(0,\frac{b_0-B}{b_0}\right),
\qquad
d_a^{\rm touch}=\max\left(0,\frac{A-a_0}{a_0}\right).
-->
![Touch distance](../../figures/equations/fill-touch-distance.svg)

Let t be the decision time in seconds. The training tape for a round contained eligible historical trades with times in [t + 2, t + 10) and at least ten units. The delay and minimum size corresponded to the earlier execution assumption. The label was a **strict trade through the price**.

<!-- equation fill-training-labels
\begin{aligned}
Y_b(B)&=\mathbf 1\{\exists j:\ t+2\le t_j<t+10,\ v_j\ge10,\ P_j<B\},\\
Y_a(A)&=\mathbf 1\{\exists j:\ t+2\le t_j<t+10,\ v_j\ge10,\ P_j>A\}.
\end{aligned}
-->
![Training labels](../../figures/equations/fill-training-labels.svg)

An empty qualifying trade set gives zero. A candidate is a hypothetical quote, so multiple candidate labels can depend on the same print. These labels estimate a crossing probability under the earlier rule. They are not confirmed fills, a measure of queue position or a full-quantity target.

The calibration grouped distances by j = round(10⁶d), evaluated the curve at xⱼ = j / 10⁶, and counted nⱼ eligible candidates and yⱼ successes. Grouping by a rounded distance approximates the unrounded model. At the rounded distances, aggregating Bernoulli log losses is exact because observations in a bucket share the same fitted probability.

### Objective and gradient

Let a = log u, with u positive and κ nonnegative. For each occupied bin define

<!-- equation fill-bin-intensity
z_j=a-\kappa x_j,\qquad
\mu_j=\exp(z_j),\qquad p_j=1-\exp(-\mu_j).
-->
![Bin intensity](../../figures/equations/fill-bin-intensity.svg)

The product of Bernoulli probabilities, grouped by distance, leads to the following negative log likelihood up to a parameter-independent constant.

<!-- equation fill-negative-log-likelihood
\begin{aligned}
\mathcal L(a,\kappa)
&=-\sum_j\big[y_j\log p_j+(n_j-y_j)\log(1-p_j)\big]\\
&=\sum_j\big[(n_j-y_j)\mu_j-y_j\log(1-e^{-\mu_j})\big].
\end{aligned}
-->
![Negative log likelihood](../../figures/equations/fill-negative-log-likelihood.svg)

Under conditional independence this is a likelihood. With overlapping candidate labels it is a composite prediction loss. Its minimizer targets marginal probabilities under the training sample weights. The raw candidate count cannot be treated as the number of independent observations for uncertainty estimates.

For one bin, use dμ/dz = μ and the chain rule. Dropping the index gives

<!-- equation fill-likelihood-derivatives
\begin{aligned}
g=\frac{d\mathcal L_j}{dz}
&=(n-y)\mu-y\,\frac{\mu}{e^\mu-1},\\
h=\frac{d^2\mathcal L_j}{dz^2}
&=(n-y)\mu+y\mu\frac{1+(\mu-1)e^\mu}{(e^\mu-1)^2}.
\end{aligned}
-->
![Likelihood derivatives](../../figures/equations/fill-likelihood-derivatives.svg)

With the column vector vⱼ = (1, −xⱼ)ᵀ, the gradient and Hessian are

<!-- equation fill-gradient-hessian
\nabla\mathcal L=\sum_j g_j v_j,\qquad
\nabla^2\mathcal L=\sum_j h_j v_jv_j^\top .
-->
![Gradient hessian](../../figures/equations/fill-gradient-hessian.svg)

### Convexity, existence and boundary conditions

**Proof.** The function b(μ) = 1 + (μ − 1) exp(μ) is zero at zero and has derivative μ exp(μ) positive for μ positive. Thus hⱼ is strictly positive in every occupied bin at finite parameters. For any direction w,

<!-- equation fill-convexity
w^\top\nabla^2\mathcal L\,w=\sum_j h_j(w_0-w_1x_j)^2\ge0.
-->
![Convexity](../../figures/equations/fill-convexity.svg)

Two distinct occupied distances make the form strictly positive for every nonzero w. Hence the ideal, unclipped loss is strictly convex, and any finite minimizer on the convex feasible set is unique. Strict convexity alone does not ensure a finite minimizer. If every bin contains only misses, the loss decreases toward zero as a tends to minus infinity. Separation of successes and misses can also send coefficients toward a boundary at infinity.

For the ideal differentiable objective, first-order optimality under κ ≥ 0 requires

<!-- equation fill-kkt
\partial_a\mathcal L=0,\qquad
\kappa\ge0,\quad\partial_\kappa\mathcal L\ge0,\quad
\kappa\,\partial_\kappa\mathcal L=0.
-->
![First order conditions with nonnegative decay](../../figures/equations/fill-kkt.svg)

These conditions are sufficient by convexity. At positive κ both derivatives vanish. At κ = 0 only nonnegative changes in κ are feasible.

### Search actually used by the external fitter

The fitter used a derivative-free local grid search with shrinking steps. It started at (a, κ) = (−2, 1000) with step widths (1, 1000). Each iteration evaluated the Cartesian product

<!-- equation fill-search-grid
\mathcal N(a,\kappa)=
\{a-\Delta_a,a,a+\Delta_a\}
\times\{\max(0,\kappa-\Delta_\kappa),\kappa,\kappa+\Delta_\kappa\}.
-->
![Search grid](../../figures/equations/fill-search-grid.svg)

It selected the lexicographically smallest triple (loss, a, κ), halved both steps whenever the loss failed to decrease strictly, and stopped when the halved intercept step fell below 10⁻⁸ or the loop reached 120 iterations. The output was κ and exp(a), along with total count, hit count and mean log loss.

The search clipped z to [−650, 5] before exponentiation and evaluated log(1 − exp(−μ)) as `log(-expm1(-μ))` to avoid subtracting nearly equal floating-point numbers. The previous iterate belongs to its own neighbourhood, so the evaluated loss cannot increase in exact arithmetic. Neither this monotonicity nor the stopping tolerance certifies the exact optimum. The convexity proof applies to the **unclipped** loss. Clipping can introduce flat regions. A numerical audit should report active clipping, boundary status and first-order residuals on the intended objective.

### What these parameters predict

The fitted u incorporates the original opportunity window and the earlier print rule. A nominal ten-second decision with a two-second delay exposes a new order to eight seconds of eligible prints. Inferring a rate requires specifying the actual exposure clock. The later persistent replay retained the fitted parameters to compare execution assumptions. Its immediate activation, equality rule and longer possible order life change the event definition. Re-estimation under that policy is necessary before interpreting the earlier fit as calibrated for those fills.

## 6. Quantity allocation in the persistent-order replay

The standalone quote function does not match orders. In the later historical study, the replay processed the recorded trade tape against active simulated orders. It did not draw a Bernoulli random variable using p.

### Clock and eligibility

At a decision time t the persistent replay built the book through the preceding second. It reviewed existing orders, attempted a new pair subject to reservations, then consumed prints in [t, t + 10). New orders were active immediately, including in the decision second. Live limits could continue receiving fills during a missing decision snapshot. Identical timestamps followed the recorded trade ordering.

The standalone probability switches and queue adjustment do not directly decide replay fills. Let Pⱼ be the market print price and vⱼ its quantity. For an active order i with remaining units Lᵢ and limit pᵢ, eligibility requires positive Lᵢ and

<!-- equation fill-print-eligibility
E_{ij}=
\begin{cases}
\mathbf 1\{P_j\le p_i\} & \text{buy},\\
\mathbf 1\{P_j\ge p_i\} & \text{sell}.
\end{cases}
-->
![Print eligibility](../../figures/equations/fill-print-eligibility.svg)

Equality qualifies. The simulated execution price is the order limit. The replay deducts no external queue. It prevents its own active bid and ask from crossing, so the same print cannot simultaneously qualify for opposing active sides.

### Sharing a print without double counting

Let ρ be the participation cap. The tested values were 10%, 50% and 100%. The budget is rounded down to whole units **once per print**. Eligible buys are sorted by higher limit first and sells by lower limit first. Within a price, earlier priority time wins, then lower order identifier. Repricing resets priority.

Write Lₖ for the quantity remaining immediately before the print on the kth eligible order in priority order. With C₀ the initial budget,

<!-- equation fill-allocation
\begin{aligned}
C_0&=\lfloor \rho v_j\rfloor,\\
f_k&=\min(L_k,C_{k-1}),\\
C_k&=C_{k-1}-f_k,\qquad L_k^{\rm after}=L_k-f_k .
\end{aligned}
-->
![Allocation](../../figures/equations/fill-allocation.svg)

**Volume conservation.** Since Cₖ = max(0, Cₖ₋₁ − Lₖ), induction and telescoping give

<!-- equation fill-volume-conservation
\begin{aligned}
C_m&=\max\left(0,C_0-\sum_{k=1}^m L_k\right),\\
\sum_{k=1}^m f_k&=C_0-C_m
=\min\left(C_0,\sum_{k=1}^m L_k\right)\le v_j .
\end{aligned}
-->
![Volume conservation](../../figures/equations/fill-volume-conservation.svg)

No simulated order receives more than its remaining quantity. Unused budget expires with that print. A positive allocation produces a fill record, and one order may accumulate several records. A count of execution records, a count of orders with any execution and a count of fully completed pairs therefore measure different events.

### Persistent orders and revisions

The replay keeps residual quantity, checks it every ten seconds and can move a buy toward best bid plus one tick or a sell toward best ask minus one tick. Daily bands, non-crossing constraints, cash, inventory and the pair's after-cost break-even limit constrain the revision. Multiple pairs can coexist. Only the outstanding imbalance of a traded pair is eligible for reissue after the session. A one-sided outcome during the training horizon can become a completed pair later.

For an unfilled order with a sequence of live intervals, let hₖ be the conditional probability of a **first** fill in interval k given survival up to that interval. Applying the probability chain rule for a specified sequence of conditional hazards gives

<!-- equation fill-repeated-survival
\Pr(T\ge t_m)=\prod_{k=1}^m(1-h_k),
\qquad \Pr(T<t_m)=1-\prod_{k=1}^m(1-h_k).
-->
![Repeated survival](../../figures/equations/fill-repeated-survival.svg)

Here tₘ is the end of the last elapsed interval. Each factor is conditional on previous survival. Repeating an unconditional marginal probability after each amendment generally changes the model. Forecasting beyond the current book also requires integrating over future book and order paths. A first-fill hazard alone cannot describe completion of a partly filled order.

## 7. Optimization over candidate prices

Calibration chooses parameters across historical observations. Quote selection instead holds those parameters fixed and chooses prices for the current book. The standalone strategy uses **finite enumeration**.

### Admissibility and scoring

The algorithm forms a geometric distance grid around the inventory-adjusted centre, anchors prices to available book levels or rounds synthetic targets to ticks, clips against the opposite touch and deduplicates prices. `distance_grid` floors the ratio at 1.05 and caps the grid at 64 entries. The reference [candidate construction](../../MATHEMATICS.md#33-the-candidates) describes the exact operations.

Let B and A denote a bid and ask candidate, f the fee parameter, r the return bar and Jₘᵢₙ the score floor. Under the code's independent binary-fill convention,

<!-- equation fill-pair-score
\begin{aligned}
R(B,A)&=(1-f)^2 A/B-1,\\
u&=p_b p_a,\qquad q=p_b(1-p_a)+(1-p_b)p_a,\\
J(B,A)&=uR(B,A)-\alpha q.
\end{aligned}
-->
![Pair score](../../figures/equations/fill-pair-score.svg)

Here u denotes joint fill probability **only in this section**. The arrival product λτ in sections 2–5 is a different quantity. The [adverse selection chapter](../../MATHEMATICS.md#adverse-selection-and-the-one-leg-penalty) derives the score, dependence assumptions and penalty sensitivity.

<!-- equation fill-admissible-pairs
\begin{aligned}
\mathcal K&=\{(B,A):R(B,A)>r,\ J(B,A)>J_{\min}\},\\
(B^*,A^*)&\in\underset{(B,A)\in\mathcal K}{\arg\max}\ J(B,A).
\end{aligned}
-->
![Admissible pairs](../../figures/equations/fill-admissible-pairs.svg)

The strict inequalities reject equality. At equal scores the strategy prefers smaller total distance, then the first pair encountered. If the set is empty, the standalone algorithm can try a single leg. At inventory boundaries it restricts the search to the inventory-reducing side when available. The external F–I study suppressed the interior single-side fallback.

**Proof of finite optimality.** Order the enumerated pairs by traversal index. After inspecting the first candidate, the stored winner is the best passing candidate seen so far or empty. Suppose the invariant holds for the first k. The next candidate is discarded if it fails, or compared with the current winner under the same ordered criteria. This preserves the invariant for k + 1. At exhaustion it holds for the full candidate product. With m bids and n asks, the pair comparisons take O(mn) time. `evaluate` also records the pair results, requiring O(mn) diagnostic storage. This proof applies before any retention of previous prices and only to the constructed finite set.

### Why optimizing the spread alone fails

Under the independence convention, differentiating the score with respect to the bid fill probability at fixed R, ask probability and penalty gives

<!-- equation fill-bid-probability
\frac{\partial J}{\partial p_b}=(R+2\alpha)p_a-\alpha.
-->
![Bid probability](../../figures/equations/fill-bid-probability.svg)

The derivative is negative when the ask probability is too low to offset additional one-sided exposure. In a smooth relaxation, moving a bid also changes the spread return. Holding the ask and centre fixed and using the unadjusted formula at positive distance,

<!-- equation fill-bid-price-gradient
\begin{aligned}
\frac{dR}{dB}&=-\frac{1+R}{B},\qquad
\frac{dp_b}{dB}=\frac{\kappa\mu_b e^{-\mu_b}}{c},\\
\frac{dJ}{dB}
&=-\frac{p_b p_a(1+R)}{B}
+\left[(R+2\alpha)p_a-\alpha\right]\frac{dp_b}{dB}.
\end{aligned}
-->
![Bid price gradient](../../figures/equations/fill-bid-price-gradient.svg)

The first term loses spread by bidding more aggressively. The second weights the extra execution probability by the value of the opposite leg. Tick rounding, discrete levels and queue changes can make the feasible objective discontinuous. The implementation therefore compares actual candidates without relying on a derivative root. After selection, hysteresis can retain a previous price subject to a fresh return check. It does not repeat the entire score optimization at the retained price.

## 8. Validation and identification

Estimate and test on chronological blocks. A training decision is complete only after its full label window and any required post-fill observation have ended. Keep the validation period out of both fitting and model selection. Compare the same symbol, side, horizon, distance origin, latency, queue and participation assumptions before interpreting a change in performance.

For observed binary outcomes Yᵢ and predicted probabilities pᵢ, report both average log loss and the Brier score. Also compare average predictions to observed frequencies by side, distance and probability range.

<!-- equation fill-validation-loss
\begin{aligned}
\operatorname{LogLoss}&=-\frac1N\sum_i[Y_i\log p_i+(1-Y_i)\log(1-p_i)],\\
\operatorname{Brier}&=\frac1N\sum_i(Y_i-p_i)^2.
\end{aligned}
-->
![Validation loss](../../figures/equations/fill-validation-loss.svg)

**Why squared error targets a probability.** Conditional on a decision state with true event probability θ, the expected squared error of a prediction p is

<!-- equation fill-brier-optimum
\theta(1-p)^2+(1-\theta)p^2
=\theta(1-\theta)+(p-\theta)^2 .
-->
![Brier optimum](../../figures/equations/fill-brier-optimum.svg)

The unique minimum occurs at p = θ. This result pertains to the event used for the labels. Accurate trade-through probabilities do not establish accurate probabilities of queue-adjusted fills or completed orders.

Evaluate any-fill probability, completion probability, filled fraction and time to first fill separately. A cancellation is a competing outcome if the target is execution before cancellation. It is a censoring event if the target is hypothetical execution had the order remained live. The second question needs extra assumptions about cancellation and future market paths. Treating a prematurely censored observation as a definite miss can bias the label.

Finally compare predicted joint fills and unmatched fills with observed pair outcomes. Accurate marginal probabilities alone cannot establish independence. Candidate labels share market prints and repeated decisions can share inventory and resting orders. Estimate uncertainty using chronological blocks or sessions. For the persistent policy, recalibrate against labels constructed under that policy before interpreting the original crossing model as a fill model for the new orders.
