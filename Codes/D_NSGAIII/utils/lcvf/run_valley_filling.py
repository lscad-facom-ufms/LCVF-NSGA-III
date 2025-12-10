import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import time
import os

DECIMAL_DIGITS = 5

# Declaração das funções do Valley Filling

from utils.lcvf.subalgorithm2 import subalgorithm2

def run_valley_filling(data_en, data_ev, results_dir, iterations):
    """
    Função principal para executar o algoritmo Valley Filling
    
    Args:
        data_en: DataFrame com dados de energia
        data_ev: DataFrame com dados dos veículos
        iterations: Número de iterações para busca de Pc
        
    Returns:
        Dicionário com resultados do Valley Filling
    """
    print("\nIniciando Valley Filling...")
    start_time = time.time()
    
    # Preparar dados
    df_en = data_en.copy()
    df_ev = data_ev.copy()
    
    # Adicionar colunas necessárias
    if 'Pconv_backup' not in df_en.columns:
        df_en['Pconv_backup'] = df_en['Pconv'].copy()
    
    if 'Energy' not in df_ev.columns and 'Power' in df_ev.columns and 'TSRemaining' in df_ev.columns:
        df_ev['Energy'] = df_ev['Power'] * df_ev['TSRemaining']
    
    if 'Intervalos_Usados' not in df_ev.columns:
        df_ev['Intervalos_Usados'] = [[] for _ in range(len(df_ev))]
    
    # Definir parâmetros iniciais
    Upper_Pc = max(df_en['Pmax_Tuc'])
    Lower_Pc = min(df_en['Pconv'])
    
    # Preparar tabela de resultados
    tabela_resultados = pd.DataFrame()
    tabela_resultados['Iteration'] = range(1, 16)
    tabela_resultados['ExecTime'] = np.nan
    tabela_resultados['Pc'] = np.nan
    tabela_resultados['UnallocatedLoad'] = np.nan
    
    # Executar subalgorithm2
    Flag, df_en_result, df_ev_result, tabela_resultados = subalgorithm2(
        df_en, 
        df_ev, 
        Upper_Pc, 
        Lower_Pc, 
        iterations, 
        tabela_resultados,
        results_dir
    )
    
    # Calcular tempo total
    elapsed_time = time.time() - start_time
    
    # Retornar resultados
    return {
        'df_en': df_en_result,
        'df_ev': df_ev_result,
        'Pc_final': (Upper_Pc + Lower_Pc) / 2,
        'tabela_resultados': tabela_resultados,
        'elapsed_time': elapsed_time,
        'flag': Flag
    }
