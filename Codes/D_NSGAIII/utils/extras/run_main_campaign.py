#!/usr/bin/env python3
"""
run_main_campaign.py — 4 instâncias sazonais, LCVF init, hybrid_ratio=0.5.

Replica a campanha principal do paper (tab:comparison-pc) com hr=0.5.

Uso (a partir de Codes/D_NSGAIII/):
  python utils/extras/run_main_campaign.py

Saída:
  Results/CampoGrande/NSGAIII/main_campaign/main_campaign_results.csv
"""
from __future__ import annotations

import sys
import time

import matplotlib
matplotlib.use('Agg')

import numpy as np
import pandas as pd
from pathlib import Path

# ── Resolução de caminhos ─────────────────────────────────────────────────────
_EXTRAS_DIR      = Path(__file__).resolve().parent          # D_NSGAIII/utils/extras/
CODE_DIR         = _EXTRAS_DIR.parent.parent                # D_NSGAIII/
REPO_ROOT        = (CODE_DIR / '../../').resolve()          # power-charging-ves/

if str(CODE_DIR) not in sys.path:
    sys.path.insert(0, str(CODE_DIR))

from utils.hybrid.run_hybrid_optimization import run_hybrid_optimization
from utils.config.update_pev_ts import sum_energy_by_timeslot

# ── Configurações ─────────────────────────────────────────────────────────────
ALL_DAYS_DIR     = REPO_ROOT / 'Datasets/ProcessedData/Cities/CampoGrande/all_days'
BOULDER_DIR      = REPO_ROOT / 'Datasets/ProcessedData/Vehicles/Boulder'
BASE_RESULTS_DIR = REPO_ROOT / 'Results' / 'CampoGrande' / 'NSGAIII'

SCENARIO        = 's6'
EV_FILE         = BOULDER_DIR / 'evp_bld_s6_baseline_increased.csv'

HYBRID_RATIO    = 0.5
POP_SIZE        = 10
MAX_GEN         = 50
CROSSOVER_RATE  = 0.9
MUTATION_RATE   = 0.002
REF_PARTITIONS  = 8
N_VF_ITERATIONS = 4
DECIMAL_DIGITS  = 5

INSTANCES = [
    {'season': 'winter', 'date': '20220707', 'dow': 'thu'},
    {'season': 'spring', 'date': '20221005', 'dow': 'wed'},
    {'season': 'summer', 'date': '20230104', 'dow': 'wed'},
    {'season': 'autumn', 'date': '20230405', 'dow': 'wed'},
]

FIXED = dict(
    hybrid_ratio    = HYBRID_RATIO,
    init_mode       = 'lcvf',
    crossover_rate  = CROSSOVER_RATE,
    mutation_rate   = MUTATION_RATE,
    ref_partitions  = REF_PARTITIONS,
    n_vf_iterations = N_VF_ITERATIONS,
)


def main() -> None:
    out_dir = BASE_RESULTS_DIR / 'main_campaign'
    out_dir.mkdir(parents=True, exist_ok=True)

    print("=" * 60)
    print("MAIN CAMPAIGN — VF-NSGA-III  (hybrid_ratio=0.5, LCVF init)")
    print(f"  pop={POP_SIZE}  gen={MAX_GEN}  hr={HYBRID_RATIO}")
    print("=" * 60)

    if not EV_FILE.exists():
        raise FileNotFoundError(f"EV file not found: {EV_FILE}")

    data_ev_base = pd.read_csv(EV_FILE)
    ev_sums_base = sum_energy_by_timeslot(data_ev_base, total_timeslots=144)
    rows = []

    for inst in INSTANCES:
        season, date, dow = inst['season'], inst['date'], inst['dow']
        city_file = ALL_DAYS_DIR / f'pc_cgr_{date}_{season}_{dow}.csv'

        if not city_file.exists():
            print(f"[SKIP] {city_file.name} not found")
            continue

        run_dir   = out_dir / season
        run_dir.mkdir(parents=True, exist_ok=True)
        inst_name = f'bld_{SCENARIO}_cgr_{date}_{season}_{dow}'

        data_en = pd.read_csv(city_file).round(DECIMAL_DIGITS)
        print(f"\n{'='*60}")
        print(f"[{season.upper()}]  {date}  base_peak={data_en['Pconv'].max():,.2f} kW")
        print(f"{'='*60}")

        t0 = time.time()
        try:
            result  = run_hybrid_optimization(
                data_en.copy(), data_ev_base.copy(),
                inst_name   = inst_name,
                results_dir = str(run_dir),
                pop_size    = POP_SIZE,
                max_gen     = MAX_GEN,
                ev_sums     = ev_sums_base,
                **FIXED,
            )
            elapsed = time.time() - t0
            F       = result['F_values']
            best_f1 = float(np.min(F[:, 0]))
            best_f2 = float(np.min(F[:, 1]))
            best_f3 = float(np.min(F[:, 2]))
            pf_size = len(result['pareto_front']['F_values'])
            status  = 'ok'
            print(f"  f1={best_f1:,.2f} kW  f2={best_f2/1e3:.3f}×10³  f3={best_f3/1e3:.3f}×10³")
            print(f"  PF size={pf_size}  time={elapsed:.1f}s")
        except Exception as exc:
            elapsed = time.time() - t0
            best_f1 = best_f2 = best_f3 = float('nan')
            pf_size = 0; status = f'error: {exc}'
            print(f"  ERROR: {exc}")

        rows.append({
            'season': season, 'date': date,
            'pop_size': POP_SIZE, 'max_gen': MAX_GEN, 'hybrid_ratio': HYBRID_RATIO,
            'init_mode': 'lcvf', 'best_f1': best_f1,
            'best_f2': best_f2, 'best_f3': best_f3,
            'pf_size': pf_size, 'elapsed_s': round(elapsed, 2), 'status': status,
        })

    df = pd.DataFrame(rows)
    csv_path = out_dir / 'main_campaign_results.csv'
    df.to_csv(csv_path, index=False)
    print(f"\nResults saved: {csv_path}")
    print(df[['season', 'best_f1', 'best_f2', 'best_f3', 'elapsed_s', 'status']].to_string(index=False))
    print(f"\nPróximo passo:")
    print(f"  python analysis.py --analysis gen_tex")


if __name__ == '__main__':
    main()
