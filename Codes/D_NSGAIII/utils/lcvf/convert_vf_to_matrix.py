
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import time
import os

DECIMAL_DIGITS = 5

# Função auxiliar para converter resultado em matriz
def convert_vf_to_matrix(df_ev_result, df_en_result):
    """
    Converte o resultado do Valley Filling em matriz binária
    
    Args:
        df_ev_result: DataFrame de veículos com resultado
        df_en_result: DataFrame de energia com resultado
        
    Returns:
        Matriz binária com alocações (n_vehicles x n_timeslots)
    """
    n_vehicles = len(df_ev_result)
    n_timeslots = len(df_en_result)
    
    # Criar matriz binária
    matrix = np.zeros((n_vehicles, n_timeslots), dtype=bool)
    
    # Preencher matriz com alocações
    for i in range(n_vehicles):
        vehicle_intervals = df_ev_result['Intervalos_Usados'][i]
        for ts in vehicle_intervals:
            # Converter para índice baseado em 0
            slot_idx = ts - 1  # Se TS começa em 1
            if 0 <= slot_idx < n_timeslots:
                matrix[i, slot_idx] = True
    
    return matrix
