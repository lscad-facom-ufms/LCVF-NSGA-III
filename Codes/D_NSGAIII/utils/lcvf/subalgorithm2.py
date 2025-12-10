import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import time
import os

DECIMAL_DIGITS = 5

from utils.lcvf.subalgorithm1 import subalgorithm1


def subalgorithm2(df_en, df_ev, Upper_Pc, Lower_Pc, qtd_while, tabela_resultados, results_dir):
    """
    Implementa o algoritmo de busca binária para encontrar o valor de Pc
    
    Args:
        df_en: DataFrame com dados de energia
        df_ev: DataFrame com dados dos veículos
        Upper_Pc: Limite superior para Pc
        Lower_Pc: Limite inferior para Pc
        qtd_while: Número de iterações
        tabela_resultados: Tabela para armazenar resultados
        
    Returns:
        Flag: Indicador de sucesso da última execução
        df_en: DataFrame de energia atualizado
        df_ev: DataFrame de veículos atualizado
        tabela_resultados: Tabela de resultados atualizada
    """
    Pc_counter = 1
    
    for j in range(qtd_while):
        print(f'CALCULATION OF {Pc_counter}th PC...')
        
        # Calcular novo Pc (método da bisseção)
        Pc = (Upper_Pc + Lower_Pc)/2
        
        # Invocar subalgorithm1
        (Flag, 
         df_en, 
         df_ev, 
         tabela_resultados) = subalgorithm1(df_en,
                                            df_ev,
                                            Pc, 
                                            Pc_counter, 
                                            tabela_resultados,
                                            results_dir)
        
        # Atualizar limites com base no resultado
        if (Flag == 1):
            Upper_Pc = Pc
        else:
            Lower_Pc = Pc
            
        Pc_counter = Pc_counter + 1
    
    return Flag, df_en, df_ev, tabela_resultados