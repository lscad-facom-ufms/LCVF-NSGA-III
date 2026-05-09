#!/usr/bin/env python3
"""
batch_nsga3.py — NSGA-III batch runners for the 32-day generalization study.

Exported: run_nsga3_batch, run_random_batch
"""

import time
from pathlib import Path

import numpy as np
import pandas as pd

from utils.extras.batch_helpers import (
    ALL_DAYS_DIR, BOULDER_DIR, GEN_DIR,
    SCENARIO_MAP, DECIMAL_DIGITS,
    POP_SIZE, MAX_GEN, N_VF_WARMUP,
    load_32_days, unc_peak, run_nsga3_day,
)


def run_nsga3_batch(exp_dir=None, pop_size=None, max_gen=None,
                    scenario_tag='s6', ev_file=None, **kwargs):
    """
    Runs VF-NSGA-III with LCVF warm-start on the 32 stratified days.
    kwargs: init_mode, mutation_rate, crossover_rate, hybrid_ratio,
            ref_partitions, n_vf_iterations
    """
    from utils.config.update_pev_ts import sum_energy_by_timeslot

    exp_dir   = exp_dir or GEN_DIR
    ev_file   = ev_file or (BOULDER_DIR / SCENARIO_MAP[scenario_tag])
    _pop      = pop_size if pop_size is not None else POP_SIZE
    _gen      = max_gen  if max_gen  is not None else MAX_GEN
    _nvf      = kwargs.get('n_vf_iterations', N_VF_WARMUP)
    OUTPUT_CSV = exp_dir / 'nsga3_results.csv'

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
        uc_pk   = unc_peak(data_en, ev_sums_base)
        print(f"  Base city peak     : {data_en['Pconv'].max():>12,.2f} kW")
        print(f"  Uncoordinated peak : {uc_pk:>12,.2f} kW")

        inst_name = f'bld_{scenario_tag}_cgr_{date}_{season}_{dow}'
        run_dir   = exp_dir / date

        print(f"  Running VF-NSGA-III (p={_pop}, g={_gen}, K={_nvf})...")
        try:
            best_f1, best_f2, best_f3, pf_size, elapsed = run_nsga3_day(
                data_en.copy(), data_ev_base.copy(), inst_name, run_dir,
                ev_sums=ev_sums_base, pop_size=_pop, max_gen=_gen, **kwargs,
            )
            delta_uc = (uc_pk - best_f1) / uc_pk * 100
            status   = 'ok'
            print(f"  VF-NSGA-III f1     : {best_f1:>12,.2f} kW  ({delta_uc:+.2f}% vs unc.)  ({elapsed:.1f}s)")

        except Exception as exc:
            best_f1 = best_f2 = best_f3 = delta_uc = float('nan')
            pf_size = 0
            elapsed = 0.0
            status  = f'error: {exc}'
            print(f"  ERROR: {exc}")

        rows.append({
            'date':          date,
            'season':        season,
            'dow':           dow,
            'base_peak_kW':  round(float(data_en['Pconv'].max()), 2),
            'unc_peak_kW':   round(uc_pk, 2),
            'n3_f1_kW':      round(best_f1, 2)  if not np.isnan(best_f1)  else float('nan'),
            'n3_f2':         round(best_f2, 2)  if not np.isnan(best_f2)  else float('nan'),
            'n3_f3':         round(best_f3, 2)  if not np.isnan(best_f3)  else float('nan'),
            'delta_unc_pct': round(delta_uc, 4) if not np.isnan(delta_uc) else float('nan'),
            'n3_time_s':     round(elapsed, 1),
            'pf_size':       pf_size,
            'status':        status,
        })
        pd.DataFrame(rows).to_csv(OUTPUT_CSV, index=False)

        elapsed_w = time.time() - wall_start
        remaining = elapsed_w / (i + 1) * (total_days - i - 1)
        print(f"  Saved. {i+1}/{total_days} | {elapsed_w/60:.1f} min | ETA {remaining/60:.1f} min")

    _print_nsga3_summary(pd.DataFrame(rows), OUTPUT_CSV, _pop, _gen, _nvf)


