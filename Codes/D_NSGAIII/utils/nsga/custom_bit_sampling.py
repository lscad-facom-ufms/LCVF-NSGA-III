import numpy as np

from utils.nsga.packets import pack_individual


def custom_bit_sampling(problem, pop_size, fully_allocated_vehicles, vf_matrix):
    """
    Gera população aleatória preservando alocações de veículos já completos.

    Otimizações:
    - Linhas fully_allocated copiadas em uma operação numpy vetorizada
    - Alocação aleatória itera apenas sobre problem.remaining_vehicles (~5k)
    - Seleção de slots vetorizada por argsort de ruído aleatório (sem loop por indivíduo)
    """
    n_var       = problem.n_var
    n_vehicles  = problem.n_vehicles
    n_timeslots = problem.n_timeslots

    population_bool = np.zeros((pop_size, n_vehicles, n_timeslots), dtype=np.bool_)

    # Copiar linhas fixas para todos os indivíduos de uma vez (vetorizado)
    if len(fully_allocated_vehicles) > 0:
        fa_idx = np.array(fully_allocated_vehicles)
        population_bool[:, fa_idx, :] = vf_matrix[fa_idx][np.newaxis, :, :]

    # Alocação aleatória apenas para veículos remanescentes
    for v in problem.remaining_vehicles:
        ts_remaining = problem._ts_remaining[v]
        if ts_remaining <= 0:
            continue

        start   = problem._start[v]
        end     = problem._end[v]
        allowed = np.arange(start, end)
        n_allowed = len(allowed)

        if n_allowed <= 0:
            continue

        if n_allowed >= ts_remaining:
            valley_slots = problem._valley_slots[v]
            valley_in_w  = np.intersect1d(allowed, valley_slots)
            nv_in_w      = np.setdiff1d(allowed, valley_slots)
            n_valley     = len(valley_in_w)
            n_nv         = len(nv_in_w)

            if n_valley >= ts_remaining:
                # Todos os slots necessários podem ser de vale — escolha aleatória dentro dos vales
                noise       = np.random.rand(pop_size, n_valley)
                chosen_idx  = np.argsort(noise, axis=1)[:, :ts_remaining]
                chosen_slots = valley_in_w[chosen_idx]
            elif n_valley > 0:
                # Preenche com todos os vales + complementa com não-vales
                n_nv_needed = ts_remaining - n_valley
                noise       = np.random.rand(pop_size, n_nv)
                chosen_nv   = nv_in_w[np.argsort(noise, axis=1)[:, :n_nv_needed]]
                chosen_slots = np.concatenate(
                    [np.tile(valley_in_w, (pop_size, 1)), chosen_nv], axis=1)
            else:
                # Nenhum slot de vale: alocação puramente aleatória
                noise       = np.random.rand(pop_size, n_allowed)
                chosen_idx  = np.argsort(noise, axis=1)[:, :ts_remaining]
                chosen_slots = allowed[chosen_idx]

            i_idx = np.repeat(np.arange(pop_size), ts_remaining)
            population_bool[i_idx, v, chosen_slots.ravel()] = True
        else:
            # Janela insuficiente: aloca todos os slots disponíveis
            population_bool[:, v, allowed] = True

    population_bool   = population_bool.reshape(pop_size, n_var)
    population_packed = np.array([pack_individual(ind) for ind in population_bool])
    return population_packed
