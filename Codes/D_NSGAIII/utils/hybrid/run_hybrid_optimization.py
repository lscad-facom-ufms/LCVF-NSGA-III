import numpy as np
import pandas as pd
import time
import os


from utils.hybrid.hybrid_valley_filling_nsga3 import hybrid_valley_filling_nsga3
from utils.nsga.non_dominated_sorting import non_dominated_sorting
from utils.nsga.visualize_nsga3_solutions_modified import visualize_nsga3_solutions_modified

from utils.hybrid.const_hiperparameters import (
    N_VF_ITERATIONS,
    POP_SIZE,
    MAX_GEN,
    CROSSOVER_RATE,
    MUTATION_RATE,
    REF_PARTITIONS,
    HYBRID_RATIO,
    VISUALIZE_INITIAL,
)


def run_hybrid_optimization(data_en, data_ev, inst_name, results_dir, output_dir='results'):
    """
    Função principal para executar o algoritmo híbrido e salvar resultados
    
    Args:
        data_en: DataFrame com dados de energia
        data_ev: DataFrame com dados dos veículos
        output_dir: Diretório para salvar resultados
        city: Nome da cidade
        scenario: Nome do cenário
    """
    print(f"\nIniciando otimização híbrida para {inst_name}\n")

    
    # Configurar parâmetros para o algoritmo híbrido
    params = {
        'n_vf_iterations': N_VF_ITERATIONS,     # Número de iterações para Valley Filling
        'pop_size': POP_SIZE,                   # Tamanho da população do NSGA-III
        'max_gen': MAX_GEN,                     # Número de gerações
        'crossover_rate': CROSSOVER_RATE,       # Taxa de crossover
        'mutation_rate': MUTATION_RATE,         # Taxa de mutação
        'ref_partitions': REF_PARTITIONS,       # Partições para direções de referência
        'hybrid_ratio': HYBRID_RATIO,           # Proporção de indivíduos baseados em Valley Filling
        'visualize_initial': VISUALIZE_INITIAL
    }

    # Executar algoritmo híbrido
    start_time = time.time()

    # Imprimir parâmetros
    print("Parâmetros do algoritmo híbrido:")
    for key, value in params.items():
        print(f"  {key}: {value}")

    # print(f'\nInstância: {inst_name}')

    population, F_values, G_values, pareto_front, problem = hybrid_valley_filling_nsga3(
        data_en, data_ev, inst_name, results_dir, **params,
    )
    
    total_time = time.time() - start_time
    print(f'total_time: {total_time} seconds\n')
        
    # Salvar frente de Pareto
    pareto_front_indices = non_dominated_sorting(population, F_values, G_values)[0]
    pareto_F = F_values[pareto_front_indices]
    
    pareto_df = pd.DataFrame(pareto_F, columns=[f'f{i+1}' for i in range(3)])
    
    # Salvar melhores soluções para cada objetivo
    best_solutions = []
    for i in range(3):
        best_idx = np.argmin(F_values[:, i])
        best_solutions.append({
            'objective': i+1,
            'F_values': F_values[best_idx].tolist(),
            'idx': best_idx
        })
        
    best_df = pd.DataFrame(best_solutions)
    
    # Salvar estatísticas
    stats = {
        'n_vf_iterations': params['n_vf_iterations'],
        'pop_size': params['pop_size'],
        'max_gen': params['max_gen'],
        'hybrid_ratio': params['hybrid_ratio'],
        'total_time_seconds': total_time,
        'pareto_front_size': len(pareto_front_indices),
        'best_f1': np.min(F_values[:, 0]),
        'best_f2': np.min(F_values[:, 1]),
        'best_f3': np.min(F_values[:, 2])
    }
    

    
    # # Criar diretório de saída
    # os.makedirs(output_dir, exist_ok=True)
    # os.makedirs(f"{output_dir}/img", exist_ok=True)
    os.makedirs(results_dir, exist_ok=True)
    os.makedirs(f"{results_dir}/figures", exist_ok=True)
    
    # # Salvar resultados
    # result_prefix = f"{output_dir}/{time.time()}_{CITY}_{SCENARIO}_hybrid"
    result_prefix = f"{results_dir}/{time.time()}_hybrid"

    stats_df = pd.DataFrame([stats])
    stats_df.to_csv(f"{result_prefix}_stats.csv", index=False)
    
    # Gerar visualizações das soluções NSGA-III
    print("\n8. Gerando visualizações das soluções NSGA-III...")
    
    visualize_nsga3_solutions_modified(population, F_values, problem, data_en, results_dir)

    print("\n8.1 Verificando atendimento da demanda energética...")
    best_f1_idx = np.argmin(F_values[:, 0])  # Índice da solução com menor pico
    
    print(f"\nOtimização concluída em {total_time:.2f} segundos")
    print(f"Resultados salvos em {output_dir}")
    
    return {
        'population': population,
        'F_values': F_values,
        'G_values': G_values,
        'pareto_front': pareto_front,
        'stats': stats
    }