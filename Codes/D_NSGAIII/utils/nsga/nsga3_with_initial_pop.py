import time
import numpy as np

from utils.nsga.generate_reference_directions import (generate_reference_directions)
from utils.nsga.custom_bit_sampling import (custom_bit_sampling)
from utils.nsga.evaluate_population import (evaluate_population)
from utils.nsga.reproduction import (reproduction)
from utils.nsga.non_dominated_sorting import (non_dominated_sorting)
from utils.nsga.niching_selection import (niching_selection)
from utils.nsga.packets import (repair_individual_unpacked, pack_individual, unpack_individual)


#########################################
# Versão modificada do NSGA-III para aceitar população inicial
#########################################
def nsga3_with_initial_pop(problem, initial_population=None, pop_size=150, max_gen=100,
                          crossover_rate=0.9, mutation_rate=0.01, ref_partitions=12):
    """
    Versão modificada do NSGA-III que aceita uma população inicial

    Args:
        problem: Instância de EVChargingProblem
        initial_population: População inicial empacotada (opcional)
        outros parâmetros: Igual ao NSGA-III original

    Returns:
        population, F_values, G_values, ref_dirs, history
        history: lista de dicts com métricas por geração para debug/análise
    """
    ref_dirs = generate_reference_directions(problem.n_obj, ref_partitions)

    # Usar população inicial fornecida ou gerar uma nova
    if initial_population is not None and len(initial_population) >= pop_size:
        population = initial_population[:pop_size]
    else:
        population = custom_bit_sampling(problem, pop_size)

    # Reparar população inicial: indivíduos VF-derivados têm veículos parciais com
    # apenas os slots LCVF pré-alocados (< TSRemaining), gerando g1 >> 0 sem reparo.
    print("  Reparando população inicial...")
    repaired = []
    for ind in population:
        ind_bool     = unpack_individual(ind, problem.n_var)
        ind_repaired = repair_individual_unpacked(ind_bool, problem)
        repaired.append(pack_individual(ind_repaired))
    population = np.array(repaired)
    print(f"  População inicial reparada: {len(population)} indivíduos")

    F_values, G_values = evaluate_population(population, problem)
    history = []

    for gen in range(max_gen):
        gen_start = time.time()

        offspring = reproduction(population, problem, crossover_rate, mutation_rate)
        offspring_F, offspring_G = evaluate_population(offspring, problem)
        combined_population = np.concatenate([population, offspring], axis=0)
        combined_F = np.concatenate([F_values, offspring_F], axis=0)
        combined_G = np.concatenate([G_values, offspring_G], axis=0)

        fronts = non_dominated_sorting(combined_population, combined_F, combined_G)

        new_population = []
        new_F = []
        new_G = []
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
        F_values = np.array(new_F)
        G_values = np.array(new_G)

        # ── coleta métricas para o histórico ──────────────────────────────────
        total_viol    = np.sum(G_values, axis=1)
        feasible_mask = total_viol <= 0
        n_feasible    = int(np.sum(feasible_mask))

        record = {
            'gen':              gen + 1,
            'n_feasible':       n_feasible,
            'feasibility_ratio': round(n_feasible / len(population), 4),
            # frente de Pareto do pool combinado (fronts[0] já calculado acima)
            'pareto_size':      len(fronts[0]),
            # g1 é a única restrição ativa (violação de energia por veículo)
            'mean_g1_sum':      round(float(np.mean(np.sum(G_values, axis=1))), 4),
            'min_g1_sum':       round(float(np.min(total_viol)), 4),
            # melhores valores de toda a população (útil quando n_feasible=0)
            'pop_best_f1':      round(float(np.min(F_values[:, 0])), 4),
            'pop_best_f2':      round(float(np.min(F_values[:, 1])), 4),
            'pop_best_f3':      round(float(np.min(F_values[:, 2])), 4),
            'gen_time_s':       round(time.time() - gen_start, 3),
        }

        if n_feasible > 0:
            F_feas = F_values[feasible_mask]
            record.update({
                'best_f1':  round(float(np.min(F_feas[:, 0])), 4),
                'best_f2':  round(float(np.min(F_feas[:, 1])), 4),
                'best_f3':  round(float(np.min(F_feas[:, 2])), 4),
                'mean_f1':  round(float(np.mean(F_feas[:, 0])), 4),
                'mean_f2':  round(float(np.mean(F_feas[:, 1])), 4),
                'mean_f3':  round(float(np.mean(F_feas[:, 2])), 4),
            })
        else:
            record.update({
                'best_f1': None, 'best_f2': None, 'best_f3': None,
                'mean_f1': None, 'mean_f2': None, 'mean_f3': None,
            })

        history.append(record)
        # ─────────────────────────────────────────────────────────────────────

        if (gen + 1) % 10 == 0 or gen == 0:
            if n_feasible > 0:
                bf1, bf2, bf3 = record['best_f1'], record['best_f2'], record['best_f3']
                feas_str = f"feasible={n_feasible}/{len(population)}"
            else:
                best_viol_idx = int(np.argmin(total_viol))
                bf1 = F_values[best_viol_idx, 0]
                bf2 = F_values[best_viol_idx, 1]
                bf3 = F_values[best_viol_idx, 2]
                feas_str = f"feasible=0/{len(population)} (min_viol={total_viol[best_viol_idx]:.1f})"
            print(f"Generation {gen+1}/{max_gen}: Best f1={bf1:.2f}, f2={bf2:.2f}, f3={bf3:.2f} | {feas_str}")

    return population, F_values, G_values, ref_dirs, history