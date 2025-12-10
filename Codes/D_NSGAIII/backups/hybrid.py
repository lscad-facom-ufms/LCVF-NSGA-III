import numpy as np
import pandas as pd
import time
import os

# Importar funções do Valley Filling
from valley_filling import (
    run_valley_filling,
    convert_vf_to_matrix,
)

# Importar funções do NSGA-III
from nsga import (
    EVChargingProblemModified,
    custom_bit_sampling,
    pack_individual,
    unpack_individual,
    non_dominated_sorting,
    nsga3_with_initial_pop,
    evaluate_population,
    verify_fixed_allocations,
)

from constants import (
    CITY,
    CITY_EV,
    SCENARIO,
    DAY,
)

#########################################
# Funções auxiliares para integração
#########################################

# Função para gerar variações preservando veículos já alocados
def hybrid_initial_population_modified(vf_matrix, n_individuals, problem, fully_allocated_vehicles, remaining_vehicles):
    """
    Cria população inicial baseada na solução Valley Filling, preservando veículos já alocados
    
    Args:
        vf_matrix: Matriz booleana com solução Valley Filling
        n_individuals: Número de indivíduos a criar
        problem: Instância de EVChargingProblemModified
        fully_allocated_vehicles: Índices dos veículos já alocados
        remaining_vehicles: Índices dos veículos com cargas remanescentes
        
    Returns:
        População em formato empacotado
    """
    n_vehicles = problem.n_vehicles
    n_timeslots = problem.n_timeslots
    n_var = problem.n_var
    
    # Criar n_individuals cópias modificadas da solução Valley Filling
    population_bool = np.zeros((n_individuals, n_vehicles, n_timeslots), dtype=np.bool_)
    
    # A primeira cópia é exatamente a solução Valley Filling
    population_bool[0] = vf_matrix.copy()
    
    # Criar variações da solução Valley Filling para o restante da população
    for i in range(1, n_individuals):
        # Copiar a solução original
        population_bool[i] = vf_matrix.copy()
        
        # Escolher tipo de variação com base no índice
        variation_type = i % 4
        
        # Aplicar variação apenas aos veículos remanescentes
        if len(remaining_vehicles) > 0:
            if variation_type == 0:
                # Variação 1: Deslocamento temporal
                population_bool[i] = time_shift_variation_modified(
                    population_bool[i].copy(), 
                    problem, 
                    fully_allocated_vehicles
                )
            elif variation_type == 1:
                # Variação 2: Redistribuição parcial
                population_bool[i] = redistribution_variation_modified(
                    population_bool[i].copy(), 
                    problem, 
                    fully_allocated_vehicles
                )
            elif variation_type == 2:
                # Variação 3: Troca entre veículos
                population_bool[i] = vehicle_swap_variation_modified(
                    population_bool[i].copy(), 
                    problem, 
                    fully_allocated_vehicles
                )
            else:
                # Variação 4: Mutação aleatória
                population_bool[i] = random_mutation_variation_modified(
                    population_bool[i].copy(), 
                    problem, 
                    fully_allocated_vehicles
                )
    
    # Remodelar para (n_individuals, n_var) e empacotar
    population_bool = population_bool.reshape(n_individuals, n_var)
    population_packed = np.array([pack_individual(ind) for ind in population_bool])
    
    return population_packed

