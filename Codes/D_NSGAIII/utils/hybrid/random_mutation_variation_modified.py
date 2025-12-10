import numpy as np

def random_mutation_variation_modified(matrix, problem, fully_allocated_vehicles, mutation_rate=0.1):
    """
    Variação de mutação aleatória que preserva veículos já alocados
    """
    n_vehicles = problem.n_vehicles
    result = matrix.copy()
    
    # Identificar veículos remanescentes modificáveis
    modifiable_vehicles = [v for v in range(n_vehicles) 
                          if v not in fully_allocated_vehicles 
                          and problem.vehicles[v]["TSRemaining"] > 0]
    
    if not modifiable_vehicles:
        return result  # Retornar se não há veículos modificáveis
    
    # Para cada veículo modificável
    for v in modifiable_vehicles:
        if np.random.random() < mutation_rate * 3:  # Aumentar chance de mutação
            # Obter janela de disponibilidade
            start = problem.vehicles[v]["Start2"] - 1
            end = problem.vehicles[v]["End2"]
            
            # Obter slots ativos e disponíveis
            active_slots = np.where(result[v] > 0)[0]
            available_slots = np.setdiff1d(np.arange(start, end), active_slots)
            
            if len(active_slots) > 0 and len(available_slots) > 0:
                # Determinar quantos slots mutar (até 20% dos slots ativos)
                n_to_mutate = max(1, int(len(active_slots) * 0.2))
                
                # Limitar ao mínimo entre slots ativos e disponíveis
                n_to_mutate = min(n_to_mutate, len(active_slots), len(available_slots))
                
                # Selecionar slots a desativar
                to_deactivate = np.random.choice(active_slots, n_to_mutate, replace=False)
                result[v, to_deactivate] = False
                
                # Selecionar novos slots a ativar
                to_activate = np.random.choice(available_slots, n_to_mutate, replace=False)
                result[v, to_activate] = True
    
    return result