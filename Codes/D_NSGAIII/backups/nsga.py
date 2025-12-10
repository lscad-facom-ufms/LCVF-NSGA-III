import numpy as np

#########################################
# 1. Função para Gerar Direções de Referência (Das–Dennis)
#########################################
def generate_reference_directions(num_objectives, p):
    """
    Gera direções de referência no simplex unitário usando o método Das-Dennis.
    Os vetores gerados terão soma igual a 1.
    """
    def recursive_combinations(n, p, prefix=[]):
        if n == 1:
            yield prefix + [p]
        else:
            for i in range(p + 1):
                yield from recursive_combinations(n - 1, p - i, prefix + [i])
                
    combos = list(recursive_combinations(num_objectives, p))
    directions = np.array(combos, dtype=float) / p
    return directions

#########################################
# 2. Definição do Problema: EVChargingProblem
#########################################

class EVChargingProblem:
    def __init__(self, timeslots, vehicles, valley_threshold):
        """
        timeslots: numpy array com o consumo convencional (T timeslots)
        vehicles: lista de dicionários com:
                  "Power": potência de carregamento,
                  "TSRemaining": número de timeslots necessários,
                  "Start2": início da disponibilidade (índice)
                  "End2": fim da disponibilidade (índice, exclusivo)
        valley_threshold: limiar para identificar timeslots de vale
        """
        self.timeslots = timeslots
        self.vehicles = vehicles
        self.valley_threshold = valley_threshold
        self.n_vehicles = len(vehicles)
        self.n_timeslots = len(timeslots)
        self.n_var = self.n_vehicles * self.n_timeslots
        self.n_obj = 3

    def evaluate(self, X):
        """
        X: array booleano de shape (n_vehicles, n_timeslots)
        Retorna:
          F: vetor com [f1, f2, f3]
          G: vetor com as violações de restrição
          
        Objetivos:
          - f1: pico de carga na rede (consumo convencional + carga EV)
          - f2: variação da carga em relação à média (escala dividida por 10)
          - f3: penalização para timeslots com carga abaixo de valley_threshold (dividido por 10)
        
        Restrições:
          (1) Para cada veículo, a soma das alocações deve ser igual a TSRemaining.
          (2) Para cada veículo, dentro do intervalo permitido, o número de alocações em timeslots
              com consumo < valley_threshold deve, idealmente, atingir:
                target_valley = min(TSRemaining, número de timeslots de vale disponíveis)
        """
        # Verificar e ajustar dimensões se necessário
        if X.shape[1] > self.n_timeslots:
            X = X[:, :self.n_timeslots]
        
        # X é do formato (n_vehicles, n_timeslots)
        power_per_vehicle = np.array([v['Power'] for v in self.vehicles]).reshape(self.n_vehicles, 1)
        total_power = self.timeslots + np.sum(X * power_per_vehicle, axis=0)

        f1 = np.max(total_power)
        mean_power = np.mean(total_power)
        f2 = np.sum(np.abs(total_power - mean_power)) / 10
        f3 = np.sum(np.maximum(self.valley_threshold - total_power, 0)) / 10

        # Restrições
        g = []
        # (1) Restrição para cada veículo: soma das alocações deve ser igual a TSRemaining.
        for i, v in enumerate(self.vehicles):
            allocated = np.sum(X[i, :])
            g.append(np.abs(allocated - v["TSRemaining"]))
        # (2) Restrição para maximizar o uso dos vales
        for i, v in enumerate(self.vehicles):
            allowed_slots = np.arange(v["Start2"], min(v["End2"], self.n_timeslots))
            valley_slots = [t for t in allowed_slots if t < self.n_timeslots and self.timeslots[t] < self.valley_threshold]
            target_valley = min(v["TSRemaining"], len(valley_slots))
            actual_valley = np.sum(X[i, valley_slots]) if valley_slots else 0
            g.append(target_valley - actual_valley)

        F = np.array([f1, f2, f3])
        G = np.array(g)
        return F, G

