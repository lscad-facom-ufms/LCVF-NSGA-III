import numpy as np

def redistribution_variation_modified(matrix, problem, fully_allocated_vehicles, redistrib_percent=0.3):
    """
    Variação de redistribuição que preserva veículos já alocados
    """
    n_vehicles = problem.n_vehicles
    result = matrix.copy()
    
    # Identificar veículos remanescentes modificáveis
    modifiable_vehicles = [v for v in range(n_vehicles) 
                          if v not in fully_allocated_vehicles 
                          and problem.vehicles[v]["TSRemaining"] > 0]
    
    if not modifiable_vehicles:
        return result  # Retornar se não há veículos modificáveis
    
    # Selecionar veículos aleatórios para redistribuição
    vehicles_to_modify = np.random.choice(
        modifiable_vehicles, 
        size=max(1, int(len(modifiable_vehicles) * 0.3)), 
        replace=False
    )
    
    for v in vehicles_to_modify:
        # Obter slots ativos
        active_slots = np.where(result[v] > 0)[0]
        
        if len(active_slots) >= 2:
            # Determinar número de slots a redistribuir
            n_to_redistribute = max(1, int(len(active_slots) * redistrib_percent))
            
            # Selecionar slots para remover
            slots_to_remove = np.random.choice(active_slots, n_to_redistribute, replace=False)
            result[v, slots_to_remove] = False
            
            # Selecionar novos slots dentro da janela permitida
            start = problem.vehicles[v]["Start2"] - 1  # Ajustar para índice 0
            end = problem.vehicles[v]["End2"]
            
            # Slots disponíveis: dentro da janela e não ocupados
            available_slots = np.setdiff1d(
                np.arange(start, end),
                np.where(result[v] > 0)[0]
            )
            
            if len(available_slots) > 0:
                # Selecionar novos slots
                new_slots = np.random.choice(
                    available_slots, 
                    min(n_to_redistribute, len(available_slots)), 
                    replace=False
                )
                result[v, new_slots] = True
                
            # Se não conseguiu redistribuir todos, compensar
            current = np.sum(result[v])
            target = problem.vehicles[v]["TSRemaining"]
            
            if current < target:
                # Tente adicionar mais slots
                available_slots = np.setdiff1d(
                    np.arange(start, end),
                    np.where(result[v] > 0)[0]
                )
                if len(available_slots) > 0:
                    to_add = np.random.choice(
                        available_slots, 
                        min(target - current, len(available_slots)), 
                        replace=False
                    )
                    result[v, to_add] = True
    
    return result