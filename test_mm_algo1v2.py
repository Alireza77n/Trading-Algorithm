"""Checks of README.md (MM_algo1v2): Propositions 4.1 to 4.7 on the generated code."""
import itertools
import math

from mm_algo1v2 import Algo1Strategy, formula_probability
from config_mm_algo1v2 import MMConfig, PROFILES


# ---- helpers from example.py (copied so that every folder's tests can run together) ----
def example_book():
    """The example book of the documents: USDTIRT-like, 11 levels a side, 20 rial apart at the touch."""
    bids = [[2_659_990, "20000"], [2_659_900, "300"], [2_658_000, "1500"], [2_655_000, "8000"],
            [2_650_000, "40000"], [2_640_000, "10000"], [2_630_000, "5000"], [2_620_000, "5000"],
            [2_610_000, "5000"], [2_600_000, "5000"], [2_590_000, "5000"]]
    asks = [[2_660_010, "5000"], [2_660_100, "400"], [2_662_000, "2000"], [2_665_000, "6000"],
            [2_670_000, "30000"], [2_680_000, "12000"], [2_690_000, "5000"], [2_700_000, "5000"],
            [2_710_000, "5000"], [2_720_000, "5000"], [2_730_000, "5000"]]
    return {"bids": bids, "asks": asks, "lastTradePrice": "2660000"}


def settings():
    """The USDT profile with the fee and bar of the live account (0.25 % a leg, 0.25 % net), no fill table
    (the formula), inventory band 0 to 50."""
    values = dict(PROFILES["usdt"])
    values.update(commission_perc=0.0025, exp_ret_min=0.0025, fill_table_enabled=False,
                  inv_min=0.0, inv_max=50.0)
    return MMConfig(**values)


def test_fill_probability_is_the_poisson_formula_and_decreases_with_distance():
    for kappa, lt in ((400.0, 1.0), (80.0, 0.3)):
        values = [formula_probability(d, kappa, lt) for d in (0.0, 0.001, 0.003, 0.01, 0.03)]
        expected = [1.0 - math.exp(-lt * math.exp(-kappa * d)) for d in (0.0, 0.001, 0.003, 0.01, 0.03)]
        assert all(abs(a - b) < 1e-12 for a, b in zip(values, expected))
        assert all(x > y for x, y in zip(values, values[1:]))


def test_the_score_is_the_expected_gain_over_the_four_outcomes():
    s = Algo1Strategy(settings())
    s.cfg.adverse_selection_perc = 0.0007
    bids, asks = s.build_candidates(example_book(), s.quote_centre(example_book(), 25.0))
    bid, ask = s._with_probability(bids[2]), s._with_probability(asks[3])
    result = s.pair_value(bid, ask)
    pb, pa, r, eta = bid.probability, ask.probability, result.net_return, 0.0007
    outcomes = {(1, 1): r, (1, 0): -eta, (0, 1): -eta, (0, 0): 0.0}
    expected = sum((pb if b else 1 - pb) * (pa if a else 1 - pa) * outcomes[(b, a)]
                   for b, a in itertools.product((0, 1), repeat=2))
    assert abs(result.expected_value - expected) < 1e-15


def test_volume_ahead_is_the_volume_at_prices_at_least_as_good():
    s, book = Algo1Strategy(settings()), example_book()
    bids, asks = s.build_candidates(book, s.quote_centre(book, 25.0))
    for c in bids:
        if c.price < float(book["asks"][0][0]) - 10.0:     # not clipped at the touch
            assert c.volume_ahead == sum(float(v) for p, v in book["bids"][: s.depth_cap(book) + 1] if float(p) >= c.price)
    for c in asks:
        if c.price > float(book["bids"][0][0]) + 10.0:
            assert c.volume_ahead == sum(float(v) for p, v in book["asks"][: s.depth_cap(book) + 1] if float(p) <= c.price)


def test_every_quote_is_passive_and_a_pair_clears_the_fee_bar():
    book = example_book()
    b0, a0 = float(book["bids"][0][0]), float(book["asks"][0][0])
    for inventory in (0.0, 2.0, 10.0, 25.0, 40.0, 48.0, 50.0):
        s = Algo1Strategy(settings())
        quote = s.decide_order(book, inventory)
        if quote is None:
            continue
        if quote["bid"] is not None:
            assert quote["bid"] <= a0 - 10.0
        if quote["ask"] is not None:
            assert quote["ask"] >= b0 + 10.0
        if quote["quote mode"] == "pair":
            assert quote["bid"] < quote["ask"]
            assert s.net_return(quote["bid"], quote["ask"]) > s.min_required_return()


def test_only_the_unwinding_side_is_quoted_at_the_band_edges():
    book = example_book()
    high = Algo1Strategy(settings()).decide_order(book, 48.0)
    low = Algo1Strategy(settings()).decide_order(book, 2.0)
    assert high is None or high["bid"] is None
    assert low is None or low["ask"] is None


def test_the_grid_is_geometric_within_its_bounds():
    s = Algo1Strategy(settings())
    grid = s.distance_grid()
    ratio = max(1.05, s.cfg.grid_ratio)
    assert grid[0] == s.cfg.grid_min_perc and grid[-1] <= s.cfg.grid_max_perc * (1 + 1e-9)
    assert all(abs(y / x - ratio) < 1e-12 for x, y in zip(grid, grid[1:]))


def test_documented_nine_pair_example_selects_the_reported_quote():
    cfg = settings()
    cfg.grid_min_perc = 0.002
    cfg.grid_ratio = 2.0
    cfg.grid_max_perc = 0.008
    cfg.adverse_selection_perc = 0.0002
    cfg.ev_min = 0.00001
    cfg.exp_ret_min = 0.0001
    strategy = Algo1Strategy(cfg)

    evaluation = strategy.evaluate(example_book(), 25.0)
    assert len(evaluation.bids) == len(evaluation.asks) == 3
    assert len(evaluation.pairs) == 9
    observed = [round(pair.expected_value, 9) for pair in evaluation.pairs]
    assert observed == [
        0.000036013, 0.000014635, -0.000019357,
        0.000015046, 0.000005106, -0.000004321,
        -0.000019108, -0.000004283, -0.000002210,
    ]
    quote = strategy.decide_order(example_book(), 25.0)
    assert (quote["bid"], quote["ask"]) == (2_650_010.0, 2_669_990.0)
    assert quote["quote mode"] == "pair"
