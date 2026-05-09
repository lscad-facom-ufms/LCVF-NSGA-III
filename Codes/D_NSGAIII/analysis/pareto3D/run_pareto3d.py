#!/usr/bin/env python3
"""
run_pareto3d.py — Gera dados para a figura 3D da frente de Pareto

Executa dois passes por estacao (winter, spring, summer, autumn):

  Passo 1 — Random init (hybrid_ratio=0.95):
    Captura todos os individuos avaliados em todas as geracoes.
    point_type: 'random_dominated' / 'random_pareto_front'

  Passo 2 — LCVF init (hybrid_ratio=0.5):
    Mesma captura, porem com warm-start LCVF e mais liberdade de exploracao.
    point_type: 'lcvf_dominated' / 'lcvf_pareto_front'

  Referencia principal (20260424-1725, hybrid_ratio=0.95, init_mode='lcvf'):
    point_type: 'lcvf_ref'  (um ponto por estacao, campanha principal)

Classificacao: sorting nao-dominado sobre TODOS os pontos historicos de cada
passe separadamente. Pontos na primeira frente = pareto_front; demais = dominated.

Uso (a partir de Codes/D_NSGAIII/):
  python analysis/pareto3D/run_pareto3d.py              # ambos os passos
  python analysis/pareto3D/run_pareto3d.py --skip-random # reutiliza random do CSV
"""
from __future__ import annotations

import argparse
import sys
import time

import matplotlib
matplotlib.use('Agg')

import numpy as np
import pandas as pd
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent
CODE_DIR   = SCRIPT_DIR.parent.parent
sys.path.insert(0, str(CODE_DIR))

# ── Importa o modulo que sera patchado e os internals necessarios ─────────────
# hybrid_valley_filling_nsga3 faz `from utils.nsga.nsga3_with_initial_pop import nsga3_with_initial_pop`,
# entao o binding local esta em _hybrid_module — e esse que precisa ser patchado.
import utils.hybrid.hybrid_valley_filling_nsga3 as _hybrid_module
from utils.nsga.generate_reference_directions import generate_reference_directions
from utils.nsga.custom_bit_sampling import custom_bit_sampling
from utils.nsga.evaluate_population import evaluate_population
from utils.nsga.reproduction import reproduction
from utils.nsga.non_dominated_sorting import non_dominated_sorting
from utils.nsga.niching_selection import niching_selection
from utils.nsga.packets import (
    repair_individual_unpacked, pack_individual, unpack_individual,
)

from utils.hybrid.run_hybrid_optimization import run_hybrid_optimization

# ── Configuracoes ─────────────────────────────────────────────────────────────
REPO_ROOT    = (CODE_DIR / '../../').resolve()
ALL_DAYS_DIR = REPO_ROOT / 'Datasets/ProcessedData/Cities/CampoGrande/all_days'
BOULDER_DIR  = REPO_ROOT / 'Datasets/ProcessedData/Vehicles/Boulder'
RESULTS_DIR  = SCRIPT_DIR / 'results'

SCENARIO = 's6'
EV_FILE  = BOULDER_DIR / 'evp_bld_s6_baseline_increased.csv'

INSTANCES = [
    {'season': 'winter', 'date': '20220707', 'dow': 'thu'},
    {'season': 'spring', 'date': '20221005', 'dow': 'wed'},
    {'season': 'summer', 'date': '20230104', 'dow': 'wed'},
    {'season': 'autumn', 'date': '20230405', 'dow': 'wed'},
]

# Resultados da campanha principal (20260424-1725, init_mode='lcvf', hybrid_ratio=0.95)
LCVF_REF = {
    'winter': (100_437.93, 260_398.38,  47_771.34),
    'spring': (137_028.72, 370_398.82, 111_790.80),
    'summer': (100_376.81, 220_966.78,  53_388.70),
    'autumn': (126_154.98, 309_864.89,  96_447.49),
}

