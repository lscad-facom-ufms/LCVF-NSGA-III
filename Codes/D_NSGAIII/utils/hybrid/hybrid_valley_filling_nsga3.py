import numpy as np
import pandas as pd
import time
import os


from utils.lcvf.run_valley_filling import (run_valley_filling)
from utils.lcvf.convert_vf_to_matrix import (convert_vf_to_matrix)
from utils.nsga.EVChargingProblemModified import (EVChargingProblemModified)
from utils.nsga.packets import (pack_individual, unpack_individual)
from utils.hybrid.hybrid_initial_population_modified import (hybrid_initial_population_modified)
from utils.nsga.custom_bit_sampling import (custom_bit_sampling)
from utils.nsga.nsga3_with_initial_pop import (nsga3_with_initial_pop)
from utils.nsga.verify_fixed_allocations import (verify_fixed_allocations)
from utils.nsga.evaluate_population import (evaluate_population)
from utils.nsga.non_dominated_sorting import (non_dominated_sorting)


from utils.hybrid.const_hiperparameters import (
    N_VF_ITERATIONS,
    POP_SIZE,
    MAX_GEN,
    CROSSOVER_RATE,
    MUTATION_RATE,
    REF_PARTITIONS,
    HYBRID_RATIO,
    VISUALIZE_INITIAL,
)

#########################################
# Função de integração principal
#########################################

def complete_vf_allocation(vf_matrix, problem):
    """
    Completes the partial LCVF matrix for remaining vehicles by assigning missing
    slots to the lowest-demand time periods within each vehicle's window.
    Returns a fully-charged matrix (g1=0 for all remaining vehicles).
    """
    X = vf_matrix.astype(np.bool_).copy()

    X_rem = X[problem._rem_idx]
    current_load = (problem.timeslots
                    + problem.fixed_consumption
                    + np.sum(X_rem * problem._rem_power, axis=0))

    for j, v_idx in enumerate(problem._rem_idx):
        current_count = int(np.sum(X[v_idx]))
        target        = int(problem._rem_ts_remaining[j])
        needed        = target - current_count

        if needed <= 0:
            continue

        start = int(problem._start[v_idx])
        end   = int(problem._end[v_idx])

        inactive_rel = np.where(~X[v_idx, start:end])[0]
        if len(inactive_rel) == 0:
            continue

        inactive_abs = inactive_rel + start
        fill_count   = min(needed, len(inactive_rel))
        sort_idx     = np.argsort(current_load[inactive_abs])
        fill_abs     = inactive_abs[sort_idx[:fill_count]]

        X[v_idx, fill_abs]      = True
        current_load[fill_abs] += problem._rem_power[j, 0]

    return X


