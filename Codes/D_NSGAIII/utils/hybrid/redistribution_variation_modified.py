import numpy as np

def redistribution_variation_modified(matrix, problem, fully_allocated_vehicles,
                                       redistrib_percent=0.3):
    """
    Variação de redistribuição que preserva veículos já alocados.
    Itera diretamente sobre problem.remaining_vehicles para evitar O(n²).
    """
    result = matrix.copy()

    modifiable = [v for v in problem.remaining_vehicles
                  if problem.vehicles[v]["TSRemaining"] > 0]

    if not modifiable:
        return result

    vehicles_to_modify = np.random.choice(
        modifiable,
        size=max(1, int(len(modifiable) * redistrib_percent)),
        replace=False,
    )

    for v in vehicles_to_modify:
        active_slots = np.where(result[v])[0]
        if len(active_slots) < 2:
            continue

        start = problem._start[v]
        end   = problem._end[v]
        n_redis = max(1, int(len(active_slots) * redistrib_percent))

        slots_to_remove = np.random.choice(active_slots, n_redis, replace=False)
        result[v, slots_to_remove] = False

        available = np.setdiff1d(np.arange(start, end), np.where(result[v])[0])
        if len(available) > 0:
            new_slots = np.random.choice(available,
                                         min(n_redis, len(available)),
                                         replace=False)
            result[v, new_slots] = True

        # Reparar
        target  = problem._ts_remaining[v]
        current = int(np.sum(result[v]))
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