POP_SIZE = 50   # overridden by --pop-size
MAX_GEN  = 150  # overridden by --max-gen
DECIMAL_DIGITS = 5

FIXED_RANDOM = dict(
    n_vf_iterations = 4,
    crossover_rate  = 0.9,
    mutation_rate   = 0.002,
    ref_partitions  = 8,
    hybrid_ratio    = 0.95,
    init_mode       = 'random',
)

# hybrid_ratio=0.5: 50% dos veiculos livres para NSGA-III explorar
# (vs 0.95 da campanha principal). Gera variacao suficiente para uma nuvem visivel.
HYBRID_RATIO_LCVF = 0.5
FIXED_LCVF = dict(
    n_vf_iterations = 4,
    crossover_rate  = 0.9,
    mutation_rate   = 0.002,
    ref_partitions  = 8,
    hybrid_ratio    = HYBRID_RATIO_LCVF,
    init_mode       = 'lcvf',
)


# ── Funcao com captura de historico completo ──────────────────────────────────
_captured_offspring_F: list[np.ndarray] = []


def _nsga3_with_history_capture(
    problem,
    initial_population=None,
    pop_size=150,
    max_gen=100,
    crossover_rate=0.9,
    mutation_rate=0.01,
    ref_partitions=12,
):
    """
    Copia exata de nsga3_with_initial_pop com captura de todos os F_values
    avaliados (populacao inicial + offspring de cada geracao).
    """
    global _captured_offspring_F
    _captured_offspring_F.clear()

    ref_dirs = generate_reference_directions(problem.n_obj, ref_partitions)

    if initial_population is not None and len(initial_population) >= pop_size:
        population = initial_population[:pop_size]
    else:
        population = custom_bit_sampling(problem, pop_size)

    print("  Reparando populacao inicial...")
    repaired = []
    for ind in population:
        ind_bool     = unpack_individual(ind, problem.n_var)
        ind_repaired = repair_individual_unpacked(ind_bool, problem)
        repaired.append(pack_individual(ind_repaired))
    population = np.array(repaired)
    print(f"  Populacao inicial reparada: {len(population)} individuos")

    F_values, G_values = evaluate_population(population, problem)
    _captured_offspring_F.append(F_values.copy())

    history = []

    for gen in range(max_gen):
        gen_start = time.time()

        offspring = reproduction(population, problem, crossover_rate, mutation_rate)
        offspring_F, offspring_G = evaluate_population(offspring, problem)
        _captured_offspring_F.append(offspring_F.copy())

        combined_population = np.concatenate([population, offspring], axis=0)
        combined_F          = np.concatenate([F_values, offspring_F], axis=0)
        combined_G          = np.concatenate([G_values, offspring_G], axis=0)

        fronts = non_dominated_sorting(combined_population, combined_F, combined_G)

        new_population, new_F, new_G = [], [], []
        for front in fronts:
            if len(new_population) + len(front) <= pop_size:
                new_population.extend(combined_population[front])
                new_F.extend(combined_F[front])
                new_G.extend(combined_G[front])
            else:
                remaining = pop_size - len(new_population)
                selected_indices = niching_selection(
                    front, combined_population, combined_F, ref_dirs, remaining,
                    already_selected_F=new_F,
                )
                new_population.extend(combined_population[selected_indices])
                new_F.extend(combined_F[selected_indices])
                new_G.extend(combined_G[selected_indices])
                break

        population = np.array(new_population)
        F_values   = np.array(new_F)
        G_values   = np.array(new_G)

        total_viol    = np.sum(G_values, axis=1)
        feasible_mask = total_viol <= 0
        n_feasible    = int(np.sum(feasible_mask))

        record = {
            'gen':               gen + 1,
            'n_feasible':        n_feasible,
            'feasibility_ratio': round(n_feasible / len(population), 4),
            'pareto_size':       len(fronts[0]),
            'mean_g1_sum':       round(float(np.mean(np.sum(G_values, axis=1))), 4),
            'min_g1_sum':        round(float(np.min(total_viol)), 4),
            'pop_best_f1':       round(float(np.min(F_values[:, 0])), 4),
            'pop_best_f2':       round(float(np.min(F_values[:, 1])), 4),
            'pop_best_f3':       round(float(np.min(F_values[:, 2])), 4),
            'gen_time_s':        round(time.time() - gen_start, 3),
        }
        if n_feasible > 0:
            F_feas = F_values[feasible_mask]
            record.update({
                'best_f1': round(float(np.min(F_feas[:, 0])), 4),
                'best_f2': round(float(np.min(F_feas[:, 1])), 4),
                'best_f3': round(float(np.min(F_feas[:, 2])), 4),
                'mean_f1': round(float(np.mean(F_feas[:, 0])), 4),
                'mean_f2': round(float(np.mean(F_feas[:, 1])), 4),
                'mean_f3': round(float(np.mean(F_feas[:, 2])), 4),
            })
        else:
            record.update({k: None for k in
                           ('best_f1', 'best_f2', 'best_f3',
                            'mean_f1', 'mean_f2', 'mean_f3')})
        history.append(record)

        if (gen + 1) % 10 == 0 or gen == 0:
            if n_feasible > 0:
                bf1, bf2, bf3 = record['best_f1'], record['best_f2'], record['best_f3']
                feas_str = f"feasible={n_feasible}/{len(population)}"
            else:
                idx = int(np.argmin(total_viol))
                bf1, bf2, bf3 = F_values[idx, 0], F_values[idx, 1], F_values[idx, 2]
                feas_str = f"feasible=0/{len(population)} (min_viol={total_viol[idx]:.1f})"
            print(f"Generation {gen+1}/{max_gen}: Best f1={bf1:.2f}, f2={bf2:.2f}, "
                  f"f3={bf3:.2f} | {feas_str}")

    return population, F_values, G_values, ref_dirs, history


