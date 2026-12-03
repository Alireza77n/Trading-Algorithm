# MM_algo1v2 | Mathematics, proofs and implementation

This is the detailed companion to the [illustrated pseudocode and its short explanation](PSEUDOCODE.md). It develops each calculation in order, states assumptions, proves the claims, follows a numerical example to the quoted prices, and states exact edge cases. The executable decision and every figure are in this repository.

## Contents

- [Step-by-step derivation and worked example](#step-by-step-derivation-and-worked-example)
- [Formal model, results and proofs](#formal-model-results-and-proofs)
- [Exact procedure and edge cases](#exact-procedure-and-edge-cases)

---

## Foundations from book to order

**F1 (the net return of a round trip).** Buying at $`B`$ and selling what was bought at $`A`$ returns

```math
R = (1-f)^2\,\frac{A}{B} - 1 .
```

*Proof.* Cash $`C`$ buys $`C/B`$ coins, of which the fee leaves $`(1-f)C/B`$; selling them at $`A`$ brings
$`(1-f)CA/B`$, of which the fee leaves $`(1-f)^2 CA/B`$. ∎

**F2 (the fee bar).** $`R > r`$ if and only if $`A/B > 1 + G`$, where

```math
G = \frac{1+r}{(1-f)^2} - 1 = 2f + r + 3f^2 + 2fr + O(f^3 + f^2 r) .
```

*Proof.* Multiply $`R > r`$ by $`(1-f)^{-2} > 0`$ and expand $`(1-f)^{-2} = 1 + 2f + 3f^2 + O(f^3)`$. ∎

At the live account's $`f = r = 0.25\,\%`$, $`G = 0.7531\,\%`$; at the demo's $`f = 0.10\,\%`$, $`r = 0.02\,\%`$,
$`G = 0.2203\,\%`$.

**F3 (the smallest symmetric half-spread).** For $`B = c(1-h)`$, $`A = c(1+h)`$ around any centre $`c > 0`$,
$`0 \le h \lt  1`$:

```math
R > r \iff h > h_{\min} = \frac{G}{2 + G} \approx f + \frac{r}{2} .
```

*Proof.* $`A/B = (1+h)/(1-h)`$ does not depend on $`c`$ and increases strictly in $`h`$; $`(1+h)/(1-h) = 1 + G`$ is
$`h(2+G) = G`$. Apply F2. ∎

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://github.com/Alireza77n/Trading-Algorithm/raw/main/figures/fee_bar_dark.svg">
  <img alt="The net return above the target against the half-spread for three fee settings; each line crosses zero at its h_min" src="figures/fee_bar.svg">
</picture>

**F4 (the symmetric widening, a diagnostic bound).** If $`A/B \le 1 + G`$, then $`w = \big((1+G)B - A\big)/(2+G) \ge 0`$ gives

```math
\frac{A + w}{B - w} = 1 + G ,
```

and one more tick outward on each side, rounded outward, clears the bar strictly (while $`B - w - \epsilon > 0`$).

*Proof.* $`A + w = (1+G)(B - w) \iff w(2+G) = (1+G)B - A`$; raising a positive ratio's numerator and lowering its
denominator raises it. ∎

**F5 (the touch clip and the outward rounding).** With raw prices $`B', A'`$, the prices sent
$`B = \lfloor \min(B', a_0 - \epsilon) \rfloor_\epsilon`$ and $`A = \lceil \max(A', b_0 + \epsilon) \rceil_\epsilon`$ satisfy
$`A/B \ge A'/B'`$, so a raw pair that clears the bar still does; and $`B \lt  a_0`$, $`A > b_0`$, so neither order
crosses the displayed book.

*Proof.* Each operation moves its price outward; $`a_0 - \epsilon`$ and $`b_0 + \epsilon`$ are on the grid. ∎

## Step-by-step derivation and worked example

Read the foundations above first. The executable decision is `mm_algo1v2.py`, configured by `config_mm_algo1v2.py`. The strategy key in the source application was `algo1`.

### The complete decision problem

The algorithm must choose among several possible bid/ask prices. A closer quote is easier to reach but offers less margin; a farther quote offers more margin but may never fill. Inventory changes the reference centre and sometimes permits only one side. The optimization therefore has three parts: construct a **finite feasible set**, estimate a **score** on that set, and choose the highest-scoring allowed candidate. These parts should not be conflated with an estimate of future mid-price drift.

| Symbol | Meaning |
|---|---|
| c, δ, d | inventory-adjusted centre, proposed grid distance, realized candidate distance |
| λτ, κ | arrival mass over the lifetime, decay of reach probability with distance |
| V, V_ref | volume ahead, queue penalty scale |
| f, r | fee per leg, strict minimum quoted net return |
| η, J_min | one-leg score penalty, strict minimum score |

The probabilities below refer to the same configured lifetime. Comparing a ten-second probability on one side to a ten-minute probability on the other would change the meaning of the score.

The diagrams below illustrate the formulas. The heatmap uses a larger grid than the nine-pair numerical example later in this document.

### Step 1 — inventory sets a reference centre

Inputs are the current book, current inventory I, band [I_min,I_max] and skew coefficient χ. Compute the mid S and normalized inventory x, then

```math
c=S[1-\chi(2x-1)].
```

This centre is our pricing reference, not a claim about the next market price. If inventory rises, c falls. Because every distance in the next stage is measured from c, inventory affects both sides before any candidate is scored. Invalid/nonpositive book data or centre prevent meaningful candidate generation.

![Centre movement across the inventory band](figures/fig4_centre_skew.png)

### Step 2 — build a finite set of distances

```math
\delta_k=\delta_{min}\rho^{k-1},\qquad \delta_k\le\delta_{max}.
```

The ratio ρ is constrained to at least 1.05 and the grid is limited to 64 points. This geometric spacing allocates more candidates close to the centre and fewer far away. The algorithm is not optimizing over every real price: it searches this finite, book-anchored set.

For each distance δ, target a buy at c(1−δ). Find the first bid-book level i, from the touch outward, satisfying b_i≤c(1−δ). If found, propose B=b_i+ε, one tick better than that level. Its visible volume ahead is Σ_(j<i)v_j^b. If no level is found, use floor_ε(c(1−δ)) and count all inspected bid volume. Cap B at a0−ε. The ask is the mirror: first a_j≥c(1+δ), quote A=a_j−ε, floor it at b0+ε. Deduplicate repeated prices.

Why anchor to book levels? The distance grid proposes an economic location; the book identifies an existing queue to improve by one tick. After anchoring, recompute actual distances d_b=(c−B)/c and d_a=(A−c)/c. Do not score the original grid distance when the actual submitted candidate moved.

![Distance-grid targets and anchored prices](figures/fig1_grid_anchoring.png)

### Step 3 — assign a fill probability to each candidate

The fallback assumes arrivals reaching distance d are Poisson with rate λ exp(−κd). Over lifetime τ, the arrival count K has mean μ=λτ exp(−κd). Its probability mass at zero is exp(−μ)μ^0/0!=exp(−μ). Therefore

```math
p(d)=P(K\ge1)=1-P(K=0)=1-\exp[-\lambda\tau e^{-\kappa d}].
```

This derivation is exact under the Poisson reach model. Reaching an order and fully filling it are not identical with finite volume and queues; the formula is a working fill approximation.

When the measured fill table is enabled, fresh and supported by enough samples, the code uses its interpolated probability instead. Otherwise it uses the fallback. The optional queue factor gives

```math
p_{adjusted}=\mathrm{clip}\{p(d)e^{-V/V_{ref}},0,1\}.
```

V is visible volume ahead; V_ref>0 sets how strongly that queue penalizes the candidate. If V_ref=0, this factor is disabled. The exponential queue factor is a chosen approximation, not derived from the Poisson event count.

To verify the direction of the distance effect, let μ(d)=λτ exp(−κd). Then μ′=−κμ and p′=exp(−μ)μ′=−κμ exp(−μ)≤0. Farther quotes are less likely to fill under this model.

![Illustrative fill probability curves](figures/fig2_fill_probability.png)

### Step 4 — derive the pair score by enumerating outcomes

For each bid/ask candidate pair, compute R=(1−f)^2 A/B−1. Let p_b and p_a be its fill probabilities. Assume independent binary fills during the lifetime. Specify the score's payoff convention: both fills earn R, exactly one fill costs η, neither earns zero.

| Event | Probability under independence | Score payoff |
|---|---|---|
| both fill | p_b p_a | R |
| only buy | p_b(1−p_a) | −η |
| only sell | (1−p_b)p_a | −η |
| neither | (1−p_b)(1−p_a) | 0 |

Expectation means multiply each payoff by its probability and add:

```math
J=p_bp_aR-\eta[p_b(1-p_a)+p_a(1-p_b)].
```

The four probabilities sum to one by expanding (p_b+1−p_b)(p_a+1−p_a). This proves J is the expected score in the specified toy payoff model. It does not prove it is actual expected portfolio profit: fill dependence, partial fills, future liquidation prices and variable adverse selection are simplified.

Keep a pair only if R>r and J>J_min. The first rule enforces the quoted fee-adjusted round trip; the second insists that the fill-weighted opportunity is worthwhile. Among passing pairs choose maximal J; equal scores prefer smaller total distance. A maximum exists because the candidate set is finite. This is optimality within that candidate set and score only.

#### Why maximum spread is not maximum score

For symmetric fill probabilities p_b=p_a=p, expand the score:

```math
J=p^2R-2\eta p(1-p)
  =p\bigl[p(R+2\eta)-2\eta\bigr].
```

For p>0 and J_min=0, positivity requires p>2η/(R+2η). A large displayed R cannot compensate for an arbitrarily small probability when η>0. If the configured score floor is positive, the threshold is stricter still. With η=0 the score is p²R, so doubling margin while reducing each side's probability by half halves the score. These statements follow from the chosen payoff model; no independence claim about real fills is established by the algebra.

If there are n_b unique bid candidates and n_a unique ask candidates, the paired branch evaluates at most n_b n_a pairs. Deduplication matters because several distances can map to the same book level. A three-point distance grid can produce fewer than three distinct prices on a side. This is also why the score must use realized d after anchoring and clipping.

![Illustrative score heatmap on a larger candidate grid](figures/fig3_ev_heatmap.png)

### Step 5 — one-sided decisions are a different branch

If x≥x_hi, score asks only to avoid increasing high inventory. If x≤x_lo, score bids only. In the middle, try pairs first; when none passes, try the best passing single leg.

```math
R_a=(1-f)^2 A/P_{ref}-1,\quad J_a=p_a(R_a-\eta),
\qquad R_b=(1-f)^2 c/B-1,\quad J_b=p_b(R_b-\eta).
```

The ask reference is known average acquisition price when cost-basis reference is enabled, otherwise c. The bid reference is c. The same return and score thresholds apply. A single-leg score is a comparison to a reference, not a completed buy-and-sell profit. In particular c is not a guaranteed future liquidation price.

![Illustrative return bar for one-sided quotes](figures/fig5_single_leg_bar.png)

The strategy estimates its known acquisition cost from increases of inventory while its own bid was resting. If K known-cost units at average P receive ΔI new units attributed to bid B_old, the weighted-average update is

```math
P_{new}=(KP+\Delta I B_{old})/(K+\Delta I).
```

The numerator is total attributed acquisition value; the denominator is attributed units. Inventory received without a known resting bid does not acquire an invented known cost. This inference is less informative than exchange fill-by-fill accounting.

### Step 6 — hysteresis and then execution

For an old price P0 define w(P0)=max(n_ticks ε,ωP0). If the proposed price lies within that band and the old price is young enough, the strategy may retain it. It rechecks the resulting pair or single-leg return before using it. Hysteresis reduces quote churn; it does not establish that the retained pair is still the maximum-J pair or still passive after a moving market. An integrating worker must separately check order sizes and submissions.

### Complete pseudocode and what each line means

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://github.com/Alireza77n/Trading-Algorithm/raw/main/figures/listing_decide_dark.svg">
  <img alt="Typeset MM_algo1v2 algorithm listing" src="figures/listing_decide.svg">
</picture>

The strategy constructs a finite set of bid and ask candidates and attaches a fill estimate to each. Inventory near either boundary restricts the search to the side that reduces exposure. Elsewhere it scores eligible pairs, then tries individual sides if no pair qualifies. A retained previous price can differ from the newly selected candidate. The engine sizes and submits only the sides permitted by balances and existing orders.

See the [illustrated short guide](PSEUDOCODE.md) for a quick reading and the [complete procedure reference](#exact-procedure-and-edge-cases) for settings and edge cases.

Read `selection_reason`, `quote mode`, `p_bid`, `p_ask`, `expected_value`, and final bid/ask together. This reveals whether the decision was limited by the model score, one-sided inventory policy, or hysteresis. An integrating worker must separately report resource-based suppression.

### Mathematical check before the worked example

For a fixed candidate pair let $`R`$ be its round-trip return, $`\eta\ge0`$ the single-fill penalty, $`p_b,p_a`$ the two marginal fill probabilities, and $`u`$ the probability that both orders fill within the horizon.

1. The probabilities of a buy-only and a sell-only fill are $`p_b-u`$ and $`p_a-u`$. These identities hold for any dependence structure.
2. Weighting both fills by $`R`$, one fill by $`-\eta`$, and no fill by zero gives

```math
J(u)=uR-\eta(p_b+p_a-2u).
```

3. The strategy uses independent fills and sets $`u=p_bp_a`$. As a check on that assumption, the difference between the general score and the code's score is exactly $`(R+2\eta)(u-p_bp_a)`$. Thus two pairs with identical marginal fill probabilities and different joint fill probabilities can have different expected payoffs under the same payoff convention.

The grid search compares the independence-based scores after its eligibility checks. The correction above identifies what would have to be measured to assess the independence assumption.

For the complete numbered arguments, see [Propositions 4.1–4.8](#4-results-and-proofs).

### Worked example — all nine scores, then the final quote

Use the book in `example.py` and the settings stated here, I=25, χ=0.002, κ=400, λτ=1, η=0.0002 and J_min=0.00001. For this teaching run choose δ_min=0.002, ratio=2 and δ_max=0.008. The queue penalty and fill table are disabled. The JSON key is `grid`.

**1. Centre and grid.** x=0.5 makes the inventory skew zero, so c=2,660,000. The distance grid is exactly [0.002,0.004,0.008].

**2. Anchor the first distance.** At δ=0.002, the bid target is 2,654,680. The first bid at or below it is level 4 at 2,650,000; quoting one tick above gives B=2,650,010. The ask target is 2,665,320; the first ask at or above it is level 4 at 2,670,000; quoting one tick below gives A=2,669,990. Neither opposite-touch constraint binds.

**3. Recompute distances and probabilities.** The actual first distance is 9,990/2,660,000=0.0037556391 on each side, not the proposed 0.002. Substitution gives

```math
p=1-\exp[-\exp(-400\times0.0037556391)]
 \approx0.1995869934.
```

The full candidate list is:

| Grid distance | Bid | Ask | Realized distance on either side | Fill probability |
|---|---:|---:|---:|---:|
| 0.002 | 2,650,010 | 2,669,990 | 0.0037556391 | 0.1995869934 |
| 0.004 | 2,640,010 | 2,679,990 | 0.0075150376 | 0.0482838935 |
| 0.008 | 2,630,010 | 2,689,990 | 0.0112744361 | 0.0109406522 |

Visible volumes ahead are still recorded, but multiplying by a queue factor is disabled in this run. The common model mass λτ=1 is a configuration value, not an estimated Hawkes intensity.

**4. Score every combination.** Each row below is a separate bid/ask pair; R and J are dimensionless fractions, not percentages.

| Bid | Ask | R | J | Passes both strict tests? |
|---:|---:|---:|---:|---|
| 2,650,010 | 2,669,990 | 0.002508193 | 0.000036013 | yes; winner |
| 2,650,010 | 2,679,990 | 0.006262920 | 0.000014635 | yes |
| 2,650,010 | 2,689,990 | 0.010017646 | −0.000019357 | no |
| 2,640,010 | 2,669,990 | 0.006305558 | 0.000015046 | yes |
| 2,640,010 | 2,679,990 | 0.010074507 | 0.000005106 | no; below J_min |
| 2,640,010 | 2,689,990 | 0.013843456 | −0.000004321 | no |
| 2,630,010 | 2,669,990 | 0.010131801 | −0.000019108 | no |
| 2,630,010 | 2,679,990 | 0.013915080 | −0.000004283 | no |
| 2,630,010 | 2,689,990 | 0.017698359 | −0.000002210 | no |

For the winner, p² is the both-fill probability and 2p(1−p) is the exactly-one-fill probability. The calculation is

```math
J=(0.1995869934)^2(0.002508193342)
 -0.0002\,[2(0.1995869934)(1-0.1995869934)]
 \approx0.00003601299113.
```

**5. Return, then execute.** No old quote exists, so hysteresis keeps nothing. The returned pair is **2,650,010 / 2,669,990**, with `pair_selected`. Its quoted net return is 0.250819%, above the required 0.01%. The largest-R pair lost because its tiny execution probabilities and one-leg penalty produced a negative score. The engine still has to size and admit orders.

At high inventory the procedure does not run this paired competition and merely erase the winning bid. It enters the ask-only branch, uses its appropriate reference price, recomputes single-leg scores, and may choose a different ask or none. This branch distinction is essential when reading pseudocode or dashboard diagnostics.


---

## Formal model, results and proofs

The derivation, worked examples, proofs, and exact edge cases below all concern Algorithm 1 version 2.


MM_algo1v2 (code key `algo1`) chooses its two prices by expected value. It moves a quote centre away from the
mid as the inventory fills, builds candidate bids and asks on a geometric grid of distances from that centre,
each anchored one tick inside a real book level, and gives every candidate the probability that it is filled
within one order lifetime. Every bid–ask pair is scored by the expected gain of quoting it, and the best pair
that clears the fee bar is sent. At the edges of the inventory band, or when no pair clears the bar, it
quotes one side alone against a reference price.

`mm_algo1v2.py` is the executable decision in this repository. F1 to F5 are stated above; the order-handling contract is in `PSEUDOCODE.md`.

### At a glance

* **Reads** the order book, the inventory and the measured fill table.
* **Believes** that the takers who reach an order arrive as a Poisson process whose rate falls exponentially
  with the order's distance from the centre.
* **Decides** by scoring every bid–ask pair on a grid of distances by its expected value and sending the best
  pair that clears the fee bar; one side alone at the edges of the inventory band.
* **Main results.** The fill probability (Proposition 4.1), the score as an expected gain (4.3), the volume
  ahead as what price–time priority fills first (4.4), every quote passive and above its bar (4.5).

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://github.com/Alireza77n/Trading-Algorithm/raw/main/figures/flow_dark.svg">
  <img alt="Flow of MM_algo1v2: the inventory sets the centre c = S(1 − χ(2x − 1)) and the centre a grid of distances δ_min ρ^(k−1) up to δ_max; with the order book these give candidates one tick inside book levels; the fill table or formula gives their fill probabilities p_b and p_a; every pair is scored by J = p_b p_a R − η P(one leg); the best pair is sent, with hysteresis, when R exceeds r and J exceeds J_min, otherwise the best lone leg or no quote." src="figures/flow.svg">
</picture>

### 1. Setting and notation

| Symbol | Meaning | Setting |
|---|---|---|
| $`b_i, v^b_i,\ a_j, v^a_j`$ | book levels and volumes, level 0 the touch | the book |
| $`D`$ | deepest level index used: $`\min(D_{\max}, n_b - 1, n_a - 1)`$ | `depth_max` |
| $`S,\ \epsilon`$ | mid, tick | |
| $`x`$ | position of the inventory in its band | `inv_min`, `inv_max` |
| $`\chi`$ | skew of the centre at the band edges | `skew_perc` |
| $`c`$ | quote centre | |
| $`\delta_{\min},\ \rho,\ \delta_{\max}`$ | first distance, ratio, last distance of the grid | `grid_min_perc`, `grid_ratio`, `grid_max_perc` |
| $`d`$ | distance of a candidate from the centre, a fraction of $`c`$ | |
| $`V`$ | volume ahead of a candidate in the queue | |
| $`p(d)`$ | probability that a candidate is filled within one lifetime $`\tau`$ | fill table or formula |
| $`\kappa,\ \lambda\tau`$ | the formula's decay per unit of distance and its fills per lifetime at the centre | `fill_kappa`, `fill_lambda_tau` |
| $`V_{\mathrm{ref}}`$ | queue scale; 0 = no queue factor | `fill_queue_volume_ref` |
| $`f,\ r`$ | fee per leg, target net return | `commission_perc`, `exp_ret_min` |
| $`\eta`$ | cost of a fill whose partner does not fill | `adverse_selection_perc` |
| $`J_{\min}`$ | floor of the expected value | `ev_min` |
| $`x_{\mathrm{lo}},\ x_{\mathrm{hi}}`$ | band edges for one-sided quoting | `one_sided_lo`, `one_sided_hi` |
| $`w(P)`$ | requote band: $`\max(n_h\epsilon,\ \omega P)`$ | `hysteresis_ticks`, `requote_band_perc` |
| $`T_r`$ | longest a kept price lives | `refresh_seconds` |

### 2. The fill model

An order resting at distance $`d`$ from the centre is reached by takers at random times. The model takes those
times to form a Poisson process of intensity $`\lambda e^{-\kappa d}`$: the farther the order, the rarer the
takers who reach it, exponentially. Over the order's lifetime $`\tau`$ this gives

```math
p(d) = 1 - \exp\!\big(-\lambda\tau\, e^{-\kappa d}\big) .
```

When a measured table `fill_table_<pair>.json` is fresh and its nearest distance buckets hold enough
observations (`fill_table_min_samples`), $`p(d)`$ is read from it instead, by linear interpolation between
bucket centres. The table is built by the project from its own price history and order outcomes. When
$`V_{\mathrm{ref}} > 0`$ the probability is multiplied by $`e^{-V/V_{\mathrm{ref}}}`$ for the volume $`V`$ resting
ahead of the order.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://github.com/Alireza77n/Trading-Algorithm/raw/main/figures/fill_model_dark.svg">
  <img alt="The fill probability against the distance for the Nobitex default and two Mazdax calibrations" src="figures/fill_model.svg">
</picture>

### 3. The algorithm

#### 3.1 The centre

```math
c = S\,\big(1 - \chi\,(2x - 1)\big) .
```

#### 3.2 The grid of distances

$`\delta_k = \delta_{\min}\,\rho^{\,k-1}`$ for $`k = 1, 2, \dots`$ while $`\delta_k \le \delta_{\max}`$, with $`\rho`$ at least
1.05 and at most 64 points.

#### 3.3 The candidates

For each $`\delta`$ of the grid, a bid candidate:

* the target is $`c(1 - \delta)`$; $`i^\star`$ is the first level $`i \le D`$ with $`b_i \le c(1 - \delta)`$;
* if it exists, $`B = b_{i^\star} + \epsilon`$ (one tick inside the level) and $`V = \sum_{i \lt  i^\star} v^b_i`$;
* otherwise $`B = \lfloor c(1-\delta) \rfloor_\epsilon`$ and $`V = \sum_{i \le D} v^b_i`$;
* if $`B > a_0 - \epsilon`$, then $`B = a_0 - \epsilon`$ and $`V = 0`$;
* its distance is $`d = (c - B)/c`$; a price already taken by an earlier $`\delta`$ is not repeated.

The ask candidates are the mirror image: the first level with $`a_j \ge c(1+\delta)`$, one tick inside it, the
floor $`A \ge b_0 + \epsilon`$, and $`d = (A - c)/c`$.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://github.com/Alireza77n/Trading-Algorithm/raw/main/figures/candidates_dark.svg">
  <img alt="The cumulative book volume on each side with the anchored candidates on it and the grid targets below" src="figures/candidates.svg">
</picture>

#### 3.4 The fill probabilities

```math
p = \mathrm{clip}\big(p(d)\, e^{-V/V_{\mathrm{ref}}},\ 0,\ 1\big)\qquad (\text{factor } 1 \text{ when } V_{\mathrm{ref}} = 0).
```

#### 3.5 The pairs

For a bid $`B`$ with probability $`p_b`$ and an ask $`A`$ with probability $`p_a`$:

```math
R = (1-f)^2\,\frac{A}{B} - 1,\qquad J = p_b\, p_a\, R - \eta\,\big[p_b(1 - p_a) + p_a(1 - p_b)\big] .
```

A pair passes when $`R > r`$ and $`J > J_{\min}`$. The passing pair with the largest $`J`$ is chosen; at equal $`J`$,
the one with the smaller total distance.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://github.com/Alireza77n/Trading-Algorithm/raw/main/figures/pairs_dark.svg">
  <img alt="The expected value of every passing pair as a heat map over bid and ask distances, with the chosen pair ringed" src="figures/pairs.svg">
</picture>

#### 3.6 One side alone

A lone ask is judged against a reference price $`P_{\mathrm{ref}}`$: the average cost of the inventory bought by
our own bids when it is known (and `cost_basis_reference` is on), else the centre. A lone bid is judged
against the centre:

```math
R_a = (1-f)^2\,\frac{A}{P_{\mathrm{ref}}} - 1,\quad J_a = p_a\,(R_a - \eta);\qquad
R_b = (1-f)^2\,\frac{c}{B} - 1,\quad J_b = p_b\,(R_b - \eta) .
```

A leg passes on the same two conditions. With $`x \ge x_{\mathrm{hi}}`$ only asks are scored and the best passing
one is sent; with $`x \le x_{\mathrm{lo}}`$ only bids. In between the pairs are scored; when none passes, the best
passing lone leg is sent; when none passes either, there is no quote.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://github.com/Alireza77n/Trading-Algorithm/raw/main/figures/inventory_dark.svg">
  <img alt="The centre, the bid and the ask across the inventory band, with one-sided quoting at the edges" src="figures/inventory.svg">
</picture>

#### 3.7 The cost basis

Between two rounds, an increase of the inventory is taken as a fill of our resting bid at its price: the
known-cost units and their average price are updated. A decrease removes known-cost units. Inventory that
arrives with no resting bid of ours has no known cost.

#### 3.8 Hysteresis

On each side a resting price $`P_0`$ is kept when the new price is within $`w(P_0)`$ of it and $`P_0`$ was set less
than $`T_r`$ ago, provided the kept prices still pass (the pair's $`R > r`$, or the lone leg's against its
reference). Otherwise the new prices are sent.

### 4. Results and proofs

**Proposition 4.1 (the fill probability).** If the takers who reach an order at distance $`d`$ arrive as a
Poisson process of intensity $`\lambda e^{-\kappa d}`$, the probability that at least one arrives within $`\tau`$
is $`p(d) = 1 - \exp(-\lambda\tau e^{-\kappa d})`$.

*Proof.* The number of arrivals within $`\tau`$ is Poisson with mean $`\mu = \lambda\tau e^{-\kappa d}`$, and the
probability of none is $`e^{-\mu}`$. ∎

**Proposition 4.2 (monotonicity).** For $`\kappa > 0`$ and $`\lambda\tau > 0`$, $`p(d)`$ decreases strictly in $`d`$
from $`1 - e^{-\lambda\tau}`$ at $`d = 0`$ toward 0. The queue factor lies in $`(0, 1]`$. For a pair, $`R`$
increases with both distances. So moving a quote away from the centre raises what a round trip earns and
lowers the chance that it happens: $`J`$ weighs the two.

*Proof.* $`d \mapsto \lambda\tau e^{-\kappa d}`$ decreases strictly and $`\mu \mapsto 1 - e^{-\mu}`$ increases
strictly. $`R`$ increases in $`A`$ and decreases in $`B`$. ∎

**Proposition 4.3 (the score is the expected gain).** Let the two legs fill or not, independently, with
probabilities $`p_b`$ and $`p_a`$ within one lifetime, a completed round trip earn $`R`$, a lone fill cost $`\eta`$
(the expected adverse move of an unhedged leg), and no fill earn nothing. The expected gain is $`J`$.

*Proof.* The four outcomes have probabilities $`p_b p_a`$, $`p_b(1-p_a)`$, $`(1-p_b)p_a`$ and $`(1-p_b)(1-p_a)`$ and
gains $`R`$, $`-\eta`$, $`-\eta`$ and $`0`$. ∎

**Proposition 4.4 (the volume ahead).** For an anchored bid, $`V`$ is the volume resting at prices at least as
good as $`B`$, which price–time priority fills before our order. For a candidate below every level, $`V`$ is the
volume of every level used. The ask likewise.

*Proof.* Prices are on the grid and fall strictly with depth, so for $`i \lt  i^\star`$,
$`b_i \ge b_{i^\star} + \epsilon = B`$, and $`b_{i^\star} \lt  B`$. For a candidate below every level,
$`B \le c(1 - \delta) \lt  b_i`$ for every $`i \le D`$. ∎

**Proposition 4.5 (new candidates are passive; returned quotes clear their bar).** Every newly constructed bid satisfies $`B \le a_0 - \epsilon`$
and every newly constructed ask $`A \ge b_0 + \epsilon`$. A pair that is returned has $`R > r`$, a lone leg has $`R_a > r`$ or $`R_b > r`$
against its reference, also after the hysteresis.

*Proof.* The candidates are clipped at the touch (3.3; F5). The selection keeps only passing pairs and legs
(3.5, 3.6). The hysteresis keeps an old price only when the kept quote still passes; otherwise it sends the new
one (3.8). A retained old price can become marketable when the book moves; hysteresis does not re-prove passivity at the new touch. ∎

**Proposition 4.6 (a lone ask covers its cost).** Against $`P_{\mathrm{ref}}`$, $`R_a > r`$ if and only if

```math
A > \frac{1 + r}{(1-f)^2}\, P_{\mathrm{ref}} = (1 + G)\, P_{\mathrm{ref}} .
```

When $`P_{\mathrm{ref}}`$ is the average cost of what we bought, a lone ask that passes sells above that cost plus
both fees and the target.

*Proof.* As F2, with $`B`$ replaced by $`P_{\mathrm{ref}}`$. ∎

**Proposition 4.7 (the grid's resolution).** Every $`\delta \in [\delta_{\min}, \delta_{\max}]`$ has a grid point
$`\delta_k`$ with $`\delta_k \le \delta \lt  \rho\,\delta_k`$ (as long as the grid reaches $`\delta_{\max}`$). The search
therefore misses the best distance by less than a factor $`\rho`$.

*Proof.* Take $`k`$ the largest index with $`\delta_k \le \delta`$; then $`\delta \lt  \delta_{k+1} = \rho\,\delta_k`$ (or
$`\delta_k`$ is the last point, at most $`\delta_{\max}`$ and within a factor $`\rho`$ of it). ∎

**Proposition 4.8 (the centre).** $`c \lt  S`$ exactly when $`x > 1/2`$, and $`|c/S - 1| \le \chi`$. A long inventory
moves both legs down: the ask closer to the touch, the bid farther from it.

*Proof.* $`c/S - 1 = -\chi(2x - 1)`$ and $`2x - 1 \in [-1, 1]`$. ∎

### 5. Pseudocode

Read the [fully explained pseudocode](PSEUDOCODE.md) for all variable definitions, procedure bodies, fallback branches and output meanings. The listing below is a compact reference, not the standalone explanation.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://github.com/Alireza77n/Trading-Algorithm/raw/main/figures/listing_decide_dark.svg">
  <img alt="Listing: DECIDE of MM_algo1v2, the centre, the anchored candidates, the fill probabilities, the expected value and the choice" src="figures/listing_decide.svg">
</picture>

The grey § numbers are sections of this document. $`B'`$ is the price of the resting bid of the previous round.

### 6. Worked example

The example book of `example.py` (USDTIRT-like, touch $`2{,}659{,}990 / 2{,}660{,}010`$), the live fee and target
$`f = r = 0.25\,\%`$, the fill formula with $`\kappa = 400`$ and $`\lambda\tau = 1`$, band 0 to 50, $`\chi = 0.2\,\%`$, grid
from 0.05 % by 1.4 to 2 % (eleven points, 0.05 % to 1.4463 %).

**Inventory 25** ($`x = 0.5`$, $`c = S = 2{,}660{,}000`$). Six bid and six ask candidates, 36 pairs, 18 of them pass.
The best is the bid $`2{,}650{,}010`$ (one tick inside bid level 4 at $`2{,}650{,}000`$, 29,800 ahead) and the ask
$`2{,}669{,}990`$, both at $`d = 0.3756\,\%`$ with $`p = 0.1996`$: $`R = 0.2508\,\%`$, $`J = 9.99 \cdot 10^{-5}`$. It is also the
tightest passing pair: every pair closer in fails the bar, every pair farther out has a smaller $`J`$.

**Inventory 48** ($`x = 0.96 \ge x_{\mathrm{hi}}`$, $`c = 2{,}655{,}105.6`$). Asks only: the best is
$`2{,}679{,}990`$ at $`d = 0.9372\,\%`$, $`p = 0.0233`$, $`R_a = 0.4332\,\%`$ against the centre (no known cost),
$`J_a = 1.01 \cdot 10^{-4}`$.

**Inventory 2** ($`x = 0.04 \le x_{\mathrm{lo}}`$, $`c = 2{,}664{,}894.4`$). Bids only: $`2{,}640{,}010`$ at $`d = 0.9338\,\%`$,
$`p = 0.0236`$, $`R_b = 0.4385\,\%`$, $`J_b = 1.03 \cdot 10^{-4}`$.

### 7. Implementation map

| Step | Code (`mm_algo1v2.py`, class `Algo1Strategy` unless stated) |
|---|---|
| 2 | `formula_probability`, `FillModel.probability`, `FillTable.lookup` |
| 3.1 | `quote_centre` |
| 3.2 | `distance_grid` |
| 3.3 | `build_candidates` |
| 3.4 | `fill_probability` |
| 3.5 | `pair_value`, `evaluate` |
| 3.6 | `single_value`, `_best_single`, `evaluate` |
| 3.7 | `_update_cost_basis`, `cost_basis` |
| 3.8 | `_apply_hysteresis`, `_hysteresis_preserves_bar` |
| F1, F2 | `net_return`, `min_required_return`, `gross_bar` (`QuoteArithmetic`) |

### 8. Settings

Defaults of the project (`config_mm_algo1v2.py`, `MMConfig`; the `usdt` profile in brackets where it differs).

| Setting | Meaning | Default |
|---|---|---:|
| `grid_min_perc`, `grid_ratio`, `grid_max_perc` | the grid | 0.0005, 1.4, 0.02 |
| `skew_perc` | $`\chi`$ | 0.002 |
| `one_sided_lo`, `one_sided_hi` | band edges | 0.1, 0.9 |
| `cost_basis_reference` | judge a lone ask against the average cost | on |
| `ev_min` | $`J_{\min}`$ | 0.00001 |
| `adverse_selection_perc` | $`\eta`$ | 0 |
| `fill_table_enabled`, `fill_table_max_age_hours`, `fill_table_min_samples` | the measured table | on, 48, 50 |
| `fill_kappa`, `fill_lambda_tau` | the formula | 400, 1 |
| `fill_queue_volume_ref` | $`V_{\mathrm{ref}}`$ | 0 |
| `hysteresis_ticks`, `requote_band_perc`, `refresh_seconds` | hysteresis | 5, 0.0003, 300 |
| `commission_perc`, `exp_ret_min` | $`f`$, $`r`$ | 0.0025, unset (0.001, 0.0002) |
| `depth_max` | $`D_{\max}`$ | 15 (10) |

### 9. Limitations

* **Independence.** Proposition 4.3 treats the two legs as independent within a lifetime; in a trending market
  they are not (one fills, the market moves on, the other does not), which $`\eta`$ prices only on average.
* **The fill model is the whole signal.** There is no forecast of the price: the quotes move with the
  inventory and the book only. An error in $`p(d)`$ moves the chosen distance directly.
* **One lifetime.** $`J`$ is the gain over one order lifetime; it does not see the value of resting longer or of
  the inventory carried afterwards.

### References

* M. Avellaneda, S. Stoikov, "High-frequency trading in a limit order book", *Quantitative Finance* 8 (2008),
  217–224 (exponential fill intensities).
* O. Guéant, *The Financial Mathematics of Market Liquidity*, Chapman and Hall/CRC (2016).
* Á. Cartea, S. Jaimungal, J. Penalva, *Algorithmic and High-Frequency Trading*, Cambridge University Press
  (2015).


---

## Exact procedure and edge cases

**Purpose:** construct a finite set of possible prices, estimate their fill probabilities, and choose the best admissible pair or single side. Source: [mm_algo1v2.py](mm_algo1v2.py), class `Algo1Strategy` (production key `algo1`). The meaning of “best” is the explicitly defined score below.


### Reading map

Start with the symbol table and the numbered main algorithm. Then consult the procedure reference for an operation's exact steps and edge cases. A **return** ends the current procedure; **continue** skips one loop item; **break** ends a loop. The arrow ← means “assign this value”. “No value” is absence, not zero.

### Symbols for the main algorithm

| Symbol | Read it as | Unit |
|---|---|---|
| $`b_0, a_0`$ | Best bid and best ask in the market | Quote currency per base unit |
| $`s=(b_0+a_0)/2`$ | Current mid-price | Price |
| $`q, q_{\min}, q_{\max}`$ | Current inventory and its configured lower/upper bounds | Base units |
| $`x`$ | Inventory position inside that band, clipped to [0,1] | Fraction |
| $`f, r`$ | Fee per transaction leg and strict minimum quoted net return | Fractions |
| $`\varepsilon`$ | Smallest allowed price increment, called the tick | Price |
| $`B, A`$ | Our proposed buy price and sell price | Price |

The normal inventory fraction is

```math
x=\min\!\left(1,\max\!\left(0,\frac{q-q_{\min}}{q_{\max}-q_{\min}}\right)\right).
```

If the inventory band or calculation is invalid, the modern helper uses x = 0.5. The prototype explicitly uses the unclipped fraction instead. A quote is accepted only when its required checks pass; “return no quote” ends the current pricing round.


#### Main algorithm: select a profitable pair or one side

| Additional symbol | Meaning |
|---|---|
| $`\chi, c`$ | Inventory-skew strength and the resulting reference price |
| $`p_b, p_a`$ | Estimated fill probabilities of one bid and one ask candidate |
| $`\alpha, J_{\min}`$ | Penalty for an unmatched fill and strict score floor |
| $`x_{\mathrm{lo}},x_{\mathrm{hi}}`$ | Lower and upper inventory thresholds for one-sided selection |

##### 1. Update the remembered acquisition cost.

Compare current inventory with the previous observation. Attribute an increase to the remembered bid only when that bid exists; reduce attributed units on a decrease. Existing holdings initially have unknown cost. The full update is specified under “Update cost”.

##### 2. Validate the book.

Require usable depth, positive best prices and a best ask strictly above the best bid. On failure, clear remembered quotes and return no quote.

##### 3. Set the inventory-adjusted reference.

Compute x, then:

```math
c=s\,[1-\chi(2x-1)].
```

If c is nonpositive, return no quote. Larger inventory lowers c, making selling more attractive and buying less attractive.

##### 4. Build the candidate prices.

Visit the configured geometric sequence of distances. For each distance, find a corresponding book level and move one tick inside it; if no level qualifies, use a synthetic tick-rounded price. Enforce opposite-touch passivity, remove duplicate prices and estimate each candidate's fill probability. “Build candidates” and “Fill probability” below define all these operations.

##### 5. Choose the comparison references.

For a sell-only decision, use the known acquisition cost when enabled and available; otherwise use c. For a buy-only decision, always use c.

##### 6. Choose the permitted search.


- If $`x\ge x_{\mathrm{hi}}`$ and sell candidates exist, examine sell candidates only.
- Otherwise, if $`x\le x_{\mathrm{lo}}`$ and buy candidates exist, examine buy candidates only.
- Otherwise, examine every bid/ask pair first. If none passes, examine individual sells followed by individual buys.
- An inventory-edge branch does not fall back to the opposite side.

##### 7. Score, filter and rank.

For a pair, calculate its quoted net return R and score J:

```math
R=(1-f)^2\frac{A}{B}-1,
```

```math
J=p_b p_a R-\alpha\,[p_b(1-p_a)+p_a(1-p_b)].
```

The first term rewards two fills; the second penalizes exactly one fill. Keep only candidates with $`R\gt r`$ and $`J\gt J_{\min}`$. Choose the largest score; ties prefer the smaller combined distance.

For one side with reference price u, use R = (1−f)² A/u − 1 for a sell or R = (1−f)² u/B − 1 for a buy. Its score is p(R−α), where p is that side's fill probability. Apply the same strict thresholds; ties prefer smaller distance. Return no quote when the permitted search has no passing result.

##### 8. Decide whether each old price can stay.

Keep an old side only when it is young enough and sufficiently close to the new proposal. Clear a side that is no longer proposed. If retaining an old price makes the final return fail the strict threshold, restore the new proposal. This does not rerun candidate optimization.

##### 9. Return the prices and diagnostics.

Report which side or pair was chosen, the final return, the probabilities and retained flags. The paired score remains the selection score; a single-side reported score is recalculated at its final price using the original probability.

**Output:** a pair, a single side, or no quote. The probabilities estimate execution; they do not establish that an order was submitted or filled.

---

### Procedure reference

The following definitions preserve the full decision logic, including configuration names, state updates and fallbacks. They expand the numbered reading sequence above.

#### Reference notation

In procedure listings, each numbered item is one operation; indented items belong to the condition or loop above them. Items labelled “Note” are explanations, not operations. *Italic labels* separate long names into words: *setting · inv min* is `cfg.inv_min`, and *memory · previous inventory* is `memory.previousInventory`. Configuration tables and quoted diagnostic values retain exact code spellings. Linked operation names lead to their definitions in this same file. All statements wrap with the page; there are no wide monospace algorithm blocks.

Helpers share the current settings, clock and memory when those arguments are not repeated. A bare state label such as *samples* refers to its persistent memory field. Clearing a remembered quote does not itself cancel an exchange order. Names in a configuration table are aliases for their listed effective values on the current call.

For arithmetic, ln is the natural logarithm, exp is the exponential, sqrt is the square root and sum adds the stated entries. An empty sum is zero. Floor rounds down; ceil rounds up; round(value, n) keeps n decimal places. Clamp(value, low, high) means min(high, max(low, value)). Median is the middle sorted value, averaging the two middle entries for an even count. Log1p(x) evaluates ln(1+x) accurately near zero. Finite excludes NaN and infinity. Ranges include both endpoints; a superscript or ^ denotes a power. A record groups named fields; a Fit or Quote expression constructs a result record.

### Input and output contract

| Name | What it contains | Unit / source |
|---|---|---|
| `book.bids[i]` | A resting bid level: `price` and `volume`, sorted from highest price downward | Price is quote currency per base unit; volume is base units |
| `book.asks[i]` | A resting ask level, sorted from lowest price upward | Same units as bids |
| `inventory` | Base asset currently held; not cash and not the configured maximum | Account or paper ledger |
| `cfg` | The configuration record; fields used below are listed explicitly | Strategy configuration |
| `now` | Current clock reading, comparable with stored timestamps | Seconds |
| `memory` | Information retained between calls; initialized as stated below | Strategy instance |

A book is the market's orders, not our own inventory. The strategy returns proposed prices, not submitted exchange orders. `NONE` means this round produced no quote. A returned `Quote` carries `bid`, `ask`, a decision `reason`, and diagnostics. An absent side has value `NONE`; a zero price is invalid. The strategy's memory of a quote is not proof that the engine submitted or filled it.

In the Python dictionary, descriptive names below correspond to `"bid"`, `"ask"`, `"quote mode"`, `"selection reason"`, `"net return"`, `"bid kept"` and `"ask kept"`. Additional diagnostics retain their source names. Proposed model depths can describe the new candidate even when hysteresis keeps an older pair; final returned prices and the recomputed final return identify the actual quote decision.

### Configuration and state dictionary

| Name in pseudocode | Configuration or definition | Meaning |
|---|---|---|
| `fee`, `requiredReturn` | `commission_perc`, `RETURN_BAR(cfg)` | Per-leg fee and strict minimum quoted net return |
| `position`, `centre` | Computed below | Inventory fraction x and inventory-adjusted price reference c |
| `skewStrength` | `skew_perc` | Relative centre adjustment caused by inventory |
| `firstDistance`, `lastDistance`, `ratio` | `grid_min_perc`, `grid_max_perc`, `max(1.05, grid_ratio)` | Geometric candidate grid; distances are relative fractions |
| `fillDecay`, `arrivalMass` | `fill_kappa`, `fill_lambda_tau` | Depth sensitivity and expected reach arrivals at zero depth over one order lifetime |
| `queueScale` | `fill_queue_volume_ref` | Base-volume scale of the optional queue penalty; nonpositive disables it |
| `oneLegPenalty`, `scoreFloor` | `adverse_selection_perc`, `ev_min` | Penalty fraction for only one fill; strict minimum score |
| `lowEdge`, `highEdge` | `one_sided_lo`, `one_sided_hi` | Inventory thresholds for one-sided selection |
| `memory.oldSide[side]` | Initially absent per side | `{price, issuedAt}` of the last quote; side is BID or ASK |
| `memory.previousInventory` | Initially NONE | Inventory observed on the previous call |
| `memory.knownUnits`, `memory.averageCost` | Initially 0 and NONE | Inventory units attributed to our bids and their average acquisition price |

`cfg.inv_min`, `cfg.inv_max`, `cfg.depth_max`, `cfg.tick` and `cfg.pair` are used by the primitive operations below. `cost_basis_reference` enables the known-cost ask reference. The retention settings are `hysteresis_ticks`, `requote_band_perc` and `refresh_seconds`. The fill-table settings are `fill_table_enabled`, `fill_table_path`, `fill_table_max_age_hours` and `fill_table_min_samples`.

A `Candidate` record has `{side, price, distance, level, volumeAhead, probability}`. `level` is a book index or NONE for a synthetic price. `distance` is measured from the computed centre after price construction, not blindly copied from the requested grid distance. `volumeAhead` is visible base volume at better prices on the same book side.

### Primitive price operations used below

These are definitions, not unspecified external functions.

#### Read book


**Code name:** `READ_BOOK` · **Inputs:** `book`, `cfg`.


<ol>
<li><p>depth ← min(<em>setting · depth max</em>, length(<em>book · bids</em>) − 1, length(<em>book · asks</em>) − 1)</p></li>
<li><p><em>best bid</em> ← numeric price at <em>book · bids</em>[0]</p></li>
<li><p><em>best ask</em> ← numeric price at <em>book · asks</em>[0]</p></li>
<li><p><strong>if</strong> these prices cannot be read, <em>best bid</em> ≤ 0, <em>best ask</em> ≤ 0, or <em>best ask</em> &lt; <em>best bid</em>:</p><ol>
<li><p><strong>return</strong> <em>no value</em></p></li>
</ol>
</li>
<li><p>mid ← (<em>best bid</em> + <em>best ask</em>) / 2</p></li>
<li><p><strong>return</strong> {<em>best bid</em>, <em>best ask</em>, mid, depth}</p></li>
</ol>


#### Position


**Code name:** `POSITION` · **Inputs:** `inventory`, `cfg`.


<ol>
<li><p>band ← <em>setting · inv max</em> - <em>setting · inv min</em></p></li>
<li><p><strong>if</strong> band is nonfinite or band ≤ 0:</p><ol>
<li><p><strong>return</strong> 0.5</p></li>
</ol>
</li>
<li><p>position ← (inventory - <em>setting · inv min</em>) / band</p></li>
<li><p><strong>if</strong> position cannot be computed or is nonfinite:</p><ol>
<li><p><strong>return</strong> 0.5</p></li>
</ol>
</li>
<li><p><strong>return</strong> clamp(position, 0, 1)</p></li>
</ol>


#### Tick


**Code name:** `TICK` · **Inputs:** `cfg`.


<ol>
<li><p><strong>if</strong> <em>setting · tick</em> is positive and finite:</p><ol>
<li><p><strong>return</strong> <em>setting · tick</em></p></li>
</ol>
</li>
<li><p><strong>if</strong> the pair name ends in <code>&quot;IRT&quot;</code>:</p><ol>
<li><p><strong>return</strong> 10</p></li>
</ol>
</li>
<li><p><strong>return</strong> 0.01</p></li>
</ol>


#### Floor tick


**Code name:** `FLOOR_TICK` · **Inputs:** `price`, `tick`.


<ol>
<li><p><strong>return</strong> round(floor(price / tick + 10⁻⁹) × tick, 8 decimal places)</p></li>
</ol>


#### Ceil tick


**Code name:** `CEIL_TICK` · **Inputs:** `price`, `tick`.


<ol>
<li><p><strong>return</strong> round(ceil(price / tick - 10⁻⁹) × tick, 8 decimal places)</p></li>
</ol>


#### Return bar


**Code name:** `RETURN_BAR` · **Inputs:** `cfg`.


<ol>
<li><p><strong>if</strong> <em>setting · exp ret min</em> is <em>no value</em>:</p><ol>
<li><p><strong>return</strong> <em>setting · commission perc</em></p></li>
</ol>
</li>
<li><p><strong>return</strong> <em>setting · exp ret min</em></p></li>
</ol>


#### Net return


**Code name:** `NET_RETURN` · **Inputs:** `bid`, `ask`, `fee`.


<ol>
<li><p><strong>if</strong> either price is absent or nonpositive:</p><ol>
<li><p><strong>return</strong> <em>no value</em></p></li>
</ol>
</li>
<li><p><strong>return</strong> (1 − fee)<sup>2</sup> × ask / bid - 1</p></li>
</ol>



`position` is the dimensionless inventory fraction x; 0.5 is the middle of the allowed band. `fee` is the fraction paid per leg, so 0.0025 means 0.25%. `RETURN_BAR` is a strict lower bound on the quoted round-trip return, not a predicted mean market return. `tick` is an absolute price increment. The small rounding offsets above prevent binary floating-point noise from moving a price by an extra tick.

### A. Update the acquisition-cost memory

#### Update cost


**Code name:** `UPDATE_COST` · **Inputs:** `inventory`, `memory`.


<ol>
<li><p><strong>if</strong> inventory is not a finite number:</p><ol>
<li><p><strong>return</strong> without changing memory</p></li>
</ol>
</li>
<li><p><strong>if</strong> <em>memory · previous inventory</em> is <em>no value</em>:</p><ol>
<li><p><em>memory · previous inventory</em> ← inventory</p></li>
<li><p><strong>return</strong><br/><em>Note: Existing holdings have unknown acquisition cost.</em></p></li>
</ol>
</li>
<li><p>change ← inventory − <em>memory · previous inventory</em></p></li>
<li><p><em>memory · previous inventory</em> ← inventory</p></li>
<li><p><strong>if</strong> change &gt; 10⁻¹² <strong>and</strong> <em>memory · old side</em>[<strong>buy</strong>] exists:</p><ol>
<li><p><em>attributed price</em> ← <em>memory · old side</em>[<strong>buy</strong>] · price</p></li>
<li><p><em>total units</em> ← <em>memory · known units</em> + change</p></li>
<li><p><strong>if</strong> <em>memory · average cost</em> is <em>no value</em> <strong>or</strong> <em>memory · known units</em> ≤ 0:</p><ol>
<li><p><em>memory · average cost</em> ← <em>attributed price</em></p></li>
</ol>
</li>
<li><p><strong>else</strong>:</p><ol>
<li><p><em>memory · average cost</em> ← (<em>memory · average cost</em> × <em>memory · known units</em> + <em>attributed price</em> × change) / <em>total units</em></p></li>
</ol>
</li>
<li><p><em>memory · known units</em> ← <em>total units</em></p></li>
</ol>
</li>
<li><p><strong>else</strong> <strong>if</strong> change &lt; -10⁻¹²:</p><ol>
<li><p><em>memory · known units</em> ← max(0, <em>memory · known units</em> + change)</p></li>
</ol>
</li>
</ol>



The tolerance ignores negligible numerical changes. An increase without a remembered bid does not acquire an invented cost. This is an inference from inventory changes, not an exchange fill ledger; unrelated transfers can invalidate the attribution. `knownCost` below is the average only when `knownUnits > 0` and cost references are enabled.

### B. Build prices and attach a probability

#### Build candidates


**Code name:** `BUILD_CANDIDATES` · **Inputs:** `book`, `centre`, `depth`, `tick`, `cfg`.


<ol>
<li><p>bids ← empty list</p></li>
<li><p>asks ← empty list</p></li>
<li><p>distance ← <em>setting · grid min perc</em></p></li>
<li><p><strong>if</strong> distance is nonpositive or nonfinite:</p><ol>
<li><p><strong>return</strong> {bids, asks}</p></li>
</ol>
</li>
<li><p>ratio ← max(1.05, <em>setting · grid ratio</em>)</p></li>
<li><p><strong>repeat</strong> at most 64 times <strong>while</strong> distance ≤ <em>setting · grid max perc</em> × (1 + 10⁻⁹):</p><ol>
<li><p><em>bid target</em> ← centre × (1 − distance)</p></li>
<li><p>i ← first index in 0..depth with <em>book · bids</em>[i] · price ≤ <em>bid target</em></p></li>
<li><p><strong>if</strong> i exists:</p><ol>
<li><p><em>bid price</em> ← round(<em>book · bids</em>[i] · price + tick, 8)</p></li>
<li><p><em>bid ahead</em> ← sum(<em>book · bids</em>[j] · volume for j &lt; i)</p></li>
</ol>
</li>
<li><p><strong>else</strong>:</p><ol>
<li><p><em>bid price</em> ← <a href="#floor-tick"><strong>floor tick</strong></a>(<em>bid target</em>, tick)</p></li>
<li><p><em>bid ahead</em> ← sum(<em>book · bids</em>[j] · volume for j in 0..depth)</p></li>
</ol>
</li>
<li><p><strong>if</strong> <em>bid price</em> &gt; round(<em>book · asks</em>[0] · price − tick, 8):</p><ol>
<li><p><em>bid price</em> ← round(<em>book · asks</em>[0] · price − tick, 8)</p></li>
<li><p><em>bid ahead</em> ← 0</p></li>
<li><p><strong>if</strong> i exists:</p><ol>
<li><p>i ← 0</p></li>
</ol>
</li>
</ol>
</li>
<li><p><strong>if</strong> <em>bid price</em> &gt; 0 <strong>and</strong> this price is not already in bids:</p><ol>
<li><p>append {<strong>buy</strong>, <em>bid price</em>, (centre − <em>bid price</em>) / centre, i, <em>bid ahead</em>} to bids</p></li>
</ol>
</li>
<li><p><em>ask target</em> ← centre × (1 + distance)</p></li>
<li><p>j ← first index in 0..depth with <em>book · asks</em>[j] · price ≥ <em>ask target</em></p></li>
<li><p><strong>if</strong> j exists:</p><ol>
<li><p><em>ask price</em> ← round(<em>book · asks</em>[j] · price − tick, 8)</p></li>
<li><p><em>ask ahead</em> ← sum(<em>book · asks</em>[i] · volume for i &lt; j)</p></li>
</ol>
</li>
<li><p><strong>else</strong>:</p><ol>
<li><p><em>ask price</em> ← <a href="#ceil-tick"><strong>ceil tick</strong></a>(<em>ask target</em>, tick)</p></li>
<li><p><em>ask ahead</em> ← sum(<em>book · asks</em>[i] · volume for i in 0..depth)</p></li>
</ol>
</li>
<li><p><strong>if</strong> <em>ask price</em> &lt; round(<em>book · bids</em>[0] · price + tick, 8):</p><ol>
<li><p><em>ask price</em> ← round(<em>book · bids</em>[0] · price + tick, 8)</p></li>
<li><p><em>ask ahead</em> ← 0</p></li>
<li><p><strong>if</strong> j exists:</p><ol>
<li><p>j ← 0</p></li>
</ol>
</li>
</ol>
</li>
<li><p><strong>if</strong> <em>ask price</em> &gt; 0 <strong>and</strong> this price is not already in asks:</p><ol>
<li><p>append {<strong>sell</strong>, <em>ask price</em>, (<em>ask price</em> − centre) / centre, j, <em>ask ahead</em>} to asks</p></li>
</ol>
</li>
<li><p>distance ← distance × ratio</p></li>
</ol>
</li>
<li><p>Sort each list by increasing actual distance</p></li>
<li><p><strong>for</strong> <strong>each</strong> candidate in both lists:</p><ol>
<li><p><em>candidate · probability</em> ← <a href="#fill-probability"><strong>fill probability</strong></a>(candidate, cfg)</p></li>
</ol>
</li>
<li><p><strong>return</strong> {bids, asks}</p></li>
</ol>


#### Fill probability


**Code name:** `FILL_PROBABILITY` · **Inputs:** `candidate`, `cfg`.


<ol>
<li><p><em>table probability</em> ← qualifying fill‑table lookup for <em>candidate · side</em> / distance</p></li>
<li><p><strong>if</strong> <em>table probability</em> exists:</p><ol>
<li><p>probability ← <em>table probability</em></p></li>
</ol>
</li>
<li><p><strong>else</strong>:</p><ol>
<li><p>d ← max(0, <em>candidate · distance</em>)</p></li>
<li><p>probability ← 1 − exp(-max(0,<em>setting · fill lambda tau</em>) × exp(-max(0,<em>setting · fill kappa</em>) × d))</p></li>
</ol>
</li>
<li><p><strong>if</strong> <em>setting · fill queue volume ref</em> &gt; 0 <strong>and</strong> <em>candidate · volume ahead</em> &gt; 0:</p><ol>
<li><p>probability ← probability × exp(-<em>candidate · volume ahead</em> / <em>setting · fill queue volume ref</em>)</p></li>
</ol>
</li>
<li><p><strong>return</strong> clamp(probability, 0, 1)</p></li>
</ol>



**The table lookup is defined as follows.** Load a changed table file; use it only if enabled and fresh. A positive maximum age requires a timestamp no older than that many hours; a nonpositive maximum age disables the age check. Filter the chosen side's distance buckets by the minimum sample count. Linearly interpolate the probability between adjacent supported distances; outside that range use the nearest endpoint. If no qualifying value exists, use the formula. Its `arrivalMass` already includes the lifetime; do not multiply it by seconds a second time. Reaching a price and fully filling an order are not identical, so these are model probabilities.

### C. Define “best” before selecting anything

#### Pair score


**Code name:** `PAIR_SCORE` · **Inputs:** `bidCandidate`, `askCandidate`, `fee`, `oneLegPenalty`.


<ol>
<li><p>net ← <a href="#net-return"><strong>net return</strong></a>(<em>bid candidate · price</em>, <em>ask candidate · price</em>, fee)</p></li>
<li><p><strong>if</strong> net is <em>no value</em>:</p><ol>
<li><p><strong>return</strong> <em>no value</em></p></li>
</ol>
</li>
<li><p>pb ← <em>bid candidate · probability</em></p></li>
<li><p>pa ← <em>ask candidate · probability</em></p></li>
<li><p><em>both fill</em> ← pb × pa</p></li>
<li><p><em>only one fills</em> ← pb × (1 − pa) + pa × (1 − pb)</p></li>
<li><p>score ← <em>both fill</em> × net − <em>one leg penalty</em> × <em>only one fills</em></p></li>
<li><p><strong>return</strong> {<em>bid candidate</em>, <em>ask candidate</em>, net, score}</p></li>
</ol>


#### Single score


**Code name:** `SINGLE_SCORE` · **Inputs:** `candidate`, `reference`, `fee`, `oneLegPenalty`.


<ol>
<li><p><strong>if</strong> reference ≤ 0 <strong>or</strong> <em>candidate · price</em> ≤ 0:</p><ol>
<li><p><strong>return</strong> <em>no value</em></p></li>
</ol>
</li>
<li><p><strong>if</strong> <em>candidate · side</em> = <strong>sell</strong>:</p><ol>
<li><p>net ← (1 − fee)<sup>2</sup> × <em>candidate · price</em> / reference − 1</p></li>
</ol>
</li>
<li><p><strong>else</strong>:</p><ol>
<li><p>net ← (1 − fee)<sup>2</sup> × reference / <em>candidate · price</em> − 1</p></li>
</ol>
</li>
<li><p>score ← <em>candidate · probability</em> × (net − <em>one leg penalty</em>)</p></li>
<li><p><strong>return</strong> {candidate, reference, net, score}</p></li>
</ol>



Keep a result only when `net > requiredReturn` **and** `score > scoreFloor`. `BEST_PAIR` means the passing result with largest score; ties prefer the smaller sum of bid and ask distances. `BEST_SINGLE` means the passing single result with largest score; ties prefer smaller candidate distance. If there are no passing results, either selector returns NONE. Exact remaining ties retain the first encountered candidate. The paired score assumes independent binary fills and a chosen one-leg penalty. It is not a guaranteed expected account P&L.

### D. Main decision and all selection branches

#### Decide


**Code name:** `DECIDE` · **Inputs:** `book`, `inventory`, `now`, `cfg`, `memory`.


<ol>
<li><p><a href="#update-cost"><strong>update cost</strong></a>(inventory, memory)</p></li>
<li><p>market ← <a href="#read-book"><strong>read book</strong></a>(book, cfg)</p></li>
<li><p><strong>if</strong> market is <em>no value</em>:</p><ol>
<li><p>clear <em>old side</em></p></li>
<li><p><strong>return</strong> <em>no value</em></p></li>
</ol>
</li>
<li><p><strong>if</strong> <em>market · depth</em> = 0 <strong>or</strong> <em>market · best ask</em> ≤ <em>market · best bid</em>:</p><ol>
<li><p>clear <em>old side</em></p></li>
<li><p><strong>return</strong> <em>no value</em></p></li>
</ol>
</li>
<li><p>position ← <a href="#position"><strong>position</strong></a>(inventory, cfg)</p></li>
<li><p>centre ← <em>market · mid</em> × (1 − <em>setting · skew perc</em> × (2 × position − 1))</p></li>
<li><p><strong>if</strong> centre ≤ 0:</p><ol>
<li><p>clear <em>old side</em></p></li>
<li><p><strong>return</strong> <em>no value</em></p></li>
</ol>
</li>
<li><p>{bids, asks} ← <a href="#build-candidates"><strong>build candidates</strong></a>(book, centre, <em>market · depth</em>, <a href="#tick"><strong>tick</strong></a>(cfg), cfg)</p></li>
<li><p><strong>if</strong> both lists are empty:</p><ol>
<li><p>clear <em>old side</em></p></li>
<li><p><strong>return</strong> <em>no value</em></p></li>
</ol>
</li>
<li><p><em>known cost</em> ← <em>memory · average cost</em> if <em>setting · cost basis reference</em> is enabled <strong>and</strong> <em>memory · known units</em>&gt;0, otherwise <em>no value</em></p></li>
<li><p><em>ask reference</em> ← <em>known cost</em> if available, otherwise centre</p></li>
<li><p><em>bid reference</em> ← centre</p></li>
<li><p><strong>if</strong> position ≥ <em>setting · one sided hi</em> <strong>and</strong> asks is not empty:</p><ol>
<li><p>chosen ← <em>best single</em>(<a href="#single-score"><strong>single score</strong></a> for every ask, using <em>ask reference</em>)</p></li>
<li><p>reason ← <code>&quot;ask_only_inventory_edge&quot;</code></p></li>
</ol>
</li>
<li><p><strong>else</strong> <strong>if</strong> position ≤ <em>setting · one sided lo</em> <strong>and</strong> bids is not empty:</p><ol>
<li><p>chosen ← <em>best single</em>(<a href="#single-score"><strong>single score</strong></a> for every bid, using <em>bid reference</em>)</p></li>
<li><p>reason ← <code>&quot;bid_only_inventory_edge&quot;</code></p></li>
</ol>
</li>
<li><p><strong>else</strong>:</p><ol>
<li><p>chosen ← <em>best pair</em>(<a href="#pair-score"><strong>pair score</strong></a> for every bid / ask combination)</p></li>
<li><p>reason ← <code>&quot;pair_selected&quot;</code></p></li>
<li><p><strong>if</strong> chosen is <em>no value</em>:</p><ol>
<li><p>chosen ← <em>best single</em>(all asks using <em>ask reference</em>, followed by all bids using <em>bid reference</em>)</p></li>
<li><p>reason ← selected side + <code>&quot;_only_fallback&quot;</code></p></li>
</ol>
</li>
</ol>
</li>
<li><p><strong>if</strong> chosen is <em>no value</em>:</p><ol>
<li><p>clear <em>old side</em></p></li>
<li><p><strong>return</strong> <em>no value</em></p></li>
</ol>
</li>
<li><p><em>Note: An inventory-edge branch does not fall back to the prohibited side.</em></p></li>
<li><p><em>proposed bid</em>, <em>proposed ask</em> ← chosen prices, with <em>no value</em> for an absent side</p></li>
<li><p><em>final bid</em>, <em>final ask</em>, kept ← <em>retain sides</em>(<em>proposed bid</em>, <em>proposed ask</em>, now, cfg, memory)</p></li>
<li><p><strong>if</strong> at least one side was retained <strong>and</strong> the final quote&#x27;s return fails the strict bar:</p><ol>
<li><p><em>final bid</em>, <em>final ask</em> ← <em>proposed bid</em>, <em>proposed ask</em></p></li>
<li><p>store each present proposed side with <em>issued at</em>=now</p></li>
<li><p>mark kept=<strong>false</strong></p></li>
</ol>
</li>
<li><p><strong>if</strong> chosen is a pair:</p><ol>
<li><p><em>reported score</em> ← <em>chosen · score</em></p></li>
<li><p><em>Note: Paired score remains the selection-stage diagnostic.</em></p></li>
</ol>
</li>
<li><p><strong>else</strong>:</p><ol>
<li><p><em>final candidate</em> ← <em>chosen · candidate</em> with its price replaced by the final side price</p></li>
<li><p><em>reported score</em> ← <a href="#single-score"><strong>single score</strong></a>(<em>final candidate</em>, <em>chosen · reference</em>, fee, <em>one leg penalty</em>).score</p></li>
<li><p><em>Note: Keep the original probability, but recompute the single-side margin and score.</em></p></li>
</ol>
</li>
<li><p><strong>return</strong> Quote(<em>final bid</em>, <em>final ask</em>, reason, mode from present sides, final return, <em>reported score</em>, selected probabilities, kept)</p></li>
</ol>



Every score call above uses the configured fee, one-leg penalty and the two strict thresholds. The single-side final return uses its chosen reference; the pair uses ask/bid. Retention does not rerun candidate selection or re-estimate fill probabilities. The paired score remains the selected candidate pair's score; the single-side reported score is recomputed at its final price with the original probability and reference. The latter is a diagnostic update, not a second optimization or a fresh score-floor gate.

### E. Define the side-retention helper

`RETAIN_SIDES` treats BID and ASK independently. For an absent proposed side, delete that side's remembered price and return NONE. For a present side, set `band = max(max(0,hysteresis_ticks)*tick, max(0,requote_band_perc)*oldPrice)`. Keep its old price only if the band is positive, the price difference is at most `band+1e-9`, and `now-issuedAt < refresh_seconds`. Otherwise save the new price with timestamp `now`. Return the two resulting prices and a retained flag for each. Keeping a price keeps its original timestamp. The main procedure then performs the return recheck above; it does not recheck optimal score or current opposite-touch passivity for retained prices.

`reset_memory()` clears both side memories, the previous inventory, known units and average cost. Calling it is a new strategy session, not a cancellation acknowledgment from an exchange.

### Where this procedure ends

The returned prices go to the engine. The engine considers existing orders, cancellations, trend pauses, target quantities, free cash, free inventory, inventory bounds, locked-resource caps, exchange precision and minimum order sizes. A valid quote can therefore produce two orders, one order, or no order. A submission can later fill partly, fully, or not at all. The next strategy call receives the updated inventory. None of the probabilities or quoted returns in this file is proof of a fill or a realized profit.



---

## From the decision to an order

The proved results above concern quote selection, not execution or realized profit. The [numbered order-handling listing](PSEUDOCODE.md#from-quote-prices-to-submitted-orders) specifies how an integrating worker would reconcile resting orders, size a side, check cash or inventory, and submit a limit order. A quote may yield zero, one, or two accepted orders. A fill occurs only later, and the Poisson model is an estimate rather than a guarantee.
