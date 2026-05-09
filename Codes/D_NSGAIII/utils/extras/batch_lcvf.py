#!/usr/bin/env python3
"""
batch_lcvf.py — LCVF batch runner for the 32-day generalization study.

Exported: run_lcvf_batch, _print_lcvf_summary
"""

import time
from pathlib import Path

import numpy as np
import pandas as pd

from utils.extras.batch_helpers import (
    ALL_DAYS_DIR, BOULDER_DIR, GEN_DIR, LCVF_DIR,
    SCENARIO_MAP, LCVF_K, DECIMAL_DIGITS,
    load_32_days, unc_peak,
)


def run_lcvf_batch(impl='original', exp_dir=None, lcvf_dir=None,
                   scenario_tag='s6', ev_file=None):
    """
    impl='original' — non-vectorized, matches paper Table 5 timings (~1800 s/day).
    impl='fast'     — vectorized, ~16× faster (~108 s/day).
    exp_dir         — Path to experiment subfolder (e.g. GEN_DIR / 's6' / 'lcvf').
    lcvf_dir        — Path for per-instance LCVF CSV outputs (defaults to LCVF_DIR).
    scenario_tag    — EV scenario tag used in output filenames.
    ev_file         — Path to EV CSV (defaults to BOULDER_DIR / SCENARIO_MAP[scenario_tag]).
    """
    from utils.config.update_pev_ts import sum_energy_by_timeslot
    from utils.lcvf.run_valley_filling_original import run_valley_filling_original
    from utils.lcvf.run_valley_filling import run_valley_filling

    exp_dir  = exp_dir  or GEN_DIR
    lcvf_dir = lcvf_dir or LCVF_DIR
    ev_file  = ev_file  or (BOULDER_DIR / SCENARIO_MAP[scenario_tag])

    if impl == 'fast':
        OUTPUT_CSV = exp_dir / 'lcvf_fast_results.csv'
        run_fn     = run_valley_filling
        impl_label = 'fast (vectorized)'
    else:
        OUTPUT_CSV = exp_dir / 'lcvf_results.csv'
        run_fn     = run_valley_filling_original
        impl_label = 'original (non-vectorized)'

    exp_dir.mkdir(parents=True, exist_ok=True)
    lcvf_dir.mkdir(parents=True, exist_ok=True)

    gen_df = load_32_days()

    print(f"\nLoading EV data: {ev_file.name}")
    data_ev_base = pd.read_csv(ev_file)
    print(f"  {len(data_ev_base):,} vehicles loaded.")

    print("Pre-computing uncoordinated EV load profile...")
    ev_sums_base = sum_energy_by_timeslot(data_ev_base, total_timeslots=144)
    print(f"  Done. Total EV power (sum): {ev_sums_base.sum():.0f} kW\n")

    rows       = []
    wall_start = time.time()
    total_days = len(gen_df)

    for i, row in enumerate(gen_df.itertuples(index=False)):
        date, season, dow = str(row.date), row.season, row.dow

        city_file = ALL_DAYS_DIR / f'pc_cgr_{date}_{season}_{dow}.csv'
        if not city_file.exists():
            print(f"  [SKIP] {city_file.name} not found")
            continue

        print(f"\n{'='*60}")
        print(f"[{i+1}/{total_days}]  {date}  {season}  {dow}")
        print(f"{'='*60}")

        data_en = pd.read_csv(city_file).round(DECIMAL_DIGITS)
        print(f"  Base city peak   : {data_en['Pconv'].max():>12,.2f} kW")
        print(f"  Running LCVF K={LCVF_K} [{impl_label}]...")

        run_dir = exp_dir / date
        run_dir.mkdir(parents=True, exist_ok=True)

        t0 = time.time()
        try:
            result    = run_fn(data_en, data_ev_base.copy(), str(run_dir),
                               iterations=LCVF_K, ev_sums=ev_sums_base)
            lcvf_peak = result['lcvf_peak']
            tabela    = result['tabela_resultados']
            lcvf_t    = time.time() - t0
            status    = 'ok'
            print(f"  LCVF K=15 peak   : {lcvf_peak:>12,.2f} kW  ({lcvf_t:.1f}s total)")

            inst_name = f'inst_bld_{scenario_tag}_cgr_{date}_{season}_{dow}'
            tabela.to_csv(lcvf_dir / f'{inst_name}.csv', index=False)
            tabela.to_csv(run_dir  / f'{inst_name}.csv', index=False)

        except Exception as exc:
            lcvf_peak = float('nan')
            lcvf_t    = time.time() - t0
            status    = f'error: {exc}'
            print(f"  ERROR: {exc}")

        rows.append({
            'date':         date,
            'season':       season,
            'dow':          dow,
            'base_peak_kW': round(float(data_en['Pconv'].max()), 2),
            'unc_peak_kW':  round(unc_peak(data_en, ev_sums_base), 2),
            'lcvf_k15_kW':  round(lcvf_peak, 2) if not np.isnan(lcvf_peak) else float('nan'),
            'lcvf_time_s':  round(lcvf_t, 1),
            'status':       status,
        })
        pd.DataFrame(rows).to_csv(OUTPUT_CSV, index=False)

        elapsed   = time.time() - wall_start
        remaining = elapsed / (i + 1) * (total_days - i - 1)
        print(f"  Saved. {i+1}/{total_days} | {elapsed/60:.1f} min | ETA {remaining/60:.1f} min")

    _print_lcvf_summary(pd.DataFrame(rows), OUTPUT_CSV, impl_label)


def _print_lcvf_summary(lcvf_df, output_csv, impl_label=''):
    ok = lcvf_df['status'] == 'ok'
    label_suffix = f'  [{impl_label}]' if impl_label else ''
    lines = [
        "=" * 60,
        f"LCVF K=15 BATCH — SUMMARY{label_suffix}",
        "=" * 60,
        f"Days completed: {ok.sum()}/{len(lcvf_df)}",
        "",
    ]
    if ok.sum() > 0:
        lines += [
            "LCVF K=15 peak by season (kW):",
            lcvf_df[ok].groupby('season')['lcvf_k15_kW'].describe().round(2).to_string(),
            f"\n  mean LCVF time = {lcvf_df.loc[ok, 'lcvf_time_s'].mean():.1f} s",
        ]
    lines += ["", f"Results: {output_csv}"]
    summary = "\n".join(lines)
    print("\n" + summary)
    summary_path = output_csv.parent / (output_csv.stem.replace('_results', '_summary') + '.txt')
    summary_path.write_text(summary + "\n", encoding='utf-8')
