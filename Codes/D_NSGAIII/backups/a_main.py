#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
main.py — Execução consolidada (ex-notebook) do pipeline:
1) Seleciona cenário EV (pasta e arquivo) e lê CSV (data_ev)
2) Seleciona cidade (pasta e arquivo) e lê CSV (data_en)
3) Calcula soma de potência por timeslot para EVs (PEv)
4) Atualiza dataframe de energia da cidade com PEv e Pmax_Tuc
5) Constrói caminho de resultados e salva figura (gráfico stacked + linhas de pico/vale)

Como executar (exemplos):
    # Usando as escolhas padrão definidas no bloco CONFIG PADRÃO
    python main.py

    # Sobrescrevendo escolhas via CLI (não interativo):
    python main.py --scenario-dir 1 --scenario-file 3 --city 1 --city-file 5

    # Usando menus interativos (passe 0 para perguntar):
    python main.py --scenario-dir 0 --scenario-file 0 --city 0 --city-file 0

Requisitos:
    - Python 3.10+
    - pandas, numpy, matplotlib

Estrutura de diretórios esperada (exemplo):
    <repo_root>/
      Datasets/
        ProcessedData/
          Vehicles/
            Boulder/
              evp_bld_s1_baseline.csv
              ...
          Cities/
            CampoGrande/
              pc_cgr_20220611_baseline.csv
              ...
      Results/ (será criada se não existir)
