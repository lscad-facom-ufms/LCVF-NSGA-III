#!/usr/bin/env python3
"""
batch_helpers.py — constants and shared helpers for the 32-day generalization batch.

Exported:
  ALL_DAYS_DIR, BOULDER_DIR, GEN_DIR, LCVF_DIR
  SCENARIO_MAP, SCENARIO_TAG, EV_FILE
  LCVF_K, DECIMAL_DIGITS, N_PER_SEASON
  POP_SIZE, MAX_GEN, N_VF_WARMUP, CROSSOVER_RATE, MUTATION_RATE, REF_PARTITIONS, HYBRID_RATIO
  select_days, load_32_days, unc_peak, run_nsga3_day
"""

import matplotlib
matplotlib.use('Agg')

import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

# ── Path resolution ────────────────────────────────────────────────────────────
_EXTRAS_DIR = Path(__file__).resolve().parent          # D_NSGAIII/utils/extras/
CODE_DIR    = _EXTRAS_DIR.parent.parent                # D_NSGAIII/
REPO_ROOT   = (CODE_DIR / '../../').resolve()          # power-charging-ves/

if str(CODE_DIR) not in sys.path:
    sys.path.insert(0, str(CODE_DIR))

# ── Dataset paths ──────────────────────────────────────────────────────────────
ALL_DAYS_DIR = REPO_ROOT / 'Datasets/ProcessedData/Cities/CampoGrande/all_days'
BOULDER_DIR  = REPO_ROOT / 'Datasets/ProcessedData/Vehicles/Boulder'
GEN_DIR      = REPO_ROOT / 'Results/CampoGrande/NSGAIII/generalization'
LCVF_DIR     = REPO_ROOT / 'Results/CampoGrande/VF/LCVF'

# ── EV scenarios ───────────────────────────────────────────────────────────────
SCENARIO_MAP = {
    's1': 'evp_bld_s1_baseline.csv',
    's2': 'evp_bld_s2_flexible.csv',
    's3': 'evp_bld_s3_increased.csv',
    's4': 'evp_bld_s4_8hours.csv',
    's5': 'evp_bld_s5_24hours.csv',
    's6': 'evp_bld_s6_baseline_increased.csv',
}
SCENARIO_TAG = 's6'
EV_FILE      = BOULDER_DIR / SCENARIO_MAP[SCENARIO_TAG]

# ── LCVF constants (match notebook 03 - LCVF LoadConservationValleyFilling) ───
LCVF_K         = 15
DECIMAL_DIGITS = 5

# ── NSGA-III defaults ──────────────────────────────────────────────────────────
from utils.hybrid.const_hiperparameters import (
    POP_SIZE, MAX_GEN, N_VF_ITERATIONS as N_VF_WARMUP,
    CROSSOVER_RATE, MUTATION_RATE, REF_PARTITIONS, HYBRID_RATIO,
)

# ── Day sampling ───────────────────────────────────────────────────────────────
N_PER_SEASON = 8


def select_days(n_per_season: int = N_PER_SEASON) -> list:
    """
    Deterministic stratified sample: n_per_season evenly-spaced weekdays per
    season drawn from ALL_DAYS_DIR. No randomness — given the same directory
    contents the result is always identical.

    Algorithm:
      1. sort all pc_cgr_*.csv files (lexicographic → chronological)
      2. split into four season buckets, excluding sat/sun
      3. for each season take every (len // n_per_season)-th file, up to n_per_season
    """
    files = sorted(ALL_DAYS_DIR.glob('pc_cgr_*.csv'))
    by_season: dict = {s: [] for s in ('autumn', 'winter', 'spring', 'summer')}
    for f in files:
        parts = f.stem.split('_')   # pc, cgr, YYYYMMDD, season, dow
        season, dow = parts[3], parts[4]
        if season in by_season and dow not in ('sat', 'sun'):
            by_season[season].append(f)

    selected = []
    for season in ('winter', 'spring', 'summer', 'autumn'):
        day_files = by_season[season]
        step  = max(1, len(day_files) // n_per_season)
        picks = day_files[::step][:n_per_season]
        selected.extend(picks)
    return selected


def load_32_days() -> pd.DataFrame:
    """
    Build the 32-day list from the all_days directory using select_days().
    Returns a DataFrame with columns: date, season, dow.
    """
    paths = select_days()
    rows = []
    for p in paths:
        parts = p.stem.split('_')   # pc, cgr, YYYYMMDD, season, dow
        rows.append({'date': parts[2], 'season': parts[3], 'dow': parts[4]})
    df = pd.DataFrame(rows)
    print(f"Selected {len(df)} days ({N_PER_SEASON}/season) from {ALL_DAYS_DIR.name}")
    return df


def unc_peak(data_en: pd.DataFrame, ev_sums: np.ndarray) -> float:
    """Uncoordinated peak: max(Pconv + EV_power_per_slot)."""
    return float(np.max(data_en['Pconv'].values + ev_sums))


def run_nsga3_day(data_en, data_ev, inst_name, run_dir,
                  init_mode='lcvf', ev_sums=None,
                  pop_size=None, max_gen=None, **kwargs):
    """
    Runs hybrid VF-NSGA-III via run_hybrid_optimization (saves stats + figures).
    Returns (best_f1, best_f2, best_f3, pf_size, elapsed_s).
    kwargs: mutation_rate, crossover_rate, hybrid_ratio, ref_partitions, n_vf_iterations
    """
    from utils.hybrid.run_hybrid_optimization import run_hybrid_optimization
    run_dir.mkdir(parents=True, exist_ok=True)

    _pop = pop_size if pop_size is not None else POP_SIZE
    _gen = max_gen  if max_gen  is not None else MAX_GEN

    t0     = time.time()
    result = run_hybrid_optimization(
        data_en, data_ev,
        inst_name=inst_name,
        results_dir=str(run_dir),
        init_mode=init_mode,
        pop_size=_pop,
        max_gen=_gen,
        ev_sums=ev_sums,
        **kwargs,
    )
    elapsed = time.time() - t0

    F_values = result['F_values']
    best_f1  = float(np.min(F_values[:, 0]))
    best_f2  = float(np.min(F_values[:, 1]))
    best_f3  = float(np.min(F_values[:, 2]))
    pf_size  = int(len(result['pareto_front']['F_values']))
    return best_f1, best_f2, best_f3, pf_size, elapsed
