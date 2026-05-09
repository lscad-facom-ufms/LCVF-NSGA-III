# choose_scenario_evs.py
# -*- coding: utf-8 -*-
"""
Seleção de **cenário EV** (pasta) e **arquivo** dentro do cenário, com suporte a:
- modo não interativo: passa índices 1..N para pular input
- modo interativo: passa 0 (ou None) para abrir menus

APIs expostas:
- choose_scenario_dir(base_ev_root: Path, scenario_choice: int) -> (scenario_name, scenario_path)
- choose_scenario_file(scenario_path: Path, file_choice: int | None, pattern: str = '*.csv')
    -> (file_name, file_path)

Exemplo de uso:
    base_ev_root = Path(repo_root) / "Datasets/ProcessedData/Vehicles"
    name, path   = choose_scenario_dir(base_ev_root, scenario_choice=0)  # menu
    fname, fpath = choose_scenario_file(path, file_choice=0, pattern='evp_*.csv')  # menu
"""

from __future__ import annotations

# ===== Stdlib =====
from pathlib import Path
from typing import Dict, Tuple, List, Optional


# =============================================================================
# =============================== CONFIG/LISTAS ===============================
# =============================================================================

# Mapa de diretórios de cenário (EVs)
SCENARIO_DIRS: Dict[int, str] = {
    1: "Boulder",
    2: "PaloAlto",
    3: "Norway",    # requires Datasets/ProcessedData/Vehicles/Norway/ with evp_nor_*.csv files
}


# =============================================================================
# ================================ UTILITÁRIOS ================================
# =============================================================================

def _print_title(title: str) -> None:
    """Imprime um título com uma linha separadora."""
    print(f"\n=== {title} ===")

def _print_table(headers: List[str], rows: List[List[str]]) -> None:
    """
    Imprime uma tabela com colunas alinhadas (somente texto).
    headers: ex. ["#", "Nome", "Caminho"]
    rows   : ex. [["1", "Boulder", "C:/.../Vehicles/Boulder"], ...]
    """
    # Largura de cada coluna
    widths = [max(len(h), *(len(r[i]) for r in rows)) for i, h in enumerate(headers)]
    # Cabeçalho
    header_line = "  ".join(h.ljust(widths[i]) for i, h in enumerate(headers))
    sep_line    = "  ".join("-" * widths[i]      for i, _ in enumerate(headers))
    print(header_line)
    print(sep_line)
    # Linhas
    for r in rows:
        print("  ".join(r[i].ljust(widths[i]) for i, _ in enumerate(headers)))

def _ask_int(prompt: str, valid_range: range) -> int:
    """Loop de entrada segura para inteiros dentro de um range."""
    while True:
        try:
            val = int(input(prompt).strip())
            if val not in valid_range:
                raise ValueError
            return val
        except ValueError:
            print("Entrada inválida! Tente novamente.\n")


# =============================================================================
# ===================== SELEÇÃO DE CENÁRIO (PASTA) ============================
# =============================================================================

def choose_scenario_dir(base_ev_root: Path, scenario_choice: int) -> Tuple[str, Path]:
    """
    Retorna (scenario_name, scenario_path).

    Parâmetros
    ----------
    base_ev_root     : Path para a pasta 'Vehicles' (raiz dos cenários).
    scenario_choice  : int
        0  → abre menu interativo
        1..N → seleciona diretamente a pasta mapeada em SCENARIO_DIRS

    Exceções
    --------
    FileNotFoundError se a pasta alvo não existir.
    """
    def resolve(idx: int) -> Tuple[str, Path]:
        name = SCENARIO_DIRS[idx]
        path = (base_ev_root / name).resolve()
        if not path.exists() or not path.is_dir():
            raise FileNotFoundError(f"Pasta do cenário não existe: {path}")
        return name, path

    # Modo NÃO interativo
    if scenario_choice in SCENARIO_DIRS and scenario_choice != 0:
        return resolve(scenario_choice)

    # Modo interativo
    _print_title("Selecione o CENÁRIO (pasta)")
    rows: List[List[str]] = []
    for k in sorted(SCENARIO_DIRS):
        name = SCENARIO_DIRS[k]
        rows.append([str(k), name, str((base_ev_root / name).resolve())])
    _print_table(["#", "Nome", "Caminho"], rows)

    valid = range(min(SCENARIO_DIRS), max(SCENARIO_DIRS) + 1)
    choice = _ask_int(f"\nEscolha uma opção [{min(valid)}-{max(valid)}]: ", valid)
    return resolve(choice)


# =============================================================================
# ===================== SELEÇÃO DE ARQUIVO DO CENÁRIO =========================
# =============================================================================

def choose_scenario_file(
    scenario_path: Path,
    file_choice: Optional[int],
    pattern: str = "*.csv",
) -> Tuple[str, Path]:
    """
    Lista os arquivos na pasta do cenário e retorna (selected_file_name, selected_file_path).

    Parâmetros
    ----------
    scenario_path : Path da pasta do cenário (ex.: .../Vehicles/Boulder)
    file_choice   : int | None
        0/None → abre menu
        1..N   → seleciona diretamente pelo índice listado
    pattern      : glob pattern (default: '*.csv')

    Exceções
    --------
    FileNotFoundError se não houver arquivos com o padrão informado.
    ValueError       se o índice for inválido.
    """
    files = sorted(scenario_path.glob(pattern))
    if not files:
        raise FileNotFoundError(f"Nenhum arquivo '{pattern}' encontrado em: {scenario_path}")

    def resolve(idx: int) -> Tuple[str, Path]:
        if not (1 <= idx <= len(files)):
            raise ValueError(f"Opção inválida: {idx}. Use 1–{len(files)}.")
        p = files[idx - 1].resolve()
        return p.name, p

    # Modo NÃO interativo
    if file_choice:
        return resolve(int(file_choice))

    # Modo interativo
    _print_title("Selecione o ARQUIVO do cenário")
    rows: List[List[str]] = []
    for i, p in enumerate(files, start=1):
        rows.append([f"{i}", p.name])
    _print_table(["#", "Arquivo"], rows)

    choice = _ask_int(f"\nEscolha uma opção [1-{len(files)}]: ", range(1, len(files) + 1))
    return resolve(choice)