def _print_nsga3_summary(df, output_csv, pop_size, max_gen, n_vf_warmup):
    ok  = df['status'] == 'ok'
    d   = df.loc[ok, 'delta_unc_pct']
    lines = [
        "=" * 60,
        "VF-NSGA-III GENERALIZATION BATCH — SUMMARY",
        "=" * 60,
        f"Days completed: {ok.sum()}/{len(df)}",
        f"Config: p={pop_size}, g={max_gen}, K_warmup={n_vf_warmup}, init=lcvf",
        "",
    ]
    if ok.sum() > 0:
        lines += [
            "Delta (%) vs uncoordinated by season:",
            df[ok].groupby('season')['delta_unc_pct'].describe().round(4).to_string(),
            f"\nOverall (n={ok.sum()}):",
            f"  mean  delta% = {d.mean():.4f}%",
            f"  std          = {d.std():.4f}%",
            f"  min          = {d.min():.4f}%",
            f"  max          = {d.max():.4f}%",
            f"  mean runtime = {df.loc[ok,'n3_time_s'].mean():.1f} s",
        ]
    lines.append(f"\nFull results: {output_csv}")
    summary = "\n".join(lines)
    print("\n" + summary)
    summary_path = output_csv.parent / (output_csv.stem.replace('_results', '_summary') + '.txt')
    summary_path.write_text(summary + "\n", encoding='utf-8')


def run_random_batch(exp_dir=None, pop_size=None, max_gen=None,
                     scenario_tag='s6', ev_file=None, **kwargs):
    """
    Runs VF-NSGA-III with init_mode='random' on the same 32 days (ablation study).
    Artifacts saved under {date}/ alongside LCVF-init artifacts.
    kwargs: mutation_rate, crossover_rate, hybrid_ratio, ref_partitions, n_vf_iterations.
    """
    from utils.config.update_pev_ts import sum_energy_by_timeslot

    kwargs.pop('init_mode', None)  # always random — ignore any caller override

    exp_dir   = exp_dir or GEN_DIR
    ev_file   = ev_file or (BOULDER_DIR / SCENARIO_MAP[scenario_tag])
    _pop      = pop_size if pop_size is not None else POP_SIZE
    _gen      = max_gen  if max_gen  is not None else MAX_GEN
    _nvf      = kwargs.get('n_vf_iterations', N_VF_WARMUP)
    OUTPUT_CSV = exp_dir / 'nsga3_random_results.csv'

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
        uc_pk   = unc_peak(data_en, ev_sums_base)
        print(f"  Base city peak     : {data_en['Pconv'].max():>12,.2f} kW")
        print(f"  Uncoordinated peak : {uc_pk:>12,.2f} kW")

        inst_name = f'bld_{scenario_tag}_cgr_{date}_{season}_{dow}_rnd'
        run_dir   = exp_dir / date

        print(f"  Running VF-NSGA-III random (p={_pop}, g={_gen}, K={_nvf})...")
        try:
            best_f1, best_f2, best_f3, pf_size, elapsed = run_nsga3_day(
                data_en.copy(), data_ev_base.copy(), inst_name, run_dir,
                init_mode='random', ev_sums=ev_sums_base,
                pop_size=_pop, max_gen=_gen, **kwargs,
            )
            delta_uc = (uc_pk - best_f1) / uc_pk * 100
            status   = 'ok'
            print(f"  VF-NSGA-III f1     : {best_f1:>12,.2f} kW  ({delta_uc:+.2f}% vs unc.)  ({elapsed:.1f}s)")

        except Exception as exc:
            best_f1 = best_f2 = best_f3 = delta_uc = float('nan')
            pf_size = 0
            elapsed = 0.0
            status  = f'error: {exc}'
            print(f"  ERROR: {exc}")

        rows.append({
            'date':          date,
            'season':        season,
            'dow':           dow,
            'base_peak_kW':  round(float(data_en['Pconv'].max()), 2),
            'unc_peak_kW':   round(uc_pk, 2),
            'n3_rnd_f1_kW':  round(best_f1, 2)  if not np.isnan(best_f1)  else float('nan'),
            'n3_rnd_f2':     round(best_f2, 2)  if not np.isnan(best_f2)  else float('nan'),
            'n3_rnd_f3':     round(best_f3, 2)  if not np.isnan(best_f3)  else float('nan'),
            'delta_unc_pct': round(delta_uc, 4) if not np.isnan(delta_uc) else float('nan'),
            'n3_rnd_time_s': round(elapsed, 1),
            'pf_size':       pf_size,
            'status':        status,
        })
        pd.DataFrame(rows).to_csv(OUTPUT_CSV, index=False)

        elapsed_w = time.time() - wall_start
        remaining = elapsed_w / (i + 1) * (total_days - i - 1)
        print(f"  Saved. {i+1}/{total_days} | {elapsed_w/60:.1f} min | ETA {remaining/60:.1f} min")

    _print_random_summary(pd.DataFrame(rows), exp_dir, _pop, _gen, _nvf)