# Versões modificadas dos operadores de variação que preservam veículos já alocados
def time_shift_variation_modified(matrix, problem, fully_allocated_vehicles, max_shift=3):
    """
    Variação de deslocamento temporal que preserva veículos já alocados
    """
    n_vehicles = problem.n_vehicles
    n_timeslots = problem.n_timeslots
    result = matrix.copy()
    
    # Aplicar apenas a veículos com cargas remanescentes
    for v in range(n_vehicles):
        if v in fully_allocated_vehicles:
            continue  # Pular veículos já alocados
        
        # Só processar veículos com cargas remanescentes
        if problem.vehicles[v]["TSRemaining"] == 0:
            continue
        
        # Obter janela de disponibilidade do veículo
        start = problem.vehicles[v]["Start2"]
        end = problem.vehicles[v]["End2"]
        
        # Obter slots ativos para este veículo
        active_slots = np.where(matrix[v] > 0)[0]
        
        if len(active_slots) > 0:
            # Determinar deslocamento aleatório
            shift = np.random.randint(-max_shift, max_shift+1)
            
            if shift == 0:
                # Sem deslocamento, manter original
                continue
            else:
                # Aplicar deslocamento dentro da janela permitida
                result[v] = False  # Limpar alocações atuais
                for slot in active_slots:
                    new_slot = slot + shift
                    # Verificar se está dentro da janela permitida
                    if start - 1 <= new_slot < end and new_slot < n_timeslots:
                        result[v, new_slot] = True
                    else:
                        # Se não cabe, colocar em outro slot permitido
                        available_slots = np.setdiff1d(np.arange(start-1, end), 
                                                      np.where(result[v] > 0)[0])
                        if len(available_slots) > 0:
                            chosen_slot = np.random.choice(available_slots)
                            result[v, chosen_slot] = True
    
    # Reparar para garantir que cada veículo tem exatamente TSRemaining alocações
    for v in range(n_vehicles):
        if v in fully_allocated_vehicles:
            continue  # Pular veículos já alocados
        
        target = problem.vehicles[v]["TSRemaining"]
        if target == 0:
            continue
            
        current = np.sum(result[v])
        
        if current < target:
            # Adicionar mais alocações
            available_slots = np.setdiff1d(
                np.arange(problem.vehicles[v]["Start2"]-1, problem.vehicles[v]["End2"]),
                np.where(result[v] > 0)[0]
            )
            if len(available_slots) > 0:
                to_add = np.random.choice(available_slots, 
                                        min(target - current, len(available_slots)), 
                                        replace=False)
                result[v, to_add] = True
        elif current > target:
            # Remover alocações extras
            active_slots = np.where(result[v] > 0)[0]
            to_remove = np.random.choice(active_slots, current - target, replace=False)
            result[v, to_remove] = False
    
    return result

def redistribution_variation_modified(matrix, problem, fully_allocated_vehicles, redistrib_percent=0.3):
    """
    Variação de redistribuição que preserva veículos já alocados
    """
    n_vehicles = problem.n_vehicles
    result = matrix.copy()
    
    # Identificar veículos remanescentes modificáveis
    modifiable_vehicles = [v for v in range(n_vehicles) 
                          if v not in fully_allocated_vehicles 
                          and problem.vehicles[v]["TSRemaining"] > 0]
    
    if not modifiable_vehicles:
        return result  # Retornar se não há veículos modificáveis
    
    # Selecionar veículos aleatórios para redistribuição
    vehicles_to_modify = np.random.choice(
        modifiable_vehicles, 
        size=max(1, int(len(modifiable_vehicles) * 0.3)), 
        replace=False
    )
    
    for v in vehicles_to_modify:
        # Obter slots ativos
        active_slots = np.where(result[v] > 0)[0]
        
        if len(active_slots) >= 2:
            # Determinar número de slots a redistribuir
            n_to_redistribute = max(1, int(len(active_slots) * redistrib_percent))
            
            # Selecionar slots para remover
            slots_to_remove = np.random.choice(active_slots, n_to_redistribute, replace=False)
            result[v, slots_to_remove] = False
            
            # Selecionar novos slots dentro da janela permitida
            start = problem.vehicles[v]["Start2"] - 1  # Ajustar para índice 0
            end = problem.vehicles[v]["End2"]
            
            # Slots disponíveis: dentro da janela e não ocupados
            available_slots = np.setdiff1d(
                np.arange(start, end),
                np.where(result[v] > 0)[0]
            )
            
            if len(available_slots) > 0:
                # Selecionar novos slots
                new_slots = np.random.choice(
                    available_slots, 
                    min(n_to_redistribute, len(available_slots)), 
                    replace=False
                )
                result[v, new_slots] = True
                
            # Se não conseguiu redistribuir todos, compensar
            current = np.sum(result[v])
            target = problem.vehicles[v]["TSRemaining"]
            
            if current < target:
                # Tente adicionar mais slots
                available_slots = np.setdiff1d(
                    np.arange(start, end),
                    np.where(result[v] > 0)[0]
                )
                if len(available_slots) > 0:
                    to_add = np.random.choice(
                        available_slots, 
                        min(target - current, len(available_slots)), 
                        replace=False
                    )
                    result[v, to_add] = True
    
    return result

