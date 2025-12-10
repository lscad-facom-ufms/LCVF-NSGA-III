import numpy as np


from utils.nsga.packets import (
    pack_individual
)


#########################################
# 3. Operadores com Representação em Bits
#########################################

# Função de geração de população modificada para preservar veículos já alocados
def custom_bit_sampling(problem, pop_size, fully_allocated_vehicles, vf_matrix):
    """
    Gera população aleatória preservando alocações de veículos já completos
    
    Args:
        problem: Instância de EVChargingProblemModified
        pop_size: Tamanho da população
        fully_allocated_vehicles: Índices dos veículos já alocados
        vf_matrix: Matriz com a solução do Valley Filling
        
    Returns:
        População em formato empacotado
    """
    n_var = problem.n_var
    n_vehicles = problem.n_vehicles
    n_timeslots = problem.n_timeslots
    
    # Criar população booleana
    population_bool = np.zeros((pop_size, n_vehicles, n_timeslots), dtype=np.bool_)
    
    # Copiar alocações dos veículos já completos para todos os indivíduos
    for i in range(pop_size):
        # Copiar alocações fixas dos veículos completamente alocados
        for v in fully_allocated_vehicles:
            population_bool[i, v] = vf_matrix[v].copy()
        
        # Gerar alocações aleatórias apenas para veículos remanescentes
        for v, vehicle in enumerate(problem.vehicles):
            if v not in fully_allocated_vehicles and vehicle["TSRemaining"] > 0:
                allowed_slots = np.arange(vehicle["Start2"], vehicle["End2"])
                # Garantir que há slots suficientes
                if len(allowed_slots) >= vehicle["TSRemaining"]:
                    chosen_slots = np.random.choice(allowed_slots, vehicle["TSRemaining"], replace=False)
                    population_bool[i, v, chosen_slots] = True
                else:
                    # Se não houver slots suficientes, usar todos disponíveis
                    population_bool[i, v, allowed_slots] = True
    
    # Remodelar para formato empacotado
    population_bool = population_bool.reshape(pop_size, n_var)
    population_packed = np.array([pack_individual(ind) for ind in population_bool])
    
    return population_packed