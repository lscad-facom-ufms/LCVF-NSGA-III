


import numpy as np

from utils.nsga.visualize_nsga3_solution_modified import visualize_nsga3_solution_modified

def visualize_nsga3_solutions_modified(population, F_values, problem, data_en, results_dir):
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
            results_dir,
            f"best_f{obj_idx+1}",
            objectives=F_values[best_idx]
        )
    
    print(f"Visualizações salvas na pasta 'results/img/'")