def vehicle_swap_variation_modified(matrix, problem, fully_allocated_vehicles):
    """
    Variação de troca entre veículos que preserva veículos já alocados
    """
    n_vehicles = problem.n_vehicles
    result = matrix.copy()
    
    # Identificar veículos remanescentes modificáveis
    modifiable_vehicles = [v for v in range(n_vehicles) 
                          if v not in fully_allocated_vehicles 
                          and problem.vehicles[v]["TSRemaining"] > 0]
    
    if len(modifiable_vehicles) < 2:
        return result  # Precisa de pelo menos 2 veículos para trocar
    
    # Selecionar pares de veículos para troca
    n_pairs = max(1, int(len(modifiable_vehicles) * 0.2))
    
    for _ in range(n_pairs):
        # Selecionar dois veículos aleatórios dentre os modificáveis
        v1, v2 = np.random.choice(modifiable_vehicles, 2, replace=False)
        
        # Verificar se a troca é possível (janelas de disponibilidade compatíveis)
        v1_start = problem.vehicles[v1]["Start2"] - 1
        v1_end = problem.vehicles[v1]["End2"]
        v2_start = problem.vehicles[v2]["Start2"] - 1
        v2_end = problem.vehicles[v2]["End2"]
        
        # Verificar sobreposição de janelas
        v1_window = set(range(v1_start, v1_end))
        v2_window = set(range(v2_start, v2_end))
        
        v1_active = set(np.where(result[v1] > 0)[0])
        v2_active = set(np.where(result[v2] > 0)[0])
        
        # Verificar se v2_active cabe na janela de v1 e vice-versa
        if v2_active.issubset(v1_window) and v1_active.issubset(v2_window):
            # Trocar completamente
            result[v1], result[v2] = result[v2].copy(), result[v1].copy()
        else:
            # Troca parcial - apenas slots compatíveis
            v1_compatible = v1_active.intersection(v2_window)
            v2_compatible = v2_active.intersection(v1_window)
            
            if v1_compatible and v2_compatible:
                # Selecionar subconjuntos para troca
                n_to_swap = min(len(v1_compatible), len(v2_compatible))
                v1_to_swap = np.random.choice(list(v1_compatible), n_to_swap, replace=False)
                v2_to_swap = np.random.choice(list(v2_compatible), n_to_swap, replace=False)
                
                # Realizar troca
                for i in range(n_to_swap):
                    result[v1, v1_to_swap[i]] = False
                    result[v2, v2_to_swap[i]] = False
                    result[v1, v2_to_swap[i]] = True
                    result[v2, v1_to_swap[i]] = True
    
    # Reparar para garantir o número correto de alocações
    for v in modifiable_vehicles:
        current = np.sum(result[v])
        target = problem.vehicles[v]["TSRemaining"]
        
        start = problem.vehicles[v]["Start2"] - 1
        end = problem.vehicles[v]["End2"]
        
        if current < target:
            # Adicionar slots
            available = np.setdiff1d(np.arange(start, end), np.where(result[v] > 0)[0])
            if len(available) > 0:
                to_add = np.random.choice(available, min(target - current, len(available)), replace=False)
                result[v, to_add] = True
        elif current > target:
            # Remover slots
            active = np.where(result[v] > 0)[0]
            to_remove = np.random.choice(active, current - target, replace=False)
            result[v, to_remove] = False
    
    return result

