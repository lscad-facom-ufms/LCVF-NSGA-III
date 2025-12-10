import numpy as np

from utils.nsga.generate_reference_directions import (generate_reference_directions)
from utils.nsga.custom_bit_sampling import (custom_bit_sampling)
from utils.nsga.evaluate_population import (evaluate_population)
from utils.nsga.reproduction import (reproduction)
from utils.nsga.non_dominated_sorting import (non_dominated_sorting)
from utils.nsga.niching_selection import (niching_selection)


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