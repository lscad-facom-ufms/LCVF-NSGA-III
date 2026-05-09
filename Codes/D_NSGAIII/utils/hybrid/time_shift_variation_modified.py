import numpy as np

def time_shift_variation_modified(matrix, problem, fully_allocated_vehicles, max_shift=3):
    """
    Variação de deslocamento temporal que preserva veículos já alocados.
    Itera diretamente sobre problem.remaining_vehicles para evitar O(n²).
    """
    result = matrix.copy()

    remaining = [v for v in problem.remaining_vehicles
                 if problem.vehicles[v]["TSRemaining"] > 0]

    for v in remaining:
        start      = problem._start[v]
        end        = problem._end[v]
        active_slots = np.where(matrix[v])[0]

        if len(active_slots) == 0:
            continue

        shift = np.random.randint(-max_shift, max_shift + 1)
        if shift == 0:
            continue

        result[v] = False
        for slot in active_slots:
            new_slot = slot + shift
            if start <= new_slot < end:
                result[v, new_slot] = True
            else:
                occupied = np.where(result[v])[0]
                available = np.setdiff1d(np.arange(start, end), occupied)
                if len(available) > 0:
                    result[v, np.random.choice(available)] = True

    # Reparar contagem de alocações
    for v in remaining:
        target    = problem._ts_remaining[v]
        current   = int(np.sum(result[v]))
        start     = problem._start[v]
        end       = problem._end[v]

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