def random_mutation_variation_modified(matrix, problem, fully_allocated_vehicles, mutation_rate=0.1):
    """
    Variação de mutação aleatória que preserva veículos já alocados
    """
    n_vehicles = problem.n_vehicles
    result = matrix.copy()
    
    # Identificar veículos remanescentes modificáveis
    modifiable_vehicles = [v for v in range(n_vehicles) 
                          if v not in fully_allocated_vehicles 
                          and problem.vehicles[v]["TSRemaining"] > 0]
    
    if not modifiable_vehicles:
        return result  # Retornar se não há veículos modificáveis
    
    # Para cada veículo modificável
    for v in modifiable_vehicles:
        if np.random.random() < mutation_rate * 3:  # Aumentar chance de mutação
            # Obter janela de disponibilidade
            start = problem.vehicles[v]["Start2"] - 1
            end = problem.vehicles[v]["End2"]
            
            # Obter slots ativos e disponíveis
            active_slots = np.where(result[v] > 0)[0]
            available_slots = np.setdiff1d(np.arange(start, end), active_slots)
            
            if len(active_slots) > 0 and len(available_slots) > 0:
                # Determinar quantos slots mutar (até 20% dos slots ativos)
                n_to_mutate = max(1, int(len(active_slots) * 0.2))
                
                # Limitar ao mínimo entre slots ativos e disponíveis
                n_to_mutate = min(n_to_mutate, len(active_slots), len(available_slots))
                
                # Selecionar slots a desativar
                to_deactivate = np.random.choice(active_slots, n_to_mutate, replace=False)
                result[v, to_deactivate] = False
                
                # Selecionar novos slots a ativar
                to_activate = np.random.choice(available_slots, n_to_mutate, replace=False)
                result[v, to_activate] = True
    
    return result

#########################################
# Função de integração principal
#########################################

def hybrid_valley_filling_nsga3(data_en, data_ev, 
                               n_vf_iterations=4, 
                               pop_size=150, 
                               max_gen=100, 
                               crossover_rate=0.9, 
                               mutation_rate=0.01, 
                               ref_partitions=12,
                               hybrid_ratio=0.3,
                               visualize_initial=True):
    """
    Algoritmo híbrido que combina Valley Filling e NSGA-III
    Adaptado para considerar veículos já alocados pelo Valley Filling
    """
    print("Iniciando algoritmo híbrido Valley Filling + NSGA-III")
    
    # 1. Executar Valley Filling
    print("\n1. Executando Valley Filling...")
    vf_start = time.time()
    
    # Executar Valley Filling
    vf_result = run_valley_filling(data_en, data_ev, iterations=n_vf_iterations)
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
    
    # Define valley_threshold como o percentil 50 do consumo convencional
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

#########################################
# Função para executar o algoritmo híbrido e salvar resultados
#########################################

