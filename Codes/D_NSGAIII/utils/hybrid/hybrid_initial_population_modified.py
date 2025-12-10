import numpy as np

from utils.hybrid.time_shift_variation_modified import time_shift_variation_modified
from utils.hybrid.redistribution_variation_modified import redistribution_variation_modified
from utils.hybrid.vehicle_swap_variation_modified import vehicle_swap_variation_modified
from utils.hybrid.random_mutation_variation_modified import random_mutation_variation_modified
from utils.nsga.packets import pack_individual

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