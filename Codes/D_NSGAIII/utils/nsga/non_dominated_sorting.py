import numpy as np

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