def _print_random_summary(df, exp_dir, pop_size, max_gen, n_vf_warmup):
    ok         = df['status'] == 'ok'
    d          = df.loc[ok, 'delta_unc_pct']
    output_csv = exp_dir / 'nsga3_random_results.csv'

    lines = [
        "=" * 60,
        "VF-NSGA-III (RANDOM INIT) — 32-DAY BATCH SUMMARY",
        "=" * 60,
        f"Days completed: {ok.sum()}/{len(df)}",
        f"Config: p={pop_size}, g={max_gen}, K_warmup={n_vf_warmup}, init=random",
        "",
    ]
    if ok.sum() > 0:
        lines += [
            "Delta (%) vs uncoordinated by season:",
            df[ok].groupby('season')['delta_unc_pct'].describe().round(4).to_string(),
            f"\nOverall (n={ok.sum()}):",
            f"  mean  delta% = {d.mean():.4f}%",
            f"  std          = {d.std():.4f}%",
            f"  min          = {d.min():.4f}%",
            f"  max          = {d.max():.4f}%",
            f"  mean runtime = {df.loc[ok, 'n3_rnd_time_s'].mean():.1f} s",
        ]

        n3_lcvf_csv = exp_dir.parent / 'nsga3' / 'nsga3_results.csv'
        if n3_lcvf_csv.exists():
            lcvf_df = pd.read_csv(n3_lcvf_csv).assign(date=lambda d: d['date'].astype(str))
            merged  = df[ok].assign(date=df[ok]['date'].astype(str)).merge(
                lcvf_df[['date', 'season', 'dow', 'n3_f1_kW']],
                on=['date', 'season', 'dow'], how='left',
            )
            merged['delta_lcvf_vs_rnd_pct'] = (
                (merged['n3_rnd_f1_kW'] - merged['n3_f1_kW']) / merged['n3_f1_kW'] * 100
            ).round(4)
            comp = merged['delta_lcvf_vs_rnd_pct'].dropna()
            if len(comp) > 0:
                lines += [
                    "\nLCVF-init advantage over Random-init",
                    "  (positive → random init is worse than LCVF-init):",
                    f"  mean  = {comp.mean():.4f}%",
                    f"  std   = {comp.std():.4f}%",
                    f"  LCVF-init better: {(comp > 0).sum()}/{len(comp)} days",
                ]

    lines.append(f"\nFull results: {output_csv}")
    summary = "\n".join(lines)
    print("\n" + summary)
    summary_path = output_csv.parent / (output_csv.stem.replace('_results', '_summary') + '.txt')
    summary_path.write_text(summary + "\n", encoding='utf-8')
