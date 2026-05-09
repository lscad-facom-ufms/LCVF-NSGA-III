import numpy as np
import pandas as pd
import time
import os
from datetime import datetime

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


from utils.hybrid.hybrid_valley_filling_nsga3 import hybrid_valley_filling_nsga3
from utils.lcvf.run_valley_filling import run_valley_filling
from utils.nsga.non_dominated_sorting import non_dominated_sorting
from utils.nsga.visualize_nsga3_solutions_modified import visualize_nsga3_solutions_modified

from utils.hybrid.const_hiperparameters import (
    N_VF_ITERATIONS,
    POP_SIZE,
    MAX_GEN,
    CROSSOVER_RATE,
    MUTATION_RATE,
    REF_PARTITIONS,
    HYBRID_RATIO,
    INIT_MODE,
    VISUALIZE_INITIAL,
)


def _plot_convergence(history, result_prefix):
    if not history:
        return
    df = pd.DataFrame(history)
    gens = df['gen'].values
    fig, axes = plt.subplots(4, 1, figsize=(10, 11), sharex=True)
    fig.suptitle('NSGA-III — Convergência Geracional', fontsize=12, y=0.99)

    axes[0].plot(gens, df['best_f1'] / 1e3, '#c0392b', lw=2, label='best')
    axes[0].plot(gens, df['mean_f1'] / 1e3, '#e74c3c', lw=1, ls='--', alpha=0.6, label='mean')
    axes[0].set_ylabel('f1 — Pico\n(×10³ kW)', fontsize=8)
    axes[0].legend(fontsize=7)
    axes[0].grid(True, ls='--', alpha=0.4)

    axes[1].plot(gens, df['best_f2'] / 1e3, '#2980b9', lw=2, label='best')
    axes[1].plot(gens, df['mean_f2'] / 1e3, '#3498db', lw=1, ls='--', alpha=0.6, label='mean')
    axes[1].set_ylabel('f2 — Variação\n(×10³)', fontsize=8)
    axes[1].legend(fontsize=7)
    axes[1].grid(True, ls='--', alpha=0.4)

    axes[2].plot(gens, df['best_f3'] / 1e3, '#8e44ad', lw=2, label='best')
    axes[2].plot(gens, df['mean_f3'] / 1e3, '#9b59b6', lw=1, ls='--', alpha=0.6, label='mean')
    axes[2].set_ylabel('f3 — Vale\n(×10³)', fontsize=8)
    axes[2].legend(fontsize=7)
    axes[2].grid(True, ls='--', alpha=0.4)

    axes[3].plot(gens, df['pareto_size'], '#27ae60', lw=2)
    axes[3].set_ylabel('Pareto front\nsize', fontsize=8)
    axes[3].set_xlabel('Geração', fontsize=9)
    axes[3].grid(True, ls='--', alpha=0.4)

    plt.tight_layout()
    out = f'{result_prefix}_convergence.png'
    fig.savefig(out, dpi=150, bbox_inches='tight')
    plt.close(fig)
    print(f'[convergence] {os.path.abspath(out)}')


def _run_lcvf_only(data_en, data_ev, inst_name, results_dir, params, ev_sums=None):
    """Executa apenas o LCVF vetorizado e salva resultados (sem NSGA-III)."""
    print(f"\nModo LCVF standalone — instância: {inst_name}")
    os.makedirs(results_dir, exist_ok=True)

    start_time = time.time()
    vf_result  = run_valley_filling(
        data_en, data_ev, results_dir,
        iterations=params['n_vf_iterations'],
        ev_sums=ev_sums,
    )
    total_time = time.time() - start_time

    result_prefix = f"{results_dir}/{datetime.now().strftime('%Y%m%d_%H%M')}_lcvf"
    vf_result['tabela_resultados'].to_csv(f"{result_prefix}_stats.csv", index=False)
    print(f"[lcvf_stats]  {os.path.abspath(result_prefix + '_stats.csv')}")

    lcvf_peak = vf_result['lcvf_peak']
    print(f"\nLCVF concluído em {total_time:.2f} s  |  Pc final = {lcvf_peak:,.2f} kW")

    stats = {
        'n_vf_iterations':   params['n_vf_iterations'],
        'init_mode':         'lcvf_only',
        'total_time_seconds': total_time,
        'lcvf_peak':         lcvf_peak,
        'flag':              int(vf_result['flag']),
    }
    return {'stats': stats}


