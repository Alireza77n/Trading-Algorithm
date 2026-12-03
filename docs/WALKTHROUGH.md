# MM_algo1v2 | Short walkthrough

[Typeset pseudocode and stage explanations](MM_algo1v2.md) · [Mathematical reference](https://github.com/Alireza77n/Limit-Order-Book/blob/base-algorithms/MM_algo1v2/MATHEMATICS.md)

## The decision in one picture

![How candidate prices sit near book levels](figures/fig1_grid_anchoring.png)

## From input to order

### 1. Read the state

Read the book, balances and resting orders. Update remembered acquisition cost when inventory changes.

### 2. Build candidates

Move the reference price with inventory. At each configured distance, place candidate prices one tick inside eligible book levels.

### 3. Estimate fills

Use a recent fill table when it qualifies. Otherwise use the configured distance model and queue adjustment.

### 4. Choose a quote

Score eligible pairs by their expected payoff and unmatched-fill cost. Near an inventory edge, consider only the side that reduces exposure. If no pair qualifies, test individual sides.

### 5. Submit eligible sides

Retain a recent price when its checks pass. The engine considers resting orders, free cash, inventory limits and minimum order size before sending each limit order.

The [typeset decision listing](MM_algo1v2.md#quote-decision) shows the calculations and conditions. The [engine listing](MM_algo1v2.md#one-engine-round) shows how a returned quote can become a limit order. A submitted order fills only if the market later executes it.
