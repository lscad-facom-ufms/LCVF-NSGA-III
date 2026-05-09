#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
experiment_pop_gen.py — Experimento de escalonamento de POP_SIZE × MAX_GEN.

Combinações disponíveis:
    pop_size=10,  max_gen=50
    pop_size=20,  max_gen=100
    pop_size=50,  max_gen=150
    pop_size=100, max_gen=200

Pode ser chamado diretamente ou via main.py:
    cd Codes/D_NSGAIII
    python utils/config/experiment_pop_gen.py

Saídas (em Results/.../experiments/):
    experiment_summary.csv  — uma linha por execução
    experiment_pareto.csv   — uma linha por solução na frente de Pareto
"""

import sys
import time
import traceback
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

# Garante que D_NSGAIII/ está no sys.path independentemente de onde o script é chamado
_D_NSGAIII_DIR = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(_D_NSGAIII_DIR))

from utils.config.run_pipeline_main import run_pipeline
from utils.hybrid.run_hybrid_optimization import run_hybrid_optimization
from utils.nsga.non_dominated_sorting import non_dominated_sorting

# =============================================================================
# Combinações disponíveis — fonte única de verdade (importada pelo main.py)
# =============================================================================

EXPERIMENT_CONFIGS = [
    {'pop_size':  10, 'max_gen':  50, 'est_time': '~2 min'},
    {'pop_size':  20, 'max_gen': 100, 'est_time': '~8 min'},
    {'pop_size':  50, 'max_gen': 150, 'est_time': '~20 min'},
    {'pop_size': 100, 'max_gen': 200, 'est_time': '~45 min'},
]

# Defaults para execução standalone
_INIT_MODE_DEFAULT    = 'random'
_PATH_ROOT            = './../../'
_EV_DIR               = 'Datasets/ProcessedData/Vehicles/'
_PC_DIR               = 'Datasets/ProcessedData/Cities/'
_SCHEMA_DIR_CHOICE    = 1   # CampoGrande
_SCHEMA_FILE_CHOICE   = 2   # pc_cgr_20220707_winter_thu.csv
_SCENARIO_DIR_CHOICE  = 1   # Boulder
_SCENARIO_FILE_CHOICE = 6   # evp_bld_s6_baseline_increased.csv


# =============================================================================
# Helpers
# =============================================================================

def append_to_csv(filepath: Path, df: pd.DataFrame) -> None:
    """Acrescenta df ao CSV, criando cabeçalho apenas na primeira vez."""
    write_header = not filepath.exists()
    df.to_csv(filepath, mode='a', index=False, header=write_header)


def _save_run(run_id, pop_size, max_gen, init_mode, inst_name,
              results, timestamp, exp_dir: Path) -> None:
    """Persiste resumo e frente de Pareto de uma execução bem-sucedida."""
    summary_csv = exp_dir / 'experiment_summary.csv'
    pareto_csv  = exp_dir / 'experiment_pareto.csv'

    F_values   = results['F_values']
    total_time = results['stats']['total_time_seconds']

    pareto_indices = non_dominated_sorting(
        results['population'], F_values, results['G_values']
    )[0]
    pareto_F = F_values[pareto_indices]

    summary_row = pd.DataFrame([{
        'run_id':             run_id,
        'timestamp':          timestamp,
        'pop_size':           pop_size,
        'max_gen':            max_gen,
        'init_mode':          init_mode,
        'total_time_seconds': round(total_time, 2),
        'pareto_front_size':  len(pareto_indices),
        'best_f1':            round(float(np.min(F_values[:, 0])), 5),
        'best_f2':            round(float(np.min(F_values[:, 1])), 5),
        'best_f3':            round(float(np.min(F_values[:, 2])), 5),
        'mean_f1_pareto':     round(float(np.mean(pareto_F[:, 0])), 5),
        'mean_f2_pareto':     round(float(np.mean(pareto_F[:, 1])), 5),
        'mean_f3_pareto':     round(float(np.mean(pareto_F[:, 2])), 5),
        'std_f1_pareto':      round(float(np.std(pareto_F[:, 0])),  5),
        'std_f2_pareto':      round(float(np.std(pareto_F[:, 1])),  5),
        'std_f3_pareto':      round(float(np.std(pareto_F[:, 2])),  5),
        'instance':           inst_name,
        'status':             'ok',
    }])
    append_to_csv(summary_csv, summary_row)

    pareto_rows = [
        {
            'run_id':        run_id,
            'pop_size':      pop_size,
            'max_gen':       max_gen,
            'init_mode':     init_mode,
            'solution_rank': rank,
            'f1_peak_kw':    round(float(f[0]), 5),
            'f2_variance':   round(float(f[1]), 5),
            'f3_valley':     round(float(f[2]), 5),
            'instance':      inst_name,
            'timestamp':     timestamp,
        }
        for rank, f in enumerate(pareto_F, start=1)
    ]
    append_to_csv(pareto_csv, pd.DataFrame(pareto_rows))

    print(f"\n[ok] run_id={run_id} concluída em {total_time:.0f}s | "
          f"Pareto={len(pareto_indices)} soluções | "
          f"best_f1={np.min(F_values[:, 0]):.2f}")


def _save_error(run_id, pop_size, max_gen, init_mode, inst_name,
                elapsed, error, exp_dir: Path, timestamp: str) -> None:
    summary_csv = exp_dir / 'experiment_summary.csv'
    error_row = pd.DataFrame([{
        'run_id':             run_id,
        'timestamp':          timestamp,
        'pop_size':           pop_size,
        'max_gen':            max_gen,
        'init_mode':          init_mode,
        'total_time_seconds': round(elapsed, 2),
        'pareto_front_size':  0,
        'best_f1': None, 'best_f2': None, 'best_f3': None,
        'mean_f1_pareto': None, 'mean_f2_pareto': None, 'mean_f3_pareto': None,
        'std_f1_pareto':  None, 'std_f2_pareto':  None, 'std_f3_pareto':  None,
        'instance':           inst_name,
        'status':             f'error: {error}',
    }])
    append_to_csv(summary_csv, error_row)


# =============================================================================
# API pública — chamada pelo main.py quando dados já estão carregados
# =============================================================================

def run_experiments_with_data(data_en, data_ev, inst_name, results_dir,
                               init_mode: str,
                               configs: list = None,
                               run_id_offset: int = 0,
                               n_vf_iterations: int | None = None) -> None:
    """
    Executa todas as combinações de EXPERIMENT_CONFIGS usando dados já carregados.

    Parâmetros
    ----------
    data_en, data_ev  : DataFrames já lidos pelo pipeline
    inst_name         : nome da instância
    results_dir       : diretório base de resultados
    init_mode         : 'lcvf' ou 'random'
    configs           : lista de dicts com 'pop_size'/'max_gen'; None → EXPERIMENT_CONFIGS
    run_id_offset     : offset para run_id (útil ao retomar experimentos parciais)
    n_vf_iterations   : iterações de VF; None → usa N_VF_ITERATIONS de const_hiperparameters
    """
    configs = configs or EXPERIMENT_CONFIGS
    exp_dir = Path(results_dir) / 'experiments'
    exp_dir.mkdir(parents=True, exist_ok=True)

    print(f"\nResultados serão salvos em: {exp_dir}")
    print(f"  • experiment_summary.csv")
    print(f"  • experiment_pareto.csv\n")

    for i, cfg in enumerate(configs):
        run_id   = run_id_offset + i + 1
        pop_size = cfg['pop_size']
        max_gen  = cfg['max_gen']

        print("\n" + "=" * 60)
        print(f"  Execução {i + 1}/{len(configs)}: "
              f"pop_size={pop_size}, max_gen={max_gen}, init_mode={init_mode}")
        print("=" * 60)

        t0        = time.time()
        timestamp = datetime.now().isoformat(timespec='seconds')

        try:
            results = run_hybrid_optimization(
                data_en, data_ev, inst_name,
                results_dir=str(results_dir),
                output_dir='results',
                init_mode=init_mode,
                pop_size=pop_size,
                max_gen=max_gen,
                n_vf_iterations=n_vf_iterations,
            )
            _save_run(run_id, pop_size, max_gen, init_mode,
                      inst_name, results, timestamp, exp_dir)

        except Exception as exc:
            elapsed = time.time() - t0
            print(f"\n[erro] run_id={run_id} falhou após {elapsed:.0f}s: {exc}")
            _save_error(run_id, pop_size, max_gen, init_mode,
                        inst_name, elapsed, exc, exp_dir, timestamp)
            traceback.print_exc()

    print("\n" + "=" * 60)
    print("  Todas as execuções concluídas.")
    print(f"  Resultados em: {exp_dir}")
    print("=" * 60)


# =============================================================================
# Execução standalone
# =============================================================================

def main():
    print("=" * 60)
    print("  Experimento standalone: POP_SIZE × MAX_GEN")
    print("=" * 60)

    print("\nCarregando dados...")
    data_en, data_ev, inst_name, results_dir = run_pipeline(
        path_root=_PATH_ROOT,
        ev_dir=_EV_DIR,
        pc_dir=_PC_DIR,
        schema_dir_choice=_SCHEMA_DIR_CHOICE,
        schema_file_choice=_SCHEMA_FILE_CHOICE,
        scenario_dir_choice=_SCENARIO_DIR_CHOICE,
        scenario_file_choice=_SCENARIO_FILE_CHOICE,
        file_pattern='*.csv',
        decimal_digits=5,
    )
    print(f"Instância: {inst_name}")
    print(f"Veículos: {len(data_ev)} | Timeslots: {len(data_en)}")

    run_experiments_with_data(
        data_en, data_ev, inst_name, results_dir,
        init_mode=_INIT_MODE_DEFAULT,
    )


if __name__ == '__main__':
    main()