# ── Classificacao global de dominancia ───────────────────────────────────────

def _global_classify(F_all: np.ndarray) -> list[str]:
    """
    Sorting nao-dominado sobre todos os F_all historicos.
    Retorna 'pareto_front' para pontos nao dominados por nenhum outro; 'dominated' para os demais.
    """
    n = len(F_all)
    is_dominated = np.zeros(n, dtype=bool)

    for i in range(n):
        fi = F_all[i]
        leq = np.all(F_all <= fi, axis=1)
        lt  = np.any(F_all <  fi, axis=1)
        dominators = leq & lt
        dominators[i] = False
        if dominators.any():
            is_dominated[i] = True

    return ['dominated' if d else 'pareto_front' for d in is_dominated]


# ── Executa um passe completo (4 estacoes) com uma config ─────────────────────

def _run_pass(data_ev_base: pd.DataFrame, fixed_params: dict, prefix: str,
              output_csv: Path, rows_so_far: list[dict]) -> list[dict]:
    """
    Executa as 4 estacoes com fixed_params. Retorna lista de rows com
    point_type = '{prefix}_dominated' ou '{prefix}_pareto_front'.
    """
    expected_evals = POP_SIZE * (MAX_GEN + 1)
    new_rows: list[dict] = []

    _original_fn = _hybrid_module.nsga3_with_initial_pop
    _hybrid_module.nsga3_with_initial_pop = _nsga3_with_history_capture

    try:
        for idx, inst in enumerate(INSTANCES, start=1):
            season = inst['season']
            date   = inst['date']
            dow    = inst['dow']

            city_file = ALL_DAYS_DIR / f'pc_cgr_{date}_{season}_{dow}.csv'
            if not city_file.exists():
                print(f"[AVISO] {city_file.name} nao encontrado -- pulando {season}")
                continue

            data_en   = pd.read_csv(city_file).round(DECIMAL_DIGITS)
            inst_name = f'bld_{SCENARIO}_cgr_{date}_{season}_{dow}'
            run_dir   = RESULTS_DIR / f'{season}_{prefix}'
            run_dir.mkdir(parents=True, exist_ok=True)

            print(f"\n{'='*60}")
            print(f"[{prefix.upper()}  {idx}/4] {season.upper()}  ({date})")
            print(f"{'='*60}")

            t0 = time.time()
            result = run_hybrid_optimization(
                data_en.copy(),
                data_ev_base.copy(),
                inst_name   = inst_name,
                results_dir = str(run_dir),
                pop_size    = POP_SIZE,
                max_gen     = MAX_GEN,
                **fixed_params,
            )
            elapsed = time.time() - t0

            # Historico completo: classificacao global dominado vs nao-dominado
            F_all_history = np.vstack(_captured_offspring_F)
            memberships   = _global_classify(F_all_history)

            for f, m in zip(F_all_history, memberships):
                new_rows.append({
                    'season':     season,
                    'f1':         float(f[0]),
                    'f2':         float(f[1]),
                    'f3':         float(f[2]),
                    'point_type': f'{prefix}_{m}',
                })

            # Frente de Pareto da ULTIMA geracao (retorno direto do algoritmo)
            F_final_pf = result['pareto_front']['F_values']
            for f in F_final_pf:
                new_rows.append({
                    'season':     season,
                    'f1':         float(f[0]),
                    'f2':         float(f[1]),
                    'f3':         float(f[2]),
                    'point_type': f'{prefix}_final_pf',
                })

            pf_mask   = np.array([m == 'pareto_front' for m in memberships])
            pf_size   = int(pf_mask.sum())
            f1_pf_min = float(F_all_history[pf_mask, 0].min()) if pf_size > 0 else float('nan')
            print(f"  Avaliados : {len(F_all_history)}  (esperado: {expected_evals})")
            print(f"  Dominados : {len(F_all_history) - pf_size}")
            print(f"  PF global : {pf_size} pontos  |  f1_min={f1_pf_min:,.2f} kW")
            print(f"  PF final  : {len(F_final_pf)} pontos")
            print(f"  Tempo     : {elapsed:.1f} s  ({elapsed/60:.1f} min)")

            # Salva incrementalmente
            all_rows = rows_so_far + new_rows
            pd.DataFrame(all_rows).to_csv(output_csv, index=False)
            print(f"  [salvo] {output_csv.name}")

    finally:
        _hybrid_module.nsga3_with_initial_pop = _original_fn
        print(f"\n[patch revertido] nsga3_with_initial_pop restaurado ({prefix}).")

    return new_rows


