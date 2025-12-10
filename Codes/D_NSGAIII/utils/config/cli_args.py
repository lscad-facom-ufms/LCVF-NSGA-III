# cli_args.py
# -*- coding: utf-8 -*-
"""
Utilitários de CLI (argparse)

Objetivo
--------
Centralizar a construção do ArgumentParser **sem** fixar defaults aqui.
A `main` informa os valores padrão via parâmetro `defaults`, mantendo a
configuração editável em um único lugar (a própria main).

API
---
- build_parser(description, epilog, defaults, scen_choices=None, schema_choices=None)
    -> argparse.ArgumentParser

Notas
-----
- `scen_choices` e `schema_choices` são listas como [0, 1, 2] para habilitar
  validação e exibição dinâmica no --help. Inclua o 0 para representar o modo
  interativo (menu).
"""

from __future__ import annotations

# ===== Stdlib =====
import argparse
from typing import Mapping, Sequence, Dict, Any, List


# =============================================================================
# ================================ FORMATTERS =================================
# =============================================================================

class _NiceHelp(argparse.ArgumentDefaultsHelpFormatter,
                argparse.RawTextHelpFormatter):
    """Formatação do --help: mostra defaults e respeita quebras de linha."""
    pass


# =============================================================================
# ================================ HELPERS ====================================
# =============================================================================

def _ensure_defaults(keys: Sequence[str], defaults: Mapping[str, Any]) -> None:
    """Garante que todas as chaves esperadas existem em `defaults`."""
    missing = [k for k in keys if k not in defaults]
    if missing:
        raise KeyError(f"Chaves ausentes em `defaults`: {', '.join(missing)}")

def _choices_kwargs(choices: Sequence[int] | None) -> Dict[str, Any]:
    """Monta kwargs para argparse (choices/metavar) se choices forem informadas."""
    if not choices:
        return {}
    return {
        "choices": choices,
        "metavar": "{" + ",".join(map(str, choices)) + "}",
    }


# =============================================================================
# ============================== CONSTRUÇÃO CLI ===============================
# =============================================================================

def build_parser(
    *,
    description: str,
    epilog: str,
    defaults: Mapping[str, Any],
    scen_choices: Sequence[int] | None = None,
    schema_choices: Sequence[int] | None = None,
) -> argparse.ArgumentParser:
    """
    Constrói e devolve um ArgumentParser usando os defaults recebidos.

    Parâmetros
    ----------
    description : str
        Texto descritivo exibido no --help.
    epilog : str
        Texto final exibido no --help.
    defaults : Mapping[str, Any]
        Mapa nome-do-arg -> valor padrão. Exemplo:
        {
            "path_root": "../../..",
            "ev_dir": "Datasets/ProcessedData/Vehicles/",
            "pc_dir": "Datasets/ProcessedData/Cities/",
            "scenario_dir_choice": 0,
            "scenario_file_choice": 0,
            "schema_dir_choice": 0,
            "schema_file_choice": 0,
            "file_pattern": "*.csv",
            "decimal_digits": 5,
            "subdir": "NSGAIII",
        }
    scen_choices : Sequence[int] | None
        Lista de valores permitidos para --scenario-dir (ex.: [0,1,2]).
    schema_choices : Sequence[int] | None
        Lista de valores permitidos para --schema-dir (ex.: [0,1,2]).

    Retorna
    -------
    argparse.ArgumentParser
        Parser pronto para `parse_args()`.
    """
    # Validação de chaves obrigatórias
    _ensure_defaults(
        [
            "path_root", "ev_dir", "pc_dir",
            "scenario_dir_choice", "scenario_file_choice",
            "schema_dir_choice", "schema_file_choice",
            "file_pattern", "decimal_digits", "subdir",
        ],
        defaults,
    )

    p = argparse.ArgumentParser(
        prog="main.py",
        description=description,
        epilog=epilog,
        formatter_class=_NiceHelp,
    )

    # Grupos (apenas organização visual do help)
    g_paths  = p.add_argument_group("Caminhos")
    g_select = p.add_argument_group("Seleção de arquivos")
    g_output = p.add_argument_group("Saída / Formatação")

    # ---- Caminhos ----
    g_paths.add_argument(
        "--path-root", default=defaults["path_root"], metavar="ROOT",
        help="Raiz do projeto (relativo ao arquivo, não ao CWD).",
    )
    g_paths.add_argument(
        "--ev-dir", default=defaults["ev_dir"], metavar="DIR",
        help="Diretório dos cenários de veículos (relativo à raiz).",
    )
    g_paths.add_argument(
        "--pc-dir", default=defaults["pc_dir"], metavar="DIR",
        help="Diretório das cidades (relativo à raiz).",
    )

    # ---- Seleção ----
    scen_kw = _choices_kwargs(scen_choices)
    schema_kw = _choices_kwargs(schema_choices)

    g_select.add_argument(
        "--scenario-dir", type=int, default=defaults["scenario_dir_choice"],
        help="Índice da pasta do cenário (0=menu interativo).",
        **scen_kw,
    )
    g_select.add_argument(
        "--scenario-file", type=int, default=defaults["scenario_file_choice"], metavar="IDX",
        help="Índice do arquivo do cenário (1..N) ou 0 para menu.",
    )
    g_select.add_argument(
        "--schema-dir", type=int, default=defaults["schema_dir_choice"],
        help="Índice da cidade (0=menu interativo).",
        **schema_kw,
    )
    g_select.add_argument(
        "--schema-file", type=int, default=defaults["schema_file_choice"], metavar="IDX",
        help="Índice do arquivo da cidade (1..N) ou 0 para menu.",
    )
    g_select.add_argument(
        "--pattern", default=defaults["file_pattern"], metavar="GLOB",
        help="Filtro de arquivos do cenário (ex.: 'evp_*.csv').",
    )

    # ---- Saída / Formatação ----
    g_output.add_argument(
        "--digits", type=int, default=defaults["decimal_digits"], metavar="N",
        help="Casas decimais para arredondamento.",
    )
    g_output.add_argument(
        "--subdir", default=defaults["subdir"], metavar="NOME",
        help="Subpasta de resultados (ex.: NSGAIII, VF).",
    )

    return p