def visualize_initial_population(initial_population, problem, data_en, folder_name="initial_pop"):
    """
    Gera um gráfico para cada indivíduo da população inicial, baseado na função visualize_nsga3_solution_modified.
    
    Args:
        initial_population: População inicial (formato empacotado)
        problem: Instância de EVChargingProblem
        data_en: DataFrame com dados de energia
        folder_name: Nome da pasta para salvar os gráficos
    """
    import matplotlib.pyplot as plt
    import os
    
    # Criar diretório para imagens
    output_dir = f'results/{folder_name}'
    os.makedirs(output_dir, exist_ok=True)
    
    # Avaliar a população
    F_values, _ = evaluate_population(initial_population, problem)
    print(f"  - Avaliação bem-sucedida: {len(F_values)} indivíduos avaliados")
    
    # Para cada indivíduo na população inicial
    total = len(initial_population)
    for i, individual_packed in enumerate(initial_population):
        try:
            # Desempacotar o indivíduo
            n_var = problem.n_var
            solution_bool = unpack_individual(individual_packed, n_var)
            solution_matrix = solution_bool.reshape(problem.n_vehicles, problem.n_timeslots)
            
            total_allocations = 0
            # Separar veículos já alocados vs. remanescentes
            fully_allocated_vehicles = getattr(problem, 'fully_allocated_vehicles', [])
            remaining_vehicles = getattr(problem, 'remaining_vehicles', list(range(problem.n_vehicles)))
            
            # Verificar alocações
            for v in remaining_vehicles:
                slots_allocated = int(np.sum(solution_matrix[v]))
                total_allocations += slots_allocated
            
            # Separar consumo dos veículos já alocados vs. remanescentes
            fixed_consumption = np.zeros(problem.n_timeslots)
            dynamic_consumption = np.zeros(problem.n_timeslots)
            
            # Calcular consumo dos veículos já alocados (fixo)
            for v in fully_allocated_vehicles:
                fixed_consumption += solution_matrix[v] * problem.vehicles[v]['Power']
            
            # Calcular consumo dos veículos remanescentes (dinâmico)
            for v in remaining_vehicles:
                dynamic_consumption += solution_matrix[v] * problem.vehicles[v]['Power']
            
            data_en_sorted = data_en.sort_values('TS')
            conventional_load = data_en_sorted['Pconv_backup']
            
            # Calcular carga total
            total_load = conventional_load + fixed_consumption + dynamic_consumption
            
            # Preparar dados para o gráfico
            categories = list(range(1, problem.n_timeslots + 1))
            y_pos = np.arange(1, problem.n_timeslots + 1)
            
            # Criar figura
            _, ax = plt.subplots(figsize=(20, 8))
            
            # Configurar grade
            ax.grid(color='#95a5a6', linestyle='--', linewidth=0.5, axis='y', alpha=0.7)
            ax.yaxis.grid(which='minor', color='#d3d3d3', linestyle='--', linewidth=0.2)
            ax.yaxis.set_minor_locator(plt.MultipleLocator(1000))
            
            # Configurar eixo Y
            y_min = min(conventional_load) * 0.9
            y_max = max(total_load) * 1.1
            y_ticks_interval = (y_max - y_min) / 8
            y_ticks = np.arange(y_min, y_max, y_ticks_interval)
            ax.set_yticks(y_ticks)
            ax.set_yticklabels([f'{int(y/1000)}k' for y in y_ticks])
            
            # Criar gráfico de barras empilhadas
            ax.bar(categories, conventional_load, color='blue', label='Carga Convencional')
            
            # Destacar de forma diferente veículos já alocados vs. remanescentes
            if np.any(fixed_consumption):
                ax.bar(categories, fixed_consumption, bottom=conventional_load, color='green', 
                      label='VEs já alocados (Valley Filling)')
            
            if np.any(dynamic_consumption):
                ax.bar(categories, dynamic_consumption, 
                      bottom=conventional_load + fixed_consumption, color='red',
                      label='VEs remanescentes (NSGA-III)')
            
            # Estatísticas importantes
            maxConv = max(conventional_load)
            minConv = min(conventional_load)
            
            # Adicionar linhas horizontais
            ax.axhline(maxConv, color='blue', linestyle='--', label=f'Max Conv: {maxConv:.3f} kW')
            ax.axhline(minConv, color='black', linestyle='solid', label=f'Min Conv: {minConv:.3f} kW')
            
            # Configurar eixo X
            ax.set_xticks(y_pos)
            ax.set_xticklabels(categories, rotation=90)
            
            # Configurar legenda e rótulos
            ax.legend()
            ax.set_xlabel('Intervalo de Tempo')
            ax.set_ylabel('Potência (kW)')
            ax.legend(loc='upper left', bbox_to_anchor=(0, 0.815))
            
            # Definir o tipo de variação (apenas para fins informativos)
            if i == 0:
                variation_type = "Valley Filling Original"
            else:
                variation_idx = (i - 1) % 4
                if variation_idx == 0:
                    variation_type = "Deslocamento Temporal"
                elif variation_idx == 1:
                    variation_type = "Redistribuição Parcial"
                elif variation_idx == 2:
                    variation_type = "Troca entre Veículos"
                else:
                    variation_type = "Mutação Aleatória"
            
            # Calcular estatísticas de alocação
            total_veh = problem.n_vehicles
            fixed_veh = len(fully_allocated_vehicles)
            dynamic_veh = len(remaining_vehicles)
            
            # Calcular total de slots necessários (apenas para veículos remanescentes)
            total_required = sum(problem.vehicles[v]["TSRemaining"] for v in remaining_vehicles if problem.vehicles[v]["TSRemaining"] > 0)
            title_text = (f"População Inicial #{i+1} - Tipo: {variation_type}\n"
                            f"Veículos já alocados: {fixed_veh}/{total_veh} ({fixed_veh/total_veh*100:.1f}%), "
                            f"Veículos remanescentes: {dynamic_veh}/{total_veh} ({dynamic_veh/total_veh*100:.1f}%)")
            if total_required > 0:
                title_text += f"\nSlots alocados: {total_allocations}/{total_required} ({total_allocations/total_required*100:.1f}%)"
            
            plt.title(title_text, fontsize=16)
            plt.xlim(0, len(categories) + 2)
            plt.ylim(y_min, y_max)
            plt.tight_layout()
            
            plt.savefig(f'{output_dir}/initial_pop_{i+1:03d}.png', dpi=300, bbox_inches='tight')
            plt.close()
            
        except Exception as plot_error:
            print(f"  - Erro ao gerar gráfico para indivíduo {i}: {str(plot_error)}")
            # Continuar para o próximo indivíduo

    print(f"\nVisualizações da população inicial salvas em '{output_dir}'")