# ── Main ──────────────────────────────────────────────────────────────────────

def main() -> None:
    global POP_SIZE, MAX_GEN, RESULTS_DIR

    parser = argparse.ArgumentParser(description='Gera dados para figura 3D Pareto')
    parser.add_argument('--skip-random', action='store_true',
                        help='Reutiliza dados random do CSV existente (apenas roda passo LCVF)')
    parser.add_argument('--pop-size', type=int, default=POP_SIZE,
                        help=f'Tamanho da populacao (default: {POP_SIZE})')
    parser.add_argument('--max-gen', type=int, default=MAX_GEN,
                        help=f'Numero maximo de geracoes (default: {MAX_GEN})')
    args = parser.parse_args()

    POP_SIZE = args.pop_size
    MAX_GEN  = args.max_gen
    RESULTS_DIR = SCRIPT_DIR / 'results' / f'p{POP_SIZE}_g{MAX_GEN}'

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_CSV = RESULTS_DIR / 'pareto3d_data.csv'

    if not EV_FILE.exists():
        raise FileNotFoundError(f"EV file not found: {EV_FILE}")

    data_ev_base = pd.read_csv(EV_FILE)

    print("=" * 60)
    print("DADOS PARA FIGURA 3D — RANDOM vs LCVF")
    print("=" * 60)
    print(f"pop={POP_SIZE}, gen={MAX_GEN}")
    print(f"Random : hybrid_ratio={FIXED_RANDOM['hybrid_ratio']}, init_mode=random")
    print(f"LCVF   : hybrid_ratio={FIXED_LCVF['hybrid_ratio']}, init_mode=lcvf")
    print(f"Saida  : {OUTPUT_CSV}\n")

    rows: list[dict] = []

    # Referencia da campanha principal (ponto unico por estacao)
    for season, (f1, f2, f3) in LCVF_REF.items():
        rows.append({'season': season, 'f1': f1, 'f2': f2, 'f3': f3,
                     'point_type': 'lcvf_ref'})

    # ── Passo 1: random init ──────────────────────────────────────────────────
    if args.skip_random and OUTPUT_CSV.exists():
        df_old = pd.read_csv(OUTPUT_CSV)
        # Renomeia tipos antigos se o CSV foi gerado antes da refatoracao
        rename_map = {
            'dominated':    'random_dominated',
            'pareto_front': 'random_pareto_front',
        }
        df_old['point_type'] = df_old['point_type'].replace(rename_map)
        # Descarta qualquer dado lcvf ja existente (sera regenerado)
        keep_mask = df_old['point_type'].isin(['random_dominated', 'random_pareto_front',
                                               'lcvf_ref'])
        rows = df_old[keep_mask].to_dict('records')
        n_random = len([r for r in rows if r['point_type'] != 'lcvf_ref'])
        print(f"[--skip-random] {n_random} pontos random carregados do CSV.")
    else:
        print("\n" + "=" * 60)
        print("PASSO 1 — RANDOM INIT")
        print("=" * 60)
        rows += _run_pass(data_ev_base, FIXED_RANDOM, 'random', OUTPUT_CSV, rows)

    # ── Passo 2: LCVF init ────────────────────────────────────────────────────
    print("\n" + "=" * 60)
    print(f"PASSO 2 — LCVF INIT  (hybrid_ratio={HYBRID_RATIO_LCVF})")
    print("=" * 60)
    rows += _run_pass(data_ev_base, FIXED_LCVF, 'lcvf', OUTPUT_CSV, rows)

    # ── Salva final e resumo ──────────────────────────────────────────────────
    df = pd.DataFrame(rows)
    df.to_csv(OUTPUT_CSV, index=False)

    print(f"\n{'='*60}")
    print("RESUMO FINAL")
    print(f"{'='*60}")
    for season in ['winter', 'spring', 'summer', 'autumn']:
        r_dom = df[(df['season'] == season) & (df['point_type'] == 'random_dominated')]
        r_pf  = df[(df['season'] == season) & (df['point_type'] == 'random_pareto_front')]
        l_dom = df[(df['season'] == season) & (df['point_type'] == 'lcvf_dominated')]
        l_pf  = df[(df['season'] == season) & (df['point_type'] == 'lcvf_pareto_front')]
        ref   = df[(df['season'] == season) & (df['point_type'] == 'lcvf_ref')]
        if len(r_dom) + len(r_pf) == 0:
            print(f"  {season:6s}: sem dados")
            continue
        r_f1  = r_pf['f1'].min() if len(r_pf) > 0 else float('nan')
        l_f1  = l_pf['f1'].min() if len(l_pf) > 0 else float('nan')
        ref_f1 = ref['f1'].iloc[0] if len(ref) > 0 else float('nan')
        print(f"  {season:6s}: random PF f1={r_f1:,.2f}  |  "
              f"lcvf PF f1={l_f1:,.2f}  |  ref={ref_f1:,.2f} kW")

    print(f"\nTotal de pontos: {len(df)}")
    print(f"Dados salvos em: {OUTPUT_CSV}")
    print(f"\nProximo passo:")
    print(f"  python analysis/pareto3D/gen_figure_pareto3d.py --data-csv {OUTPUT_CSV}")


if __name__ == '__main__':
    main()
