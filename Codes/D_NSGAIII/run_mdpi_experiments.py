#!/usr/bin/env python3
"""
run_mdpi_experiments.py — Re-executa todos os experimentos do artigo MDPI.

Salva todos os artefatos em Results/CampoGrande/MDPI/.

Experimentos:
  main_campaign     4 estações, init LCVF               tab:comparison-pc       ~2 min
  ablation_random   4 estações, init random              tab:ablation-init       ~2 min
  calibration       inverno, 4 configs, init random      tab:calibration        ~62 min
  pareto3d          4 estações, pop=50/gen=150            fig:pareto-3d          ~64 min
  spring_20221122   LCVF K=15 fast + NSGA-III            figs perfis de carga    ~4 min
  gen_lcvf          32 dias, LCVF K=15 fast              tab:generalization      ~58 min
  gen_nsga3         32 dias, NSGA-III init LCVF          tab:generalization      ~11 min
  gen_random        32 dias, NSGA-III init random        tab:generalization-init ~11 min

Uso (a partir de Codes/D_NSGAIII/):
  python run_mdpi_experiments.py                             # tudo (~3.5 h)
  python run_mdpi_experiments.py --skip calibration pareto3d
  python run_mdpi_experiments.py --only main_campaign ablation
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import matplotlib
matplotlib.use('Agg')

import numpy as np
import pandas as pd

# ── Path resolution ────────────────────────────────────────────────────────────
CODE_DIR  = Path(__file__).resolve().parent          # Codes/D_NSGAIII/
REPO_ROOT = (CODE_DIR / '../../').resolve()          # power-charging-ves/

if str(CODE_DIR) not in sys.path:
    sys.path.insert(0, str(CODE_DIR))

from utils.hybrid.run_hybrid_optimization import run_hybrid_optimization
from utils.config.update_pev_ts import sum_energy_by_timeslot
from utils.hybrid.const_hiperparameters import (
    POP_SIZE, MAX_GEN, N_VF_ITERATIONS,
    CROSSOVER_RATE, MUTATION_RATE, REF_PARTITIONS, HYBRID_RATIO,
)

# ── Dataset paths ──────────────────────────────────────────────────────────────
ALL_DAYS_DIR = REPO_ROOT / 'Datasets/ProcessedData/Cities/CampoGrande/all_days'
BOULDER_DIR  = REPO_ROOT / 'Datasets/ProcessedData/Vehicles/Boulder'
EV_FILE      = BOULDER_DIR / 'evp_bld_s6_baseline_increased.csv'
MDPI_DIR     = REPO_ROOT / 'Results/CampoGrande/MDPI'

DECIMAL_DIGITS = 5
SCENARIO       = 's6'

# Quatro instâncias primárias (S = {2022-07-07, 2022-10-05, 2023-01-04, 2023-04-05})
PRIMARY_INSTANCES = [
    {'season': 'winter', 'date': '20220707', 'dow': 'thu'},
    {'season': 'spring', 'date': '20221005', 'dow': 'wed'},
    {'season': 'summer', 'date': '20230104', 'dow': 'wed'},
    {'season': 'autumn', 'date': '20230405', 'dow': 'wed'},
]

# Hiperparâmetros padrão (valores correntes do artigo)
MAIN_FIXED = dict(
    hybrid_ratio    = HYBRID_RATIO,       # 0.50
    init_mode       = 'lcvf',
    crossover_rate  = CROSSOVER_RATE,     # 0.50
    mutation_rate   = MUTATION_RATE,      # 0.006
    ref_partitions  = REF_PARTITIONS,     # 8
    n_vf_iterations = N_VF_ITERATIONS,    # 4
)

# ── Helpers ────────────────────────────────────────────────────────────────────

def _load_ev():
    if not EV_FILE.exists():
        raise FileNotFoundError(f"EV file not found: {EV_FILE}")
    data_ev = pd.read_csv(EV_FILE)
    ev_sums = sum_energy_by_timeslot(data_ev, total_timeslots=144)
    return data_ev, ev_sums


def _load_city(date, season, dow):
    path = ALL_DAYS_DIR / f'pc_cgr_{date}_{season}_{dow}.csv'
    if not path.exists():
        raise FileNotFoundError(f"City file not found: {path.name}")
    return pd.read_csv(path).round(DECIMAL_DIGITS)


def _run_nsga3(data_en, data_ev, date, season, dow, out_dir, ev_sums,
               pop_size=None, max_gen=None, **kwargs):
    """Single VF-NSGA-III run. Returns result dict + elapsed seconds."""
    _pop = pop_size if pop_size is not None else POP_SIZE
    _gen = max_gen  if max_gen  is not None else MAX_GEN
    inst = f'bld_{SCENARIO}_cgr_{date}_{season}_{dow}'
    out_dir.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    result = run_hybrid_optimization(
        data_en.copy(), data_ev.copy(),
        inst_name   = inst,
        results_dir = str(out_dir),
        pop_size    = _pop,
        max_gen     = _gen,
        ev_sums     = ev_sums,
        **kwargs,
    )
    return result, time.time() - t0


def _best(result):
    F = result['F_values']
    return float(np.min(F[:, 0])), float(np.min(F[:, 1])), float(np.min(F[:, 2]))


def _header(title):
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}")


# ══════════════════════════════════════════════════════════════════════════════
# 1. MAIN CAMPAIGN — 4 instâncias sazonais, init LCVF (tab:comparison-pc)
# ══════════════════════════════════════════════════════════════════════════════

def run_main_campaign():
    _header("MAIN CAMPAIGN — init LCVF  (tab:comparison-pc)")
    out_dir = MDPI_DIR / 'main_campaign'
    out_dir.mkdir(parents=True, exist_ok=True)

    data_ev, ev_sums = _load_ev()
    rows = []

    for inst in PRIMARY_INSTANCES:
        season, date, dow = inst['season'], inst['date'], inst['dow']
        data_en = _load_city(date, season, dow)
        print(f"\n[{season.upper()}]  {date}  base_peak={data_en['Pconv'].max():,.2f} kW")

        result, elapsed = _run_nsga3(
            data_en, data_ev, date, season, dow,
            out_dir / f'{season}_{date}', ev_sums, **MAIN_FIXED,
        )
        f1, f2, f3 = _best(result)
        pf = len(result['pareto_front']['F_values'])
        print(f"  f1={f1:,.2f} kW  f2={f2/1e3:.3f}×10³  f3={f3/1e3:.3f}×10³  PF={pf}  {elapsed:.1f}s")
        rows.append({'season': season, 'date': date, 'init_mode': 'lcvf',
                     'best_f1': f1, 'best_f2': f2, 'best_f3': f3,
                     'pf_size': pf, 'elapsed_s': round(elapsed, 2)})

    df = pd.DataFrame(rows)
    df.to_csv(out_dir / 'main_campaign_results.csv', index=False)
    print(f"\nSalvo: {out_dir / 'main_campaign_results.csv'}")
    return df


# ══════════════════════════════════════════════════════════════════════════════
# 2. ABLATION — 4 instâncias sazonais, init RANDOM (tab:ablation-init)
# ══════════════════════════════════════════════════════════════════════════════

def run_ablation_random():
    _header("ABLATION — init RANDOM  (tab:ablation-init)")
    out_dir = MDPI_DIR / 'ablation_random'
    out_dir.mkdir(parents=True, exist_ok=True)

    fixed = {**MAIN_FIXED, 'init_mode': 'random'}
    data_ev, ev_sums = _load_ev()
    rows = []

    for inst in PRIMARY_INSTANCES:
        season, date, dow = inst['season'], inst['date'], inst['dow']
        data_en = _load_city(date, season, dow)
        print(f"\n[{season.upper()}]  {date}  base_peak={data_en['Pconv'].max():,.2f} kW")

        result, elapsed = _run_nsga3(
            data_en, data_ev, date, season, dow,
            out_dir / season, ev_sums, **fixed,
        )
        f1, f2, f3 = _best(result)
        pf = len(result['pareto_front']['F_values'])
        print(f"  f1={f1:,.2f} kW  f2={f2/1e3:.3f}×10³  f3={f3/1e3:.3f}×10³  PF={pf}  {elapsed:.1f}s")
        rows.append({'season': season, 'date': date, 'init_mode': 'random',
                     'best_f1': f1, 'best_f2': f2, 'best_f3': f3,
                     'pf_size': pf, 'elapsed_s': round(elapsed, 2)})

    df = pd.DataFrame(rows)
    df.to_csv(out_dir / 'ablation_random_results.csv', index=False)
    print(f"\nSalvo: {out_dir / 'ablation_random_results.csv'}")
    return df


# ══════════════════════════════════════════════════════════════════════════════
# 3. CALIBRATION — inverno, 4 configs, init random (tab:calibration)
#    Parâmetros intencionalmente antigos (mr=0.002, cr=0.9, hr=0.95):
#    init random + configs maiores mostram variabilidade → argumento do warm-start.
# ══════════════════════════════════════════════════════════════════════════════

CALIB_FIXED = dict(
    n_vf_iterations = N_VF_ITERATIONS,
    crossover_rate  = 0.9,
    mutation_rate   = 0.002,
    ref_partitions  = 8,
    hybrid_ratio    = 0.95,
    init_mode       = 'random',
)
CALIB_CONFIGS = [
    {'pop_size':  10, 'max_gen':   50},
    {'pop_size':  20, 'max_gen':  100},
    {'pop_size':  50, 'max_gen':  150},
    {'pop_size': 100, 'max_gen':  500},
]


def run_calibration():
    _header("CALIBRATION — inverno, 4 configs, random init  (tab:calibration)")
    out_dir = MDPI_DIR / 'calibration'
    out_dir.mkdir(parents=True, exist_ok=True)

    data_ev, ev_sums = _load_ev()
    data_en = _load_city('20220707', 'winter', 'thu')
    print(f"  Instância: winter 2022-07-07  base_peak={data_en['Pconv'].max():,.2f} kW")
    rows = []

    for idx, cfg in enumerate(CALIB_CONFIGS, 1):
        pop, gen = cfg['pop_size'], cfg['max_gen']
        evals = pop * (gen + 1)
        print(f"\n[Config {idx}/4]  pop={pop}, gen={gen}  ({evals:,} avaliações)")
        cfg_dir = out_dir / f'p{pop}_g{gen}'

        result, elapsed = _run_nsga3(
            data_en, data_ev, '20220707', 'winter', 'thu',
            cfg_dir, ev_sums,
            pop_size=pop, max_gen=gen, **CALIB_FIXED,
        )
        f1, f2, f3 = _best(result)
        print(f"  f1={f1:,.2f} kW  f2={f2/1e3:.3f}×10³  f3={f3/1e3:.3f}×10³  {elapsed/60:.1f} min")
        rows.append({'pop_size': pop, 'max_gen': gen, 'evaluations': evals,
                     'time_s': round(elapsed, 1), 'time_min': round(elapsed/60, 1),
                     'best_f1_kW': round(f1, 2), 'best_f2': round(f2, 2),
                     'best_f3': round(f3, 2)})
        pd.DataFrame(rows).to_csv(out_dir / 'calibration_results.csv', index=False)

    df = pd.DataFrame(rows)
    df.to_csv(out_dir / 'calibration_results.csv', index=False)
    print(f"\nSalvo: {out_dir / 'calibration_results.csv'}")
    return df


# ══════════════════════════════════════════════════════════════════════════════
# 4. PARETO 3D — 4 instâncias, pop=50/gen=150, random + LCVF (fig:pareto-3d)
# ══════════════════════════════════════════════════════════════════════════════

PARETO3D_POP = 50
PARETO3D_GEN = 150

PARETO3D_FIXED_RANDOM = dict(
    n_vf_iterations = N_VF_ITERATIONS,
    crossover_rate  = CROSSOVER_RATE,
    mutation_rate   = MUTATION_RATE,
    ref_partitions  = REF_PARTITIONS,
    hybrid_ratio    = 0.95,
    init_mode       = 'random',
)
PARETO3D_FIXED_LCVF = dict(
    n_vf_iterations = N_VF_ITERATIONS,
    crossover_rate  = CROSSOVER_RATE,
    mutation_rate   = MUTATION_RATE,
    ref_partitions  = REF_PARTITIONS,
    hybrid_ratio    = HYBRID_RATIO,
    init_mode       = 'lcvf',
)


def run_pareto3d():
    _header("PARETO 3D — pop=50/gen=150, random + LCVF  (fig:pareto-3d)")
    out_dir = MDPI_DIR / f'pareto3D/p{PARETO3D_POP}_g{PARETO3D_GEN}'
    out_dir.mkdir(parents=True, exist_ok=True)

    data_ev, ev_sums = _load_ev()
    rows = []

    for label, fixed in [('random', PARETO3D_FIXED_RANDOM), ('lcvf', PARETO3D_FIXED_LCVF)]:
        print(f"\n--- Passe: {label.upper()} ---")
        for inst in PRIMARY_INSTANCES:
            season, date, dow = inst['season'], inst['date'], inst['dow']
            data_en = _load_city(date, season, dow)
            print(f"  [{season.upper()}]  {date}", end='  ', flush=True)

            result, elapsed = _run_nsga3(
                data_en, data_ev, date, season, dow,
                out_dir / f'{season}_{label}', ev_sums,
                pop_size=PARETO3D_POP, max_gen=PARETO3D_GEN, **fixed,
            )
            F_all = result['F_values']
            pf_F  = result['pareto_front']['F_values']
            f1_min = float(np.min(F_all[:, 0]))
            print(f"f1_min={f1_min:,.2f} kW  PF={len(pf_F)}  {elapsed/60:.1f} min")

            for f in F_all:
                rows.append({'season': season, 'init': label,
                             'f1': float(f[0]), 'f2': float(f[1]), 'f3': float(f[2]),
                             'is_pareto': False})
            for f in pf_F:
                rows.append({'season': season, 'init': label,
                             'f1': float(f[0]), 'f2': float(f[1]), 'f3': float(f[2]),
                             'is_pareto': True})

        pd.DataFrame(rows).to_csv(out_dir / 'pareto3d_data.csv', index=False)

    df = pd.DataFrame(rows)
    df.to_csv(out_dir / 'pareto3d_data.csv', index=False)
    print(f"\nSalvo: {out_dir / 'pareto3d_data.csv'}")
    return df


# ══════════════════════════════════════════════════════════════════════════════
# 5. SPRING 2022-11-22 — LCVF K=15 fast + VF-NSGA-III  (figs perfis de carga)
# ══════════════════════════════════════════════════════════════════════════════

def run_spring_20221122():
    _header("SPRING 2022-11-22 — LCVF K=15 fast + NSGA-III  (figs perfis de carga)")
    out_dir = MDPI_DIR / 'spring_20221122'

    data_ev, ev_sums = _load_ev()
    data_en = _load_city('20221122', 'spring', 'tue')
    print(f"  base_peak={data_en['Pconv'].max():,.2f} kW")

    # LCVF K=15 fast
    from utils.lcvf.run_valley_filling import run_valley_filling
    lcvf_dir = out_dir / 'lcvf'
    lcvf_dir.mkdir(parents=True, exist_ok=True)
    print("\n  Executando LCVF K=15 fast...")
    t0 = time.time()
    lcvf_result = run_valley_filling(
        data_en.copy(), data_ev.copy(), str(lcvf_dir),
        iterations=15, ev_sums=ev_sums,
    )
    lcvf_t = time.time() - t0
    lcvf_peak = lcvf_result.get('lcvf_peak', float('nan'))
    print(f"  LCVF K=15 peak={lcvf_peak:,.2f} kW  {lcvf_t:.1f}s")

    # VF-NSGA-III LCVF init
    print("\n  Executando VF-NSGA-III (init LCVF)...")
    nsga_dir = out_dir / 'nsga3'
    result, elapsed = _run_nsga3(
        data_en, data_ev, '20221122', 'spring', 'tue',
        nsga_dir, ev_sums, **MAIN_FIXED,
    )
    f1, f2, f3 = _best(result)
    print(f"  VF-NSGA-III f1={f1:,.2f} kW  f2={f2/1e3:.3f}×10³  f3={f3/1e3:.3f}×10³  {elapsed:.1f}s")

    summary = {'lcvf_peak_kW': round(lcvf_peak, 2), 'lcvf_time_s': round(lcvf_t, 1),
                'n3_f1_kW': round(f1, 2), 'n3_f2': round(f2, 2), 'n3_f3': round(f3, 2),
                'n3_time_s': round(elapsed, 1)}
    pd.DataFrame([summary]).to_csv(out_dir / 'spring_20221122_summary.csv', index=False)
    print(f"\nSalvo: {out_dir / 'spring_20221122_summary.csv'}")
    return summary


# ══════════════════════════════════════════════════════════════════════════════
# 6–8. GENERALIZATION — 32 dias (tab:generalization, tab:generalization-init)
# ══════════════════════════════════════════════════════════════════════════════

def _select_32_days():
    """Deterministic stratified sample: 8 weekdays per season."""
    files = sorted(ALL_DAYS_DIR.glob('pc_cgr_*.csv'))
    by_season: dict = {s: [] for s in ('autumn', 'winter', 'spring', 'summer')}
    for f in files:
        parts = f.stem.split('_')
        season, dow = parts[3], parts[4]
        if season in by_season and dow not in ('sat', 'sun'):
            by_season[season].append(f)

    selected = []
    n = 8
    for season in ('winter', 'spring', 'summer', 'autumn'):
        day_files = by_season[season]
        step = max(1, len(day_files) // n)
        selected.extend(day_files[::step][:n])
    return selected


def run_gen_lcvf():
    """32 dias — LCVF K=15 fast (baseline para tab:generalization)."""
    _header("GENERALIZATION — 32 dias, LCVF K=15 fast")
    from utils.lcvf.run_valley_filling import run_valley_filling

    out_dir = MDPI_DIR / 'generalization' / 'lcvf'
    out_dir.mkdir(parents=True, exist_ok=True)

    data_ev, ev_sums = _load_ev()
    days = _select_32_days()
    print(f"  {len(days)} dias selecionados")
    rows = []
    wall = time.time()

    for i, path in enumerate(days):
        parts  = path.stem.split('_')
        date, season, dow = parts[2], parts[3], parts[4]
        data_en = pd.read_csv(path).round(DECIMAL_DIGITS)
        base_pk = float(data_en['Pconv'].max())
        print(f"\n[{i+1}/{len(days)}]  {date}  {season}  {dow}  base_peak={base_pk:,.2f} kW")

        run_dir = out_dir / date
        run_dir.mkdir(parents=True, exist_ok=True)
        t0 = time.time()
        try:
            res = run_valley_filling(
                data_en.copy(), data_ev.copy(), str(run_dir),
                iterations=15, ev_sums=ev_sums,
            )
            lcvf_peak = res.get('lcvf_peak', float('nan'))
            status = 'ok'
        except Exception as exc:
            lcvf_peak = float('nan')
            status = f'error: {exc}'
        elapsed = time.time() - t0
        print(f"  LCVF K=15 peak={lcvf_peak:,.2f} kW  {elapsed:.1f}s")

        rows.append({'date': date, 'season': season, 'dow': dow,
                     'base_peak_kW': round(base_pk, 2),
                     'lcvf_k15_kW': round(lcvf_peak, 2) if not np.isnan(lcvf_peak) else float('nan'),
                     'lcvf_time_s': round(elapsed, 1), 'status': status})
        pd.DataFrame(rows).to_csv(out_dir / 'gen_lcvf_results.csv', index=False)

        rem = (time.time() - wall) / (i + 1) * (len(days) - i - 1)
        print(f"  ETA {rem/60:.1f} min")

    df = pd.DataFrame(rows)
    df.to_csv(out_dir / 'gen_lcvf_results.csv', index=False)
    print(f"\nSalvo: {out_dir / 'gen_lcvf_results.csv'}")
    return df


def _run_gen_nsga3_batch(init_mode, out_subdir, csv_name):
    """32 dias — VF-NSGA-III com init_mode especificado."""
    out_dir = MDPI_DIR / 'generalization' / out_subdir
    out_dir.mkdir(parents=True, exist_ok=True)

    fixed = {**MAIN_FIXED, 'init_mode': init_mode}
    data_ev, ev_sums = _load_ev()
    days = _select_32_days()
    print(f"  {len(days)} dias  init_mode={init_mode}")
    rows = []
    wall = time.time()

    for i, path in enumerate(days):
        parts  = path.stem.split('_')
        date, season, dow = parts[2], parts[3], parts[4]
        data_en = pd.read_csv(path).round(DECIMAL_DIGITS)
        base_pk = float(data_en['Pconv'].max())
        uc_pk   = float(np.max(data_en['Pconv'].values + ev_sums))
        print(f"\n[{i+1}/{len(days)}]  {date}  {season}  {dow}  base_peak={base_pk:,.2f} kW")

        try:
            result, elapsed = _run_nsga3(
                data_en, data_ev, date, season, dow,
                out_dir / date, ev_sums, **fixed,
            )
            f1, f2, f3 = _best(result)
            pf = len(result['pareto_front']['F_values'])
            delta_uc = (uc_pk - f1) / uc_pk * 100
            status = 'ok'
            print(f"  f1={f1:,.2f} kW  Δunc={delta_uc:+.2f}%  PF={pf}  {elapsed:.1f}s")
        except Exception as exc:
            f1 = f2 = f3 = delta_uc = float('nan')
            pf = 0; elapsed = 0.0; status = f'error: {exc}'
            print(f"  ERROR: {exc}")

        rows.append({'date': date, 'season': season, 'dow': dow,
                     'base_peak_kW': round(base_pk, 2), 'unc_peak_kW': round(uc_pk, 2),
                     'n3_f1_kW': round(f1, 2) if not np.isnan(f1) else float('nan'),
                     'n3_f2': round(f2, 2) if not np.isnan(f2) else float('nan'),
                     'n3_f3': round(f3, 2) if not np.isnan(f3) else float('nan'),
                     'delta_unc_pct': round(delta_uc, 4) if not np.isnan(delta_uc) else float('nan'),
                     'n3_time_s': round(elapsed, 1), 'pf_size': pf, 'status': status})
        pd.DataFrame(rows).to_csv(out_dir / csv_name, index=False)

        rem = (time.time() - wall) / (i + 1) * (len(days) - i - 1)
        print(f"  ETA {rem/60:.1f} min")

    df = pd.DataFrame(rows)
    df.to_csv(out_dir / csv_name, index=False)
    print(f"\nSalvo: {out_dir / csv_name}")
    return df


def run_gen_nsga3():
    _header("GENERALIZATION — 32 dias, NSGA-III init LCVF  (tab:generalization)")
    return _run_gen_nsga3_batch('lcvf', 'nsga3_lcvf', 'gen_nsga3_lcvf_results.csv')


def run_gen_random():
    _header("GENERALIZATION — 32 dias, NSGA-III init RANDOM  (tab:generalization-init)")
    return _run_gen_nsga3_batch('random', 'nsga3_random', 'gen_nsga3_random_results.csv')


# ══════════════════════════════════════════════════════════════════════════════
# Orquestrador
# ══════════════════════════════════════════════════════════════════════════════

EXPERIMENTS = {
    'main_campaign':   (run_main_campaign,   '~2 min'),
    'ablation_random': (run_ablation_random, '~2 min'),
    'calibration':     (run_calibration,     '~62 min'),
    'pareto3d':        (run_pareto3d,        '~64 min'),
    'spring_20221122': (run_spring_20221122, '~4 min'),
    'gen_lcvf':        (run_gen_lcvf,        '~58 min'),
    'gen_nsga3':       (run_gen_nsga3,       '~11 min'),
    'gen_random':      (run_gen_random,      '~11 min'),
}


def main():
    parser = argparse.ArgumentParser(
        description='Re-executa experimentos do artigo MDPI.',
        formatter_class=argparse.RawTextHelpFormatter,
    )
    parser.add_argument(
        '--skip', nargs='+', metavar='EXP',
        choices=list(EXPERIMENTS), default=[],
        help='Pula os experimentos listados.',
    )
    parser.add_argument(
        '--only', nargs='+', metavar='EXP',
        choices=list(EXPERIMENTS), default=None,
        help='Executa apenas os experimentos listados.',
    )
    args = parser.parse_args()

    to_run = list(EXPERIMENTS) if args.only is None else args.only
    to_run = [e for e in to_run if e not in args.skip]

    MDPI_DIR.mkdir(parents=True, exist_ok=True)

    print("=" * 60)
    print("  MDPI EXPERIMENTS")
    print(f"  Saída: {MDPI_DIR}")
    print("=" * 60)
    print("Experimentos a executar:")
    for name in to_run:
        _, est = EXPERIMENTS[name]
        print(f"  {name:<20} {est}")
    print()

    results = {}
    wall_start = time.time()

    for name in to_run:
        fn, est = EXPERIMENTS[name]
        t0 = time.time()
        try:
            results[name] = fn()
            elapsed = time.time() - t0
            print(f"\n[OK] {name}  ({elapsed/60:.1f} min)")
        except Exception as exc:
            elapsed = time.time() - t0
            print(f"\n[ERRO] {name}: {exc}  ({elapsed/60:.1f} min)")
            results[name] = None

    total = time.time() - wall_start
    print(f"\n{'='*60}")
    print(f"  Concluído em {total/60:.1f} min")
    print(f"  Artefatos em: {MDPI_DIR}")
    print(f"{'='*60}")


if __name__ == '__main__':
    main()
