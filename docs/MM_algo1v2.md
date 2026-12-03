# MM_algo1v2 | Expected-value grid

## Pseudocode

### One engine round

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://github.com/Alireza77n/Trading-Algorithm/raw/main/docs/figures/listing1_round_dark.svg">
  <img alt="Typeset listing of a MM_algo1v2 engine round from market data to submitted limit orders" src="figures/listing1_round.svg">
</picture>

**What each line does:**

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

### Quote decision

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://github.com/Alireza77n/Trading-Algorithm/raw/main/docs/figures/listing2_decide_dark.svg">
  <img alt="Typeset DECIDE listing for MM_algo1v2, with numbered steps and formulas" src="figures/listing2_decide.svg">
</picture>

**What each line does:**

1. Update acquisition cost if a resting bid added inventory.
2. Find the depth that is available on both book sides.
3. Stop if depth is unusable or the book is crossed.
4. Move the midpoint according to inventory position.
5. Try each configured candidate distance from that centre.
6. Choose a bid one tick inside a suitable book level, or round the target.
7. Choose an ask one tick inside a suitable book level, or round the target.
8. Keep the bid below the best ask and the ask above the best bid.
9. Estimate each candidate's chance of filling.
10. Near the upper inventory limit, consider only a sell.
11. Near the lower inventory limit, consider only a buy.
12. Evaluate each remaining buy and sell pair.
13. Reward two fills after fees and penalize an unmatched fill.
14. Choose the highest-scoring pair that clears the return and score bars.
15. If no pair qualifies, use a feasible single side or no quote.
16. Check whether the new price is close to the last price on each side.
17. Keep that last price only while it is recent and still clears the bar.
18. Return the selected bid, ask, or single side.

[Step-by-step mathematics](https://github.com/Alireza77n/Limit-Order-Book/blob/base-algorithms/MM_algo1v2/MATHEMATICS.md) · [Formal proofs](https://github.com/Alireza77n/Limit-Order-Book/blob/base-algorithms/MM_algo1v2/MATHEMATICS.md#4-results-and-proofs) · [Branch implementation reference](https://github.com/Alireza77n/Limit-Order-Book/blob/base-algorithms/MM_algo1v2/MATHEMATICS.md#recorded-exchange-implementation-and-evaluation)
