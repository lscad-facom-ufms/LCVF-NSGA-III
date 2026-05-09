# results_function_save.py
# -*- coding: utf-8 -*-
"""
Utilitários para:
- extrair tokens a partir dos nomes de arquivos (cenário EV e esquema de cidade)
- construir nomes de instância
- montar caminhos de resultados (com ou sem pasta de heurística)
- garantir/criar diretórios de saída

APIs
----
- extrair_token_scenario(path_ou_nome) -> str
- extrair_power_consumption_schema(selected_city_file) -> str
- build_instance_name(selected_file, selected_city_file, prefix="inst_", with_extension=False) -> str
- build_results_path(path_root, city_name, inst_name, subdir="NSGAIII", heuristic_alias=None) -> Path
- ensure_results_dir(results_path) -> Path

Exemplos
--------
>>> build_instance_name("evp_bld_s1_baseline.csv", "pc_cgr_20220611_baseline.csv")
'inst_bld_s1_cgr_20220611_baseline'

>>> build_results_path("../../..", "CampoGrande", "inst_bld_s1_cgr_20220611_baseline")
.../Results/CampoGrande/NSGAIII/inst_bld_s1_cgr_20220611_baseline

>>> build_results_path("../../..", "CampoGrande", "inst...", heuristic_alias="CVF")
.../Results/CampoGrande/NSGAIII/CVF/inst...
"""

from __future__ import annotations

# ===== Stdlib =====
from datetime import datetime
from pathlib import Path, PurePath
from typing import Union, Optional
import re
import traceback

__all__ = [
    "extrair_token_scenario",
    "extrair_power_consumption_schema",
    "build_instance_name",
    "build_results_path",
    "ensure_results_dir",
]

# =============================================================================
# ================================ CONSTANTES =================================
# =============================================================================

# Cenários aceitos: 'sN' | 'minimum' | 'reduced' imediatamente após 'evp_bld_'
SCENARIO_RE = re.compile(r"^evp_bld_(s\d+|minimum|reduced)(?:_|$)", re.IGNORECASE)


# =============================================================================
# ============================ FUNÇÕES DE EXTRAÇÃO ============================
# =============================================================================

def _stem_lower(path_or_name: Union[str, Path]) -> str:
    """Normaliza a entrada devolvendo o nome SEM extensão e em minúsculas."""
    return PurePath(path_or_name).stem.lower()


def extrair_token_scenario(path_ou_nome: Union[str, Path]) -> str:
    """
    A partir de nomes como 'evp_bld_s1_baseline.csv', captura 'bld_s1'.

    Regras:
    - Prefixo obrigatório: 'evp_bld_'
    - Token aceito: sN | minimum | reduced (logo após o prefixo)

    Raises
    ------
    ValueError : se o nome não obedecer ao padrão esperado.
    """
    name = _stem_lower(path_ou_nome)
    m = SCENARIO_RE.match(name)
    if not m:
        raise ValueError(f"Formato inesperado (cenário): {name}")
    return f"bld_{m.group(1)}"


def extrair_power_consumption_schema(selected_city_file: Union[str, Path]) -> str:
    """
    De nomes como 'pc_cgr_20220611_baseline.csv' devolve 'cgr_20220611_baseline'.

    Regras:
    - Deve começar com 'pc_'
    - Extensão '.csv'

    Raises
    ------
    ValueError : se o nome não obedecer ao padrão esperado.
    """
    p = PurePath(selected_city_file)
    fname = p.name
    if not (fname.lower().startswith("pc_") and p.suffix.lower() == ".csv"):
        raise ValueError(f"Formato inesperado (cidade): {fname}")
    return p.stem[3:]  # remove 'pc_'


# =============================================================================
# ====================== CONSTRUÇÃO DE NOMES E CAMINHOS =======================
# =============================================================================

