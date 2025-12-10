
import numpy as np
import matplotlib.pyplot as plt
import os
import time

from utils.nsga.packets import unpack_individual


def visualize_nsga3_solution_modified(solution_packed, problem, df_en, results_dir, solution_id, objectives=None):
    """
    Visualiza uma solução do NSGA-III destacando veículos já alocados vs. remanescentes
    
    Args:
        solution_packed: Solução em formato empacotado
        problem: Instância de EVChargingProblemModified
        df_en: DataFrame com dados de energia
        solution_id: Identificador da solução
        objectives: Valores dos objetivos
    """
    
    # Criar diretório para imagens

    # TODO: VERIFICAR NECESSIDADE DE POR O NOME DO ARQUIVO!
    os.makedirs(f'{results_dir}/figures', exist_ok=True)
    
    # Desempacotar a solução
    n_var = problem.n_var
    solution_bool = unpack_individual(solution_packed, n_var)
    solution_matrix = solution_bool.reshape(problem.n_vehicles, problem.n_timeslots)
    
    # Separar consumo dos veículos já alocados vs. remanescentes
    fixed_consumption = np.zeros(problem.n_timeslots)
    partial_fixed_consumption = np.zeros(problem.n_timeslots)
    dynamic_consumption = np.zeros(problem.n_timeslots)
    
    # Calcular consumo dos veículos já alocados (fixo)
    if hasattr(problem, 'fully_allocated_vehicles') and problem.fully_allocated_vehicles:
        for v in problem.fully_allocated_vehicles:
            fixed_consumption += solution_matrix[v] * problem.vehicles[v]['Power']

    # Calcular consumo dos veículos parcialmente alocados (fixo)
    if hasattr(problem, 'partial_allocated_vehicles') and problem.partial_allocated_vehicles:
        i = 0
        for v in problem.partial_allocated_vehicles:
            partial_fixed_consumption += problem.partially_allocated_matrix[i] * problem.vehicles[v]['Power']
            i += 1
    
    # Calcular consumo dos veículos remanescentes (dinâmico)
    if hasattr(problem, 'remaining_vehicles') and problem.remaining_vehicles:
        for v in problem.remaining_vehicles:
            dynamic_consumption += solution_matrix[v] * problem.vehicles[v]['Power']
    
    # Recuperar consumo convencional
    conventional_load = df_en['Pconv']
    
    # Calcular carga total
    total_load = conventional_load + fixed_consumption + partial_fixed_consumption + dynamic_consumption
    
    # Preparar dados para o gráfico
    categories = list(range(1, problem.n_timeslots + 1))
    y_pos = np.arange(1, problem.n_timeslots + 1)
    
    # Criar figura
    fig, ax = plt.subplots(figsize=(20, 8))
    
    # Configurar grade
    ax.grid(color='#95a5a6', linestyle='--', linewidth=0.5, axis='y', alpha=0.7)
    ax.yaxis.grid(which='minor', color='#d3d3d3', linestyle='--', linewidth=0.2)
    ax.yaxis.set_minor_locator(plt.MultipleLocator(1000))
    
    # Configurar eixo Y
    y_min = min(conventional_load) * 0.9
    y_max = max(total_load) * 1.1


    # Set the desired interval for labels on the y-axis
    y_ticks_interval = 6000

    # Set the labels on the y-axis with a fixed interval of 5 thousand units
    y_ticks = np.arange(y_min, y_max, y_ticks_interval)
    ax.set_yticks(y_ticks)

    # Add formatted labels in thousands
    ax.set_yticklabels([f'{int(y/1000)}k' for y in y_ticks])
    
    # Create stacked bar chart
    ax.bar(categories, conventional_load, color='blue', label='Conventional load')

    # Highlight previously allocated vs remaining vehicles
    if np.any(fixed_consumption):
        ax.bar(
            categories,
            fixed_consumption,
            bottom=conventional_load,
            color='green',
            label='Fully allocated EVs (LCVF)'
        )

    if np.any(partial_fixed_consumption):
        ax.bar(
            categories,
            partial_fixed_consumption,
            bottom=conventional_load + fixed_consumption,
            color='pink',
            label='Partially allocated EVs (LCVF)'
        )

    if np.any(dynamic_consumption):
        ax.bar(
            categories,
            dynamic_consumption,
            bottom=conventional_load + fixed_consumption + partial_fixed_consumption,
            color='red',
            label='Remaining EVs (NSGA-III)'
        )

    
    # Estatísticas importantes
    maxConv = max(conventional_load)
    minConv = min(conventional_load)
    
    # Adicionar linhas horizontais
    ax.axhline(maxConv, color='blue', linestyle='--', label=f'Max Conv: {maxConv:.3f} kW')
    ax.axhline(minConv, color='black', linestyle='solid', label=f'Min Conv: {minConv:.3f} kW')
    
    # ---------- MELHORIAS NO EIXO X ----------

    # Número máximo de rótulos visíveis (ajuste conforme necessário)
    max_labels = 24
    step = max(1, len(categories) // max_labels)
    # categories é uma lista com valores começando em 1. Usar os próprios valores
    # como posições de tick (em vez de indexá-los novamente) evita deslocamento.
    xticks_pos = np.array(categories)[::step]
    xticks_labels = [str(x) for x in xticks_pos]

    # Configurar eixo X
    ax.set_xticks(xticks_pos)
    ax.set_xticklabels(xticks_labels, rotation=45, ha='right', fontsize=18)
    

    # -----------------------------------------
    # Configure legend and labels
    ax.legend()
    ax.set_xlabel('Time Interval', fontsize=20)
    ax.set_ylabel('Power (kW)', fontsize=20)
    ax.legend(loc='upper left', bbox_to_anchor=(0, 0.815), fontsize=18)
    ax.tick_params(axis='both', labelsize=20)


    
    # Calcular estatísticas de alocação
    total_veh = problem.n_vehicles
    fixed_veh = len(problem.fully_allocated_vehicles) if hasattr(problem, 'fully_allocated_vehicles') else 0
    dynamic_veh = len(problem.remaining_vehicles) if hasattr(problem, 'remaining_vehicles') else 0
    
    # Verificar se todos os veículos foram atendidos
    all_vehicles_served = True
    unmet_vehicles = 0
    
    # Verificar alocações para veículos remanescentes
    if hasattr(problem, 'remaining_vehicles') and problem.remaining_vehicles:
        for v in problem.remaining_vehicles:
            # Calcular energia alocada para este veículo
            allocated_slots = np.sum(solution_matrix[v])
            required_slots = problem.vehicles[v]['TSRemaining']
            
            if allocated_slots < required_slots:
                all_vehicles_served = False
                unmet_vehicles += 1
    
    # Service status
    if all_vehicles_served:
        service_status = "✓ All vehicles served"
    else:
        service_status = f"✗ {unmet_vehicles} vehicle(s) not fully served"
    
    # Título com objetivos, informações sobre veículos e status de atendimento
    if objectives is not None:
        title_text = (f'NSGA-III Solution {solution_id} - {service_status}\n'
                    f'f1 (peak): {objectives[0]:.2f}, f2 (variance): {objectives[1]:.2f}, '
                    f'f3 (valley): {objectives[2]:.2f}\n'
                    f'Pre-allocated vehicles: {fixed_veh}/{total_veh} ({fixed_veh/total_veh*100:.1f}%), '
                    f'Remaining vehicles: {dynamic_veh}/{total_veh} ({dynamic_veh/total_veh*100:.1f}%)')
    else:
        title_text = (f'NSGA-III Solution {solution_id} - {service_status}\n'
                    f'Pre-allocated vehicles: {fixed_veh}/{total_veh} ({fixed_veh/total_veh*100:.1f}%), '
                    f'Remaining vehicles: {dynamic_veh}/{total_veh} ({dynamic_veh/total_veh*100:.1f}%)')

    
    plt.title(title_text, fontsize=18)
    
    # Ajustes finais
    # Para gráficos de barras com categorias inteiras 1..n, usar 0.5..n+0.5
    # garante que a primeira/última barra fiquem totalmente visíveis.
    plt.xlim(0.5, len(categories) + 0.5)
    plt.ylim(y_min, y_max)
    plt.tight_layout()
    
    # Salvar e fechar
    plt.savefig(f'{results_dir}/figures/{time.time()}_NSGA3_solution_{solution_id}.png', dpi=360, bbox_inches='tight')
    plt.close()