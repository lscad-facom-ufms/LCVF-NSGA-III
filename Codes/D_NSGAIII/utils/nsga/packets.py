import numpy as np

def unpack_individual(individual_packed, n_var):
    """
    Desempacota o indivíduo e recorta para n_var bits.
    """
    unpacked = np.unpackbits(individual_packed)[:n_var]
    return unpacked.astype(np.bool_)

def pack_individual(individual_bool):
    """
    Empacota o vetor booleano.
    """
    return np.packbits(individual_bool)

def evaluate_population(population_packed, problem):
    """
    Avalia todos os indivíduos da população (desempacotando-os).
    Retorna arrays de F_values e G_values.
    """
    pop_size = population_packed.shape[0]
    n_var = problem.n_var
    F_values = []
    G_values = []
    for i in range(pop_size):
        indiv_bool = unpack_individual(population_packed[i], n_var)
        # Reshape para (n_vehicles, n_timeslots) e avalia
        F, G = problem.evaluate(indiv_bool.reshape(problem.n_vehicles, problem.n_timeslots))
        F_values.append(F)
        G_values.append(G)
    return np.array(F_values), np.array(G_values)

# Função de reparo modificada para respeitar veículos já alocados

def repair_individual_unpacked(individual, problem):
    """
    Repara o indivíduo preservando alocações de veículos já completos
    
    Args:
        individual: Indivíduo desempacotado (booleano)
        problem: Instância de EVChargingProblemModified
        
    Returns:
        Indivíduo reparado
    """
    X = individual.reshape(problem.n_vehicles, problem.n_timeslots)

    if hasattr(problem, 'fully_allocated_vehicles') and problem.fully_allocated_vehicles:
        if hasattr(problem, 'fully_allocated_matrix') and problem.fully_allocated_matrix is not None:
            for i, v in enumerate(problem.fully_allocated_vehicles):
                if i < len(problem.fully_allocated_matrix):
                    # Forçar alocações originais para veículos já alocados
                    X[v] = problem.fully_allocated_matrix[i].copy()
    
    # Reparar apenas veículos com cargas remanescentes
    for i in problem.remaining_vehicles:
        vehicle = problem.vehicles[i]
        current = np.sum(X[i, :])
        target = vehicle["TSRemaining"]
        
        if current != target:
            start = max(0, vehicle["Start2"] - 1)  # Índice base 0
            end = min(problem.n_timeslots, vehicle["End2"])
            
            if current > target:
                # Remover alocações excedentes
                active_slots = np.where(X[i, :])[0]
                to_flip = np.random.choice(active_slots, current - target, replace=False)
                X[i, to_flip] = False
            elif current < target:
                # Adicionar alocações faltantes
                zeros = np.where(~X[i, :])[0]
                allowed = np.arange(start, end)
                allowed_zeros = np.intersect1d(zeros, allowed)
                
                if len(allowed_zeros) >= (target - current):
                    to_flip = np.random.choice(allowed_zeros, target - current, replace=False)
                    X[i, to_flip] = True
                else:
                    # Se não há slots suficientes, usar todos os disponíveis
                    X[i, allowed_zeros] = True
    
    return X.flatten()

# Operadores modificados para preservar veículos já alocados
def uniform_crossover_unpacked(parent1, parent2, crossover_rate, problem):
    """
    Realiza crossover uniforme preservando veículos já alocados
    """
    if np.random.rand() >= crossover_rate:
        return parent1.copy(), parent2.copy()
    
    # Criar matriz booleana para cada pai
    p1 = parent1.reshape(problem.n_vehicles, problem.n_timeslots)
    p2 = parent2.reshape(problem.n_vehicles, problem.n_timeslots)
    
    # Criar filhos
    c1 = p1.copy()
    c2 = p2.copy()
    
    # Aplicar crossover apenas a veículos remanescentes
    for v in problem.remaining_vehicles:
        if np.random.rand() < 0.5:  # 50% de chance de trocar
            c1[v, :] = p2[v, :].copy()
            c2[v, :] = p1[v, :].copy()

    if hasattr(problem, 'fully_allocated_matrix') and problem.fully_allocated_matrix is not None:
        for i, v in enumerate(problem.fully_allocated_vehicles):
            if i < len(problem.fully_allocated_matrix):
                c1[v] = problem.fully_allocated_matrix[i].copy()
                c2[v] = problem.fully_allocated_matrix[i].copy()
    
    return c1.flatten(), c2.flatten()

def bit_flip_mutation_unpacked(individual, mutation_rate, problem):
    """
    Realiza mutação preservando veículos já alocados
    """
    # Remodelar para matriz
    X = individual.reshape(problem.n_vehicles, problem.n_timeslots)
    result = X.copy()

    if hasattr(problem, 'fully_allocated_vehicles') and problem.fully_allocated_vehicles:
        if hasattr(problem, 'fully_allocated_matrix') and problem.fully_allocated_matrix is not None:
            for i, v in enumerate(problem.fully_allocated_vehicles):
                if i < len(problem.fully_allocated_matrix):
                    result[v] = problem.fully_allocated_matrix[i].copy()
    
    # Mutar apenas veículos remanescentes
    for v in problem.remaining_vehicles:
        # Taxa de mutação por veículo
        if np.random.rand() < mutation_rate * 3:
            # Encontrar slots ativos e inativos dentro da janela de disponibilidade
            start = problem.vehicles[v]["Start2"] - 1
            end = problem.vehicles[v]["End2"]
            
            active_slots = np.intersect1d(np.where(X[v, :])[0], np.arange(start, end))
            inactive_slots = np.intersect1d(np.where(~X[v, :])[0], np.arange(start, end))
            
            if len(active_slots) > 0 and len(inactive_slots) > 0:
                # Número de bits a mutar
                n_mutations = max(1, min(
                    int(problem.vehicles[v]["TSRemaining"] * 0.2),  # 20% dos slots requeridos
                    len(active_slots),
                    len(inactive_slots)
                ))
                
                # Selecionar slots para desligar
                to_turn_off = np.random.choice(active_slots, n_mutations, replace=False)
                
                # Selecionar slots para ligar
                to_turn_on = np.random.choice(inactive_slots, n_mutations, replace=False)
                
                # Realizar mutação
                result[v, to_turn_off] = False
                result[v, to_turn_on] = True
    
    return result.flatten()