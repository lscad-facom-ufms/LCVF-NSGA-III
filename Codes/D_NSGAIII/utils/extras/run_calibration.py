#!/usr/bin/env python3
"""
run_calibration.py — Experimento de calibração de hiperparâmetros (tab:calibration)

Executa VF-NSGA-III com 4 configurações de (pop_size, max_gen) na instância
de inverno (2022-07-07, cenário S6) e registra f1, f2, f3, tempo e avaliações.

Configurações testadas:
  Config 1: pop_size= 10, max_gen=  50  (  510 avaliações)
  Config 2: pop_size= 20, max_gen= 100  (2.020 avaliações)
  Config 3: pop_size= 50, max_gen= 150  (7.550 avaliações)
  Config 4: pop_size=100, max_gen= 500  (50.100 avaliações)

Estratégia de inicialização: init_mode='random'
  Com init_mode='lcvf' o algoritmo converge na geração 1 e nenhum dos 4 configs
  produz variação em f1/f2/f3. A init aleatória mostra variação real: configs
  maiores convergem melhor, reforçando o argumento de que o warm-start LCVF
  elimina essa dependência e torna N_pop=10, N_gen=50 suficiente.

Hiperparâmetros fixos (mesmos valores do artigo, exceto init_mode):
  n_vf_iterations=4, hybrid_ratio=0.95, crossover_rate=0.9,
  mutation_rate=0.002, ref_partitions=8, init_mode='random'

Uso (a partir de Codes/D_NSGAIII/):
  python utils/extras/run_calibration.py

Saídas:
  Results/CampoGrande/NSGAIII/calibration/calibration_results.csv
  Results/CampoGrande/NSGAIII/calibration/calibration_summary.txt
  Results/CampoGrande/NSGAIII/calibration/p<N>_g<G>/   <- artefatos por configuração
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
_EXTRAS_DIR = Path(__file__).resolve().parent          # D_NSGAIII/utils/extras/
CODE_DIR    = _EXTRAS_DIR.parent.parent                # D_NSGAIII/
REPO_ROOT   = (CODE_DIR / '../../').resolve()          # power-charging-ves/

if str(CODE_DIR) not in sys.path:
    sys.path.insert(0, str(CODE_DIR))

from utils.hybrid.run_hybrid_optimization import run_hybrid_optimization

ALL_DAYS_DIR = REPO_ROOT / 'Datasets/ProcessedData/Cities/CampoGrande/all_days'
BOULDER_DIR  = REPO_ROOT / 'Datasets/ProcessedData/Vehicles/Boulder'
RESULTS_DIR  = REPO_ROOT / 'Results' / 'CampoGrande' / 'NSGAIII' / 'calibration'

# ── Instância de referência ───────────────────────────────────────────────────
DATE         = '20220707'
SEASON       = 'winter'
DOW          = 'thu'
SCENARIO     = 's6'
EV_FILE      = BOULDER_DIR / 'evp_bld_s6_baseline_increased.csv'
CITY_FILE    = ALL_DAYS_DIR / f'pc_cgr_{DATE}_{SEASON}_{DOW}.csv'
DECIMAL_DIGITS = 5

# ── Hiperparâmetros fixos ─────────────────────────────────────────────────────
# init_mode='random' intencional: com 'lcvf' o algoritmo converge na gen 1 e
# todos os configs produzem f1/f2/f3 idênticos (sem variação para a tabela).
FIXED = dict(
    n_vf_iterations = 4,
    crossover_rate  = 0.9,
    mutation_rate   = 0.002,
    ref_partitions  = 8,
    hybrid_ratio    = 0.95,
    init_mode       = 'random',
)

# ── Grade de calibração ───────────────────────────────────────────────────────
CONFIGS = [
    {'pop_size':  10, 'max_gen':  50},
    {'pop_size':  20, 'max_gen': 100},
    {'pop_size':  50, 'max_gen': 150},
    {'pop_size': 100, 'max_gen': 500},
]


def main() -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_CSV = RESULTS_DIR / 'calibration_results.csv'

    if not CITY_FILE.exists():
        raise FileNotFoundError(f"Arquivo da cidade não encontrado: {CITY_FILE}")
    if not EV_FILE.exists():
        raise FileNotFoundError(f"Arquivo de VEs não encontrado: {EV_FILE}")

    data_en_base = pd.read_csv(CITY_FILE).round(DECIMAL_DIGITS)
    data_ev_base = pd.read_csv(EV_FILE)

    print("=" * 60)
    print("CALIBRAÇÃO DE HIPERPARÂMETROS — VF-NSGA-III")
    print("=" * 60)
    print(f"Instância : {CITY_FILE.name}")
    print(f"Veículos  : {len(data_ev_base):,}")
    print(f"Pico base : {data_en_base['Pconv'].max():,.2f} kW")
    print(f"Fixos     : {FIXED}")
    print(f"Saídas    : {RESULTS_DIR}\n")

    rows: list[dict] = []

    for idx, cfg in enumerate(CONFIGS, start=1):
        pop_size    = cfg['pop_size']
        max_gen     = cfg['max_gen']
        evaluations = pop_size * (max_gen + 1)

        tag     = f'p{pop_size}_g{max_gen}'
        run_dir = RESULTS_DIR / tag
        run_dir.mkdir(parents=True, exist_ok=True)

        inst_name = f'bld_{SCENARIO}_cgr_{DATE}_{SEASON}_{DOW}'

        print(f"\n{'='*60}")
        print(f"[Config {idx}/{len(CONFIGS)}]  pop={pop_size}, gen={max_gen}"
              f"  |  {evaluations} avaliações")
        print(f"{'='*60}")

        t0 = time.time()
        try:
            result = run_hybrid_optimization(
                data_en_base.copy(),
                data_ev_base.copy(),
                inst_name   = inst_name,
                results_dir = str(run_dir),
                pop_size    = pop_size,
                max_gen     = max_gen,
                **FIXED,
            )
            elapsed = time.time() - t0

            F_values = result['F_values']
            pf_F     = result['pareto_front']['F_values']
            best_f1  = float(np.min(F_values[:, 0]))
            best_f2  = float(np.min(F_values[:, 1]))
            best_f3  = float(np.min(F_values[:, 2]))
            pf_size  = int(len(pf_F))
            status   = 'ok'

            print(f"  f1 (kW)       : {best_f1:>14,.2f}")
            print(f"  f2 (×10³)     : {best_f2/1e3:>14,.3f}")
            print(f"  f3 (×10³)     : {best_f3/1e3:>14,.3f}")
            print(f"  Pareto size   : {pf_size}")
            print(f"  Tempo         : {elapsed:.1f} s  ({elapsed/60:.1f} min)")

        except Exception as exc:
            elapsed = time.time() - t0
            best_f1 = best_f2 = best_f3 = float('nan')
            pf_size = 0
            status  = f'error: {exc}'
            print(f"  ERRO: {exc}")

        rows.append({
            'pop_size':    pop_size,
            'max_gen':     max_gen,
            'evaluations': evaluations,
            'time_s':      round(elapsed,      1),
            'time_min':    round(elapsed / 60, 1),
            'pf_size':     pf_size,
            'best_f1_kW':  round(best_f1, 2) if not np.isnan(best_f1) else float('nan'),
            'best_f2':     round(best_f2, 2) if not np.isnan(best_f2) else float('nan'),
            'best_f3':     round(best_f3, 2) if not np.isnan(best_f3) else float('nan'),
            'status':      status,
        })
        # Salva incrementalmente (tolerante a interrupção)
        pd.DataFrame(rows).to_csv(OUTPUT_CSV, index=False)

    df = pd.DataFrame(rows)
    _print_summary(df, OUTPUT_CSV)


def _print_summary(df: pd.DataFrame, output_csv: Path) -> None:
    ok = df['status'] == 'ok'
    lines = [
        "",
        "=" * 60,
        "RESUMO FINAL",
        "=" * 60,
        "",
        df.to_string(index=False),
        "",
    ]
    if ok.sum() >= 2:
        base  = df.loc[ok].iloc[0]
        last  = df.loc[ok].iloc[-1]
        f1_0, f1_1 = base['best_f1_kW'], last['best_f1_kW']
        t0,   t1   = base['time_min'],   last['time_min']
        ev0,  ev1  = base['evaluations'], last['evaluations']
        if f1_0 > 0:
            gain_pct = (f1_0 - f1_1) / f1_0 * 100
            lines += [
                f"Melhoria F1 (config 1 -> ultima) : {gain_pct:.4f}%",
                f"Razao de avaliacoes              : {ev1/ev0:.1f}x",
                f"Razao de tempo                   : {t1/t0:.1f}x  "
                f"({t0:.1f} min -> {t1:.1f} min)",
                "",
            ]
    lines += [
        f"Resultados completos : {output_csv}",
        f"Sumário textual      : {output_csv.parent / 'calibration_summary.txt'}",
    ]
    summary = "\n".join(lines)
    print(summary)
    (output_csv.parent / 'calibration_summary.txt').write_text(
        summary + "\n", encoding='utf-8'
    )


if __name__ == '__main__':
    main()