def visualize_nsga3_solution_modified(solution_packed, problem, df_en, solution_id, objectives=None):
    """
    Visualiza uma solução do NSGA-III destacando veículos já alocados vs. remanescentes
    
    Args:
        solution_packed: Solução em formato empacotado
        problem: Instância de EVChargingProblemModified
        df_en: DataFrame com dados de energia
        solution_id: Identificador da solução
        objectives: Valores dos objetivos
    """
    import matplotlib.pyplot as plt
    import os
    
    # Criar diretório para imagens
    os.makedirs(f'results/img/{CITY}_{SCENARIO}', exist_ok=True)
    
    # Desempacotar a solução
    n_var = problem.n_var
    solution_bool = unpack_individual(solution_packed, n_var)
    solution_matrix = solution_bool.reshape(problem.n_vehicles, problem.n_timeslots)
    
    # Separar consumo dos veículos já alocados vs. remanescentes
    fixed_consumption = np.zeros(problem.n_timeslots)
    partial_fixed_consumption = np.zeros(problem.n_timeslots)
    dynamic_consumption = np.zeros(problem.n_timeslots)
    
    # Calcular consumo dos veículos já alocados (fixo)
    if hasattr(problem, 'fully_allocated_vehicles') and problem.fully_allocated_vehicles:
        for v in problem.fully_allocated_vehicles:
            fixed_consumption += solution_matrix[v] * problem.vehicles[v]['Power']

    # Calcular consumo dos veículos parcialmente alocados (fixo)
    if hasattr(problem, 'partial_allocated_vehicles') and problem.partial_allocated_vehicles:
        i = 0
        for v in problem.partial_allocated_vehicles:
            partial_fixed_consumption += problem.partially_allocated_matrix[i] * problem.vehicles[v]['Power']
            i += 1
    
    # Calcular consumo dos veículos remanescentes (dinâmico)
    if hasattr(problem, 'remaining_vehicles') and problem.remaining_vehicles:
        for v in problem.remaining_vehicles:
            dynamic_consumption += solution_matrix[v] * problem.vehicles[v]['Power']
    
    # Recuperar consumo convencional
    conventional_load = df_en['Pconv']
    
    # Calcular carga total
    total_load = conventional_load + fixed_consumption + partial_fixed_consumption + dynamic_consumption
    
    # Preparar dados para o gráfico
    categories = list(range(1, problem.n_timeslots + 1))
    y_pos = np.arange(1, problem.n_timeslots + 1)
    
    # Criar figura
    fig, ax = plt.subplots(figsize=(20, 8))
    
    # Configurar grade
    ax.grid(color='#95a5a6', linestyle='--', linewidth=0.5, axis='y', alpha=0.7)
    ax.yaxis.grid(which='minor', color='#d3d3d3', linestyle='--', linewidth=0.2)
    ax.yaxis.set_minor_locator(plt.MultipleLocator(1000))
    
    # Configurar eixo Y
    y_min = min(conventional_load) * 0.9
    y_max = max(total_load) * 1.1
    
    # Criar gráfico de barras empilhadas
    ax.bar(categories, conventional_load, color='blue', label='Carga Convencional')
    
    # Destacar de forma diferente veículos já alocados vs. remanescentes
    if np.any(fixed_consumption):
        ax.bar(categories, fixed_consumption, bottom=conventional_load, color='green', 
               label='VEs completamente alocados (Valley Filling)')
        
    if np.any(partial_fixed_consumption):
        ax.bar(categories, partial_fixed_consumption, 
               bottom=conventional_load + fixed_consumption, color='pink', 
               label='VEs parcialmente alocados (Valley Filling)')
    
    if np.any(dynamic_consumption):
        ax.bar(categories, dynamic_consumption, 
               bottom=conventional_load + fixed_consumption + partial_fixed_consumption, color='red',
               label='VEs remanescentes (NSGA-III)')
    
    # Estatísticas importantes
    maxConv = max(conventional_load)
    minConv = min(conventional_load)
    
    # Adicionar linhas horizontais
    ax.axhline(maxConv, color='blue', linestyle='--', label=f'Max Conv: {maxConv:.3f} kW')
    ax.axhline(minConv, color='black', linestyle='solid', label=f'Min Conv: {minConv:.3f} kW')
    
    # Configurar eixo X
    ax.set_xticks(y_pos)  # Mostrar apenas a cada 6 slots
    ax.set_xticklabels(categories, rotation=90)
    
    # Configurar legenda e rótulos
    ax.legend()
    ax.set_xlabel('Intervalo de Tempo')
    ax.set_ylabel('Potência (kW)')
    ax.legend(loc='upper left', bbox_to_anchor=(0, 0.815))
    
    # Calcular estatísticas de alocação
    total_veh = problem.n_vehicles
    fixed_veh = len(problem.fully_allocated_vehicles) if hasattr(problem, 'fully_allocated_vehicles') else 0
    dynamic_veh = len(problem.remaining_vehicles) if hasattr(problem, 'remaining_vehicles') else 0
    
    # Verificar se todos os veículos foram atendidos
    all_vehicles_served = True
    unmet_vehicles = 0
    
    # Verificar alocações para veículos remanescentes
    if hasattr(problem, 'remaining_vehicles') and problem.remaining_vehicles:
        for v in problem.remaining_vehicles:
            # Calcular energia alocada para este veículo
            allocated_slots = np.sum(solution_matrix[v])
            required_slots = problem.vehicles[v]['TSRemaining']
            
            if allocated_slots < required_slots:
                all_vehicles_served = False
                unmet_vehicles += 1
    
    # Status de atendimento
    if all_vehicles_served:
        service_status = "✓ Todos os veículos atendidos"
    else:
        service_status = f"✗ {unmet_vehicles} veículo(s) não atendido(s) completamente"
    
    # Título com objetivos, informações sobre veículos e status de atendimento
    if objectives is not None:
        title_text = (f'NSGA-III Solução {solution_id} - {service_status}\n'
                     f'f1 (pico): {objectives[0]:.2f}, f2 (variância): {objectives[1]:.2f}, '
                     f'f3 (vale): {objectives[2]:.2f}\n'
                     f'Veículos pré-alocados: {fixed_veh}/{total_veh} ({fixed_veh/total_veh*100:.1f}%), '
                     f'Veículos remanescentes: {dynamic_veh}/{total_veh} ({dynamic_veh/total_veh*100:.1f}%)')
    else:
        title_text = (f'NSGA-III Solução {solution_id} - {service_status}\n'
                     f'Veículos pré-alocados: {fixed_veh}/{total_veh} ({fixed_veh/total_veh*100:.1f}%), '
                     f'Veículos remanescentes: {dynamic_veh}/{total_veh} ({dynamic_veh/total_veh*100:.1f}%)')
    
    plt.title(title_text, fontsize=16)
    
    # Ajustes finais
    plt.xlim(0, len(categories) + 2)
    plt.ylim(y_min, y_max)
    plt.tight_layout()
    
    # Salvar e fechar
    plt.savefig(f'results/img/{CITY}_{SCENARIO}/{time.time()}_NSGA3_solution_{solution_id}.png', dpi=360, bbox_inches='tight')
    plt.close()

