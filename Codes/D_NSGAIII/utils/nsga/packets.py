import numpy as np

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

    rem = problem._rem_idx
    if len(rem) == 0:
        return X.flatten()

    # Vectorized check — sum all vehicles (contiguous) then index; faster than X[rem].sum
    current_counts = X.sum(axis=1)[rem]
    needs_repair = np.where(current_counts != problem._rem_ts_remaining)[0]
    if len(needs_repair) == 0:
        return X.flatten()

    for j in needs_repair:
        i = int(rem[j])
        current = int(current_counts[j])
        target = int(problem._ts_remaining[i])
        start = int(problem._start[i])
        end = int(problem._end[i])

        if current > target:
            active_slots = np.where(X[i, :])[0]
            to_flip = np.random.choice(active_slots, current - target, replace=False)
            X[i, to_flip] = False
        else:
            zeros = np.where(~X[i, :])[0]
            allowed = np.arange(start, end)
            allowed_zeros = np.intersect1d(zeros, allowed)

            needed = target - current
            if len(allowed_zeros) >= needed:
                to_flip = np.random.choice(allowed_zeros, needed, replace=False)
                X[i, to_flip] = True
            else:
                X[i, allowed_zeros] = True

    return X.flatten()

# Operadores modificados para preservar veículos já alocados
def uniform_crossover_unpacked(parent1, parent2, crossover_rate, problem):
    """
    Realiza crossover uniforme preservando veículos já alocados
    """
    if np.random.rand() >= crossover_rate:
        return parent1.copy(), parent2.copy()

    p1 = parent1.reshape(problem.n_vehicles, problem.n_timeslots)
    p2 = parent2.reshape(problem.n_vehicles, problem.n_timeslots)
    c1 = p1.copy()
    c2 = p2.copy()

    # Vectorized: decide all vehicle swaps at once instead of a Python for-loop
    rem = problem._rem_idx
    swap = np.random.rand(len(rem)) < 0.5
    swap_idx = rem[swap]
    c1[swap_idx] = p2[swap_idx]
    c2[swap_idx] = p1[swap_idx]

    return c1.flatten(), c2.flatten()

def bit_flip_mutation_unpacked(individual, mutation_rate, problem):
    """
    Realiza mutação preservando veículos já alocados
    """
    X = individual.reshape(problem.n_vehicles, problem.n_timeslots)
    result = X.copy()

    rem = problem._rem_idx
    mutate_mask = np.random.rand(len(rem)) < mutation_rate
    mutate_indices = np.where(mutate_mask)[0]  # skip non-mutated vehicles without iterating

    for j in mutate_indices:
        v = int(rem[j])
        start = int(problem._start[v])
        end   = int(problem._end[v])

        # Window slice (view, no copy) — avoids intersect1d with arange(start,end)
        xv = X[v, start:end]
        active_rel   = np.nonzero(xv)[0]
        inactive_rel = np.nonzero(~xv)[0]

        if len(active_rel) == 0 or len(inactive_rel) == 0:
            continue

        n_mutations = max(1, min(
            int(problem._ts_remaining[v] * 0.5),
            len(active_rel),
            len(inactive_rel),
        ))

        to_turn_off_rel = np.random.choice(active_rel,   n_mutations, replace=False)
        to_turn_on_rel  = np.random.choice(inactive_rel, n_mutations, replace=False)

        result[v, start + to_turn_off_rel] = False
        result[v, start + to_turn_on_rel]  = True

    return result.flatten()