import numpy as np

from utils.nsga.packets import (unpack_individual)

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