class EVChargingProblemModified(EVChargingProblem):
    def __init__(self, timeslots, vehicles, valley_threshold, fully_allocated_matrix=None, partially_allocated_matrix=None):
        """
        Versão modificada que considera veículos já alocados pelo Valley Filling
        
        Args:
            timeslots: numpy array com o consumo convencional
            vehicles: lista de dicionários com dados dos veículos
            valley_threshold: limiar para identificar timeslots de vale
            fully_allocated_matrix: matriz com alocações dos veículos já completos
        """
        self.n_vehicles = len(vehicles)
        
        super().__init__(timeslots, vehicles, valley_threshold)
        
        self.fully_allocated_vehicles = [i for i, v in enumerate(vehicles) if v.get('FullyAllocated', False)]
        self.partial_allocated_vehicles = [i for i, v in enumerate(vehicles) if v.get('PartiallyAllocated', False)]
        self.remaining_vehicles = [i for i, v in enumerate(vehicles) if not v.get('FullyAllocated', False)]
        
        # Matriz com alocações fixas (veículos já alocados, parcialmente ou não)
        self.fully_allocated_matrix = fully_allocated_matrix
        self.partially_allocated_matrix = partially_allocated_matrix;
        
        # Pré-calcular o consumo dos veículos já alocados
        if self.fully_allocated_matrix is not None:
            power_per_vehicle = np.array([v['Power'] for v in self.vehicles if v.get('FullyAllocated', False)]).reshape(-1, 1)
            if power_per_vehicle.shape[0] > 0:
                self.fixed_consumption = np.sum(self.fully_allocated_matrix * power_per_vehicle, axis=0)
            else:
                self.fixed_consumption = np.zeros(self.n_timeslots)
        else:
            self.fixed_consumption = np.zeros(self.n_timeslots)

    def enforce_fixed_allocations(self, X):
        """
        Enforces that all fully allocated vehicles maintain their fixed allocations from Valley Filling.
        This method should be called at every evaluation to ensure consistency.
        
        Args:
            X: Matrix of shape (n_vehicles, n_timeslots)
            
        Returns:
            Corrected matrix with fixed allocations enforced
        """
        result = X.copy()
        
        # If we have a fully allocated matrix, enforce it for fully allocated vehicles
        if hasattr(self, 'fully_allocated_matrix') and self.fully_allocated_matrix is not None:
            for i, v in enumerate(self.fully_allocated_vehicles):
                if i < len(self.fully_allocated_matrix):
                    # Copy the allocation pattern from fully_allocated_matrix
                    result[v] = self.fully_allocated_matrix[i].copy()
        
        return result

    def evaluate(self, X):
        """
        Avalia a solução considerando veículos já alocados
        
        Args:
            X: array booleano de shape (n_vehicles, n_timeslots)
                
        Returns:
            F: vetor com valores dos objetivos
            G: vetor com violações de restrição
        """
        X = self.enforce_fixed_allocations(X)

        # Adicionar consumo dos veículos remanescentes
        dynamic_consumption = np.zeros(self.n_timeslots)
        if len(self.remaining_vehicles) > 0:
            power_per_vehicle = np.array([v['Power'] for v in self.vehicles if not v.get('FullyAllocated', False)]).reshape(-1, 1)
            dynamic_part = X[np.ix_(self.remaining_vehicles)] if len(self.remaining_vehicles) > 1 else X.reshape(1, -1)
            if dynamic_part.shape[1] > self.n_timeslots:
                dynamic_part = dynamic_part[:, :self.n_timeslots]
            dynamic_consumption = np.sum(dynamic_part * power_per_vehicle, axis=0)
        
        # Consumo total: convencional + fixo + dinâmico
        total_power = self.timeslots + self.fixed_consumption + dynamic_consumption
        
        # Calcular os objetivos
        f1 = np.max(total_power)  # Pico de consumo
        mean_power = np.mean(total_power)
        f2 = np.sum(np.abs(total_power - mean_power)) / 10  # Variação de carga
        f3 = np.sum(np.maximum(self.valley_threshold - total_power, 0)) / 10  # Penalização vale
        
        # Restrições - verificar apenas para veículos remanescentes
        g = []
        
        # Restrição 1: cada veículo tem sua cota de slots
        for i in self.remaining_vehicles:
            allocated = np.sum(X[i, :])
            g.append(np.abs(allocated - self.vehicles[i]["TSRemaining"]))
        
        # Restrição 2: usar timeslots de vale quando possível
        for i in self.remaining_vehicles:
            allowed_slots = np.arange(self.vehicles[i]["Start2"], min(self.vehicles[i]["End2"], self.n_timeslots))
            valley_slots = [t for t in allowed_slots if t < self.n_timeslots and self.timeslots[t] < self.valley_threshold]
            target_valley = min(self.vehicles[i]["TSRemaining"], len(valley_slots))
            actual_valley = np.sum(X[i, valley_slots]) if valley_slots else 0
            g.append(target_valley - actual_valley)
        
        # Para veículos completamente alocados, não há restrições
        # Adicionar zeros para manter a dimensão correta de G
        for i in self.fully_allocated_vehicles:
            g.append(0.0)  # Restrição 1
            g.append(0.0)  # Restrição 2
        
        return np.array([f1, f2, f3]), np.array(g)

