# choose_schema_pc.py
# -*- coding: utf-8 -*-
"""
Seleção do **esquema de Power Consumption (cidade/pasta)** e do **arquivo** dentro da cidade,
com suporte a:
- modo não interativo: passa índices 1..N para pular input
- modo interativo: passa 0 (ou None) para abrir menus

APIs expostas:
- choose_city(base_dir: Path, city_choice: int) -> (city_name, city_path)
- choose_city_file(city_path: Path, file_choice: int | None, pattern: str = '*.csv')
    -> Path do arquivo selecionado

Exemplo de uso:
    base_pc_root   = Path(repo_root) / "Datasets/ProcessedData/Cities"
    city_name, p   = choose_city(base_pc_root, city_choice=0)  # menu
    city_csv_path  = choose_city_file(p, file_choice=0, pattern="*.csv")  # menu
"""

from __future__ import annotations

# ===== Stdlib =====
from pathlib import Path
from typing import Dict, Tuple, List, Optional


# =============================================================================
# =============================== CONFIG/LISTAS ===============================
# =============================================================================

# Mapa de cidades (carga convencional)
SCHEMA_DIRS: Dict[int, str] = {
    1: "CampoGrande",
    2: "Tetuan",
    # 3: "OutraCidade",
}


# =============================================================================
# ================================ UTILITÁRIOS ================================
# =============================================================================

def _print_title(title: str) -> None:
    """Imprime um título com linha separadora."""
    print(f"\n=== {title} ===")

def _print_table(headers: List[str], rows: List[List[str]]) -> None:
    """
    Imprime uma tabela com colunas alinhadas (somente texto).
    headers: ex. ["#", "Nome", "Caminho"]
    rows   : ex. [["1", "CampoGrande", "C:/.../Cities/CampoGrande"], ...]
    """
    widths = [max(len(h), *(len(r[i]) for r in rows)) for i, h in enumerate(headers)]
    header_line = "  ".join(h.ljust(widths[i]) for i, h in enumerate(headers))
    sep_line    = "  ".join("-" * widths[i]      for i, _ in enumerate(headers))
    print(header_line)
    print(sep_line)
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
# ================  SELEÇÃO ESQUEMA (PowerConsumption City) ===================
# =============================================================================

def choose_city(base_dir: Path, city_choice: int) -> Tuple[str, Path]:
    """
    Retorna (city_name, city_path).

    Parâmetros
    ----------
    base_dir    : Path para a pasta 'Cities' (raiz dos esquemas).
    city_choice : int
        0    → abre menu interativo
        1..N → seleciona diretamente a pasta mapeada em SCHEMA_DIRS

    Exceções
    --------
    FileNotFoundError se a pasta alvo não existir.
    """
    def resolve(choice: int) -> Tuple[str, Path]:
        name = SCHEMA_DIRS[choice]
        path = (base_dir / name).resolve()
        if not path.exists() or not path.is_dir():
            raise FileNotFoundError(f"Pasta da cidade não existe: {path}")
        return name, path

    # Modo NÃO interativo
    if city_choice in SCHEMA_DIRS and city_choice != 0:
        return resolve(city_choice)

    # Modo interativo
    _print_title("Selecione a CIDADE (pasta)")
    rows: List[List[str]] = []
    for k in sorted(SCHEMA_DIRS):
        name = SCHEMA_DIRS[k]
        rows.append([str(k), name, str((base_dir / name).resolve())])
    _print_table(["#", "Nome", "Caminho"], rows)

    valid = range(min(SCHEMA_DIRS), max(SCHEMA_DIRS) + 1)
    choice = _ask_int(f"\nEscolha uma opção [{min(valid)}-{max(valid)}]: ", valid)
    return resolve(choice)


def choose_city_file(
    city_path: Path,
    file_choice: Optional[int],
    pattern: str = "*.csv",
) -> Path:
    """
    Lista os arquivos da cidade e retorna o Path do arquivo selecionado.

    Parâmetros
    ----------
    city_path  : Path da pasta da cidade (ex.: .../Cities/CampoGrande)
    file_choice: int | None
        0/None → abre menu
        1..N   → seleciona diretamente pelo índice listado
    pattern   : glob pattern (default: '*.csv')

    Exceções
    --------
    FileNotFoundError se não houver arquivos com o padrão informado.
    ValueError       se o índice for inválido.
    """
    files = sorted(city_path.glob(pattern))
    if not files:
        raise FileNotFoundError(f"Nenhum arquivo '{pattern}' encontrado em: {city_path}")

    def resolve(idx: int) -> Path:
        if not (1 <= idx <= len(files)):
            raise ValueError(f"Opção inválida: {idx}. Use 1–{len(files)}.")
        return files[idx - 1].resolve()

    # Modo NÃO interativo
    if file_choice:
        return resolve(int(file_choice))

    # Modo interativo
    _print_title("Selecione o ARQUIVO da cidade")
    rows: List[List[str]] = []
    for i, p in enumerate(files, start=1):
        # rows.append([f"{i}", p.name, str(p.resolve())])
        rows.append([f"{i}", p.name])
    # _print_table(["#", "Arquivo", "Caminho"], rows)
    _print_table(["#", "Arquivo"], rows)

    choice = _ask_int(f"\nEscolha uma opção [1-{len(files)}]: ", range(1, len(files) + 1))
    return resolve(choice)