def visualize_nsga3_solutions_modified(population, F_values, problem, data_en):
    """
    Visualiza múltiplas soluções do NSGA-III com distinção de veículos já alocados
    """
    # Visualizar melhores soluções para cada objetivo
    for obj_idx in range(problem.n_obj):
        best_idx = np.argmin(F_values[:, obj_idx])
        visualize_nsga3_solution_modified(
            population[best_idx],
            problem,
            data_en,
            f"best_f{obj_idx+1}",
            objectives=F_values[best_idx]
        )
    
    print(f"Visualizações salvas na pasta 'results/img/'")

def run_hybrid_optimization(data_en, data_ev, output_dir='results'):
    """
    Função principal para executar o algoritmo híbrido e salvar resultados
    
    Args:
        data_en: DataFrame com dados de energia
        data_ev: DataFrame com dados dos veículos
        output_dir: Diretório para salvar resultados
        city: Nome da cidade
        scenario: Nome do cenário
    """
    print(f"Iniciando otimização híbrida para {CITY}/{SCENARIO}")
    
    # Configurar parâmetros para o algoritmo híbrido
    params = {
        'n_vf_iterations': 4,     # Número de iterações para Valley Filling
        'pop_size': 10,          # Tamanho da população do NSGA-III
        'max_gen': 50,            # Número de gerações
        'crossover_rate': 0.9,    # Taxa de crossover
        'mutation_rate': 0.1,    # Taxa de mutação
        'ref_partitions': 12,     # Partições para direções de referência
        'hybrid_ratio': 0.95,       # Proporção de indivíduos baseados em Valley Filling
        'visualize_initial': False 
    }
    
    # Executar algoritmo híbrido
    start_time = time.time()
    population, F_values, G_values, pareto_front, problem = hybrid_valley_filling_nsga3(
        data_en, data_ev, **params
    )
    total_time = time.time() - start_time
    
    # Criar diretório de saída
    os.makedirs(output_dir, exist_ok=True)
    os.makedirs(f"{output_dir}/img", exist_ok=True)
    
    # Salvar resultados
    result_prefix = f"{output_dir}/{time.time()}_{CITY}_{SCENARIO}_hybrid"
    
    # Salvar frente de Pareto
    pareto_front_indices = non_dominated_sorting(population, F_values, G_values)[0]
    pareto_F = F_values[pareto_front_indices]
    
    pareto_df = pd.DataFrame(pareto_F, columns=[f'f{i+1}' for i in range(3)])
    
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
        'total_time_seconds': total_time,
        'pareto_front_size': len(pareto_front_indices),
        'best_f1': np.min(F_values[:, 0]),
        'best_f2': np.min(F_values[:, 1]),
        'best_f3': np.min(F_values[:, 2])
    }
    
    stats_df = pd.DataFrame([stats])
    stats_df.to_csv(f"{result_prefix}_stats.csv", index=False)
    
    # Gerar visualizações das soluções NSGA-III
    print("\n8. Gerando visualizações das soluções NSGA-III...")
    
    visualize_nsga3_solutions_modified(population, F_values, problem, data_en)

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

#########################################
# Exemplo de uso
#########################################

if __name__ == "__main__":
    # Configuração dos Dados
    # ===========================
    script_dir = os.getcwd()

    dataset_path = os.path.join(script_dir, 'Datasets', 'scenarios', CITY, DAY, f'data_en_{SCENARIO}.csv')
    data_en = pd.read_csv(dataset_path, sep=',')

    dataset_path = os.path.join(script_dir, 'Datasets', 'scenarios', CITY, 'vehicles_consumption', CITY_EV, f'data_ev_{SCENARIO}.csv')
    data_ev = pd.read_csv(dataset_path, sep=',')
    data_ev['Energy'] = data_ev['Power'] * data_ev['TSRemaining']
    
    for i in range(1):
        # Executar algoritmo híbrido e salvar resultados
        results = run_hybrid_optimization(
            data_en, 
            data_ev, 
            output_dir='results'
        )
        
        # Mostrar estatísticas finais
        print("\nEstatísticas finais:")
        for key, value in results['stats'].items():
            print(f"{key}: {value}")