import numpy as np

from utils.nsga.packets import (unpack_individual)


def verify_fixed_allocations(population, problem, print_msg=True):
    """
    Verifica se todos os veículos completamente alocados mantiveram suas alocações originais
    
    Args:
        population: População em formato empacotado
        problem: Instância de EVChargingProblemModified
        print_msg: Se deve imprimir mensagens de verificação
        
    Returns:
        True se todas as alocações fixas foram preservadas, False caso contrário
    """
    if not hasattr(problem, 'fully_allocated_vehicles') or not problem.fully_allocated_vehicles:
        return True
    
    if not hasattr(problem, 'fully_allocated_matrix') or problem.fully_allocated_matrix is None:
        return True
    
    violations = 0
    for indiv_idx, indiv_packed in enumerate(population):
        indiv_bool = unpack_individual(indiv_packed, problem.n_var)
        indiv_matrix = indiv_bool.reshape(problem.n_vehicles, problem.n_timeslots)
        
        for i, v in enumerate(problem.fully_allocated_vehicles):
            if i < len(problem.fully_allocated_matrix):
                original = problem.fully_allocated_matrix[i]
                current = indiv_matrix[v]
                
                # Verificar se as alocações são iguais
                if not np.array_equal(original, current):
                    violations += 1
                    if print_msg:
                        print(f"VIOLAÇÃO: Veículo {v} teve suas alocações modificadas no indivíduo {indiv_idx}")
                        print(f"Original: {original.sum()} slots, Atual: {current.sum()} slots")
    
    if print_msg:
        if violations == 0:
            print("[OK] Todas as alocacoes fixas foram preservadas corretamente")
        else:
            print(f"[!!] Encontradas {violations} violacoes das alocacoes fixas")
    
    return violations == 0