#########################################
# 3. Operadores com Representação em Bits
#########################################

# Função de geração de população modificada para preservar veículos já alocados
def custom_bit_sampling(problem, pop_size, fully_allocated_vehicles, vf_matrix):
    """
    Gera população aleatória preservando alocações de veículos já completos
    
    Args:
        problem: Instância de EVChargingProblemModified
        pop_size: Tamanho da população
        fully_allocated_vehicles: Índices dos veículos já alocados
        vf_matrix: Matriz com a solução do Valley Filling
        
    Returns:
        População em formato empacotado
    """
    n_var = problem.n_var
    n_vehicles = problem.n_vehicles
    n_timeslots = problem.n_timeslots
    
    # Criar população booleana
    population_bool = np.zeros((pop_size, n_vehicles, n_timeslots), dtype=np.bool_)
    
    # Copiar alocações dos veículos já completos para todos os indivíduos
    for i in range(pop_size):
        # Copiar alocações fixas dos veículos completamente alocados
        for v in fully_allocated_vehicles:
            population_bool[i, v] = vf_matrix[v].copy()
        
        # Gerar alocações aleatórias apenas para veículos remanescentes
        for v, vehicle in enumerate(problem.vehicles):
            if v not in fully_allocated_vehicles and vehicle["TSRemaining"] > 0:
                allowed_slots = np.arange(vehicle["Start2"], vehicle["End2"])
                # Garantir que há slots suficientes
                if len(allowed_slots) >= vehicle["TSRemaining"]:
                    chosen_slots = np.random.choice(allowed_slots, vehicle["TSRemaining"], replace=False)
                    population_bool[i, v, chosen_slots] = True
                else:
                    # Se não houver slots suficientes, usar todos disponíveis
                    population_bool[i, v, allowed_slots] = True
    
    # Remodelar para formato empacotado
    population_bool = population_bool.reshape(pop_size, n_var)
    population_packed = np.array([pack_individual(ind) for ind in population_bool])
    
    return population_packed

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

# Versão modificada da função de reprodução para o NSGA-III
def reproduction(population_packed, problem, crossover_rate, mutation_rate):
    """
    Gera offspring respeitando veículos já alocados
    
    Args:
        population_packed: População em formato empacotado
        problem: Instância de EVChargingProblemModified
        crossover_rate: Taxa de crossover
        mutation_rate: Taxa de mutação
        
    Returns:
        Nova população em formato empacotado
    """
    pop_size = population_packed.shape[0]
    n_var = problem.n_var
    new_population_packed = []
    
    while len(new_population_packed) < pop_size:
        # Selecionar pais
        idx = np.random.choice(pop_size, 2, replace=False)
        p1_packed = population_packed[idx[0]]
        p2_packed = population_packed[idx[1]]
        
        # Desempacotar
        p1 = unpack_individual(p1_packed, n_var)
        p2 = unpack_individual(p2_packed, n_var)
        
        # Crossover
        child1_bool, child2_bool = uniform_crossover_unpacked(p1, p2, crossover_rate, problem)
        
        # Mutação
        child1_bool = bit_flip_mutation_unpacked(child1_bool, mutation_rate, problem)
        child2_bool = bit_flip_mutation_unpacked(child2_bool, mutation_rate, problem)
        
        # Reparo
        child1_bool = repair_individual_unpacked(child1_bool, problem)
        child2_bool = repair_individual_unpacked(child2_bool, problem)
        
        # Empacotar
        child1_packed = pack_individual(child1_bool)
        child2_packed = pack_individual(child2_bool)
        
        # Adicionar à nova população
        new_population_packed.append(child1_packed)
        new_population_packed.append(child2_packed)
    
    # Limitar ao tamanho da população
    new_population_packed = np.array(new_population_packed[:pop_size])
    
    return new_population_packed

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