def build_instance_name(
    selected_file: Union[str, Path],
    selected_city_file: Union[str, Path],
    *,
    prefix: str = "inst_",
    with_extension: bool = False,
) -> str:
    """
    Constrói o nome da instância a partir do cenário e do schema da cidade.

    Ex.: 'inst_bld_s1_cgr_20220611_baseline'

    Params
    ------
    selected_file       : caminho/nome do cenário EV (ex.: 'evp_bld_s1_baseline.csv')
    selected_city_file  : caminho/nome da cidade (ex.: 'pc_cgr_20220611_baseline.csv')
    prefix              : prefixo do nome gerado (default: 'inst_')
    with_extension      : True adiciona '.csv' ao final

    Returns
    -------
    str
    """
    token  = extrair_token_scenario(selected_file)               # ex.: 'bld_s1'
    schema = extrair_power_consumption_schema(selected_city_file)  # ex.: 'cgr_20220611_baseline'
    base   = f"{prefix}{token}_{schema}"
    return f"{base}.csv" if with_extension else base


def build_results_path(
    path_root: Union[str, Path],
    city_name: str,
    inst_name: str,
    *,
    subdir: str = "NSGAIII",
    heuristic_alias: Optional[str] = None,
    run_ts: Optional[str] = None,
) -> Path:
    """
    Constrói o caminho-base de resultados:

        <path_root>/Results/<city_name>/<subdir>/[<heuristic_alias>/]<inst_name>/<YYYYMMDD-HHMM>

    Observação:
    - Se `heuristic_alias` for None/''/apenas espaços, a pasta de heurística é **omitida**.
    - `run_ts` define o nome da subpasta de execução. Se None, usa a data/hora atual
      no formato 'YYYYMMDD-HHMM'. Passe uma string explícita para fixar o valor
      (útil para agrupar múltiplas execuções num mesmo experimento).

    Params
    ------
    path_root       : raiz do projeto (absoluto ou relativo)
    city_name       : nome da cidade (pasta)
    inst_name       : nome da instância
    subdir          : subpasta do módulo/etapa (ex.: 'NSGAIII', 'VF')
    heuristic_alias : nome da heurística (opcional)
    run_ts          : timestamp da execução no formato 'YYYYMMDD-HHMM' (opcional)

    Returns
    -------
    Path (absoluto, resolvido)
    """
    root = Path(path_root)
    parts = [root, "Results", city_name, subdir]

    if heuristic_alias and str(heuristic_alias).strip():
        parts.append(str(heuristic_alias).strip())

    parts.append(inst_name)
    parts.append(run_ts or datetime.now().strftime("%Y%m%d-%H%M"))
    return Path(*parts).resolve()


def ensure_results_dir(results_path: Union[str, Path]) -> Path:
    """
    Garante a existência do diretório de resultados.

    Regras:
    - Se `results_path` apontar para **arquivo** (tiver sufixo), usa a pasta PAI.
    - Se já existir como diretório: retorna.
    - Se não existir: cria recursivamente.

    Raises
    ------
    FileExistsError : se existir **um arquivo** com o mesmo nome do diretório.

    Returns
    -------
    Path : o diretório de resultados (absoluto).
    """
    # mostra a cadeia de chamadas
    # print("\n[debug] ensure_results_dir chamado")
    # print("".join(traceback.format_stack(limit=6)[:-1])) 

    p = Path(results_path)

    # Se parece arquivo (tem sufixo), trabalhar no diretório pai
    if p.suffix:
        print(f"[info] Caminho parece arquivo ('{p.name}'); usando pasta pai.")
        p = p.parent

    if p.exists():
        if p.is_dir():
            print(f"[ok] Pasta já existe: {p.resolve()}")
            return p
        raise FileExistsError(f"Já existe um arquivo com este nome: {p}")

    p.mkdir(parents=True, exist_ok=True)
    print(f"[ok] Pasta criada: {p.resolve()}")
    return p


# =============================================================================
# ================================ EXECUÇÃO DEV ===============================
# =============================================================================

if __name__ == "__main__":
    # Pequeno smoke-test manual
    inst = build_instance_name("evp_bld_s1_baseline.csv", "pc_cgr_20220611_baseline.csv")
    print("inst:", inst)

    path1 = build_results_path("../../..", "CampoGrande", inst, subdir="NSGAIII")
    path2 = build_results_path("../../..", "CampoGrande", inst, subdir="NSGAIII", heuristic_alias="CVF")
    print("sem heurística:", path1)
    print("com heurística:", path2)

    ensure_results_dir(path1)