def hybrid_valley_filling_nsga3(data_en, data_ev, inst_name, results_dir,
                               n_vf_iterations=N_VF_ITERATIONS,
                               pop_size=POP_SIZE,
                               max_gen=MAX_GEN,
                               crossover_rate=CROSSOVER_RATE,
                               mutation_rate=MUTATION_RATE,
                               ref_partitions=REF_PARTITIONS,
                               hybrid_ratio=HYBRID_RATIO,
                               visualize_initial=True,
                               init_mode='lcvf',
                               ev_sums=None,
                               ):
    """
    Algoritmo híbrido que combina Valley Filling e NSGA-III.

    init_mode : 'lcvf'   – executa 4 iterações de Valley Filling antes do NSGA-III
                           (população inicial híbrida: VF-derivada + aleatória)
                'random' – pula o Valley Filling; população inicial totalmente aleatória
    """
    print("\nIniciando algoritmo híbrido Valley Filling + NSGA-III")
    print(f"Modo de inicialização: {init_mode}")

    timeslots_data = data_en['Pconv'].values
    valley_threshold = np.percentile(timeslots_data, 50)

    # -------------------------------------------------------------------------
    # Caminho A: inicialização com LCVF (Valley Filling)
    # -------------------------------------------------------------------------
    if init_mode in ('lcvf', 'lcvf_fast'):

        # 1. Executar Valley Filling
        print("\n1. Executando Valley Filling...")
        vf_start = time.time()
        print(f'\nInstância: {inst_name}')

        vf_result = run_valley_filling(data_en, data_ev, results_dir, iterations=n_vf_iterations, ev_sums=ev_sums)
        df_en_result = vf_result['df_en'].sort_values(by='TS', ascending=True).reset_index(drop=True)
        df_ev_result = vf_result['df_ev'].sort_values(by='N', ascending=True).reset_index(drop=True)

        vf_time = time.time() - vf_start
        print(f"Valley Filling concluído em {vf_time:.2f} segundos")

        # Lookup por N para acessar dados originais independente da ordem do CSV
        data_ev_by_n = data_ev.set_index('N')

        # 2. Identificar veículos alocados
        print("\n2. Identificando veículos alocados e remanescentes...")
        fully_allocated_vehicles  = []
        partial_allocated_vehicles = []
        remaining_vehicles         = []

        indexEV = 0
        for i, row in df_ev_result.iterrows():
            orig_energy = float(data_ev_by_n.loc[row['N'], 'Energy'])
            if row['Energy'] <= 0:
                fully_allocated_vehicles.append(indexEV)
            elif row['Energy'] < orig_energy:
                partial_allocated_vehicles.append(indexEV)
                remaining_vehicles.append(indexEV)
            else:
                remaining_vehicles.append(indexEV)
            indexEV += 1

        print(f"Veículos completamente alocados:         {len(fully_allocated_vehicles)}/{len(df_ev_result)}")
        print(f"Veículos parcialmente alocados:          {len(partial_allocated_vehicles)}/{len(df_ev_result)}")
        print(f"Veículos com cargas remanescentes:       {len(remaining_vehicles)}/{len(df_ev_result)}")

        # 3. Converter VF para matriz booleana
        print("\n3. Convertendo resultado para formato NSGA-III...")
        vf_matrix = convert_vf_to_matrix(df_ev_result, df_en_result)

        # 4. Configurar problema
        print("\n4. Configurando problema para NSGA-III...")
        vehicles_data = []
        for i, row in df_ev_result.iterrows():
            vehicles_data.append({
                'Power':              float(row['Power']),
                'TSRemaining':        int(data_ev_by_n.loc[row['N'], 'TSRemaining']),
                'Start2':             int(row['Start2']),
                'End2':               int(row['End2']),
                'Energy':             float(row['Energy']),
                'FullyAllocated':     i in fully_allocated_vehicles,
                'PartiallyAllocated': i in partial_allocated_vehicles,
                'OriginalIndex':      i,
            })

        # Diagnóstico: veículos estruturalmente inviáveis (TSRemaining > janela disponível)
        ts_arr  = np.array([v['TSRemaining'] for v in vehicles_data])
        win_arr = np.array([v['End2'] - max(0, v['Start2'] - 1) for v in vehicles_data])
        n_over  = int(np.sum(ts_arr > win_arr))
        if n_over > 0:
            print(f"\n  AVISO: {n_over}/{len(vehicles_data)} veículo(s) com TSRemaining > janela disponível")
            print(f"  TSRemaining médio: {ts_arr.mean():.1f}  |  janela média: {win_arr.mean():.1f}")
            print("  Estes veículos não podem atingir carga completa dentro da janela — g1 será > 0.")

        print("\nCriando instância do problema com dimensões consistentes:")
        print(f"  - n_vehicles: {len(vehicles_data)}")
        print(f"  - n_timeslots (timeslots_data): {len(timeslots_data)}")

        fully_allocated_matrix    = vf_matrix[fully_allocated_vehicles]
        partially_allocated_matrix = vf_matrix[partial_allocated_vehicles]

        problem = EVChargingProblemModified(
            timeslots_data,
            vehicles_data,
            valley_threshold,
            fully_allocated_matrix=fully_allocated_matrix,
            partially_allocated_matrix=partially_allocated_matrix,
        )
        print(f"  - Problema configurado: n_vehicles={problem.n_vehicles}, n_timeslots={problem.n_timeslots}")

        # 4.5 Completar alocação do LCVF para veículos remanescentes
        # (atribui slots faltantes aos períodos de menor demanda → individual 0 ≈ ótimo greedy)
        complete_vf_matrix = complete_vf_allocation(vf_matrix, problem)
        F_complete, _ = problem.evaluate(complete_vf_matrix)
        print(f"\n  [complete_vf] f1={F_complete[0]:.2f}, f2={F_complete[1]:.2f}, f3={F_complete[2]:.2f}")

        # 5. Criar população inicial híbrida
        print("\n5. Criando população inicial híbrida...")

        if len(remaining_vehicles) == 0:
            print("AVISO: Todos os veículos foram completamente alocados pelo Valley Filling!")
            print("Retornando a solução do Valley Filling como resultado final.")
            F, G = problem.evaluate(vf_matrix)
            vf_packed = pack_individual(vf_matrix.flatten())
            return np.array([vf_packed]), np.array([F]), np.array([G]), {
                'population': np.array([vf_packed]),
                'F_values':   np.array([F]),
                'G_values':   np.array([G]),
            }, problem

        n_vf_derived = int(pop_size * hybrid_ratio)
        n_random     = pop_size - n_vf_derived

        print(f"  - {n_vf_derived} indivíduos derivados da solução Valley Filling")
        print(f"  - {n_random} indivíduos gerados aleatoriamente")

        vf_population = hybrid_initial_population_modified(
            complete_vf_matrix, n_vf_derived, problem,
            fully_allocated_vehicles, remaining_vehicles,
        )
        random_population = custom_bit_sampling(
            problem, n_random, fully_allocated_vehicles, vf_matrix,
        )
        initial_population = np.vstack([vf_population, random_population])
        print(f"  - População inicial criada: {len(initial_population)} indivíduos")

        # Referência para o fallback de erro do NSGA-III
        fallback_matrix = complete_vf_matrix

    # -------------------------------------------------------------------------
    # Caminho B: inicialização totalmente aleatória (sem Valley Filling)
    # -------------------------------------------------------------------------
    else:  # init_mode == 'random'

        print("\n1. [random] Pulando Valley Filling — configurando problema diretamente...")
        print(f'\nInstância: {inst_name}')

        vehicles_data = []
        for i, row in data_ev.iterrows():
            vehicles_data.append({
                'Power':              float(row['Power']),
                'TSRemaining':        int(row['TSRemaining']),
                'Start2':             int(row['Start2']),
                'End2':               int(row['End2']),
                'Energy':             float(row['Energy']),
                'FullyAllocated':     False,
                'PartiallyAllocated': False,
                'OriginalIndex':      i,
            })

        # Diagnóstico: veículos estruturalmente inviáveis (TSRemaining > janela disponível)
        ts_arr  = np.array([v['TSRemaining'] for v in vehicles_data])
        win_arr = np.array([v['End2'] - max(0, v['Start2'] - 1) for v in vehicles_data])
        n_over  = int(np.sum(ts_arr > win_arr))
        if n_over > 0:
            print(f"\n  AVISO: {n_over}/{len(vehicles_data)} veículo(s) com TSRemaining > janela disponível")
            print(f"  TSRemaining médio: {ts_arr.mean():.1f}  |  janela média: {win_arr.mean():.1f}")
            print("  Estes veículos não podem atingir carga completa dentro da janela — g1 será > 0.")

        print("\nCriando instância do problema com dimensões consistentes:")
        print(f"  - n_vehicles: {len(vehicles_data)}")
        print(f"  - n_timeslots (timeslots_data): {len(timeslots_data)}")

        problem = EVChargingProblemModified(
            timeslots_data,
            vehicles_data,
            valley_threshold,
            fully_allocated_matrix=None,
            partially_allocated_matrix=None,
        )
        print(f"  - Problema configurado: n_vehicles={problem.n_vehicles}, n_timeslots={problem.n_timeslots}")

        # Todos os veículos são remanescentes; nenhuma alocação fixa
        fully_allocated_vehicles = []
        dummy_vf_matrix = np.zeros((problem.n_vehicles, problem.n_timeslots), dtype=np.bool_)

        print(f"\n2. [random] Gerando população inicial totalmente aleatória ({pop_size} indivíduos)...")
        initial_population = custom_bit_sampling(
            problem, pop_size, fully_allocated_vehicles, dummy_vf_matrix,
        )
        print(f"  - População inicial criada: {len(initial_population)} indivíduos")

        # Referência para o fallback de erro do NSGA-III
        fallback_matrix = dummy_vf_matrix

    # -------------------------------------------------------------------------
    # Trecho comum: execução do NSGA-III e análise de resultados
    # -------------------------------------------------------------------------

    print("\n6. Executando NSGA-III com população inicial...")
    nsga3_start = time.time()

    try:
        population, F_values, G_values, ref_dirs, history = nsga3_with_initial_pop(
            problem,
            initial_population=initial_population,
            pop_size=pop_size,
            max_gen=max_gen,
            crossover_rate=crossover_rate,
            mutation_rate=mutation_rate,
            ref_partitions=ref_partitions,
        )

        nsga3_time = time.time() - nsga3_start
        print(f"NSGA-III concluído em {nsga3_time:.2f} segundos")

        print("\n6.1 Verificando integridade das alocações fixas...")
        allocation_integrity = verify_fixed_allocations(population, problem)
        if not allocation_integrity:
            print("ATENÇÃO: Algumas alocações fixas foram alteradas, forçando correção...")
            for i, indiv_packed in enumerate(population):
                indiv_bool   = unpack_individual(indiv_packed, problem.n_var)
                indiv_matrix = indiv_bool.reshape(problem.n_vehicles, problem.n_timeslots)
                indiv_matrix = problem.enforce_fixed_allocations(indiv_matrix)
                population[i] = pack_individual(indiv_matrix.flatten())
            F_values, G_values = evaluate_population(population, problem)
            print("Correção aplicada e população re-avaliada.")

        # 7. Analisar resultados
        print("\n7. Analisando resultados...")
        fronts = non_dominated_sorting(population, F_values, G_values)
        pareto_front_indices = fronts[0]
        pareto_front = {
            'population': population[pareto_front_indices],
            'F_values':   F_values[pareto_front_indices],
            'G_values':   G_values[pareto_front_indices],
        }
        print(f"Encontradas {len(pareto_front_indices)} soluções não-dominadas na frente de Pareto")

        # 8. Melhores soluções por objetivo
        print("\n8. Melhores soluções por objetivo:")
        for i in range(problem.n_obj):
            best_idx = np.argmin(F_values[:, i])
            print(f"Melhor solução para objetivo {i+1}: F = {F_values[best_idx]}")

        return population, F_values, G_values, pareto_front, problem, history

    except Exception as nsga_error:
        print(f"ERRO durante execução do NSGA-III: {str(nsga_error)}")
        print("Retornando a solução de fallback como resultado final.")

        F, G = problem.evaluate(fallback_matrix)
        fallback_packed = pack_individual(fallback_matrix.flatten())

        return np.array([fallback_packed]), np.array([F]), np.array([G]), {
            'population': np.array([fallback_packed]),
            'F_values':   np.array([F]),
            'G_values':   np.array([G]),
        }, problem, []
