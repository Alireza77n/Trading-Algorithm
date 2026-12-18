# MM_algo1v2 | Expected-value grid

## Quote decision

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://github.com/Alireza77n/Trading-Algorithm/raw/main/figures/listing_decide_dark.svg">
  <img alt="Typeset DECIDE listing for MM_algo1v2, with numbered steps and formulas" src="figures/listing_decide.svg">
</picture>

The numbers below match the lines in the listing above. Each line has one short explanation.

### What each numbered line does

1. **Update acquisition cost.** If a resting bid filled, add the new inventory at its purchase price to the cost basis.
2. **Check the book.** Find depth usable on both sides and stop if the book is crossed or too shallow.
3. **Set the centre.** Move the midpoint according to where inventory sits inside its allowed range.
4. **Try grid distances.** Generate candidate quote distances between the configured minimum and maximum.
5. **Choose a bid.** Anchor each buy candidate one tick inside a suitable book level, or round the target price.
6. **Choose an ask.** Do the same on the sell side, one tick inside a suitable ask level.
7. **Stay passive.** Keep the bid below the best ask and the ask above the best bid.
8. **Estimate fills.** For each candidate, estimate its chance of filling and adjust for queue position.
9. **Handle high inventory.** Near the upper inventory limit, consider only a sell order that passes its checks.
10. **Handle low inventory.** Near the lower limit, consider only a buy order that passes its checks.
11. **Compare pairs.** Evaluate every remaining bid and ask combination. See [fill probabilities, calibration and the optimization proof](docs/algorithms/FILL_PROBABILITY.md).
12. **Score each pair.** Reward two fills after fees and apply the [adverse selection penalty](MATHEMATICS.md#adverse-selection-and-the-one-leg-penalty) to the probability of exactly one fill.
13. **Pick the best valid pair.** Choose the highest score among pairs clearing both return and score thresholds.
14. **Use a one-sided fallback.** If no pair qualifies, choose a passing single side or return no quote.
15. **Avoid needless replacement.** Keep a recent old price on each side when it is close and still passes the checks.
16. **Return the quote.** Pass the chosen bid, ask, or single side to the order-handling worker.

## Decision path

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://github.com/Alireza77n/Trading-Algorithm/raw/main/figures/flow_dark.svg">
  <img alt="Overview of the MM_algo1v2 decision" src="figures/flow.svg">
</picture>

## From quote prices to submitted orders

The strategy above returns prices. The following listing shows the order-handling contract used when these prices are integrated with a worker. It is an execution specification; the standalone code in this repository does **not** connect to an exchange or place orders.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://github.com/Alireza77n/Trading-Algorithm/raw/main/figures/listing_round_dark.svg">
  <img alt="Numbered engine round from order book to limit-order submission" src="figures/listing_round.svg">
</picture>

**What each numbered line does:**

1. Load the saved demo settings for this round.
2. Read the current book and its best bid and ask.
3. Skip this round if the book is missing or incomplete.
4. Inspect each order we already have resting.
5. In demo mode, mark an order filled when the market crosses its price, subject to the side's size limit.
6. Cancel resting orders that exceeded their maximum age.
7. Read inventory, including coins reserved by open sell orders.
8. Ask the strategy for a bid and ask using Listing 2.
9. If the strategy returns nothing, record the round and stop.
10. Check recent price movement and pause the side exposed to a strong trend.
11. Process the sell side, then the buy side.
12. For a paused side, cancel its orders and skip new submission.
13. Skip this side if the strategy supplied no price for it.
14. Use the strategy's ask or bid as this side's proposed limit price.
15. Cancel this side's orders whose prices are too far from the proposal.
16. If a close order remains, keep it and avoid a duplicate.
17. Adjust target buy and sell sizes according to inventory position.
18. Cap a sell by free inventory and a buy by available cash.
19. Submit the limit order only if minimum size and other caps pass.
20. Record what happened in the round.

In demo mode, submission creates a paper order; in live mode, it sends a limit-order request to the exchange. Only an accepted order ID is tracked as submitted. A fill is recorded later.

The quote decision and order execution are separate. A returned price can fail sizing, balance, lifetime, or venue checks; submission is recorded only after the exchange accepts an order ID. A later fill is a different event.

## Short visual walkthrough

1. **Inventory changes the centre.** The same book can lead to different quotes at different inventory levels.

   ![Inventory shifts the quote centre](figures/fig4_centre_skew.png)

2. **Grid targets become book prices.** Each distance is anchored to a suitable level, one tick inside it.

   ![Candidate grid anchored to book levels](figures/fig1_grid_anchoring.png)

3. **Each price gets a fill estimate.** The Poisson fallback declines with distance; a supported measured table can replace it.

   ![Fill probabilities across distance](figures/fig2_fill_probability.png)

4. **Compare admissible pairs.** The score combines the two-fill return with the cost of exactly one fill. The chart illustrates a larger grid than the nine-pair example in the mathematics document.

   ![Expected-value heatmap for candidate pairs](figures/fig3_ev_heatmap.png)

5. **At an inventory edge, evaluate only the reducing side.** A lone leg must pass its return and score bars against a reference price.

   ![Return bar for a one-sided quote](figures/fig5_single_leg_bar.png)

[Step-by-step mathematics, proofs, examples, and figures](MATHEMATICS.md)
