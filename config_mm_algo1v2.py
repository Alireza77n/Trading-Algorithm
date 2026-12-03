"""Settings and two example market profiles for standalone MM_algo1v2."""
import os
from dataclasses import dataclass
from typing import Optional

# Where the fill table fill_table_<pair>.json is looked for: this folder.
RESULTS_DIR = os.path.dirname(os.path.abspath(__file__))


@dataclass
class MMConfig:
    adverse_selection_perc: float = 0.0
    commission_perc: float = 0.0025
    cost_basis_reference: bool = True
    depth_max: int = 15
    ev_min: float = 1e-05
    exp_ret_min: Optional[float] = None
    fill_kappa: float = 400.0
    fill_lambda_tau: float = 1.0
    fill_queue_volume_ref: float = 0.0
    fill_table_enabled: bool = True
    fill_table_max_age_hours: float = 48.0
    fill_table_min_samples: int = 50
    fill_table_path: Optional[str] = None
    grid_max_perc: float = 0.02
    grid_min_perc: float = 0.0005
    grid_ratio: float = 1.4
    hysteresis_ticks: int = 5
    inv_max: float = 0.000365215
    inv_min: float = 0.0
    one_sided_hi: float = 0.9
    one_sided_lo: float = 0.1
    order_size: float = 1.5e-05
    pair: str = 'BTCIRT'
    refresh_seconds: float = 300.0
    requote_band_perc: float = 0.0003
    skew_perc: float = 0.002
    tick: float = 0.0


# Both profiles run the same Algorithm 1 v2 decision on different books.
PROFILES = {
    'btc': {
        'adverse_selection_perc': 0.0,
        'commission_perc': 0.001,
        'cost_basis_reference': True,
        'depth_max': 10,
        'ev_min': 1e-05,
        'exp_ret_min': 0.0002,
        'fill_kappa': 400.0,
        'fill_lambda_tau': 1.0,
        'fill_queue_volume_ref': 0.0,
        'fill_table_enabled': True,
        'fill_table_max_age_hours': 48.0,
        'fill_table_min_samples': 50,
        'grid_max_perc': 0.02,
        'grid_min_perc': 0.0005,
        'grid_ratio': 1.4,
        'hysteresis_ticks': 5,
        'inv_max': 0.000472,
        'inv_min': 0.0,
        'one_sided_hi': 0.9,
        'one_sided_lo': 0.1,
        'order_size': 1.5e-05,
        'pair': 'BTCIRT',
        'refresh_seconds': 300.0,
        'requote_band_perc': 0.0003,
        'skew_perc': 0.002,
    },
    'usdt': {
        'adverse_selection_perc': 0.0,
        'commission_perc': 0.001,
        'cost_basis_reference': True,
        'depth_max': 10,
        'ev_min': 1e-05,
        'exp_ret_min': 0.0002,
        'fill_kappa': 400.0,
        'fill_lambda_tau': 1.0,
        'fill_queue_volume_ref': 0.0,
        'fill_table_enabled': True,
        'fill_table_max_age_hours': 48.0,
        'fill_table_min_samples': 50,
        'grid_max_perc': 0.02,
        'grid_min_perc': 0.0005,
        'grid_ratio': 1.4,
        'hysteresis_ticks': 5,
        'inv_max': 50,
        'inv_min': 0.0,
        'one_sided_hi': 0.9,
        'one_sided_lo': 0.1,
        'order_size': 1,
        'pair': 'USDTIRT',
        'refresh_seconds': 300.0,
        'requote_band_perc': 0.0003,
        'skew_perc': 0.002,
    },
}
