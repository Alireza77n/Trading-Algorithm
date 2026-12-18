# Trading-Algorithm — Algorithm 1, version 2

This repository contains **only MM_algo1v2**: its standalone quote decision, settings, worked example, tests, typeset pseudocode, diagrams, and detailed mathematical derivations. The decision accepts an order book and inventory and returns bid/ask prices, one price, or no quote. It does not submit live orders.

## Start reading

1. [Typeset pseudocode, every step explained, and the path from quote to order](PSEUDOCODE.md)
2. [Mathematics, assumptions, proofs, numerical examples, and figures](MATHEMATICS.md)
   - [Adverse selection, penalty estimation and quote selection](MATHEMATICS.md#adverse-selection-and-the-one-leg-penalty)
3. [Order fills, parameter estimation, mathematical proofs and quote optimization](docs/algorithms/FILL_PROBABILITY.md)
4. [PnL attribution — price movement, trading and fees](docs/algorithms/PNL_ATTRIBUTION.md)

All four documents and every figure they use are **in this repository**. No other branch is needed to understand or review this algorithm.

Display equations are local SVGs so they remain readable without a browser math extension. The editable TeX is in the Markdown comment directly above each equation. See [the optional equation renderer](docs/render-equations.cjs) to regenerate them.

## Run the example and tests

```bash
python example.py
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

The implementation is [`mm_algo1v2.py`](mm_algo1v2.py), configured by [`config_mm_algo1v2.py`](config_mm_algo1v2.py). [`test_mm_algo1v2.py`](test_mm_algo1v2.py) checks the fill formula, score, passive prices, fee bar, and inventory edge decisions. The code uses Python's standard library; pytest is needed only for tests.

The algorithm is a research and decision component. The order-submission listing is an integration contract, not an exchange connection. Neither a positive score nor a returned quote proves that an order was accepted or profitable.

Source provenance: the standalone decision and mathematical reference were extracted from `Limit-Order-Book` branch `base-algorithms`, revision `02d9961917bdae5520a7ffb5cac4e1a694d91012`. This repository has an independent history for focused MM_algo1v2 development.
