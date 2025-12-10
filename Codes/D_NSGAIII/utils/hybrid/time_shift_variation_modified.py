import numpy as np

# Versões modificadas dos operadores de variação que preservam veículos já alocados
def time_shift_variation_modified(matrix, problem, fully_allocated_vehicles, max_shift=3):
    """
    Variação de deslocamento temporal que preserva veículos já alocados
    """
    n_vehicles = problem.n_vehicles
    n_timeslots = problem.n_timeslots
    result = matrix.copy()
    
    # Aplicar apenas a veículos com cargas remanescentes
    for v in range(n_vehicles):
        if v in fully_allocated_vehicles:
            continue  # Pular veículos já alocados
        
        # Só processar veículos com cargas remanescentes
        if problem.vehicles[v]["TSRemaining"] == 0:
            continue
        
        # Obter janela de disponibilidade do veículo
        start = problem.vehicles[v]["Start2"]
        end = problem.vehicles[v]["End2"]
        
        # Obter slots ativos para este veículo
        active_slots = np.where(matrix[v] > 0)[0]
        
        if len(active_slots) > 0:
            # Determinar deslocamento aleatório
            shift = np.random.randint(-max_shift, max_shift+1)
            
            if shift == 0:
                # Sem deslocamento, manter original
                continue
            else:
                # Aplicar deslocamento dentro da janela permitida
                result[v] = False  # Limpar alocações atuais
                for slot in active_slots:
                    new_slot = slot + shift
                    # Verificar se está dentro da janela permitida
                    if start - 1 <= new_slot < end and new_slot < n_timeslots:
                        result[v, new_slot] = True
                    else:
                        # Se não cabe, colocar em outro slot permitido
                        available_slots = np.setdiff1d(np.arange(start-1, end), 
                                                      np.where(result[v] > 0)[0])
                        if len(available_slots) > 0:
                            chosen_slot = np.random.choice(available_slots)
                            result[v, chosen_slot] = True
    
    # Reparar para garantir que cada veículo tem exatamente TSRemaining alocações
    for v in range(n_vehicles):
        if v in fully_allocated_vehicles:
            continue  # Pular veículos já alocados
        
        target = problem.vehicles[v]["TSRemaining"]
        if target == 0:
            continue
            
        current = np.sum(result[v])
        
        if current < target:
            # Adicionar mais alocações
            available_slots = np.setdiff1d(
                np.arange(problem.vehicles[v]["Start2"]-1, problem.vehicles[v]["End2"]),
                np.where(result[v] > 0)[0]
            )
            if len(available_slots) > 0:
                to_add = np.random.choice(available_slots, 
                                        min(target - current, len(available_slots)), 
                                        replace=False)
                result[v, to_add] = True
        elif current > target:
            # Remover alocações extras
            active_slots = np.where(result[v] > 0)[0]
            to_remove = np.random.choice(active_slots, current - target, replace=False)
            result[v, to_remove] = False
    
    return result