def run_hybrid_optimization(data_en, data_ev, inst_name, results_dir, output_dir='results',
                             init_mode=INIT_MODE, pop_size=None, max_gen=None,
                             mutation_rate=None, crossover_rate=None, hybrid_ratio=None,
                             ref_partitions=None, n_vf_iterations=None, ev_sums=None):
    """
    Função principal para executar o algoritmo híbrido e salvar resultados
    
    Args:
        data_en: DataFrame com dados de energia
        data_ev: DataFrame com dados dos veículos
        output_dir: Diretório para salvar resultados
        city: Nome da cidade
        scenario: Nome do cenário
    """
    print(f"\nIniciando otimização híbrida para {inst_name}\n")

    
    # Configurar parâmetros para o algoritmo híbrido
    params = {
        'n_vf_iterations': n_vf_iterations if n_vf_iterations is not None else N_VF_ITERATIONS,
        'pop_size':         pop_size        if pop_size        is not None else POP_SIZE,
        'max_gen':          max_gen         if max_gen         is not None else MAX_GEN,
        'crossover_rate':   crossover_rate  if crossover_rate  is not None else CROSSOVER_RATE,
        'mutation_rate':    mutation_rate   if mutation_rate   is not None else MUTATION_RATE,
        'ref_partitions':   ref_partitions  if ref_partitions  is not None else REF_PARTITIONS,
        'hybrid_ratio':     hybrid_ratio    if hybrid_ratio    is not None else HYBRID_RATIO,
        'visualize_initial': VISUALIZE_INITIAL,
        'init_mode':        init_mode,
    }

    # Imprimir parâmetros
    print("Parâmetros do algoritmo híbrido:")
    for key, value in params.items():
        print(f"  {key}: {value}")

    # ── Modo LCVF standalone (sem NSGA-III) ───────────────────────────────────
    if init_mode == 'lcvf_only':
        return _run_lcvf_only(data_en, data_ev, inst_name, results_dir, params, ev_sums=ev_sums)

    # Executar algoritmo híbrido
    start_time = time.time()

    # print(f'\nInstância: {inst_name}')

    population, F_values, G_values, pareto_front, problem, history = hybrid_valley_filling_nsga3(
        data_en, data_ev, inst_name, results_dir, **params, ev_sums=ev_sums,
    )
    
    total_time = time.time() - start_time
    print(f'total_time: {total_time} seconds\n')
        
    # Extract season from inst_name (format: inst_bld_sN_cgr_YYYYMMDD_season_dow)
    _inst_parts = inst_name.split('_')
    _season = _inst_parts[-2] if len(_inst_parts) >= 2 else 'unknown'

    # Save full final population so gen_pareto_fig.py can compute the dominance front
    # with real diversity. Saving only non-dominated points collapses to 1 row when
    # LCVF warm-start dominates all random individuals from generation 1.
    pareto_front_indices = non_dominated_sorting(population, F_values, G_values)[0]
    pareto_df = pd.DataFrame(F_values, columns=[f'f{i+1}' for i in range(3)])
    pareto_df.insert(0, 'season', _season)
    
    # Salvar melhores soluções para cada objetivo
    best_solutions = []
    for i in range(3):
        best_idx = np.argmin(F_values[:, i])
        best_solutions.append({
            'objective': i+1,
            'F_values': F_values[best_idx].tolist(),
            'idx': best_idx
        })
        
    best_df = pd.DataFrame(best_solutions)
    
    # Salvar estatísticas
    stats = {
        'n_vf_iterations': params['n_vf_iterations'],
        'pop_size': params['pop_size'],
        'max_gen': params['max_gen'],
        'hybrid_ratio': params['hybrid_ratio'],
        'init_mode': init_mode,
        'total_time_seconds': total_time,
        'pareto_front_size': len(pareto_front_indices),
        'best_f1': np.min(F_values[:, 0]),
        'best_f2': np.min(F_values[:, 1]),
        'best_f3': np.min(F_values[:, 2])
    }
    

    
    # # Criar diretório de saída
    # os.makedirs(output_dir, exist_ok=True)
    # os.makedirs(f"{output_dir}/img", exist_ok=True)
    os.makedirs(results_dir, exist_ok=True)
    
    # # Salvar resultados
    # result_prefix = f"{output_dir}/{time.time()}_{CITY}_{SCENARIO}_hybrid"
    result_prefix = f"{results_dir}/{datetime.now().strftime('%Y%m%d_%H%M')}_hybrid"

    stats_df = pd.DataFrame([stats])
    stats_df.to_csv(f"{result_prefix}_stats.csv", index=False)

    n_pf = len(pareto_front_indices)
    pareto_df.to_csv(f"{result_prefix}_pareto_front.csv", index=False)
    print(f'[pareto_front] {os.path.abspath(result_prefix + "_pareto_front.csv")} '
          f'({len(pareto_df)} indivíduos, {n_pf} não-dominados)')

    if history:
        history_df = pd.DataFrame(history)
        history_df.to_csv(f"{result_prefix}_gen_history.csv", index=False)
        _plot_convergence(history, result_prefix)

    # Gerar visualizações das soluções NSGA-III
    print("\n8. Gerando visualizações das soluções NSGA-III...")
    
    visualize_nsga3_solutions_modified(population, F_values, problem, data_en, results_dir)

    print("\n8.1 Verificando atendimento da demanda energética...")
    best_f1_idx = np.argmin(F_values[:, 0])  # Índice da solução com menor pico
    
    print(f"\nOtimização concluída em {total_time:.2f} segundos")
    print(f"Resultados salvos em {output_dir}")
    
    return {
        'population': population,
        'F_values': F_values,
        'G_values': G_values,
        'pareto_front': pareto_front,
        'stats': stats
    }