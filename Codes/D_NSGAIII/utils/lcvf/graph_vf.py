import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import time
import os

def grafico_VF(df_en_backup, Pc, Pc_counter, remaining_charge, results_dir):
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
    # os.makedirs(f'results/img/{CITY}_{SCENARIO}', exist_ok=True)
    # plt.savefig(f'results/img/{CITY}_{SCENARIO}/Fig_{str(Pc_counter)}_VF_exec.png', dpi=360, bbox_inches='tight')

    print('Saving VF figure in results directory...')
    print(f'{results_dir}/figures/Fig_{str(Pc_counter)}_VF_exec.png')
    
    os.makedirs(f'{results_dir}/figures/', exist_ok=True)
    plt.savefig(f'{results_dir}/figures/Fig_{str(Pc_counter)}_VF_exec.png', dpi=360, bbox_inches='tight')