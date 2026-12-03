"""Run MM_algo1v2 on the example book (MATHEMATICS.md, worked example).

    python example.py
"""
from config_mm_algo1v2 import MMConfig, PROFILES
from mm_algo1v2 import Algo1Strategy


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


if __name__ == "__main__":
    book = example_book()
    cfg = settings()
    strategy = Algo1Strategy(cfg)
    print("grid of distances:", ", ".join(f"{d:.4%}" for d in strategy.distance_grid()))
    for inventory in (25.0, 48.0, 2.0):
        strategy.reset_memory()
        quote = strategy.decide_order(book, inventory)
        if quote is None:
            print(f"inventory {inventory:>5}: no quote ({strategy.no_quote_reason(book, inventory)})")
            continue
        fields = {k: quote[k] for k in ("quote mode", "selection reason", "centre", "bid", "ask",
                                        "bid distance", "ask distance", "bid exec prob", "ask exec prob",
                                        "net return", "expected value")}
        print(f"inventory {inventory:>5}:", {k: (round(v, 6) if isinstance(v, float) else v) for k, v in fields.items()})
    document = strategy.diagnostics(book, 25.0, round_no=1, session_id="example")
    print("pairs scored at inventory 25:", len(document["candidate_results"]),
          "| passing the bar:", sum(1 for c in document["candidate_results"] if c.get("passed")),
          "| reason:", document["selection_reason"])
