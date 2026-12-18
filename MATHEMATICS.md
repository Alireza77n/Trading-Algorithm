# MM_algo1v2 | Mathematics, proofs and implementation

This is the detailed companion to the [illustrated pseudocode and its short explanation](PSEUDOCODE.md). It develops each calculation in order, states assumptions, proves the claims, follows a numerical example to the quoted prices, and states exact edge cases. The executable decision and every figure are in this repository.

## Contents

- [Order fills, calibration and price optimization](docs/algorithms/FILL_PROBABILITY.md)
- [Step-by-step derivation and worked example](#step-by-step-derivation-and-worked-example)
- [Formal model, results and proofs](#formal-model-results-and-proofs)
- [Adverse selection and the one-leg penalty](#adverse-selection-and-the-one-leg-penalty)
- [Exact procedure and edge cases](#exact-procedure-and-edge-cases)

---

## Foundations from book to order

**F1 (the net return of a round trip).** Buying at <i>B</i> and selling what was bought at <i>A</i> returns

<!-- equation math-net-round-trip
R = (1-f)^2\,\frac{A}{B} - 1 .
-->
![Net round trip](figures/equations/math-net-round-trip.svg)

*Proof.* Cash <i>C</i> buys <i>C/B</i> coins, of which the fee leaves <i>(1−f)C/B</i>; selling them at <i>A</i> brings
<i>(1−f)CA/B</i>, of which the fee leaves <i>(1−f)<sup>2</sup> CA/B</i>. ∎

**F2 (the fee bar).** <i>R &gt; r</i> if and only if <i>A/B &gt; 1 + G</i>, where

<!-- equation math-fee-return-bar
G = \frac{1+r}{(1-f)^2} - 1 = 2f + r + 3f^2 + 2fr + O(f^3 + f^2 r) .
-->
![Fee return bar](figures/equations/math-fee-return-bar.svg)

*Proof.* Multiply <i>R &gt; r</i> by <i>(1−f)<sup>−2</sup> &gt; 0</i> and expand <i>(1−f)<sup>−2</sup> = 1 + 2f + 3f<sup>2</sup> + O(f<sup>3</sup>)</i>. ∎

At the live account's <i>f = r = 0.25%</i>, <i>G = 0.7531%</i>; at the demo's <i>f = 0.10%</i>, <i>r = 0.02%</i>,
<i>G = 0.2203%</i>.

**F3 (the smallest symmetric half-spread).** For <i>B = c(1−h)</i>, <i>A = c(1+h)</i> around any centre <i>c &gt; 0</i>,
<i>0 ≤ h &lt; 1</i>:

<!-- equation math-symmetric-half-spread
R > r \iff h > h_{\min} = \frac{G}{2 + G} \approx f + \frac{r}{2} .
-->
![Symmetric half spread](figures/equations/math-symmetric-half-spread.svg)

*Proof.* <i>A/B = (1+h)/(1−h)</i> does not depend on <i>c</i> and increases strictly in <i>h</i>; <i>(1+h)/(1−h) = 1 + G</i> is
<i>h(2+G) = G</i>. Apply F2. ∎

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://github.com/Alireza77n/Trading-Algorithm/raw/main/figures/fee_bar_dark.svg">
  <img alt="The net return above the target against the half-spread for three fee settings; each line crosses zero at its h_min" src="figures/fee_bar.svg">
</picture>

**F4 (the symmetric widening, a diagnostic bound).** If <i>A/B ≤ 1 + G</i>, then <i>w = ((1+G)B − A)/(2+G) ≥ 0</i> gives

<!-- equation math-outward-shift
\frac{A + w}{B - w} = 1 + G ,
-->
![Outward shift](figures/equations/math-outward-shift.svg)

and one more tick outward on each side, rounded outward, clears the bar strictly (while <i>B − w − ε &gt; 0</i>).

*Proof.* <i>A + w = (1+G)(B − w) ⇔ w(2+G) = (1+G)B − A</i>; raising a positive ratio's numerator and lowering its
denominator raises it. ∎

**F5 (the touch clip and the outward rounding).** With raw prices <i>B', A'</i>, the prices sent
<i>B = ⌊ min(B', a<sub>0</sub> − ε) ⌋<sub>ε</sub></i> and <i>A = ⌈ max(A', b<sub>0</sub> + ε) ⌉<sub>ε</sub></i> satisfy
<i>A/B ≥ A'/B'</i>, so a raw pair that clears the bar still does; and <i>B &lt; a<sub>0</sub></i>, <i>A &gt; b<sub>0</sub></i>, so neither order
crosses the displayed book.

*Proof.* Each operation moves its price outward; <i>a<sub>0</sub> − ε</i> and <i>b<sub>0</sub> + ε</i> are on the grid. ∎

## Step-by-step derivation and worked example

Read the foundations above first. The executable decision is `mm_algo1v2.py`, configured by `config_mm_algo1v2.py`. The strategy key in the source application was `algo1`.

### The complete decision problem

The algorithm must choose among several possible bid/ask prices. A closer quote is easier to reach but offers less margin; a farther quote offers more margin but may never fill. Inventory changes the reference centre and sometimes permits only one side. The optimization therefore has three parts: construct a **finite feasible set**, estimate a **score** on that set, and choose the highest-scoring allowed candidate. These parts should not be conflated with an estimate of future mid-price drift.

| Symbol | Meaning |
|---|---|
| c, δ, d | inventory-adjusted centre, proposed grid distance, realized candidate distance |
| λτ, κ | arrival mass over the lifetime, decay of reach probability with distance |
| V, V<sub>ref</sub> | volume ahead, queue penalty scale |
| f, r | fee per leg, strict minimum quoted net return |
| η, J<sub>min</sub> | one-leg score penalty, strict minimum score |

The probabilities below refer to the same configured lifetime. Comparing a ten-second probability on one side to a ten-minute probability on the other would change the meaning of the score.

The diagrams below illustrate the formulas. The heatmap uses a larger grid than the nine-pair numerical example later in this document.

### Step 1 — inventory sets a reference centre

Inputs are the current book, current inventory I, band [I<sub>min</sub>,I<sub>max</sub>] and skew coefficient χ. Compute the mid S and normalized inventory x, then

<!-- equation math-inventory-centre
c=S[1-\chi(2x-1)].
-->
![Inventory centre](figures/equations/math-inventory-centre.svg)

This centre is our pricing reference, not a claim about the next market price. If inventory rises, c falls. Because every distance in the next stage is measured from c, inventory affects both sides before any candidate is scored. Invalid/nonpositive book data or centre prevent meaningful candidate generation.

![Centre movement across the inventory band](figures/fig4_centre_skew.png)

### Step 2 — build a finite set of distances

<!-- equation math-distance-grid
\delta_k=\delta_{min}\rho^{k-1},\qquad \delta_k\le\delta_{max}.
-->
![Distance grid](figures/equations/math-distance-grid.svg)

The ratio ρ is constrained to at least 1.05 and the grid is limited to 64 points. This geometric spacing allocates more candidates close to the centre and fewer far away. The algorithm is not optimizing over every real price: it searches this finite, book-anchored set.

For each distance δ, target a buy at c(1−δ). Find the first bid-book level i, from the touch outward, satisfying b<sub>i</sub>≤c(1−δ). If found, propose B=b<sub>i</sub>+ε, one tick better than that level. Its visible volume ahead is Σ<sub>j &lt; i</sub> v<sub>j</sub><sup>b</sup>. If no level is found, use floor<sub>ε</sub>(c(1−δ)) and count all inspected bid volume. Cap B at a<sub>0</sub>−ε. The ask is the mirror: first a<sub>j</sub>≥c(1+δ), quote A=a<sub>j</sub>−ε, floor it at b<sub>0</sub>+ε. Deduplicate repeated prices.

Why anchor to book levels? The distance grid proposes an economic location; the book identifies an existing queue to improve by one tick. After anchoring, recompute actual distances d<sub>b</sub>=(c−B)/c and d<sub>a</sub>=(A−c)/c. Do not score the original grid distance when the actual submitted candidate moved.

![Distance-grid targets and anchored prices](figures/fig1_grid_anchoring.png)

### Step 3 — assign a fill probability to each candidate

The fallback assumes arrivals reaching distance d are Poisson with rate λ exp(−κd). Over lifetime τ, the arrival count K has mean μ=λτ exp(−κd). Its probability mass at zero is exp(−μ)μ<sup>0</sup>/0! = exp(−μ). Therefore

<!-- equation math-poisson-reach
p(d)=P(K\ge1)=1-P(K=0)=1-\exp[-\lambda\tau e^{-\kappa d}].
-->
![Poisson reach](figures/equations/math-poisson-reach.svg)

This derivation is exact under the Poisson reach model. Reaching an order and fully filling it are not identical with finite volume and queues; the formula is a working fill approximation.

When the measured fill table is enabled, fresh and supported by enough samples, the code uses its interpolated probability instead. Otherwise it uses the fallback. The optional queue factor gives

<!-- equation math-queue-discount
p_{adjusted}=\mathrm{clip}\{p(d)e^{-V/V_{ref}},0,1\}.
-->
![Queue discount](figures/equations/math-queue-discount.svg)

V is visible volume ahead; V<sub>ref</sub> &gt; 0 sets how strongly that queue penalizes the candidate. If V<sub>ref</sub>=0, this factor is disabled. The exponential queue factor is a chosen approximation, not derived from the Poisson event count.

To verify the direction of the distance effect, let μ(d)=λτ exp(−κd). Then μ′=−κμ and p′=exp(−μ)μ′=−κμ exp(−μ)≤0. Farther quotes are less likely to fill under this model.

![Illustrative fill probability curves](figures/fig2_fill_probability.png)

### Step 4 — derive the pair score by enumerating outcomes

For each bid/ask candidate pair, compute R=(1−f)² A/B−1. Let p<sub>b</sub> and p<sub>a</sub> be its fill probabilities. Assume independent binary fills during the lifetime. Specify the score's payoff convention: both fills earn R, exactly one fill costs η, neither earns zero.

| Event | Probability under independence | Score payoff |
|---|---|---|
| both fill | p<sub>b</sub> p<sub>a</sub> | R |
| only buy | p<sub>b</sub>(1−p<sub>a</sub>) | −η |
| only sell | (1−p<sub>b</sub>)p<sub>a</sub> | −η |
| neither | (1−p<sub>b</sub>)(1−p<sub>a</sub>) | 0 |

Expectation means multiply each payoff by its probability and add:

<!-- equation math-pair-ev
J=p_bp_aR-\eta[p_b(1-p_a)+p_a(1-p_b)].
-->
![Pair ev](figures/equations/math-pair-ev.svg)

The four probabilities sum to one by expanding (p<sub>b</sub>+1−p<sub>b</sub>)(p<sub>a</sub>+1−p<sub>a</sub>). This proves J is the expected score in the specified toy payoff model. It does not prove it is actual expected portfolio profit: fill dependence, partial fills, future liquidation prices and variable adverse selection are simplified.

Keep a pair only if R>r and J>J<sub>min</sub>. The first rule enforces the quoted fee-adjusted round trip; the second insists that the fill-weighted opportunity is worthwhile. Among passing pairs choose maximal J; equal scores prefer smaller total distance. A maximum exists because the candidate set is finite. This is optimality within that candidate set and score only.

#### Why maximum spread is not maximum score

For symmetric fill probabilities p<sub>b</sub>=p<sub>a</sub>=p, expand the score:

<!-- equation math-symmetric-score
J=p^2R-2\eta p(1-p)
  =p\bigl[p(R+2\eta)-2\eta\bigr].
-->
![Symmetric score](figures/equations/math-symmetric-score.svg)

For p>0 and J<sub>min</sub>=0, positivity requires p>2η/(R+2η). A large displayed R cannot compensate for an arbitrarily small probability when η>0. If the configured score floor is positive, the threshold is stricter still. With η=0 the score is p²R, so doubling margin while reducing each side's probability by half halves the score. These statements follow from the chosen payoff model; no independence claim about real fills is established by the algebra.

If there are n<sub>b</sub> unique bid candidates and n<sub>a</sub> unique ask candidates, the paired branch evaluates at most n<sub>b</sub> n<sub>a</sub> pairs. Deduplication matters because several distances can map to the same book level. A three-point distance grid can produce fewer than three distinct prices on a side. This is also why the score must use realized d after anchoring and clipping.

![Illustrative score heatmap on a larger candidate grid](figures/fig3_ev_heatmap.png)

### Step 5 — one-sided decisions are a different branch

If x≥x<sub>hi</sub>, score asks only to avoid increasing high inventory. If x≤x<sub>lo</sub>, score bids only. In the middle, try pairs first; when none passes, try the best passing single leg.

<!-- equation math-single-side-score
R_a=(1-f)^2 A/P_{ref}-1,\quad J_a=p_a(R_a-\eta),
\qquad R_b=(1-f)^2 c/B-1,\quad J_b=p_b(R_b-\eta).
-->
![Single side score](figures/equations/math-single-side-score.svg)

The ask reference is known average acquisition price when cost-basis reference is enabled, otherwise c. The bid reference is c. The same return and score thresholds apply. A single-leg score is a comparison to a reference, not a completed buy-and-sell profit. In particular c is not a guaranteed future liquidation price.

![Illustrative return bar for one-sided quotes](figures/fig5_single_leg_bar.png)

The strategy estimates its known acquisition cost from increases of inventory while its own bid was resting. If K known-cost units at average P receive ΔI new units attributed to bid B<sub>old</sub>, the weighted-average update is

<!-- equation math-cost-basis
P_{new}=(KP+\Delta I B_{old})/(K+\Delta I).
-->
![Cost basis](figures/equations/math-cost-basis.svg)

The numerator is total attributed acquisition value; the denominator is attributed units. Inventory received without a known resting bid does not acquire an invented known cost. This inference is less informative than exchange fill-by-fill accounting.

### Step 6 — hysteresis and then execution

For an old price P0 define w(P0)=max(n<sub>ticks</sub> ε,ωP0). If the proposed price lies within that band and the old price is young enough, the strategy may retain it. It rechecks the resulting pair or single-leg return before using it. Hysteresis reduces quote churn; it does not establish that the retained pair is still the maximum-J pair or still passive after a moving market. An integrating worker must separately check order sizes and submissions.

### Complete pseudocode and what each line means

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://github.com/Alireza77n/Trading-Algorithm/raw/main/figures/listing_decide_dark.svg">
  <img alt="Typeset MM_algo1v2 algorithm listing" src="figures/listing_decide.svg">
</picture>

The strategy constructs a finite set of bid and ask candidates and attaches a fill estimate to each. Inventory near either boundary restricts the search to the side that reduces exposure. Elsewhere it scores eligible pairs, then tries individual sides if no pair qualifies. A retained previous price can differ from the newly selected candidate. The engine sizes and submits only the sides permitted by balances and existing orders.

See the [illustrated short guide](PSEUDOCODE.md) for a quick reading and the [complete procedure reference](#exact-procedure-and-edge-cases) for settings and edge cases.

Read `selection_reason`, `quote mode`, `p_bid`, `p_ask`, `expected_value`, and final bid/ask together. This reveals whether the decision was limited by the model score, one-sided inventory policy, or hysteresis. An integrating worker must separately report resource-based suppression.

### Mathematical check before the worked example

For a fixed candidate pair let <i>R</i> be its round-trip return, <i>η≥0</i> the single-fill penalty, <i>p<sub>b</sub>,p<sub>a</sub></i> the two marginal fill probabilities, and <i>u</i> the probability that both orders fill within the horizon.

1. The probabilities of a buy-only and a sell-only fill are <i>p<sub>b</sub>−u</i> and <i>p<sub>a</sub>−u</i>. These identities hold for any dependence structure.
2. Weighting both fills by <i>R</i>, one fill by <i>−η</i>, and no fill by zero gives

<!-- equation math-joint-score
J(u)=uR-\eta(p_b+p_a-2u).
-->
![Joint score](figures/equations/math-joint-score.svg)

3. The strategy uses independent fills and sets <i>u=p<sub>b</sub>p<sub>a</sub></i>. As a check on that assumption, the difference between the general score and the code's score is exactly <i>(R+2η)(u−p<sub>b</sub>p<sub>a</sub>)</i>. Thus two pairs with identical marginal fill probabilities and different joint fill probabilities can have different expected payoffs under the same payoff convention.

The grid search compares the independence-based scores after its eligibility checks. The correction above identifies what would have to be measured to assess the independence assumption.

For the complete numbered arguments, see [Propositions 4.1–4.8](#4-results-and-proofs).

### Worked example — all nine scores, then the final quote

Use the book in `example.py` and the settings stated here, I=25, χ=0.002, κ=400, λτ=1, η=0.0002 and J<sub>min</sub>=0.00001. For this teaching run choose δ<sub>min</sub>=0.002, ratio=2 and δ<sub>max</sub>=0.008. The queue penalty and fill table are disabled. The JSON key is `grid`.

**1. Centre and grid.** x=0.5 makes the inventory skew zero, so c=2,660,000. The distance grid is exactly [0.002,0.004,0.008].

**2. Anchor the first distance.** At δ=0.002, the bid target is 2,654,680. The first bid at or below it is level 4 at 2,650,000; quoting one tick above gives B=2,650,010. The ask target is 2,665,320; the first ask at or above it is level 4 at 2,670,000; quoting one tick below gives A=2,669,990. Neither opposite-touch constraint binds.

**3. Recompute distances and probabilities.** The actual first distance is 9,990/2,660,000=0.0037556391 on each side, not the proposed 0.002. Substitution gives

<!-- equation math-sample-probability
p=1-\exp[-\exp(-400\times0.0037556391)]
 \approx0.1995869934.
-->
![Sample probability](figures/equations/math-sample-probability.svg)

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
| 2,640,010 | 2,679,990 | 0.010074507 | 0.000005106 | no; below J<sub>min</sub> |
| 2,640,010 | 2,689,990 | 0.013843456 | −0.000004321 | no |
| 2,630,010 | 2,669,990 | 0.010131801 | −0.000019108 | no |
| 2,630,010 | 2,679,990 | 0.013915080 | −0.000004283 | no |
| 2,630,010 | 2,689,990 | 0.017698359 | −0.000002210 | no |

For the winner, p² is the both-fill probability and 2p(1−p) is the exactly-one-fill probability. The calculation is

<!-- equation math-sample-score
J=(0.1995869934)^2(0.002508193342)
 -0.0002\,[2(0.1995869934)(1-0.1995869934)]
 \approx0.00003601299113.
-->
![Sample score](figures/equations/math-sample-score.svg)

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
  <img alt="Flow of MM_algo1v2: the inventory sets the centre c = S(1 − χ(2x − 1)) and the centre a grid of distances δ<sub>min</sub> ρ^(k−1) up to δ<sub>max</sub>; with the order book these give candidates one tick inside book levels; the fill table or formula gives their fill probabilities p<sub>b</sub> and p<sub>a</sub>; every pair is scored by J = p<sub>b</sub> p<sub>a</sub> R − η P(one leg); the best pair is sent, with hysteresis, when R exceeds r and J exceeds J<sub>min</sub>, otherwise the best lone leg or no quote." src="figures/flow.svg">
</picture>

### 1. Setting and notation

| Symbol | Meaning | Setting |
|---|---|---|
| <i>b<sub>i</sub>, v<sup>b</sup><sub>i</sub>, a<sub>j</sub>, v<sup>a</sup><sub>j</sub></i> | book levels and volumes, level 0 the touch | the book |
| <i>D</i> | deepest level index used: <i>min(D<sub>max</sub>, n<sub>b</sub> − 1, n<sub>a</sub> − 1)</i> | `depth_max` |
| <i>S, ε</i> | mid, tick | |
| <i>x</i> | position of the inventory in its band | `inv_min`, `inv_max` |
| <i>χ</i> | skew of the centre at the band edges | `skew_perc` |
| <i>c</i> | quote centre | |
| <i>δ<sub>min</sub>, ρ, δ<sub>max</sub></i> | first distance, ratio, last distance of the grid | `grid_min_perc`, `grid_ratio`, `grid_max_perc` |
| <i>d</i> | distance of a candidate from the centre, a fraction of <i>c</i> | |
| <i>V</i> | volume ahead of a candidate in the queue | |
| <i>p(d)</i> | probability that a candidate is filled within one lifetime <i>τ</i> | fill table or formula |
| <i>κ, λτ</i> | the formula's decay per unit of distance and its fills per lifetime at the centre | `fill_kappa`, `fill_lambda_tau` |
| <i>V<sub>ref</sub></i> | queue scale; 0 = no queue factor | `fill_queue_volume_ref` |
| <i>f, r</i> | fee per leg, target net return | `commission_perc`, `exp_ret_min` |
| <i>η</i> | cost of a fill whose partner does not fill | `adverse_selection_perc` |
| <i>J<sub>min</sub></i> | floor of the expected value | `ev_min` |
| <i>x<sub>lo</sub>, x<sub>hi</sub></i> | band edges for one-sided quoting | `one_sided_lo`, `one_sided_hi` |
| <i>w(P)</i> | requote band: <i>max(n<sub>h</sub>ε, ω P)</i> | `hysteresis_ticks`, `requote_band_perc` |
| <i>T<sub>r</sub></i> | longest a kept price lives | `refresh_seconds` |

### 2. The fill model

See [the full derivation of fill probabilities, parameter estimation and execution allocation](docs/algorithms/FILL_PROBABILITY.md).

An order resting at distance <i>d</i> from the centre is reached by takers at random times. The model takes those
times to form a Poisson process of intensity <i>λ e<sup>−κ d</sup></i>: the farther the order, the rarer the
takers who reach it, exponentially. Over the order's lifetime <i>τ</i> this gives

<!-- equation math-lifetime-probability
p(d) = 1 - \exp\!\big(-\lambda\tau\, e^{-\kappa d}\big) .
-->
![Lifetime probability](figures/equations/math-lifetime-probability.svg)

When a fresh enabled `fill_table_<pair>.json` has usable buckets for the requested side, the code filters by `fill_table_min_samples`, interpolates between the surviving centres and holds the endpoint values outside their range. The standalone reader expects a table supplied separately. When
<i>V<sub>ref</sub> &gt; 0</i> the probability is multiplied by <i>e<sup>−V/V<sub>ref</sub></sup></i> for the volume <i>V</i> resting
ahead of the order.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://github.com/Alireza77n/Trading-Algorithm/raw/main/figures/fill_model_dark.svg">
  <img alt="The fill probability against the distance for the Nobitex default and two Mazdax calibrations" src="figures/fill_model.svg">
</picture>

### 3. The algorithm

#### 3.1 The centre

<!-- equation math-quoting-centre
c = S\,\big(1 - \chi\,(2x - 1)\big) .
-->
![Quoting centre](figures/equations/math-quoting-centre.svg)

#### 3.2 The grid of distances

<i>δ<sub>k</sub> = δ<sub>min</sub>ρ<sup>k−1</sup></i> for <i>k = 1, 2, …</i> while <i>δ<sub>k</sub> ≤ δ<sub>max</sub></i>, with <i>ρ</i> at least
1.05 and at most 64 points.

#### 3.3 The candidates

For each <i>δ</i> of the grid, a bid candidate:

* the target is <i>c(1 − δ)</i>; <i>i<sup>⋆</sup></i> is the first level <i>i ≤ D</i> with <i>b<sub>i</sub> ≤ c(1 − δ)</i>;
* if it exists, <i>B = b<sub>i<sup>⋆</sup></sub> + ε</i> (one tick inside the level) and <i>V = Σ<sub>i &lt; i<sup>⋆</sup></sub> v<sup>b</sup><sub>i</sub></i>;
* otherwise <i>B = ⌊ c(1−δ) ⌋<sub>ε</sub></i> and <i>V = Σ<sub>i ≤ D</sub> v<sup>b</sup><sub>i</sub></i>;
* if <i>B &gt; a<sub>0</sub> − ε</i>, then <i>B = a<sub>0</sub> − ε</i> and <i>V = 0</i>;
* its distance is <i>d = (c − B)/c</i>; a price already taken by an earlier <i>δ</i> is not repeated.

The ask candidates are the mirror image: the first level with <i>a<sub>j</sub> ≥ c(1+δ)</i>, one tick inside it, the
floor <i>A ≥ b<sub>0</sub> + ε</i>, and <i>d = (A − c)/c</i>.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://github.com/Alireza77n/Trading-Algorithm/raw/main/figures/candidates_dark.svg">
  <img alt="The cumulative book volume on each side with the anchored candidates on it and the grid targets below" src="figures/candidates.svg">
</picture>

#### 3.4 The fill probabilities

<!-- equation math-adjusted-probability
p = \mathrm{clip}\big(p(d)\, e^{-V/V_{\mathrm{ref}}},\ 0,\ 1\big)\qquad (\text{factor } 1 \text{ when } V_{\mathrm{ref}} = 0).
-->
![Adjusted probability](figures/equations/math-adjusted-probability.svg)

#### 3.5 The pairs

For a bid <i>B</i> with probability <i>p<sub>b</sub></i> and an ask <i>A</i> with probability <i>p<sub>a</sub></i>:

<!-- equation math-pair-return-score
R = (1-f)^2\,\frac{A}{B} - 1,\qquad J = p_b\, p_a\, R - \eta\,\big[p_b(1 - p_a) + p_a(1 - p_b)\big] .
-->
![Pair return score](figures/equations/math-pair-return-score.svg)

A pair passes when <i>R &gt; r</i> and <i>J &gt; J<sub>min</sub></i>. The passing pair with the largest <i>J</i> is chosen; at equal <i>J</i>,
the one with the smaller total distance.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://github.com/Alireza77n/Trading-Algorithm/raw/main/figures/pairs_dark.svg">
  <img alt="The expected value of every passing pair as a heat map over bid and ask distances, with the chosen pair ringed" src="figures/pairs.svg">
</picture>

#### 3.6 One side alone

A lone ask is judged against a reference price <i>P<sub>ref</sub></i>: the average cost of the inventory bought by
our own bids when it is known (and `cost_basis_reference` is on), else the centre. A lone bid is judged
against the centre:

<!-- equation math-single-returns
R_a = (1-f)^2\,\frac{A}{P_{\mathrm{ref}}} - 1,\quad J_a = p_a\,(R_a - \eta);\qquad
R_b = (1-f)^2\,\frac{c}{B} - 1,\quad J_b = p_b\,(R_b - \eta) .
-->
![Single returns](figures/equations/math-single-returns.svg)

A leg passes on the same two conditions. With <i>x ≥ x<sub>hi</sub></i> only asks are scored and the best passing
one is sent; with <i>x ≤ x<sub>lo</sub></i> only bids. In between the pairs are scored; when none passes, the best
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

On each side a resting price <i>P<sub>0</sub></i> is kept when the new price is within <i>w(P<sub>0</sub>)</i> of it and <i>P<sub>0</sub></i> was set less
than <i>T<sub>r</sub></i> ago, provided the kept prices still pass (the pair's <i>R &gt; r</i>, or the lone leg's against its
reference). Otherwise the new prices are sent.

### 4. Results and proofs

**Proposition 4.1 (the fill probability).** If the takers who reach an order at distance <i>d</i> arrive as a
Poisson process of intensity <i>λ e<sup>−κ d</sup></i>, the probability that at least one arrives within <i>τ</i>
is <i>p(d) = 1 − exp(−λτ e<sup>−κ d</sup>)</i>.

*Proof.* The number of arrivals within <i>τ</i> is Poisson with mean <i>μ = λτ e<sup>−κ d</sup></i>, and the
probability of none is <i>e<sup>−μ</sup></i>. ∎

**Proposition 4.2 (monotonicity).** For <i>κ &gt; 0</i> and <i>λτ &gt; 0</i>, <i>p(d)</i> decreases strictly in <i>d</i>
from <i>1 − e<sup>−λτ</sup></i> at <i>d = 0</i> toward 0. The queue factor lies in <i>(0, 1]</i>. For a pair, <i>R</i>
increases with both distances. So moving a quote away from the centre raises what a round trip earns and
lowers the chance that it happens: <i>J</i> weighs the two.

*Proof.* <i>d ↦ λτ e<sup>−κ d</sup></i> decreases strictly and <i>μ ↦ 1 − e<sup>−μ</sup></i> increases
strictly. <i>R</i> increases in <i>A</i> and decreases in <i>B</i>. ∎

**Proposition 4.3 (the score is the expected gain).** Let the two legs fill or not, independently, with
probabilities <i>p<sub>b</sub></i> and <i>p<sub>a</sub></i> within one lifetime, a completed round trip earn <i>R</i>, a lone fill cost <i>η</i>
(the expected adverse move of an unhedged leg), and no fill earn nothing. The expected gain is <i>J</i>.

*Proof.* The four outcomes have probabilities <i>p<sub>b</sub> p<sub>a</sub></i>, <i>p<sub>b</sub>(1−p<sub>a</sub>)</i>, <i>(1−p<sub>b</sub>)p<sub>a</sub></i> and <i>(1−p<sub>b</sub>)(1−p<sub>a</sub>)</i> and
gains <i>R</i>, <i>−η</i>, <i>−η</i> and <i>0</i>. ∎

The [adverse selection chapter](#adverse-selection-and-the-one-leg-penalty) derives the conditional cost, the dependence correction and the effect of the penalty on the optimizer.

**Proposition 4.4 (the volume ahead).** For an anchored bid, <i>V</i> is the volume resting at prices at least as
good as <i>B</i>, which price–time priority fills before our order. For a candidate below every level, <i>V</i> is the
volume of every level used. The ask likewise.

*Proof.* Prices are on the grid and fall strictly with depth, so for <i>i &lt; i<sup>⋆</sup></i>,
<i>b<sub>i</sub> ≥ b<sub>i<sup>⋆</sup></sub> + ε = B</i>, and <i>b<sub>i<sup>⋆</sup></sub> &lt; B</i>. For a candidate below every level,
<i>B ≤ c(1 − δ) &lt; b<sub>i</sub></i> for every <i>i ≤ D</i>. ∎

**Proposition 4.5 (new candidates are passive; returned quotes clear their bar).** Every newly constructed bid satisfies <i>B ≤ a<sub>0</sub> − ε</i>
and every newly constructed ask <i>A ≥ b<sub>0</sub> + ε</i>. A pair that is returned has <i>R &gt; r</i>, a lone leg has <i>R<sub>a</sub> &gt; r</i> or <i>R<sub>b</sub> &gt; r</i>
against its reference, also after the hysteresis.

*Proof.* The candidates are clipped at the touch (3.3; F5). The selection keeps only passing pairs and legs
(3.5, 3.6). The hysteresis keeps an old price only when the kept quote still passes; otherwise it sends the new
one (3.8). A retained old price can become marketable when the book moves; hysteresis does not re-prove passivity at the new touch. ∎

**Proposition 4.6 (a lone ask covers its cost).** Against <i>P<sub>ref</sub></i>, <i>R<sub>a</sub> &gt; r</i> if and only if

<!-- equation math-ask-price-floor
A > \frac{1 + r}{(1-f)^2}\, P_{\mathrm{ref}} = (1 + G)\, P_{\mathrm{ref}} .
-->
![Ask price floor](figures/equations/math-ask-price-floor.svg)

When <i>P<sub>ref</sub></i> is the average cost of what we bought, a lone ask that passes sells above that cost plus
both fees and the target.

*Proof.* As F2, with <i>B</i> replaced by <i>P<sub>ref</sub></i>. ∎

**Proposition 4.7 (the grid's resolution).** Every <i>δ ∈ [δ<sub>min</sub>, δ<sub>max</sub>]</i> has a grid point
<i>δ<sub>k</sub></i> with <i>δ<sub>k</sub> ≤ δ &lt; ρδ<sub>k</sub></i> (as long as the grid reaches <i>δ<sub>max</sub></i>). The search
therefore misses the best distance by less than a factor <i>ρ</i>.

*Proof.* Take <i>k</i> the largest index with <i>δ<sub>k</sub> ≤ δ</i>; then <i>δ &lt; δ<sub>k+1</sub> = ρδ<sub>k</sub></i> (or
<i>δ<sub>k</sub></i> is the last point, at most <i>δ<sub>max</sub></i> and within a factor <i>ρ</i> of it). ∎

**Proposition 4.8 (the centre).** <i>c &lt; S</i> exactly when <i>x &gt; 1/2</i>, and <i>∣c/S − 1∣ ≤ χ</i>. A long inventory
moves both legs down: the ask closer to the touch, the bid farther from it.

*Proof.* <i>c/S − 1 = −χ(2x − 1)</i> and <i>2x − 1 ∈ [−1, 1]</i>. ∎

### 5. Pseudocode

Read the [fully explained pseudocode](PSEUDOCODE.md) for all variable definitions, procedure bodies, fallback branches and output meanings. The listing below is a compact reference, not the standalone explanation.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://github.com/Alireza77n/Trading-Algorithm/raw/main/figures/listing_decide_dark.svg">
  <img alt="Listing: DECIDE of MM_algo1v2, the centre, the anchored candidates, the fill probabilities, the expected value and the choice" src="figures/listing_decide.svg">
</picture>

The grey § numbers are sections of this document. <i>B'</i> is the price of the resting bid of the previous round.

### 6. Worked example

The example book of `example.py` (USDTIRT-like, touch <i>2,659,990 / 2,660,010</i>), the live fee and target
<i>f = r = 0.25%</i>, the fill formula with <i>κ = 400</i> and <i>λτ = 1</i>, band 0 to 50, <i>χ = 0.2%</i>, grid
from 0.05 % by 1.4 to 2 % (eleven points, 0.05 % to 1.4463 %).

**Inventory 25** (<i>x = 0.5</i>, <i>c = S = 2,660,000</i>). Six bid and six ask candidates, 36 pairs, 18 of them pass.
The best is the bid <i>2,650,010</i> (one tick inside bid level 4 at <i>2,650,000</i>, 29,800 ahead) and the ask
<i>2,669,990</i>, both at <i>d = 0.3756%</i> with <i>p = 0.1996</i>: <i>R = 0.2508%</i>, <i>J = 9.99 · 10<sup>−5</sup></i>. It is also the
tightest passing pair: every pair closer in fails the bar, every pair farther out has a smaller <i>J</i>.

**Inventory 48** (<i>x = 0.96 ≥ x<sub>hi</sub></i>, <i>c = 2,655,105.6</i>). Asks only: the best is
<i>2,679,990</i> at <i>d = 0.9372%</i>, <i>p = 0.0233</i>, <i>R<sub>a</sub> = 0.4332%</i> against the centre (no known cost),
<i>J<sub>a</sub> = 1.01 · 10<sup>−4</sup></i>.

**Inventory 2** (<i>x = 0.04 ≤ x<sub>lo</sub></i>, <i>c = 2,664,894.4</i>). Bids only: <i>2,640,010</i> at <i>d = 0.9338%</i>,
<i>p = 0.0236</i>, <i>R<sub>b</sub> = 0.4385%</i>, <i>J<sub>b</sub> = 1.03 · 10<sup>−4</sup></i>.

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
| `skew_perc` | <i>χ</i> | 0.002 |
| `one_sided_lo`, `one_sided_hi` | band edges | 0.1, 0.9 |
| `cost_basis_reference` | judge a lone ask against the average cost | on |
| `ev_min` | <i>J<sub>min</sub></i> | 0.00001 |
| `adverse_selection_perc` | <i>η</i> | 0 |
| `fill_table_enabled`, `fill_table_max_age_hours`, `fill_table_min_samples` | the measured table | on, 48, 50 |
| `fill_kappa`, `fill_lambda_tau` | the formula | 400, 1 |
| `fill_queue_volume_ref` | <i>V<sub>ref</sub></i> | 0 |
| `hysteresis_ticks`, `requote_band_perc`, `refresh_seconds` | hysteresis | 5, 0.0003, 300 |
| `commission_perc`, `exp_ret_min` | <i>f</i>, <i>r</i> | 0.0025, unset (0.001, 0.0002) |
| `depth_max` | <i>D<sub>max</sub></i> | 15 (10) |

### 9. Limitations

* **Independence.** Proposition 4.3 treats the two legs as independent within a lifetime; in a trending market
  they are not (one fills, the market moves on, the other does not), which <i>η</i> prices only on average.
* **The fill model is the whole signal.** There is no forecast of the price: the quotes move with the
  inventory and the book only. An error in <i>p(d)</i> moves the chosen distance directly.
* **One lifetime.** <i>J</i> is the gain over one order lifetime; it does not see the value of resting longer or of
  the inventory carried afterwards.

### References

* M. Avellaneda, S. Stoikov, "High-frequency trading in a limit order book", *Quantitative Finance* 8 (2008),
  217–224 (exponential fill intensities).
* O. Guéant, *The Financial Mathematics of Market Liquidity*, Chapman and Hall/CRC (2016).
* Á. Cartea, S. Jaimungal, J. Penalva, *Algorithmic and High-Frequency Trading*, Cambridge University Press
  (2015).


---

## Adverse selection and the one-leg penalty

A market maker chooses which prices to offer. Other traders influence when those offers execute. The distribution of future price changes conditional on a fill can therefore differ from the distribution before observing the fill. The relevant cost depends on both **how often** a quote leaves exposure and **how large** the adverse move is given that exposure.

Throughout this chapter <i>α=η</i> denotes the same parameter as in [the formal pair model](#35-the-pairs). It is a nonnegative **return fraction**. The score is <i>J</i>, the joint fill probability is <i>u</i>, and the probability of exactly one fill is <i>q</i>. Keeping these quantities distinct matters for estimation and for interpreting the optimizer.

[`Algo1Strategy`](mm_algo1v2.py) reads <i>α</i> from `adverse_selection_perc` through `_adverse_selection` and clips it at zero. The [default configuration](config_mm_algo1v2.py) sets it to zero. The strategy takes this parameter as given during quote selection. The statistical derivations below describe how to estimate and validate a penalty **outside** the strategy.

### Information revealed by a fill

Fix the information <i>F<sub>t</sub></i> available before quoting, a candidate <i>z=(B,A)</i> and an execution policy. The policy specifies when orders become active, which executions count, and how amendments and cancellations work. All probabilities and expectations in this section condition on this information, candidate and policy. Write them as <i>Pr<sub>t</sub></i> and <i>𝔼<sub>t</sub></i>.

Let <i>D</i> denote a fill event with positive probability, <i>I<sub>D</sub></i> its indicator, and <i>Y</i> an integrable future price change defined on **all** opportunities over a common interval. The conditional law satisfies

<!-- equation math-conditional-law
\Pr_t(Y\in dy\mid D)
=\frac{\Pr_t(D\mid Y=y)}{\Pr_t(D)}\,\Pr_t(Y\in dy).
-->
![Conditional law](figures/equations/math-conditional-law.svg)

The likelihood ratio reweights the market distribution by the propensity to execute. The corresponding change in the mean is

<!-- equation math-conditional-covariance
\begin{aligned}
\mathbb E_t[Y\mid D]-\mathbb E_t[Y]
&=\frac{\mathbb E_t[I_D Y]-\Pr_t(D)\mathbb E_t[Y]}{\Pr_t(D)}\\
&=\frac{\operatorname{Cov}_t(I_D,Y)}{\Pr_t(D)}.
\end{aligned}
-->
![Conditional covariance](figures/equations/math-conditional-covariance.svg)

For the maker's bid, negative covariance lowers the conditional value of the acquired unit. For the maker's ask, positive covariance increases the value of the unit surrendered. With <i>s=+1</i> for a maker buy and <i>s=−1</i> for a maker sell, the adverse component relative to the unconditional benchmark is

<!-- equation math-adverse-component
\mathcal A_s(D)
=-s\left(\mathbb E_t[Y\mid D]-\mathbb E_t[Y]\right).
-->
![Adverse component](figures/equations/math-adverse-component.svg)

A positive <i>A<sub>s</sub></i> means that the fill selects unfavorable moves relative to that benchmark. Zero unconditional drift does not imply zero conditional drift. Conversely, an unfavorable conditional drift alone cannot identify informed trading. A common trend, latency, inventory-dependent quoting and the execution policy can all affect which observations enter the sample. The information mechanism is developed in [Glosten and Milgrom, *Bid, Ask and Transaction Prices in a Specialist Market with Heterogeneously Informed Traders*](https://milgrom.people.stanford.edu/wp-content/uploads/1984/09/Bid-Ask-and-Transaction-Prices.pdf).

### From execution value to a signed markout

Let <i>T</i> be the first relevant fill time, <i>P<sub>T</sub></i> its price, <i>M<sub>T</sub></i> the midpoint, <i>h</i> the measurement horizon after the fill and <i>c<sub>T</sub></i> the execution cost per unit. For one unit, the change in marked wealth relative to leaving the inventory unchanged is

<!-- equation math-wealth-markout
\begin{aligned}
\Delta W_s(h)
&=s(M_{T+h}-P_T)-c_T\\
&=\underbrace{s(M_T-P_T)}_{\text{execution relative to midpoint}}
+\underbrace{s(M_{T+h}-M_T)}_{\text{movement after execution}}-c_T.
\end{aligned}
-->
![Wealth markout](figures/equations/math-wealth-markout.svg)

The second term measures the price move borne by the new exposure. Normalize it by a positive midpoint to compare observations across price levels. Define the signed midpoint return <i>m<sub>h</sub></i> and the corresponding loss <i>L<sub>h</sub></i> by

<!-- equation math-signed-loss
m_h=s\frac{M_{T+h}-M_T}{M_T},
\qquad L_h=-m_h,
\qquad
\frac{\Delta W_s(h)}{M_T}
=s\frac{M_T-P_T}{M_T}-L_h-\frac{c_T}{M_T}.
-->
![Signed loss](figures/equations/math-signed-loss.svg)

Both a falling midpoint after a buy and a rising midpoint after a sell give <i>L<sub>h</sub>&gt;0</i>. This convention uses the maker's side. The [SEC research discussion of signed midpoint changes](https://www.sec.gov/files/marketstructure/research/dera_wp_tick_size-market_quality.pdf#page=11) gives background on using price impact as a proxy for adverse selection. The simple return and horizon here define our own measurement convention.

The random time <i>T</i> exists only on filled observations. Thus a fill-time markout cannot simply be substituted for <i>Y</i> in the preceding covariance identity. A comparison with unfilled opportunities needs a common measurement clock and an explicit benchmark. In particular, assigning a zero move to every unfilled quote changes the estimand.

### Derivation of the pair objective

Let <i>X<sub>b</sub>,X<sub>a</sub>∈{0,1}</i> indicate whether the bid and ask fill within the same decision horizon <i>τ</i>. Define

<!-- equation math-marginal-joint-fills
p_b=\mathbb E_t[X_b],\qquad p_a=\mathbb E_t[X_a],
\qquad u=\mathbb E_t[X_bX_a].
-->
![Marginal joint fills](figures/equations/math-marginal-joint-fills.svg)

For the event <i>O={X<sub>b</sub>+X<sub>a</sub>=1}</i>, the unmatched exposure indicator has three equivalent forms.

<!-- equation math-exposure-identity
\begin{aligned}
I_O&=X_b(1-X_a)+(1-X_b)X_a\\
&=|X_b-X_a|=(X_b-X_a)^2,\\
q&=\mathbb E_t[I_O]=p_b+p_a-2u.
\end{aligned}
-->
![Exposure identity](figures/equations/math-exposure-identity.svg)

The square identity uses binary fills. In particular <i>q</i> measures the probability of imbalance, whereas <i>p<sub>b</sub>−p<sub>a</sub></i> measures its expected **direction**. Equal marginal probabilities can give zero expected direction and substantial unmatched exposure.

Under the payoff convention of [Proposition 4.3](#4-results-and-proofs), a completed pair earns the quoted net return <i>R</i>, an unmatched fill incurs <i>α</i>, and an unfilled pair earns zero. The random score <i>G</i> and its expectation are

<!-- equation math-binary-payoff
\begin{aligned}
R(B,A)&=(1-f)^2\frac{A}{B}-1,\\
G&=R X_bX_a-\alpha I_O,\\
J(u,\alpha)&=\mathbb E_t[G]=uR-q\alpha\\
&=(R+2\alpha)u-\alpha(p_b+p_a).
\end{aligned}
-->
![Binary payoff](figures/equations/math-binary-payoff.svg)

The multiplication by <i>q</i> follows from conditional expectation. For <i>q&gt;0</i>, define the untruncated conditional loss <i>μ<sub>O</sub>=𝔼<sub>t</sub>[L<sub>h</sub>∣ O]</i>. Interpret <i>I<sub>O</sub> L<sub>h</sub></i> as zero outside <i>O</i>. Then

<!-- equation math-conditional-cost
\mathbb E_t[I_O L_h]=q\mu_O.
-->
![Conditional cost](figures/equations/math-conditional-cost.svg)

A penalty already averaged across **all** attempts would include the event probability. Multiplying that quantity by <i>q</i> again would count the probability twice. The code prices an unmatched outcome using a fixed nonnegative charge. Equality to the untruncated average markout cost requires the charge to equal <i>μ<sub>O</sub></i>.

The implementation of `pair_value` sets <i>u=p<sub>b</sub>p<sub>a</sub></i>, yielding

<!-- equation math-expected-pair-score
\boxed{J=p_bp_aR-\alpha\left[p_b(1-p_a)+(1-p_b)p_a\right]}.
-->
![Expected pair score](figures/equations/math-expected-pair-score.svg)

This is an expected score under the assigned outcomes. A midpoint markout omits the initial execution edge and costs of an unmatched leg, and a binary pair payoff omits partial quantities and the timing of later exits. The score does not establish an identity with [realized PnL attribution](docs/algorithms/PNL_ATTRIBUTION.md).

### Dependence and what the marginals identify

With <i>γ=Cov<sub>t</sub>(X<sub>b</sub>,X<sub>a</sub>)</i>, the joint fill probability is <i>u=p<sub>b</sub>p<sub>a</sub>+γ</i>. At fixed <i>R,α</i> the exact score error from imposing independence is

<!-- equation math-dependence-correction
J(u,\alpha)-J(p_bp_a,\alpha)=(R+2\alpha)\gamma.
-->
![Dependence correction](figures/equations/math-dependence-correction.svg)

Nonnegativity of the four outcome probabilities implies the sharp bounds

<!-- equation math-joint-bounds
\begin{aligned}
u_-&=\max(0,p_b+p_a-1)\le u\le\min(p_b,p_a)=u_+,\\
|p_b-p_a|&\le q\le\min(p_b+p_a,\,2-p_b-p_a).
\end{aligned}
-->
![Joint bounds](figures/equations/math-joint-bounds.svg)

Every <i>u</i> in this interval defines valid masses <i>u,p<sub>b</sub>−u,p<sub>a</sub>−u,1−p<sub>b</sub>−p<sub>a</sub>+u</i>, which proves sharpness. Since <i>J</i> is affine in <i>u</i>, its minimum and maximum occur at the endpoints. When <i>R+2α≥0</i>,

<!-- equation math-score-bounds
J(u_-,\alpha)\le J(u,\alpha)\le J(u_+,\alpha).
-->
![Score bounds](figures/equations/math-score-bounds.svg)

Reverse the endpoints when the slope is negative. The lower bound tests whether the score clears its floor under every admissible dependence structure **for a fixed conditional charge**. The code uses the independence estimate. A change in execution policy can change both <i>u</i> and the conditional loss distribution.


### Estimating the conditional penalty

Keep the fill horizon <i>τ</i> distinct from the markout horizon <i>h</i>. The former determines membership in <i>O</i>. The latter determines the endpoint of the return measured from the first qualifying fill. If <i>T+h&lt;t+τ</i>, the markout can be known before the eventual one-sided status is known. A training observation is usable only after both quantities have been determined.

The following construction estimates a constant penalty for a specified population of submitted pairs. It is an offline calibration method. The strategy class has no markout estimator.

For decision <i>i</i>, let <i>D<sub>i</sub></i> indicate that both orders were submitted, <i>O<sub>i</sub></i> indicate that only one side executed within the horizon, and <i>V<sub>i</sub></i> indicate valid midpoint observations. Count the decision once, using its first fill on the executed side. Set

<!-- equation math-eligible-estimator
W_i=D_i O_i V_i,\qquad
N=\sum_i W_i,\qquad
\widehat\mu=\frac{\sum_{i:W_i=1}L_{i,h}}{N},
\qquad \widehat\alpha=[\widehat\mu]_+,
\qquad [x]_+=\max(0,x).
-->
![Eligible estimator](figures/equations/math-eligible-estimator.svg)

When <i>N=0</i>, the sample does not identify a penalty. A fallback parameter must be declared separately. Missing midpoint observations can select a different population. Estimating the full conditional mean from complete records requires the missingness mechanism to preserve that mean or an explicit correction.

**Why average before truncating?** For a square-integrable loss, the constant that minimizes conditional squared prediction error subject to nonnegativity satisfies

<!-- equation math-conditional-squared-error
\begin{aligned}
\mathbb E[(L_h-a)^2\mid W=1]
&=\operatorname{Var}(L_h\mid W=1)+(\mu-a)^2,\\
\mu&=\mathbb E[L_h\mid W=1],\\
\arg\min_{a\ge0}\mathbb E[(L_h-a)^2\mid W=1]&=[\mu]_+.
\end{aligned}
-->
![Conditional squared loss equals variance plus squared bias. The optimal nonnegative penalty is the positive part of the mean loss.](figures/equations/math-conditional-squared-error.svg)

The cross term vanishes by centering at <i>μ</i>. Replacing conditional expectations with empirical averages gives <i>α̂</i>. This proves optimality under squared prediction error alone. The constrained estimator gives no credit for a favorable mean. Convexity of the positive part implies

<!-- equation math-positive-part-inequality
\left[\mathbb E[L_h\mid W=1]\right]_+
\le \mathbb E[[L_h]_+\mid W=1].
-->
![Positive part inequality](figures/equations/math-positive-part-inequality.svg)

The right side discards favorable moves before averaging. It estimates downside alone. To see the role of frequency and severity separately, define <i>π<sub>−</sub>,π<sub>+</sub></i> as the conditional probabilities of negative and positive <i>m<sub>h</sub></i>, and <i>d<sub>−</sub>,d<sub>+</sub></i> as their conditional mean absolute magnitudes. Terms with zero mass contribute zero. Then

<!-- equation math-loss-frequency-severity
\alpha_{\mathrm{net}}=[\pi_-d_- - \pi_+d_+]_+.
-->
![Loss frequency severity](figures/equations/math-loss-frequency-severity.svg)

**Pooling the two sides.** For a qualifying pair, let <i>μ<sub>b</sub>,μ<sub>a</sub></i> denote the untruncated conditional mean losses for bid-only and ask-only fills. With complete observations and <i>q&gt;0</i>, the law of total expectation gives

<!-- equation math-side-mixture
\mu_O=\frac{(p_b-u)\mu_b+(p_a-u)\mu_a}{q}.
-->
![Side mixture](figures/equations/math-side-mixture.svg)

A pooled estimate depends on the mixture of sides. A constant fitted across states also depends on which quotes the training policy submitted. Writing <i>Z</i> for market state and quote choice, the population mean over valid training observations is

<!-- equation math-policy-mixture
\mathbb E[L_h\mid W=1]
=\int \mathbb E[L_h\mid W=1,Z=z]\,dP(z\mid W=1).
-->
![Policy mixture](figures/equations/math-policy-mixture.svg)

A change in quote placement, latency, queue priority, lifetime or amendment rules can alter either factor. The same qualification applies when transferring a coefficient fitted to submitted pairs to the strategy's single-order branch.

**Observation weights.** If the aim is loss per unit of exposed notional, let <i>w<sub>i</sub>&gt;0</i> be the chosen exposure weights. For the same eligible sample,

<!-- equation math-weighted-loss
\widehat\mu_w=\frac{\sum_{i:W_i=1}w_i L_{i,h}}{\sum_{i:W_i=1}w_i}.
-->
![Weighted loss](figures/equations/math-weighted-loss.svg)

Equal weighting estimates a typical qualifying decision. Notional weighting estimates the loss on a typical unit of exposed capital. In the population, the difference between the two raw means equals <i>Cov(w,L<sub>h</sub>∣ W=1)/𝔼[w∣ W=1]</i>. The weighting convention must match the quantity the score is meant to predict.

### How the penalty controls quote selection

Fix the book, inventory, candidate set, fee, fill probabilities and reference prices. The following results concern the selection stage before price retention. Write <i>r</i> for the strict return bar and <i>J<sub>min</sub></i> for `ev_min`. For candidate <i>k</i>, define

<!-- equation math-pair-intercept
g_k=u_kR_k,\qquad q_k=p_{b,k}+p_{a,k}-2u_k,\qquad
J_k(\alpha)=g_k-q_k\alpha.
-->
![Pair intercept](figures/equations/math-pair-intercept.svg)

The implementation uses <i>u<sub>k</sub>=p<sub>b,k</sub>p<sub>a,k</sub></i>. For any fixed nonnegative <i>q<sub>k</sub></i> the marginal effect and finite change are exact.

<!-- equation math-penalty-slope
\frac{\partial J_k}{\partial\alpha}=-q_k,\qquad
J_k(\alpha+\Delta)-J_k(\alpha)=-q_k\Delta.
-->
![Penalty slope](figures/equations/math-penalty-slope.svg)

The intercept is the expected spread contribution. The magnitude of the slope is the probability of unmatched exposure. Thus identical increases in the penalty change different candidate scores by different amounts.

#### Eligibility and the required spread

A pair must pass **both** <i>R<sub>k</sub>&gt;r</i> and <i>J<sub>k</sub>&gt;J<sub>min</sub></i>. For <i>q<sub>k</sub>&gt;0</i>, the second test is equivalent to

<!-- equation math-penalty-cutoff
\alpha<\alpha_k^{\mathrm{crit}}
=\frac{u_k R_k-J_{\min}}{q_k}.
-->
![Penalty cutoff](figures/equations/math-penalty-cutoff.svg)

Equality fails. A nonpositive cutoff excludes every allowed penalty. If <i>q<sub>k</sub>=0</i>, the score is independent of the penalty and the test reduces to <i>u<sub>k</sub>R<sub>k</sub>&gt;J<sub>min</sub></i>. If <i>u<sub>k</sub>=0</i>, the score is <i>−q<sub>k</sub>α</i> and cannot clear a nonnegative floor.

For <i>u<sub>k</sub>&gt;0</i> and <i>0≤ f&lt;1</i>, both requirements can instead be expressed as a strict bound on the quote ratio.

<!-- equation math-quote-ratio-floor
\begin{aligned}
R_k &> \max\left\{r,\frac{J_{\min}+q_k\alpha}{u_k}\right\},\\
\frac{A_k}{B_k}
&>\frac{1+\max\left\{r,(J_{\min}+q_k\alpha)/u_k\right\}}{(1-f)^2}.
\end{aligned}
-->
![Quote ratio floor](figures/equations/math-quote-ratio-floor.svg)

When the score constraint binds, the required net return rises at rate <i>q<sub>k</sub>/u<sub>k</sub></i> with respect to <i>α</i>. A wider spread changes the fill probabilities too. These bounds compare fixed candidates and do not prescribe a mechanical price adjustment.

#### Ranking, switching and rejection

For two return-eligible candidates with <i>q<sub>i</sub>≠ q<sub>j</sub></i>, their scores cross at

<!-- equation math-switching-point
\alpha_{ij}=\frac{g_i-g_j}{q_i-q_j},\qquad
J_i-J_j=(q_i-q_j)(\alpha_{ij}-\alpha).
-->
![Switching point](figures/equations/math-switching-point.svg)

A crossing matters only if it lies in the feasible penalty domain, both scores pass and no other candidate dominates them. Equal slopes preserve the ranking of the intercepts. For equal passing scores the code prefers the smaller total distance, then the first encountered candidate.

Let <i>K</i> be the finite set of pairs that pass the return bar. Introduce the floor as a comparison level and define

<!-- equation math-optimal-envelope
V(\alpha)=\max\left(\{J_{\min}\}\cup
\{g_k-q_k\alpha:k\in\mathcal K\}\right).
-->
![Optimal envelope](figures/equations/math-optimal-envelope.svg)

A pair is available precisely when <i>V(α)&gt;J<sub>min</sub></i>. The floor is a decision threshold, not a payoff from abstaining. As the maximum of finitely many affine nonincreasing functions, <i>V</i> is convex, continuous, piecewise linear and nonincreasing. Where a single pair is the unique maximizer above the floor, <i>V'(α)=−q<sub>k</sub></i>.

**Monotonicity of selected exposure.** Let <i>α<sub>1</sub>&lt;α<sub>2</sub></i> and suppose pairs <i>i,j</i> win at the respective penalties. Optimality at each penalty gives

<!-- equation math-revealed-preference
\begin{aligned}
g_i-q_i\alpha_1&\ge g_j-q_j\alpha_1,\\
g_j-q_j\alpha_2&\ge g_i-q_i\alpha_2.
\end{aligned}
-->
![Revealed preference](figures/equations/math-revealed-preference.svg)

Adding cancels the intercepts and yields <i>(q<sub>i</sub>−q<sub>j</sub>)(α<sub>2</sub>−α<sub>1</sub>)≥0</i>, hence <i>q<sub>j</sub>≤ q<sub>i</sub></i>. A higher penalty can only preserve or reduce the **modeled** one-sided probability of the winning pair in this fixed search. The proof does not order realized imbalances, quote distances or profits over a replay where earlier decisions change inventory and the future candidate set.

#### Sensitivity to fill estimates

Under independence the score can be expanded as

<!-- equation math-expanded-score
J=(R+2\alpha)p_bp_a-\alpha(p_b+p_a).
-->
![Expanded score](figures/equations/math-expanded-score.svg)

Holding the other inputs fixed gives

<!-- equation math-probability-gradient
\begin{aligned}
\partial_{p_b}J&=(R+2\alpha)p_a-\alpha,\\
\partial_{p_a}J&=(R+2\alpha)p_b-\alpha,\\
\partial_R J&=p_bp_a,\qquad \partial_\alpha J=-q.
\end{aligned}
-->
![Probability gradient](figures/equations/math-probability-gradient.svg)

When <i>R+2α&gt;0</i>, increasing the bid fill probability improves the score exactly when <i>p<sub>a</sub>&gt;α/(R+2α)</i>. The opposite side must be sufficiently likely to execute. The symmetric result holds for the ask.

For a differentiable parameter <i>z</i> affecting the candidate, the total derivative is

<!-- equation math-total-derivative
\frac{dJ}{dz}
=p_bp_aR'
+\left[(R+2\alpha)p_a-\alpha\right]p_b'
+\left[(R+2\alpha)p_b-\alpha\right]p_a'
-q\alpha'.
-->
![Total derivative](figures/equations/math-total-derivative.svg)

The last term vanishes for a fixed configured penalty. The derivative describes local trade-offs in a smooth relaxation. The implementation searches a discrete tick grid.


### Single orders, retention and residual risk

The [single-order branch](#36-one-side-alone) deliberately offers one side. There is no partner leg. With side <i>s</i>, execution probability <i>p<sub>s</sub></i> and reference-based return <i>R<sub>s</sub></i>, `single_value` uses

<!-- equation math-single-penalty
J_s=p_s(R_s-\alpha),\qquad \frac{\partial J_s}{\partial\alpha}=-p_s.
-->
![Single penalty](figures/equations/math-single-penalty.svg)

For <i>p<sub>s</sub>&gt;0</i>, acceptance requires <i>R<sub>s</sub>&gt;r</i> and <i>α&lt;R<sub>s</sub>−J<sub>min</sub>/p<sub>s</sub></i>. For <i>p<sub>s</sub>=0</i>, the score equals zero and the strict floor still applies. A common configuration coefficient therefore influences both pair selection and inventory-reducing orders. Their conditional execution costs need not coincide.

The strategy can try a single side when no pair passes and can restrict the search to one side near an inventory boundary. The pair monotonicity proof applies within a fixed pair search. It does not extend across these priority rules. [Hysteresis](#38-hysteresis) may also retain a previous price after selection without re-estimating its fill probability. The resulting quote is not necessarily the maximizer of a fresh score at the retained price.

To see the remaining quantity risk, let <i>Q<sub>b</sub>,Q<sub>a</sub>∈[0,1]</i> be the fractions filled on two legs of equal intended size. Then

<!-- equation math-residual-quantity
Q_{\mathrm{matched}}=\min(Q_b,Q_a),\qquad
Q_{\mathrm{open}}=|Q_b-Q_a|=Q_b+Q_a-2Q_{\mathrm{matched}}.
-->
![Residual quantity](figures/equations/math-residual-quantity.svg)

For binary fills these reduce to <i>X<sub>b</sub>X<sub>a</sub></i> and <i>I<sub>O</sub></i>. Under partial fills, a positive residual can remain even when both sides execute. A quantity-aware research objective, under a common return normalization, would use

<!-- equation math-quantity-score
\mathbb E_t\!\left[
R Q_{\mathrm{matched}}
-L_b(Q_b-Q_a)_+
-L_a(Q_a-Q_b)_+
\right],
-->
![Quantity score](figures/equations/math-quantity-score.svg)

where <i>L<sub>b</sub>,L<sub>a</sub></i> are per-unit losses on the respective residual exposures. This expression illustrates what the binary score omits. It is not implemented. The configured penalty neither forces an offsetting fill nor liquidates open inventory. Applying it again to the cash ledger would introduce an artificial charge.

### Estimation error and decision stability

Suppose a calibration supplies a nonnegative interval <i>[α<sub>−</sub>,α<sub>+</sub>]</i> while the book, return and fill probabilities remain fixed. Let <i>m<sub>k</sub>(α)=J<sub>k</sub>(α)−J<sub>min</sub></i> be the margin over the score floor. Then

<!-- equation math-margin-bounds
m_k(\alpha_+)\le m_k(\alpha)\le m_k(\alpha_-).
-->
![Margin bounds](figures/equations/math-margin-bounds.svg)

A return-eligible pair passes throughout the interval if its lower score margin is strictly positive. It fails throughout if its upper score margin is nonpositive. Otherwise the estimated cost can change the decision. For a strict winner <i>i</i> at <i>α̂</i>, write <i>δ</i> for a bound on the absolute estimation error. The inequalities

<!-- equation math-winner-stability
\begin{aligned}
J_i(\widehat\alpha)-J_{\min}&>q_i\delta,\\
J_i(\widehat\alpha)-J_j(\widehat\alpha)&>|q_i-q_j|\delta
\quad\text{for every other return-eligible }j
\end{aligned}
-->
![Winner stability](figures/equations/math-winner-stability.svg)

are sufficient for the winner to remain admissible and strictly preferred. This follows by bounding the absolute change in each affine difference. Small margins identify decisions sensitive to calibration error even when the average estimated loss changes little.

**Validation.** Fit a penalty only on decisions whose fill windows and markouts have ended before the evaluation period. Preserve temporal order. Overlapping markouts and repeated fills can induce dependence, so estimate uncertainty over chronological blocks or sessions. Evaluate the joint fill and unmatched frequencies separately from conditional signed returns. Compare the resulting score margins, actual residual quantities, turnover, fees and realized trading results under the same execution policy. The purpose is to test both the probabilities and the cost assigned when exposure occurs.

---

## Exact procedure and edge cases

**Purpose:** construct a finite set of possible prices, estimate their fill probabilities, and choose the best admissible pair or single side. Source: [mm_algo1v2.py](mm_algo1v2.py), class `Algo1Strategy` (production key `algo1`). The meaning of “best” is the explicitly defined score below.


### Reading map

Start with the symbol table and the numbered main algorithm. Then consult the procedure reference for an operation's exact steps and edge cases. A **return** ends the current procedure; **continue** skips one loop item; **break** ends a loop. The arrow ← means “assign this value”. “No value” is absence, not zero.

### Symbols for the main algorithm

| Symbol | Read it as | Unit |
|---|---|---|
| <i>b<sub>0</sub>, a<sub>0</sub></i> | Best bid and best ask in the market | Quote currency per base unit |
| <i>s=(b<sub>0</sub>+a<sub>0</sub>)/2</i> | Current mid-price | Price |
| <i>q, q<sub>min</sub>, q<sub>max</sub></i> | Current inventory and its configured lower/upper bounds | Base units |
| <i>x</i> | Inventory position inside that band, clipped to [0,1] | Fraction |
| <i>f, r</i> | Fee per transaction leg and strict minimum quoted net return | Fractions |
| <i>ε</i> | Smallest allowed price increment, called the tick | Price |
| <i>B, A</i> | Our proposed buy price and sell price | Price |

The normal inventory fraction is

<!-- equation math-inventory-position
x=\min\!\left(1,\max\!\left(0,\frac{q-q_{\min}}{q_{\max}-q_{\min}}\right)\right).
-->
![Inventory position](figures/equations/math-inventory-position.svg)

If the inventory band or calculation is invalid, the modern helper uses x = 0.5. The prototype explicitly uses the unclipped fraction instead. A quote is accepted only when its required checks pass; “return no quote” ends the current pricing round.


#### Main algorithm: select a profitable pair or one side

| Additional symbol | Meaning |
|---|---|
| <i>χ, c</i> | Inventory-skew strength and the resulting reference price |
| <i>p<sub>b</sub>, p<sub>a</sub></i> | Estimated fill probabilities of one bid and one ask candidate |
| <i>α, J<sub>min</sub></i> | Penalty for an unmatched fill and strict score floor |
| <i>x<sub>lo</sub>,x<sub>hi</sub></i> | Lower and upper inventory thresholds for one-sided selection |

##### 1. Update the remembered acquisition cost.

Compare current inventory with the previous observation. Attribute an increase to the remembered bid only when that bid exists; reduce attributed units on a decrease. Existing holdings initially have unknown cost. The full update is specified under “Update cost”.

##### 2. Validate the book.

Require usable depth, positive best prices and a best ask strictly above the best bid. On failure, clear remembered quotes and return no quote.

##### 3. Set the inventory-adjusted reference.

Compute x, then:

<!-- equation math-centre-update
c=s\,[1-\chi(2x-1)].
-->
![Centre update](figures/equations/math-centre-update.svg)

If c is nonpositive, return no quote. Larger inventory lowers c, making selling more attractive and buying less attractive.

##### 4. Build the candidate prices.

Visit the configured geometric sequence of distances. For each distance, find a corresponding book level and move one tick inside it; if no level qualifies, use a synthetic tick-rounded price. Enforce opposite-touch passivity, remove duplicate prices and estimate each candidate's fill probability. “Build candidates” and “Fill probability” below define all these operations.

##### 5. Choose the comparison references.

For a sell-only decision, use the known acquisition cost when enabled and available; otherwise use c. For a buy-only decision, always use c.

##### 6. Choose the permitted search.


- If <i>x≥ x<sub>hi</sub></i> and sell candidates exist, examine sell candidates only.
- Otherwise, if <i>x≤ x<sub>lo</sub></i> and buy candidates exist, examine buy candidates only.
- Otherwise, examine every bid/ask pair first. If none passes, examine individual sells followed by individual buys.
- An inventory-edge branch does not fall back to the opposite side.

##### 7. Score, filter and rank.

For a pair, calculate its quoted net return R and score J:

<!-- equation math-required-net-return
R=(1-f)^2\frac{A}{B}-1,
-->
![Required net return](figures/equations/math-required-net-return.svg)

<!-- equation math-pair-objective
J=p_b p_a R-\alpha\,[p_b(1-p_a)+p_a(1-p_b)].
-->
![Pair objective](figures/equations/math-pair-objective.svg)

The first term rewards two fills; the second penalizes exactly one fill. Keep only candidates with <i>R&gt; r</i> and <i>J&gt; J<sub>min</sub></i>. Choose the largest score; ties prefer the smaller combined distance.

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
