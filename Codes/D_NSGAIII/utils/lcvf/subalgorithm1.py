import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import time
import os


DECIMAL_DIGITS = 5


from utils.lcvf.graph_vf import grafico_VF


def subalgorithm1(df_en, df_ev, Pc, Pc_counter, tabela_resultados, results_dir):

    """
    Implementa o algoritmo Valley Filling principal
    
    Args:
        df_en: DataFrame com dados de energia
        df_ev: DataFrame com dados dos veículos
        Pc: Valor de Pc atual
        Pc_counter: Contador de iterações Pc
        tabela_resultados: Tabela para armazenar resultados
        
    Returns:
        Flag: Indicador de sucesso (1) ou não (0)
        df_en: DataFrame de energia atualizado
        df_ev: DataFrame de veículos atualizado
        tabela_resultados: Tabela de resultados atualizada
    """

    


    Start_time = time.time()

    lista_H = []
    df_en['Psup'] = 0.0
    df_en['Pdem'] = 0.0
    df_en['IndexTS'] = 0.0
    df_en['PHacc'] = 0.0

    df_en_backup = pd.DataFrame()

    len_df_en = len(df_en.TS)
    len_df_n = len(df_ev.N)
    
    df_ev_bkp = df_ev.copy()
    df_en_bkp = df_en.copy()
    
    iteration = 1




    while (len_df_en > 0):

        if iteration == 1:
            print(f'--- Iteration {iteration} ---')
        elif (iteration % 10 == 0):
            print(f'--- Iteration {iteration} ---')
        elif (iteration > 140):
            print(f'--- Iteration {iteration} ---')

        iteration = iteration + 1

        df_en['Psup'] = 0.0
        df_en['Pdem'] = 0.0
        df_en['IndexTS'] = 0.0
        df_ev['IndexEV'] = 0.0
        
        # Calcular Psup
        df_en['Psup'] = (Pc - df_en['Pconv']).astype(float).round(DECIMAL_DIGITS)
        
        # Calcular Pdem
        def calculate_Pdem(row):
            return df_ev[(df_ev['Start2'] <= row['TS']) &
                        (row['TS'] <= df_ev['End2']) &
                        (df_ev['Energy'] > 0)]['Power'].sum()
        
        df_en['Pdem'] = df_en.apply(calculate_Pdem, axis=1).round(DECIMAL_DIGITS)
        
        # Calcular IndexTS
        df_en['IndexTS'] = (df_en['Psup'] / df_en['Pdem']).round(DECIMAL_DIGITS)
        
        # Encontrar H (slot com maior IndexTS)
        H = np.argmax(df_en.IndexTS)
        lista_H.append(df_en.TS[H])
                   
        # Alocar cargas para os veículos
        for n in range(len_df_n):
            if ((df_en.at[H, 'TS'] >= df_ev.at[n, 'Start2']) and
                    (df_en.at[H, 'TS'] <= df_ev.at[n, 'End2']) and
                    (df_ev.at[n, 'Energy'] > 0) and
                    (df_ev.at[n, 'TSRemaining'] > 0) and
                    (df_en.Psup[H] - df_ev.Power[n] > 0) and
                    (not (df_en.at[H, 'TS'] in df_ev.at[n, 'Intervalos_Usados']))):

                df_ev.at[n, 'Intervalos_Usados'] = df_ev.at[n, 'Intervalos_Usados'] + [df_en.at[H, 'TS']]
                df_ev.at[n, 'Intervalos_Usados'] = sorted(df_ev.at[n, 'Intervalos_Usados'])

                df_en.loc[H, 'PHacc'] += df_ev['Power'][n].copy()
                df_en.loc[H, 'Psup'] = df_en.loc[H, 'Psup'] - df_ev['Power'][n]

                df_ev.loc[n, 'Energy'] -= df_ev.loc[n, 'Power']
                df_ev.loc[n, 'TSRemaining'] -= 1
        
        # Preparar para próxima iteração
        df_ev = df_ev.sort_values(by='Start2', ascending=False)
        df_ev = df_ev.reset_index(drop=True)

        line_removed = df_en.iloc[H]
        df_en_backup = pd.concat([df_en_backup, line_removed.to_frame().T], ignore_index=True)
        df_en = df_en.drop(H).reset_index(drop=True)
        len_df_en -= 1
    
    # Finalizar o algoritmo
    df_en = df_en_backup.copy()

    # Ajustar as energias muito pequenas para zero
    tolerance = 1e-5
    df_ev.loc[df_ev['Energy'] < tolerance, 'Energy'] = 0
    sum_energy = df_ev['Energy'].sum()

    # print(f'\n\nIMPRESSÂO DO GRÁFICO....\n\n')
    # Gerar gráfico
    grafico_VF(df_en, Pc, Pc_counter, sum_energy, results_dir)

    # Verificar se a soma está dentro da tolerância zero
    if abs(sum_energy) < tolerance:
        Flag = 1
        df_ev = df_ev_bkp.copy()
        df_en = df_en_bkp.copy()
    else:
        Flag = 0
        df_en['Pconv'] += df_en['PHacc']

    # Atualizar tabela de resultados
    tabela_resultados.at[Pc_counter-1, 'ExecTime'] = round((time.time() - Start_time), 2)
    tabela_resultados.at[Pc_counter-1, 'Pc'] = round(Pc, 2)
    tabela_resultados.at[Pc_counter-1, 'UnallocatedLoad'] = round(sum_energy, 2)

    return Flag, df_en, df_ev, tabela_resultados