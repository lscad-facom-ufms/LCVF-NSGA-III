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

def build_base_parser(
    *,
    description: str,
    epilog: str,
    defaults: Mapping[str, Any],
    scen_choices: Sequence[int] | None = None,
    schema_choices: Sequence[int] | None = None,
) -> argparse.ArgumentParser:
    """
    Constrói e devolve um ArgumentParser com os argumentos comuns a todos os scripts.

    Parâmetros
    ----------
    description : str
        Texto descritivo exibido no --help.
    epilog : str
        Texto final exibido no --help.
    defaults : Mapping[str, Any]
        Mapa nome-do-arg -> valor padrão. Chaves obrigatórias:
        "path_root", "ev_dir", "pc_dir",
        "scenario_dir_choice", "scenario_file_choice",
        "schema_dir_choice", "schema_file_choice",
        "file_pattern", "decimal_digits", "subdir"
    scen_choices : Sequence[int] | None
        Lista de valores permitidos para --scenario-dir (ex.: [0,1,2]).
    schema_choices : Sequence[int] | None
        Lista de valores permitidos para --schema-dir (ex.: [0,1,2]).

    Retorna
    -------
    argparse.ArgumentParser
        Parser pronto para receber argumentos adicionais e `parse_args()`.
    """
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
        description=description,
        epilog=epilog,
        formatter_class=_NiceHelp,
    )

    g_paths  = p.add_argument_group("Caminhos")
    g_select = p.add_argument_group("Seleção de arquivos")
    g_output = p.add_argument_group("Saída / Formatação")

    # ---- Caminhos ----
    g_paths.add_argument(
        "--path-root", default=defaults["path_root"], metavar="ROOT",
        help="Raiz do projeto relativa ao script.\nAltere se executar de outro diretorio.",
    )
    g_paths.add_argument(
        "--ev-dir", default=defaults["ev_dir"], metavar="DIR",
        help="Pasta dos perfis de VEs, relativa a --path-root.",
    )
    g_paths.add_argument(
        "--pc-dir", default=defaults["pc_dir"], metavar="DIR",
        help="Pasta dos perfis de consumo da cidade, relativa a --path-root.",
    )

    # ---- Seleção ----
    scen_kw   = _choices_kwargs(scen_choices)
    schema_kw = _choices_kwargs(schema_choices)

    g_select.add_argument(
        "--scenario-dir", type=int, default=defaults["scenario_dir_choice"],
        help="Pasta do cenario de VEs.  1=Boulder  2=PaloAlto  0=menu.",
        **scen_kw,
    )
    g_select.add_argument(
        "--scenario-file", type=int, default=defaults["scenario_file_choice"], metavar="IDX",
        help="Indice do arquivo de cenario (1..N) ou 0 para menu.",
    )
    g_select.add_argument(
        "--schema-dir", type=int, default=defaults["schema_dir_choice"],
        help="Pasta da cidade.  1=CampoGrande  2=Tetuan  0=menu.",
        **schema_kw,
    )
    g_select.add_argument(
        "--schema-file", type=int, default=defaults["schema_file_choice"], metavar="IDX",
        help="Indice do arquivo de cidade (1..N) ou 0 para menu.",
    )
    g_select.add_argument(
        "--pattern", default=defaults["file_pattern"], metavar="GLOB",
        help="Filtro glob para arquivos do cenario.",
    )

    # ---- Saída / Formatação ----
    g_output.add_argument(
        "--digits", type=int, default=defaults["decimal_digits"], metavar="N",
        help="Casas decimais nos CSVs de saida.",
    )
    g_output.add_argument(
        "--subdir", default=defaults["subdir"], metavar="NOME",
        help="Subpasta dentro de Results/<Cidade>/.",
    )

    return p
