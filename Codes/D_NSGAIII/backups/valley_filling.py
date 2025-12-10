import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import time
import os

decimal_digits = 5

# Declaração das funções do Valley Filling

from constants import (
    CITY,
    SCENARIO,
)

def grafico_VF(df_en_backup, Pc, Pc_counter, remaining_charge):
    """
    Gera gráfico para visualização do resultado do algoritmo Valley Filling
    
    Args:
        df_en_backup: DataFrame com dados de energia
        Pc: Valor de Pc atual
        Pc_counter: Contador de iterações Pc
        remaining_charge: Carga não alocada restante
    """
    df_en_backup = df_en_backup.sort_values(by='TS', ascending=True)
    df_en_backup = df_en_backup.reset_index(drop=True)
    
    # Remaining Charge in the Title
    title_text = f'3rd Technique/scenario: Interaction #{Pc_counter} - Unallocated EV Loads: {remaining_charge}'
    
    # Example Data
    categories = list(df_en_backup['TS'])
    values1 = df_en_backup['Pconv']
    values2 = df_en_backup['PHacc']
    values_orig = df_en_backup['Pconv_backup']
    y_pos = np.arange(1, len(df_en_backup['TS'])+1)
    
    # Create the figure and axis (ax) object
    fig, ax = plt.subplots(figsize=(20, 8))
    
    # Configure the main grid
    ax.grid(color='#95a5a6', linestyle='--', linewidth=0.5, axis='y', alpha=0.7)
    
    # Configure the smaller grid
    ax.yaxis.grid(which='minor', color='#d3d3d3', linestyle='--', linewidth=0.2)
    
    # Set the y-axis to show the smaller grid
    ax.yaxis.set_minor_locator(plt.MultipleLocator(1000))
    
    # Set the desired interval for labels on the y-axis
    y_ticks_interval = 6000
    
    # Set the labels on the y-axis with a fixed interval of 5 thousand units
    y_ticks = np.arange(min(values_orig) * 0.9, max(values1 + values2) * 1.1, y_ticks_interval)
    ax.set_yticks(y_ticks)
    
    # Add formatted labels in thousands
    ax.set_yticklabels([f'{int(y/1000)}k' for y in y_ticks])
    
    # Create the stacked bar chart
    ax.bar(categories, values1, color='green', label='Conventional Load')
    ax.bar(categories, values2, bottom=values1, color='red', label='EVs Charging Loads')
    ax.bar(categories, values_orig, color='blue', label='EVs Charging Loads')
    
    maxConv = max(values1)
    maxTotal = max(values1 + values2)
    minConv = min(values_orig)
    
    # Plot the horizontal lines with the defined values
    ax.axhline(maxConv, color='blue', linestyle='--', label=f'Max Conv: {maxConv:.3f} kW')
    ax.axhline(minConv, color='black', linestyle='solid', label=f'Min Conv: {minConv:.3f} kW')
    ax.axhline(Pc, color='green', linestyle='solid', label=f'Pc: {Pc:.3f} kW')
    
    # Rotate the labels on the X-axis
    ax.set_xticks(y_pos)
    ax.set_xticklabels(categories, rotation=90)
    
    # Configure legend and labels
    ax.legend()
    ax.set_xlabel('Time of Day')
    ax.set_ylabel('Power')
    
    # Configure the legend and set the position
    ax.legend(loc='upper left', bbox_to_anchor=(0, 0.815))
    
    # Add the title with the remaining_charge value
    plt.title(title_text, fontsize=16)
    
    # Remove white margins on the sides of the plot
    plt.xlim(0, len(categories) + 2)
    plt.ylim(minConv * 0.9, maxTotal * 1.1)
    plt.tight_layout()
    
    # Salvar gráfico
    os.makedirs(f'results/img/{CITY}_{SCENARIO}', exist_ok=True)
    plt.savefig(f'results/img/{CITY}_{SCENARIO}/Fig_{str(Pc_counter)}_VF_exec.png', dpi=360, bbox_inches='tight')

def subalgorithm1(df_en, df_ev, Pc, Pc_counter, tabela_resultados):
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
        iteration = iteration + 1

        df_en['Psup'] = 0.0
        df_en['Pdem'] = 0.0
        df_en['IndexTS'] = 0.0
        df_ev['IndexEV'] = 0.0
        
        # Calcular Psup
        df_en['Psup'] = (Pc - df_en['Pconv']).astype(float).round(decimal_digits)
        
        # Calcular Pdem
        def calculate_Pdem(row):
            return df_ev[(df_ev['Start2'] <= row['TS']) &
                        (row['TS'] <= df_ev['End2']) &
                        (df_ev['Energy'] > 0)]['Power'].sum()
        
        df_en['Pdem'] = df_en.apply(calculate_Pdem, axis=1).round(decimal_digits)
        
        # Calcular IndexTS
        df_en['IndexTS'] = (df_en['Psup'] / df_en['Pdem']).round(decimal_digits)
        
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

    # Gerar gráfico
    grafico_VF(df_en, Pc, Pc_counter, sum_energy)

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

def subalgorithm2(df_en, df_ev, Upper_Pc, Lower_Pc, qtd_while, tabela_resultados):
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
        Flag, df_en, df_ev, tabela_resultados = subalgorithm1(df_en, df_ev, Pc, Pc_counter, tabela_resultados)
        
        # Atualizar limites com base no resultado
        if (Flag == 1):
            Upper_Pc = Pc
        else:
            Lower_Pc = Pc
            
        Pc_counter = Pc_counter + 1
    
    return Flag, df_en, df_ev, tabela_resultados

def run_valley_filling(data_en, data_ev, iterations=4):
    """
    Função principal para executar o algoritmo Valley Filling
    
    Args:
        data_en: DataFrame com dados de energia
        data_ev: DataFrame com dados dos veículos
        iterations: Número de iterações para busca de Pc
        
    Returns:
        Dicionário com resultados do Valley Filling
    """
    print("Iniciando Valley Filling...")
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
        df_en, df_ev, Upper_Pc, Lower_Pc, iterations, tabela_resultados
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
