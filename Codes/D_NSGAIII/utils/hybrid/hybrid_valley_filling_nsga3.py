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

def hybrid_valley_filling_nsga3(data_en, data_ev, inst_name, results_dir,
                               n_vf_iterations=N_VF_ITERATIONS, 
                            #    pop_size=150, 
                            #    max_gen=100, 
                               pop_size=POP_SIZE, 
                               max_gen=MAX_GEN, 
                               crossover_rate=CROSSOVER_RATE, 
                               mutation_rate=MUTATION_RATE, 
                               ref_partitions=REF_PARTITIONS,
                               hybrid_ratio=HYBRID_RATIO,
                               visualize_initial=True
                               ):
    """
    Algoritmo híbrido que combina Valley Filling e NSGA-III
    Adaptado para considerar veículos já alocados pelo Valley Filling
    """
    print("\nIniciando algoritmo híbrido Valley Filling + NSGA-III")
    
    # 1. Executar Valley Filling
    print("\n1. Executando Valley Filling...")
    vf_start = time.time()
    
    print(f'\nInstância: {inst_name}')

    # Executar Valley Filling
    vf_result = run_valley_filling(data_en, data_ev, results_dir, iterations=N_VF_ITERATIONS)
    df_en_result = vf_result['df_en'].sort_values(by='TS', ascending=True)
    df_ev_result = vf_result['df_ev'].sort_values(by='N', ascending=True)
    
    vf_time = time.time() - vf_start
    print(f"Valley Filling concluído em {vf_time:.2f} segundos")
    
    # 2. Identificar veículos completamente alocados e remanescentes
    print("\n2. Identificando veículos alocados e remanescentes...")
    
    fully_allocated_vehicles = []  # Índices dos veículos completamente alocados
    partial_allocated_vehicles = [] # Índices dos veículos parcialmente alocados
    remaining_vehicles = []        # Índices dos veículos com cargas remanescentes
    
    indexEV = 0
    for i, row in df_ev_result.iterrows():
        if row['Energy'] <= 0:
                fully_allocated_vehicles.append(indexEV)
        elif row['Energy'] < data_ev['Energy'][indexEV]:
            partial_allocated_vehicles.append(indexEV)
            remaining_vehicles.append(indexEV)
        else:
            remaining_vehicles.append(indexEV)
        indexEV += 1
    
    print(f"Veículos completamente alocados: {len(fully_allocated_vehicles)}/{len(df_ev_result)}")
    print(f"Veículos com cargas parcialmente alocadas: {len(partial_allocated_vehicles)}/{len(df_ev_result)}")
    print(f"Veículos com cargas remanescentes: {len(remaining_vehicles)}/{len(df_ev_result)}")
    
    # 3. Converter resultado do Valley Filling para matriz booleana
    print("\n3. Convertendo resultado para formato NSGA-III...")
    
    # Converter para matriz binária
    vf_matrix = convert_vf_to_matrix(df_ev_result, df_en_result)
    
    # 4. Configurar problema para NSGA-III considerando apenas veículos remanescentes
    print("\n4. Configurando problema para NSGA-III...")
    
    # Extrair dados necessários para o problema
    timeslots_data = df_en_result['Pconv'].values
    
    # Converter df_ev para o formato esperado pelo EVChargingProblem
    vehicles_data = []
    
    for i, row in df_ev_result.iterrows():
        # Só considerar veículos com cargas remanescentes para o NSGA-III
        vehicle = {
            'Power': row['Power'],
            'TSRemaining': row['TSRemaining'],
            'Start2': row['Start2'],
            'End2': row['End2'],
            'Energy': row['Energy'],
            'FullyAllocated': i in fully_allocated_vehicles,  # Novo campo para indicar alocação completa
            'PartiallyAllocated': i in partial_allocated_vehicles,
            'OriginalIndex': i  # Preservar índice original para depois
        }
        vehicles_data.append(vehicle)
    
    # # Define valley_threshold como o percentil 50 do consumo convencional
    valley_threshold = np.percentile(timeslots_data, 50)
    
    # Criar instância modificada do problema que considera veículos já alocados
    print("\nCriando instância do problema com dimensões consistentes:")
    print(f"  - n_vehicles: {len(vehicles_data)}")
    print(f"  - n_timeslots (timeslots_data): {len(timeslots_data)}")
    
    # Criar matriz com alocações de veículos já alocados
    fully_allocated_matrix = vf_matrix[fully_allocated_vehicles]
    partially_allocated_matrix = vf_matrix[partial_allocated_vehicles]
    
    problem = EVChargingProblemModified(
        timeslots_data, 
        vehicles_data, 
        valley_threshold,
        fully_allocated_matrix=fully_allocated_matrix,
        partially_allocated_matrix=partially_allocated_matrix,
    )
    
    print(f"  - Problema configurado: n_vehicles={problem.n_vehicles}, n_timeslots={problem.n_timeslots}")
    
    # 5. Criar população inicial híbrida (considerando apenas veículos remanescentes)
    print("\n5. Criando população inicial híbrida...")
    
    if len(remaining_vehicles) == 0:
        print("AVISO: Todos os veículos foram completamente alocados pelo Valley Filling!")
        print("Retornando a solução do Valley Filling como resultado final.")
        
        # Criar uma "solução final" baseada apenas no Valley Filling
        F, G = problem.evaluate(vf_matrix)
        
        # Empacotamos a matriz para manter o formato
        vf_packed = pack_individual(vf_matrix.flatten())
        
        return np.array([vf_packed]), np.array([F]), np.array([G]), {
            'population': np.array([vf_packed]),
            'F_values': np.array([F]),
            'G_values': np.array([G])
        }

    # Número de indivíduos da população a serem derivados do Valley Filling
    n_vf_derived = int(pop_size * hybrid_ratio)
    # Número de indivíduos gerados aleatoriamente
    n_random = pop_size - n_vf_derived
    
    print(f"  - {n_vf_derived} indivíduos derivados da solução Valley Filling")
    print(f"  - {n_random} indivíduos gerados aleatoriamente")
    
    # Gerar população derivada da solução Valley Filling
    # (apenas modificando os veículos remanescentes)
    vf_population = hybrid_initial_population_modified(
        vf_matrix,
        n_vf_derived,
        problem,
        fully_allocated_vehicles,
        remaining_vehicles
    )

    # Gerar população aleatória para complementar
    # (mantendo veículos já alocados fixos)
    random_population = custom_bit_sampling(
        problem, 
        n_random,
        fully_allocated_vehicles,
        vf_matrix
    )
    
    # Combinar as duas populações
    initial_population = np.vstack([vf_population, random_population])

    print(f"  - População inicial criada: {len(initial_population)} indivíduos")
    
    # 6. Executar NSGA-III modificado
    print("\n6. Executando NSGA-III com população inicial híbrida...")
    nsga3_start = time.time()
    
    # Usar o NSGA-III com a população inicial personalizada
    try:
        population, F_values, G_values, ref_dirs = nsga3_with_initial_pop(
            problem, 
            initial_population=initial_population,
            pop_size=pop_size, 
            max_gen=max_gen, 
            crossover_rate=crossover_rate, 
            mutation_rate=mutation_rate, 
            ref_partitions=ref_partitions
        )
        
        nsga3_time = time.time() - nsga3_start
        print(f"NSGA-III concluído em {nsga3_time:.2f} segundos")

        print("\n6.1 Verificando integridade das alocações fixas...")
        allocation_integrity = verify_fixed_allocations(population, problem)
        if not allocation_integrity:
            print("ATENÇÃO: Algumas alocações fixas foram alteradas, forçando correção...")
            # Corrigir alocações alteradas
            for i, indiv_packed in enumerate(population):
                indiv_bool = unpack_individual(indiv_packed, problem.n_var)
                indiv_matrix = indiv_bool.reshape(problem.n_vehicles, problem.n_timeslots)
               
                # Forçar alocações fixas
                indiv_matrix = problem.enforce_fixed_allocations(indiv_matrix)
                
                # Re-empacotar
                population[i] = pack_individual(indiv_matrix.flatten())
            
            # Re-avaliar
            F_values, G_values = evaluate_population(population, problem)
            print("Correção aplicada e população re-avaliada.")
        
        # 7. Analisar resultados
        print("\n7. Analisando resultados...")
        
        # Identificar frente de Pareto
        fronts = non_dominated_sorting(population, F_values, G_values)
        pareto_front_indices = fronts[0]
        pareto_front = {
            'population': population[pareto_front_indices],
            'F_values': F_values[pareto_front_indices],
            'G_values': G_values[pareto_front_indices]
        }
        
        print(f"Encontradas {len(pareto_front_indices)} soluções não-dominadas na frente de Pareto")
        
        # 8. Visualizar melhores soluções
        print("\n8. Melhores soluções por objetivo:")
        
        for i in range(problem.n_obj):
            best_idx = np.argmin(F_values[:, i])
            print(f"Melhor solução para objetivo {i+1}: F = {F_values[best_idx]}")
        
        # Retornar resultados
        return population, F_values, G_values, pareto_front, problem
        
    except Exception as nsga_error:
        print(f"ERRO durante execução do NSGA-III: {str(nsga_error)}")
        print("Retornando a solução do Valley Filling como resultado final.")
        
        # Criar uma "solução final" baseada apenas no Valley Filling
        F, G = problem.evaluate(vf_matrix)
        
        # Empacotamos a matriz para manter o formato
        vf_packed = pack_individual(vf_matrix.flatten())
        
        return np.array([vf_packed]), np.array([F]), np.array([G]), {
            'population': np.array([vf_packed]),
            'F_values': np.array([F]),
            'G_values': np.array([G])
        }