import numpy as np

def vehicle_swap_variation_modified(matrix, problem, fully_allocated_vehicles):
    """
    Variação de troca entre veículos que preserva veículos já alocados.
    Itera diretamente sobre problem.remaining_vehicles para evitar O(n²).
    """
    result = matrix.copy()

    modifiable = [v for v in problem.remaining_vehicles
                  if problem.vehicles[v]["TSRemaining"] > 0]

    if len(modifiable) < 2:
        return result

    n_pairs = max(1, int(len(modifiable) * 0.2))

    for _ in range(n_pairs):
        v1, v2 = np.random.choice(modifiable, 2, replace=False)

        v1_start, v1_end = problem._start[v1], problem._end[v1]
        v2_start, v2_end = problem._start[v2], problem._end[v2]

        v1_window = set(range(v1_start, v1_end))
        v2_window = set(range(v2_start, v2_end))
        v1_active = set(np.where(result[v1])[0])
        v2_active = set(np.where(result[v2])[0])

        if v2_active.issubset(v1_window) and v1_active.issubset(v2_window):
            result[v1], result[v2] = result[v2].copy(), result[v1].copy()
        else:
            v1_compatible = v1_active & v2_window
            v2_compatible = v2_active & v1_window
            if v1_compatible and v2_compatible:
                n_swap = min(len(v1_compatible), len(v2_compatible))
                v1_swap = np.random.choice(list(v1_compatible), n_swap, replace=False)
                v2_swap = np.random.choice(list(v2_compatible), n_swap, replace=False)
                result[v1, v1_swap] = False
                result[v2, v2_swap] = False
                result[v1, v2_swap] = True
                result[v2, v1_swap] = True

    # Reparar contagem
    for v in modifiable:
        target  = problem._ts_remaining[v]
        current = int(np.sum(result[v]))
        start   = problem._start[v]
        end     = problem._end[v]

        if current < target:
            available = np.setdiff1d(np.arange(start, end), np.where(result[v])[0])
            if len(available) > 0:
                to_add = np.random.choice(available,
                                          min(target - current, len(available)),
                                          replace=False)
                result[v, to_add] = True
        elif current > target:
            active = np.where(result[v])[0]
            result[v, np.random.choice(active, current - target, replace=False)] = False

    return result
