import numpy as np

def random_mutation_variation_modified(matrix, problem, fully_allocated_vehicles,
                                        mutation_rate=0.3):
    """
    Variação de mutação aleatória que preserva veículos já alocados.
    Itera diretamente sobre problem.remaining_vehicles para evitar O(n²).
    """
    result = matrix.copy()

    modifiable = [v for v in problem.remaining_vehicles
                  if problem.vehicles[v]["TSRemaining"] > 0]

    if not modifiable:
        return result

    for v in modifiable:
        if np.random.random() >= mutation_rate:
            continue

        start        = problem._start[v]
        end          = problem._end[v]
        active_slots = np.where(result[v])[0]
        available    = np.setdiff1d(np.arange(start, end), active_slots)

        if len(active_slots) == 0 or len(available) == 0:
            continue

        n_mutate = max(1, int(len(active_slots) * 0.2))
        n_mutate = min(n_mutate, len(active_slots), len(available))

        to_deactivate = np.random.choice(active_slots, n_mutate, replace=False)
        to_activate   = np.random.choice(available,    n_mutate, replace=False)
        result[v, to_deactivate] = False
        result[v, to_activate]   = True

    return result
