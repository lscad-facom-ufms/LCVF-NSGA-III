import numpy as np

def vehicle_swap_variation_modified(matrix, problem, fully_allocated_vehicles):
    """
    Variação de troca entre veículos que preserva veículos já alocados
    """
    n_vehicles = problem.n_vehicles
    result = matrix.copy()
    
    # Identificar veículos remanescentes modificáveis
    modifiable_vehicles = [v for v in range(n_vehicles) 
                          if v not in fully_allocated_vehicles 
                          and problem.vehicles[v]["TSRemaining"] > 0]
    
    if len(modifiable_vehicles) < 2:
        return result  # Precisa de pelo menos 2 veículos para trocar
    
    # Selecionar pares de veículos para troca
    n_pairs = max(1, int(len(modifiable_vehicles) * 0.2))
    
    for _ in range(n_pairs):
        # Selecionar dois veículos aleatórios dentre os modificáveis
        v1, v2 = np.random.choice(modifiable_vehicles, 2, replace=False)
        
        # Verificar se a troca é possível (janelas de disponibilidade compatíveis)
        v1_start = problem.vehicles[v1]["Start2"] - 1
        v1_end = problem.vehicles[v1]["End2"]
        v2_start = problem.vehicles[v2]["Start2"] - 1
        v2_end = problem.vehicles[v2]["End2"]
        
        # Verificar sobreposição de janelas
        v1_window = set(range(v1_start, v1_end))
        v2_window = set(range(v2_start, v2_end))
        
        v1_active = set(np.where(result[v1] > 0)[0])
        v2_active = set(np.where(result[v2] > 0)[0])
        
        # Verificar se v2_active cabe na janela de v1 e vice-versa
        if v2_active.issubset(v1_window) and v1_active.issubset(v2_window):
            # Trocar completamente
            result[v1], result[v2] = result[v2].copy(), result[v1].copy()
        else:
            # Troca parcial - apenas slots compatíveis
            v1_compatible = v1_active.intersection(v2_window)
            v2_compatible = v2_active.intersection(v1_window)
            
            if v1_compatible and v2_compatible:
                # Selecionar subconjuntos para troca
                n_to_swap = min(len(v1_compatible), len(v2_compatible))
                v1_to_swap = np.random.choice(list(v1_compatible), n_to_swap, replace=False)
                v2_to_swap = np.random.choice(list(v2_compatible), n_to_swap, replace=False)
                
                # Realizar troca
                for i in range(n_to_swap):
                    result[v1, v1_to_swap[i]] = False
                    result[v2, v2_to_swap[i]] = False
                    result[v1, v2_to_swap[i]] = True
                    result[v2, v1_to_swap[i]] = True
    
    # Reparar para garantir o número correto de alocações
    for v in modifiable_vehicles:
        current = np.sum(result[v])
        target = problem.vehicles[v]["TSRemaining"]
        
        start = problem.vehicles[v]["Start2"] - 1
        end = problem.vehicles[v]["End2"]
        
        if current < target:
            # Adicionar slots
            available = np.setdiff1d(np.arange(start, end), np.where(result[v] > 0)[0])
            if len(available) > 0:
                to_add = np.random.choice(available, min(target - current, len(available)), replace=False)
                result[v, to_add] = True
        elif current > target:
            # Remover slots
            active = np.where(result[v] > 0)[0]
            to_remove = np.random.choice(active, current - target, replace=False)
            result[v, to_remove] = False
    
    return result