#########################################
# 4. Ordenação Não Dominada e Seleção Nichada
#########################################
def non_dominated_sorting(population, F_values, G_values):
    """
    Realiza a ordenação não-dominada da população.
    Retorna uma lista de fronts (cada front é uma lista de índices).
    """
    pop_size = population.shape[0]
    domination_count = np.zeros(pop_size, dtype=int)
    dominated_solutions = [set() for _ in range(pop_size)]
    
    total_violation = np.array([np.sum(G_values[i]) for i in range(pop_size)])
    is_feasible = total_violation <= 0
    
    for p in range(pop_size):
        for q in range(pop_size):
            if p == q:
                continue
            if is_feasible[p] and not is_feasible[q]:
                dominated_solutions[p].add(q)
            elif not is_feasible[p] and is_feasible[q]:
                domination_count[p] += 1
            else:
                if np.all(F_values[p] <= F_values[q]) and np.any(F_values[p] < F_values[q]):
                    dominated_solutions[p].add(q)
                elif np.all(F_values[q] <= F_values[p]) and np.any(F_values[q] < F_values[p]):
                    domination_count[p] += 1
    fronts = []
    first_front = [p for p in range(pop_size) if domination_count[p] == 0]
    fronts.append(first_front)
    
    current_front = 0
    while fronts[current_front]:
        next_front = []
        for p in fronts[current_front]:
            for q in dominated_solutions[p]:
                domination_count[q] -= 1
                if domination_count[q] == 0:
                    next_front.append(q)
        current_front += 1
        fronts.append(next_front)
    fronts.pop()
    return fronts

def niching_selection(front, population, F_values, ref_dirs, remaining):
    """
    Seleciona 'remaining' indivíduos de 'front' usando seleção nichada.
    Retorna lista de índices selecionados.
    """
    assignments = []
    for idx in front:
        f = F_values[idx]
        dists = np.linalg.norm(f - ref_dirs, axis=1)
        closest = np.argmin(dists)
        assignments.append((idx, closest, dists[closest]))
    assignments.sort(key=lambda x: x[2])
    selected = [a[0] for a in assignments[:remaining]]
    return selected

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
        Os mesmos retornos do NSGA-III original
    """
    ref_dirs = generate_reference_directions(problem.n_obj, ref_partitions)
    
    # Usar população inicial fornecida ou gerar uma nova
    if initial_population is not None and len(initial_population) >= pop_size:
        population = initial_population[:pop_size]
    else:
        population = custom_bit_sampling(problem, pop_size)
    
    F_values, G_values = evaluate_population(population, problem)
    
    for gen in range(max_gen):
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
                selected_indices = niching_selection(front, combined_population, combined_F, ref_dirs, remaining)
                new_population.extend(combined_population[selected_indices])
                new_F.extend(combined_F[selected_indices])
                new_G.extend(combined_G[selected_indices])
                break
        population = np.array(new_population)
        F_values = np.array(new_F)
        G_values = np.array(new_G)
        
        if (gen + 1) % 10 == 0 or gen == 0:
            print(f"Generation {gen+1}/{max_gen}: Best f1 = {np.min(F_values[:, 0]):.2f}, Best f2 = {np.min(F_values[:, 1]):.2f}, Best f3 = {np.min(F_values[:, 2]):.2f}")
    
    return population, F_values, G_values, ref_dirs

def verify_fixed_allocations(population, problem, print_msg=True):
    """
    Verifica se todos os veículos completamente alocados mantiveram suas alocações originais
    
    Args:
        population: População em formato empacotado
        problem: Instância de EVChargingProblemModified
        print_msg: Se deve imprimir mensagens de verificação
        
    Returns:
        True se todas as alocações fixas foram preservadas, False caso contrário
    """
    if not hasattr(problem, 'fully_allocated_vehicles') or not problem.fully_allocated_vehicles:
        return True
    
    if not hasattr(problem, 'fully_allocated_matrix') or problem.fully_allocated_matrix is None:
        return True
    
    violations = 0
    for indiv_idx, indiv_packed in enumerate(population):
        indiv_bool = unpack_individual(indiv_packed, problem.n_var)
        indiv_matrix = indiv_bool.reshape(problem.n_vehicles, problem.n_timeslots)
        
        for i, v in enumerate(problem.fully_allocated_vehicles):
            if i < len(problem.fully_allocated_matrix):
                original = problem.fully_allocated_matrix[i]
                current = indiv_matrix[v]
                
                # Verificar se as alocações são iguais
                if not np.array_equal(original, current):
                    violations += 1
                    if print_msg:
                        print(f"VIOLAÇÃO: Veículo {v} teve suas alocações modificadas no indivíduo {indiv_idx}")
                        print(f"Original: {original.sum()} slots, Atual: {current.sum()} slots")
    
    if print_msg:
        if violations == 0:
            print("✓ Todas as alocações fixas foram preservadas corretamente")
        else:
            print(f"✗ Encontradas {violations} violações das alocações fixas")
    
    return violations == 0

