# run_pipeline_main.py
# -*- coding: utf-8 -*-

"""
Módulo de execução do pipeline (sem CLI e sem defaults).
Recebe as configurações da main via objeto Settings e executa:

1) Seleciona cenário EV (pasta/arquivo) e lê CSV (data_ev)
2) Seleciona cidade (pasta/arquivo) e lê CSV (data_en)
3) Calcula PEv por timeslot a partir de data_ev
4) Constrói diretório de resultados e salva a figura 01b

Observação:
- Este módulo NÃO faz parse de argumentos e NÃO define defaults.
- Toda configuração vem da main (ou de testes) via Settings.
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Union
import pandas as pd

from datetime import datetime

from utils.config.resolve_repo_root import resolve_repo_root
from utils.config.choose_scenario_evs import choose_scenario_dir, choose_scenario_file
from utils.config.choose_schema_pc import choose_city, choose_city_file
from utils.config.helpers import info, ok, warn
from utils.config.results_function_save import ensure_results_dir, build_instance_name, build_results_path
from utils.config.update_pev_ts import sum_energy_by_timeslot
from utils.config.save_figure_01b import plot_and_save_en
from utils.hybrid.const_hiperparameters import POP_SIZE, MAX_GEN, HYBRID_RATIO, INIT_MODE, MUTATION_RATE, REF_PARTITIONS

# =============================================================================
# ========================== OBJETO DE CONFIGURAÇÃO ===========================
# =============================================================================

@dataclass(frozen=True)
class Settings:
    """
    Pacote de configurações passado pela main.
    Deixe os defaults e o parse na main; aqui só tipamos os campos.
    """
    path_root: Union[str, Path]
    ev_dir: str
    pc_dir: str
    schema_dir_choice: int
    schema_file_choice: int
    scenario_dir_choice: int
    scenario_file_choice: int
    file_pattern: str
    decimal_digits: int
    subdir: str = "NSGAIII"   # opcional: para organizar os resultados por etapa


# =============================================================================
# ============================ FUNÇÃO PRINCIPAL ===============================
# =============================================================================

def run_pipeline(
    path_root: Union[str, Path],
    ev_dir: str,
    pc_dir: str,
    schema_dir_choice: int,
    schema_file_choice: int,
    scenario_dir_choice: int,
    scenario_file_choice: int,
    file_pattern: str,
    decimal_digits: int,
    init_mode: str = INIT_MODE,
    pop_size: int = POP_SIZE,
    max_gen: int = MAX_GEN,
) -> None:
    """
    Executa o fluxo completo de leitura, cálculo e geração de figura.
    """
    # Raiz do repositório ancorada no local do script (independe do CWD)
    repo_root = resolve_repo_root(path_root)

    # Bases absolutas
    base_ev_root = (repo_root / ev_dir).resolve()
    base_pc_root = (repo_root / pc_dir).resolve()

    # 1) Cidade (pasta e arquivo)
    city_name, city_path = choose_city(base_pc_root, schema_dir_choice)
    ok(f"Cidade selecionada: {city_name}")
    info(f"Pasta da cidade: {city_path}")

    selected_city_file = choose_city_file(city_path, schema_file_choice, pattern="*.csv")
    ok(f"Arquivo de cidade escolhido: {selected_city_file.name}")
    info(f"Caminho do arquivo cidade: {selected_city_file}")

    if not selected_city_file.exists():
        raise FileNotFoundError(f"Arquivo da cidade não encontrado: {selected_city_file}")

    data_en = pd.read_csv(selected_city_file).round(decimal_digits)

    # 2) Cenário EV (pasta e arquivo)
    scenario_name, scenario_path = choose_scenario_dir(base_ev_root, scenario_dir_choice)
    ok(f"Cenário selecionado: {scenario_name}")
    info(f"Pasta do cenário: {scenario_path}")

    selected_file_name, selected_file_path = choose_scenario_file(scenario_path, scenario_file_choice, pattern=file_pattern)
    ok(f"Arquivo EV escolhido: {selected_file_name}\n")
    info(f"Caminho do arquivo EV: {selected_file_path}")

    if not selected_file_path.exists():
        raise FileNotFoundError(f"Arquivo EV não encontrado: {selected_file_path}")

    data_ev = pd.read_csv(selected_file_path)

    # 3) Cálculo de PEv por timeslot
    info("Calculando soma de potência por timeslot (EVs)...")
    timeslot_sums = sum_energy_by_timeslot(data_ev, total_timeslots=144)  # 96 se 15-min; 144 se 10-min; ajuste conforme seu dataset

    # Verificação de tamanho (opcional; aqui assumimos data_en com 144 linhas correspondendo a 'TS')
    if len(timeslot_sums) != len(data_en):
        warn("Tamanho do vetor de PEv difere do número de linhas de data_en. Ajuste necessário se as granularidades forem diferentes.")
        # Em cenários reais, faça mapeamento/agg por TS aqui, se preciso.

    # Atualiza Pmax_Tuc com a carga máxima possível (Pconv + carga EV total),
    # necessário para que o LCVF use o Upper_Pc correto na busca binária.
    data_en['Pmax_Tuc'] = (data_en['Pconv'] + timeslot_sums).round(decimal_digits)

    # 4) Construir nomes/caminhos de saída
    inst_name = build_instance_name(selected_file_name, selected_city_file, with_extension=False)
    ok(f"Instância: {inst_name}")

    init_tag   = {'lcvf': 'lcv', 'random': 'rnd'}.get(init_mode, init_mode[:3])
    ratio_tag  = f"r{int(round(HYBRID_RATIO * 100))}"   # r40, r50, r60
    run_tag    = (
        f"{datetime.now().strftime('%Y%m%d-%H%M')}"
        f"_{init_tag}"
        f"_p{pop_size}"
        f"_g{max_gen}"
        f"_{ratio_tag}"
        f"_ref{REF_PARTITIONS}"
        f"_mut{str(MUTATION_RATE).replace('.', '')}"
    )
    # results_dir = build_results_path(repo_root, city_name, heuristic_alias, inst_name, subdir="NSGAIII")
    results_dir = build_results_path(repo_root, city_name, inst_name, subdir="NSGAIII", run_ts=run_tag)
    ensure_results_dir(results_dir)

    # 5) Plotar e salvar figura
    plot_and_save_en(
        data_en=data_en,
        vehicles_consumption=timeslot_sums,
        results_dir=results_dir,
        decimal_digits=decimal_digits,
        filename="Fig_01b_EN_All_EVs.png",
    )

    return data_en, data_ev, inst_name, results_dir


