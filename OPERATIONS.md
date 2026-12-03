# MM_algo1v2 operations

## Settings

Per pair in `TRADING_PROFILES` of [`market_maker/config.py`](market_maker/config.py); editable from the
admin panel. Values are the profile values (BTC / USDT where they differ).

| Setting | Meaning | Default |
|---|---|---|
| `time_step` | seconds between rounds | 60 / 10 |
| `depth_max` | deepest book level used | 10 |
| `grid_min_perc`, `grid_ratio`, `grid_max_perc` | distance grid (11 points, 0.05 % to 1.45 %) | 0.0005, 1.4, 0.02 |
| `skew_perc` | centre shift $`\sigma`$ at the band edges | 0.002 |
| `inv_min`, `inv_max` | inventory band | 0, 0.000472 / 0, 50 |
| `one_sided_lo`, `one_sided_hi` | band positions for bids only, asks only | 0.1, 0.9 |
| `cost_basis_reference` | judge a lone sell against the average purchase price | true |
| `commission_perc` | fee per leg $`f`$ (live: at least 0.0025) | 0.0010 |
| `exp_ret_min` | required net return $`r_{\min}`$ (live: starts at 0.0025) | 0.0002 |
| `ev_min` | expected-value floor $`J_{\min}`$ | 0.00001 |
| `adverse_selection_perc` | cost $`\eta`$ when only one leg fills | 0 |
| `fill_table_enabled`, `fill_table_max_age_hours`, `fill_table_min_samples` | when the measured fill table is used | true, 48, 50 |
| `fill_kappa`, `fill_lambda_tau` | fallback fill formula | 400, 1.0 |
| `fill_queue_volume_ref` | queue correction, 0 = off | 0 |
| `hysteresis_ticks`, `requote_band_perc`, `refresh_seconds` | requote band and how long a price is kept | 5, 0.0003, 300 |
| `cancel_after_minutes` | order lifetime | 3 |
| `order_size` | base size $`S`$ | 0.000015 / 1 |
| `inventory_sizing_enabled`, `inventory_sizing_strength`, `inventory_sizing_min_fraction` | sizing rule, $`k`$, $`\phi`$ | true, 1.0, 0.0 |
| `trend_window_seconds`, `trend_pause_perc` | trend pause | 600, 0.003 |
| `buy_locked_cash_limit_*`, `sell_locked_inventory_limit_*` | exposure guards (live: on, at most 0.25) | off, 0.8 |

All settings, with the `MMConfig` defaults and when each applies: [section 11 of the exchange reference](https://github.com/Alireza77n/Limit-Order-Book/blob/base-algorithms/MM_algo1v2/MATHEMATICS.md#11-settings).

## Run, test, deploy

```bash
# local stack: both demo workers, dashboard on :8050, admin panel on :8051/admin/
docker compose up -d --build --wait

# one demo worker without Docker (paper orders on the real Nobitex book)
cd market_maker && python run.py --profile usdt --mode demo
# --mode real places real orders with the API key in market_maker/.env

# tests (Linux or the Docker image; no network or exchange account needed)
pip install -r requirements-dev.txt
LOB_DISABLE_DOTENV=1 python -m pytest market_maker/tests -q

# fill-probability table, horizon = 60 * cancel_after_minutes (the server rebuilds it daily)
cd market_maker && python -m tools.build_fill_table --pair usdt --horizon-seconds 180 \
  --csv results/usdt_track_demo.csv --out results/fill_table_usdtirt.json

# server stack (secrets stay in market_maker/.env and deploy/admin.env, never committed)
docker compose -p limit-order-book -f deploy/docker-compose.production.yml \
  --env-file deploy/demo.env up -d --build --wait
```

The decision is in [`market_maker/strategy/algo1.py`](market_maker/strategy/algo1.py), the fill
probabilities in [`market_maker/fill_model.py`](market_maker/fill_model.py) and the round loop in
[`market_maker/engine.py`](market_maker/engine.py); the full code map is at the top of the
specification. This is research software; live mode trades real money.