"""

# ===== Stdlib =====
import argparse
import sys
from pathlib import Path, PurePath
from typing import Union, Tuple, Dict

# ===== Third-party =====
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
import re

# (Opcional) Se você tiver um constants.py, o import abaixo é seguro
try:
    from constants import (
        CITY,
        CITY_EV,
        SCENARIO,
        DAY,
    )
except Exception:
    # Não é obrigatório existir; seguimos sem usar.
    CITY = CITY_EV = SCENARIO = DAY = None


# =============================================================================
# ========================== CONFIG PADRÃO (EDITÁVEL) =========================
# =============================================================================

# Escolhas padrão (modo NÃO interativo). Use 0 para abrir menus interativos.
SCENARIO_DIR_CHOICE_DEFAULT  = 0   # 1 - Boulder | 2 - PaloAlto | 0 para perguntar
SCENARIOFILE_CHOICE_DEFAULT  = 0   # 1..N escolhe direto | 0 para perguntar

CITY_DIR_CHOICE_DEFAULT      = 0   # 1 - CampoGrande | 2 - Tetuan | 0 para perguntar
CITYFILE_CHOICE_DEFAULT      = 0   # 1..N escolhe direto | 0 para perguntar

ITERATION_COUNT_DEFAULT = 15       # Mantido para compatibilidade (não utilizado neste trecho)
DECIMAL_DIGITS_DEFAULT  = 5

# =============================================================================
# =============================== VARIÁVEIS ===================================
# =============================================================================

# Caminho relativo para “subir” da pasta atual até a raiz do projeto.
# (Será resolvido a partir do local do script, não do CWD.)
PATH_ROOT_DEFAULT = './../../'

# Pastas base relativas à raiz
POWER_CONSUMPTION_DIR = 'Datasets/ProcessedData/Cities/'
EV_CHARGING_DIR       = 'Datasets/ProcessedData/Vehicles/'

FILE_PATTERN_DEFAULT    = "*.csv"   # filtro ao listar arquivos (ex.: "evp_*.csv")
# HEURISTIC_ALIAS_DEFAULT = "CVF"     # nome da heurística (para salvar resultados)

# Mapa de diretórios de cenário (EVs)
SCENARIO_DIRS: Dict[int, str] = {
    1: "Boulder",
    2: "PaloAlto",
    # 3: "OutraCidade",
}

# Mapa de cidades (carga convencional)
CITIES: Dict[int, str] = {1: "CampoGrande", 2: "Tetuan"}


# =============================================================================
# ============================ AJUSTE DE CAMINHOS =============================
# =============================================================================

_HERE = Path(__file__).resolve()  # ex.: .../power-charging-ves/Codes/D_NSGAIII/main.py

def resolve_repo_root(path_root: str | Path) -> Path:
    """
    Resolve a raiz do projeto de forma robusta:
    1) Se path_root for absoluto, usa direto;
    2) Tenta encontrar a pasta 'power-charging-ves' subindo a partir do script;
    3) Fallback: usa path_root relativo ao diretório do script.
    """
    p = Path(path_root)
    if p.is_absolute():
        return p

    # Tenta detectar automaticamente a pasta do repositório pelo nome
    for q in (_HERE, *_HERE.parents):
        if q.name == "power-charging-ves":
            return q

    # Fallback: resolve path_root relativo ao script (não ao CWD)
    return (_HERE.parent / p).resolve()


# =============================================================================
# ================================ HELPERS ====================================
# =============================================================================

def info(msg: str) -> None:
    print(f"[info] {msg}")

def ok(msg: str) -> None:
    print(f"[ok]   {msg}")

def warn(msg: str) -> None:
    print(f"[warn] {msg}")

def err(msg: str) -> None:
    print(f"[erro] {msg}", file=sys.stderr)


# =============================================================================
# ===================== SELEÇÃO DE CENÁRIO (EVs) ==============================
# =============================================================================

def choose_scenario_dir(base_ev_root: Path, scenario_choice: int) -> Tuple[str, Path]:
    """
    Retorna (scenario_name, scenario_path).
    Se scenario_choice == 0: abre menu interativo.
    Caso contrário: usa o valor 1..N diretamente.
    """
    def resolve(idx: int) -> Tuple[str, Path]:
        name = SCENARIO_DIRS[idx]
        path = (base_ev_root / name).resolve()
        if not path.exists() or not path.is_dir():
            raise FileNotFoundError(f"Pasta do cenário não existe: {path}")
        return name, path

    if scenario_choice in SCENARIO_DIRS:
        return resolve(scenario_choice)

    # Interativo
    print("\n=== Selecione o CENÁRIO (pasta) ===")
    for k in sorted(SCENARIO_DIRS):
        name = SCENARIO_DIRS[k]
        print(f"{k}. {name}  -> {(base_ev_root / name).resolve()}")
    print("")
    while True:
        try:
            choice = int(input(f"Escolha uma opção [{min(SCENARIO_DIRS)}-{max(SCENARIO_DIRS)}]: ").strip())
            if choice not in SCENARIO_DIRS:
                raise ValueError
            return resolve(choice)
        except ValueError:
            print("Entrada inválida! Tente novamente.\n")


def choose_scenario_file(scenario_path: Path, file_choice: int | None, pattern: str = "*.csv") -> Tuple[str, Path]:
    """
    Lista os arquivos na pasta do cenário e retorna (selected_file_name, selected_file_path).
    - file_choice: 1..N pula a interação; 0/None pergunta.
    """
    files = sorted(scenario_path.glob(pattern))
    if not files:
        raise FileNotFoundError(f"Nenhum arquivo '{pattern}' encontrado em: {scenario_path}")

    def resolve(idx: int) -> Tuple[str, Path]:
        if not (1 <= idx <= len(files)):
            raise ValueError(f"Opção inválida: {idx}. Use 1–{len(files)}.")
        p = files[idx - 1].resolve()
        return p.name, p

    if file_choice:  # não interativo
        return resolve(int(file_choice))

    # Interativo
    print("\n=== Selecione o arquivo do cenário ===")
    name_width = max(len(p.name) for p in files)
    for i, p in enumerate(files, start=1):
        print(f"{i:>2}. {p.name:<{name_width}}")
    print("")
    while True:
        try:
            idx = int(input(f"Escolha uma opção [1-{len(files)}]: ").strip())
            return resolve(idx)
        except ValueError:
            print("Entrada inválida! Tente novamente.\n")


# =============================================================================
# ===================== SELEÇÃO DE CIDADE (PConv) =============================
# =============================================================================

def choose_city(base_dir: Path, city_choice: int) -> Tuple[str, Path]:
    """
    Retorna (city_name, city_path).
    Se city_choice == 0: abre menu interativo.
    Caso contrário: usa 1..N diretamente.
    """
    def resolve(choice: int) -> Tuple[str, Path]:
        name = CITIES[choice]
        return name, (base_dir / name).resolve()

    if city_choice in CITIES:  # não interativo
        return resolve(city_choice)

    # Interativo
    print("\n=== Selecione a cidade (pasta) ===")
    for k in sorted(CITIES):
        print(f"{k}. {CITIES[k]}  -> {(base_dir / CITIES[k]).resolve()}")
    print("")
    while True:
        try:
            choice = int(input(f"Escolha uma opção [{min(CITIES)}-{max(CITIES)}]: ").strip())
            if choice not in CITIES:
                raise ValueError
            return resolve(choice)
        except ValueError:
            print("Entrada inválida! Tente novamente.\n")


def choose_city_file(city_path: Path, file_choice: int | None, pattern: str = "*.csv") -> Path:
    """
    Lista os arquivos da cidade e retorna o Path do arquivo selecionado.
    - file_choice: 1..N pula a interação; 0/None pergunta.
    """
    files = sorted(city_path.glob(pattern))
    if not files:
        raise FileNotFoundError(f"Nenhum arquivo '{pattern}' encontrado em: {city_path}")

    def resolve(idx: int) -> Path:
        if not (1 <= idx <= len(files)):
            raise ValueError(f"Opção inválida: {idx}. Use 1–{len(files)}.")
        return files[idx - 1].resolve()

    if file_choice:  # não interativo
        return resolve(int(file_choice))

    # Interativo
    print("\n=== Selecione o arquivo da cidade ===")
    name_width = max(len(p.name) for p in files)
    for i, p in enumerate(files, start=1):
        print(f"{i:>2}. {p.name:<{name_width}}  -> {p.resolve()}")
    print("")
    while True:
        try:
            idx = int(input(f"Escolha uma opção [1-{len(files)}]: ").strip())
            return resolve(idx)
        except ValueError:
            print("Entrada inválida! Tente novamente.\n")


# =============================================================================
# ================== EXTRAÇÃO DE TOKENS E CONSTRUÇÃO DE NOMES =================
# =============================================================================

SCENARIO_RE = re.compile(r'^evp_bld_(s\d+|minimum|reduced)(?:_|$)', re.IGNORECASE)

def _stem_lower(path_or_name: Union[str, Path]) -> str:
    """Normaliza a entrada devolvendo apenas o nome SEM extensão e em minúsculas."""
    return PurePath(path_or_name).stem.lower()

def extrair_token_scenario(path_ou_nome: Union[str, Path]) -> str:
    """
    A partir de nomes como 'evp_bld_s1_baseline.csv', captura 'bld_s1'.
    Aceita padrões: sN | minimum | reduced logo após 'evp_bld_'.
    """
    name = _stem_lower(path_ou_nome)
    m = SCENARIO_RE.match(name)
    if not m:
        raise ValueError(f"Formato inesperado (cenário): {name}")
    return f"bld_{m.group(1)}"

def extrair_power_consumption_schema(selected_city_file: Union[str, Path]) -> str:
    """
    De nomes como 'pc_cgr_20220611_baseline.csv' devolve 'cgr_20220611_baseline'.
    """
    p = PurePath(selected_city_file)
    fname = p.name
    if not (fname.lower().startswith("pc_") and p.suffix.lower() == ".csv"):
        raise ValueError(f"Formato inesperado (cidade): {fname}")
    return p.stem[3:]

def build_instance_name(
    selected_file: Union[str, Path],
    selected_city_file: Union[str, Path],
    prefix: str = "inst_",
    with_extension: bool = False,
) -> str:
    """
    Constrói o nome da instância a partir do cenário e do schema da cidade.
    Ex.: 'inst_bld_s1_cgr_20220611_baseline'
    """
    token = extrair_token_scenario(selected_file)
    schema = extrair_power_consumption_schema(selected_city_file)
    base = f"{prefix}{token}_{schema}"
    return f"{base}.csv" if with_extension else base

def build_results_path(
    path_root: Union[str, Path],
    city_name: str,
    # heuristic_alias: str,
    inst_name: str,
    subdir: str = "NSGAIII",
) -> Path:
    """
    Constrói: <path_root>/Results/<city_name>/<subdir>/<heuristic>/<inst_name>
    """
    root = Path(path_root)
    # return (root / "Results" / city_name / subdir / heuristic_alias / inst_name).resolve()
    return (root / "Results" / city_name / subdir / inst_name).resolve()

def ensure_results_dir(results_path: Union[str, Path]) -> Path:
    """
    Garante a existência do diretório de resultados.
    - Se 'results_path' tiver sufixo (parecer arquivo), usa o PAI como diretório.
    - Cria recursivamente se não existir.
    """
    p = Path(results_path)
    if p.suffix:
        info(f"Caminho parece arquivo ('{p.name}'); usando pasta pai.")
        p = p.parent
    if p.exists():
        if p.is_dir():
            ok(f"Pasta já existe: {p.resolve()}")
            return p
        raise FileExistsError(f"Já existe um arquivo com este nome: {p}")
    p.mkdir(parents=True, exist_ok=True)
    ok(f"Pasta criada: {p.resolve()}")
    return p


# =============================================================================
# ============================ CÁLCULO DE PEv =================================
# =============================================================================

def sum_energy_by_timeslot(df: pd.DataFrame, total_timeslots: int = 144) -> np.ndarray:
    """
    Soma potência por timeslot a partir do dataset de EVs.
    Supõe colunas: Start2 (1-index), End2 (fim exclusivo), Power, TSRemaining.
    Retorna um vetor de tamanho 'total_timeslots' com as somas.
    """
    timeslot_energy = np.zeros(total_timeslots)

    for row in df.itertuples(index=False):
        start = max(int(getattr(row, 'Start2', 1)) - 1, 0)
        end   = min(int(getattr(row, 'End2', total_timeslots)), total_timeslots)
        power = float(getattr(row, 'Power', 0.0))
        remaining = int(getattr(row, 'TSRemaining', 0))

        for t in range(start, end):
            if remaining <= 0:
                break
            timeslot_energy[t] += power
            remaining -= 1

    return timeslot_energy


# =============================================================================
# ============================ PLOT / FIGURA ==================================
# =============================================================================

def plot_and_save_en(
    data_en: pd.DataFrame,
    vehicles_consumption: pd.Series | np.ndarray,
    results_dir: Path,
    decimal_digits: int = 5,
    filename: str = "Fig_01b_EN_All_EVs.png",
) -> Path:
    """
    Gera o gráfico stacked (Pconv + PEv) com linhas de pico/vale e salva em 'results_dir/filename'.
    Requisitos em data_en: colunas 'TS' (x), 'Pconv' (base).
    """
    # Preparação
    df = data_en.copy()
    df['PEv'] = np.asarray(vehicles_consumption)
    df['Pmax_Tuc'] = df['Pconv'] + df['PEv']
    df = df.round(decimal_digits)

    # Dados
    time_slots = list(df['TS'])
    conventional_consumption = df['Pconv'].to_numpy()
    vehicles_consumption = df['PEv'].to_numpy()

    # Figura
    fig, ax = plt.subplots(figsize=(20, 8))
    ax.grid(color='#95a5a6', linestyle='--', linewidth=0.5, axis='y', alpha=0.7)

    # Barras (stacked)
    ax.bar(time_slots, conventional_consumption, color='#00f', label='Conventional Load')

    # Métricas
    maxConv = float(np.max(conventional_consumption))
    maxTotal = float(np.max(conventional_consumption + vehicles_consumption))
    minConv = float(np.min(conventional_consumption))

    # Linhas horizontais
    ax.axhline(maxConv, color='blue', linestyle='--', label='Max Conv')
    ax.axhline(minConv, color='black', linestyle='solid', label='Min Conv')

    # Anotações de pico/vale
    min_index = int(np.argmin(conventional_consumption))
    max_index = int(np.argmax(conventional_consumption))
    ax.annotate('Valley',
                xy=(min_index + 1, minConv),
                xytext=(min_index - 5, minConv * 1.1),
                arrowprops=dict(facecolor='red', arrowstyle='->', linewidth=2, edgecolor='red'),
                fontsize=24, color='red')
    ax.annotate('Peak',
                xy=(max_index + 1, maxConv),
                xytext=(max_index + 1, maxConv * 1.1),
                arrowprops=dict(facecolor='red', arrowstyle='->', linewidth=2, edgecolor='red'),
                fontsize=24, color='red')

    # Eixos e rótulos
    interval = 5
    ax.set_xticks(np.arange(1, len(time_slots) + 1, interval))
    ax.set_xlabel('Time of Day (Time Slots)', fontsize=24)
    ax.set_ylabel('Power (kW)', fontsize=24)
    ax.set_title('Original Data: Conventional + Electric Vehicles Consumptions', fontsize=28)

    # Y em kW (com "k" para mil)
    formatter = FuncFormatter(lambda x, _: '{:.0f}k'.format(x / 1000))
    ax.yaxis.set_major_formatter(formatter)

    ax.tick_params(axis='y', labelsize=18)
    ax.tick_params(axis='x', labelsize=18)
    ax.legend(fontsize=16, loc='upper left', bbox_to_anchor=(0.05, 0.95))

    # Limites e salvamento
    plt.xlim(0, len(time_slots) + 1)
    plt.ylim(minConv * 0.9, maxTotal * 1.1)

    results_dir = ensure_results_dir(results_dir)
    fig_path = results_dir / filename
    plt.savefig(fig_path, dpi=360, bbox_inches="tight")
    ok(f"Figura salva em: {fig_path.resolve()}")
    # plt.show()  # opcional: descomente para exibir durante execução local
    plt.close(fig)

    return fig_path


# =============================================================================
# ================================= MAIN ======================================
# =============================================================================

def run_pipeline(
    path_root: Union[str, Path],
    ev_dir: str,
    pc_dir: str,
    scenario_dir_choice: int,
    scenario_file_choice: int,
    city_dir_choice: int,
    city_file_choice: int,
    file_pattern: str,
    # heuristic_alias: str,
    decimal_digits: int,
) -> None:
    """
    Executa o fluxo completo de leitura, cálculo e geração de figura.
    """
    # Raiz do repositório ancorada no local do script (independe do CWD)
    repo_root = resolve_repo_root(path_root)

    # Bases absolutas
    base_ev_root = (repo_root / ev_dir).resolve()
    base_pc_root = (repo_root / pc_dir).resolve()

    # 1) Cenário EV (pasta e arquivo)
    scenario_name, scenario_path = choose_scenario_dir(base_ev_root, scenario_dir_choice)
    ok(f"Cenário selecionado: {scenario_name}")
    info(f"Pasta do cenário: {scenario_path}")

    selected_file_name, selected_file_path = choose_scenario_file(scenario_path, scenario_file_choice, pattern=file_pattern)
    ok(f"Arquivo EV escolhido: {selected_file_name}")
    info(f"Caminho do arquivo EV: {selected_file_path}")

    if not selected_file_path.exists():
        raise FileNotFoundError(f"Arquivo EV não encontrado: {selected_file_path}")

    data_ev = pd.read_csv(selected_file_path)

    # 2) Cidade (pasta e arquivo)
    city_name, city_path = choose_city(base_pc_root, city_dir_choice)
    ok(f"Cidade selecionada: {city_name}")
    info(f"Pasta da cidade: {city_path}")

    selected_city_file = choose_city_file(city_path, city_file_choice, pattern="*.csv")
    ok(f"Arquivo de cidade escolhido: {selected_city_file.name}")
    info(f"Caminho do arquivo cidade: {selected_city_file}")

    if not selected_city_file.exists():
        raise FileNotFoundError(f"Arquivo da cidade não encontrado: {selected_city_file}")

    data_en = pd.read_csv(selected_city_file).round(decimal_digits)

    # 3) Cálculo de PEv por timeslot
    info("Calculando soma de potência por timeslot (EVs)...")
    timeslot_sums = sum_energy_by_timeslot(data_ev, total_timeslots=144)  # 96 se 15-min; 144 se 10-min; ajuste conforme seu dataset

    # Verificação de tamanho (opcional; aqui assumimos data_en com 144 linhas correspondendo a 'TS')
    if len(timeslot_sums) != len(data_en):
        warn("Tamanho do vetor de PEv difere do número de linhas de data_en. Ajuste necessário se as granularidades forem diferentes.")
        # Em cenários reais, faça mapeamento/agg por TS aqui, se preciso.

    # 4) Construir nomes/caminhos de saída
    inst_name = build_instance_name(selected_file_name, selected_city_file, with_extension=False)
    ok(f"Instância: {inst_name}")

    # results_dir = build_results_path(repo_root, city_name, heuristic_alias, inst_name, subdir="NSGAIII")
    results_dir = build_results_path(repo_root, city_name, inst_name, subdir="NSGAIII")
    ensure_results_dir(results_dir)

    # 5) Plotar e salvar figura
    plot_and_save_en(
        data_en=data_en,
        vehicles_consumption=timeslot_sums,
        results_dir=results_dir,
        decimal_digits=decimal_digits,
        filename="Fig_01b_EN_All_EVs.png",
    )


def parse_args() -> argparse.Namespace:
    """
    Argumentos de linha de comando (todos opcionais).
    Passe 0 para ativar modo interativo de seleção.
    """
    p = argparse.ArgumentParser(
        description="Executa o pipeline EV + Cidade e salva figura de resultados.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    p.add_argument("--path-root", default=PATH_ROOT_DEFAULT, help="Caminho relativo ou absoluto para a raiz do projeto (será resolvido a partir do local do script)")
    p.add_argument("--ev-dir", default=EV_CHARGING_DIR, help="Diretório dos cenários de veículos (relativo à raiz)")
    p.add_argument("--pc-dir", default=POWER_CONSUMPTION_DIR, help="Diretório das cidades (relativo à raiz)")

    p.add_argument("--scenario-dir", type=int, default=SCENARIO_DIR_CHOICE_DEFAULT,
                   help="Índice da pasta do cenário de EVs (0 para perguntar)")
    p.add_argument("--scenario-file", type=int, default=SCENARIOFILE_CHOICE_DEFAULT,
                   help="Índice do arquivo do cenário de EVs (0 para perguntar)")

    p.add_argument("--city", type=int, default=CITY_DIR_CHOICE_DEFAULT,
                   help="Índice da cidade (0 para perguntar)")
    p.add_argument("--city-file", type=int, default=CITYFILE_CHOICE_DEFAULT,
                   help="Índice do arquivo da cidade (0 para perguntar)")

    p.add_argument("--pattern", default=FILE_PATTERN_DEFAULT, help="Padrão de busca de arquivos do cenário EV")
    # p.add_argument("--heuristic", default=HEURISTIC_ALIAS_DEFAULT, help="Alias da heurística para compor o caminho de resultados")
    p.add_argument("--digits", type=int, default=DECIMAL_DIGITS_DEFAULT, help="Casas decimais para arredondamento")
    return p.parse_args()


def main() -> None:
    args = parse_args()
    try:
        run_pipeline(
            path_root=args.path_root,
            ev_dir=args.ev_dir,
            pc_dir=args.pc_dir,
            scenario_dir_choice=args.scenario_dir,
            scenario_file_choice=args.scenario_file,
            city_dir_choice=args.city,
            city_file_choice=args.city_file,
            file_pattern=args.pattern,
            # heuristic_alias=args.heuristic,
            decimal_digits=args.digits,
        )
        ok("Execução concluída.")
    except Exception as e:
        err(str(e))
        sys.exit(1)


if __name__ == "__main__":
    main()