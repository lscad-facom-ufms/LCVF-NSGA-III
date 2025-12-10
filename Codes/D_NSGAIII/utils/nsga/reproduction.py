import numpy as np

from utils.nsga.packets import (
    pack_individual,
    unpack_individual,
    uniform_crossover_unpacked,
    bit_flip_mutation_unpacked,
    repair_individual_unpacked,
)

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