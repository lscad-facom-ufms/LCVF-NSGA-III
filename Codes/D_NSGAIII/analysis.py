#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
analysis.py — pós-processamento e análise de resultados.

Modos disponíveis (--analysis):
  compare        — comparação multi-instância a partir de resultados salvos em generalization/
  pareto3D       — gera dados para a figura 3D da frente de Pareto (4 estações, 2 passes)
  gen_pareto3d   — gera figuras 3D a partir dos dados gerados por pareto3D
  table2         — experimento de calibração de hiperparâmetros (tab:calibration)
  update_tex     — atualiza tab:calibration em MDPI/00-all-text.tex com os resultados salvos
  main_campaign  — campanha principal hr=0.5: 4 estações, LCVF init (tab:comparison-pc)
  ablation       — ablação hr=0.5: 4 estações, random init (tab:ablation-init)
  gen_tex        — gera MDPI/00-all-text-v2.tex com tracked changes dos resultados hr=0.5

Exemplos:
  python analysis.py --analysis compare
  python analysis.py --analysis compare --scenario s6 --instances lcvf p10_g50/nsga3
  python analysis.py --analysis pareto3D --pop-size 50 --max-gen 150
  python analysis.py --analysis gen_pareto3d --pop-size 50 --max-gen 150
  python analysis.py --analysis gen_pareto3d --pop-size 50 --max-gen 150 --copy
  python analysis.py --analysis table2
  python analysis.py --analysis update_tex
  python analysis.py --analysis update_tex --dry-run
  python analysis.py --analysis main_campaign
  python analysis.py --analysis ablation
  python analysis.py --analysis gen_tex
  python analysis.py --analysis gen_tex --dry-run
"""

import sys
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

import argparse
from pathlib import Path

CODE_DIR     = Path(__file__).parent
ANALYSIS_DIR = CODE_DIR / 'analysis'

if str(CODE_DIR) not in sys.path:
    sys.path.insert(0, str(CODE_DIR))
if str(ANALYSIS_DIR) not in sys.path:
    sys.path.insert(0, str(ANALYSIS_DIR))


# =============================================================================
# Handlers
# =============================================================================

def _run_compare(args) -> None:
    from utils.extras.batch_compare import (
        discover_instances, _resolve_instances, _select_instances_interactive,
        run_compare_multi,
    )
    from utils.extras.batch_helpers import GEN_DIR

    scenario          = args.scenario or 's6'
    effective_gen_dir = GEN_DIR / scenario

    infos = discover_instances(effective_gen_dir)
    if not infos:
        print(f"ERRO: nenhuma instância encontrada em {effective_gen_dir}")
        return

    selected = (
        _resolve_instances(infos, args.instances) if args.instances
        else _select_instances_interactive(infos)
    )
    if selected is None:
        return

    print(f"\nAnalysis: compare  |  {' + '.join(i.key for i in selected)}\n")
    run_compare_multi(selected, effective_gen_dir)


def _run_pareto3d(args) -> None:
    from utils.extras.run_pareto3d import main as pareto3d_main
    pareto3d_main(
        pop_size    = args.pop_size,
        max_gen     = args.max_gen,
        skip_random = args.skip_random,
    )


def _run_gen_pareto3d(args) -> None:
    from pathlib import Path as _Path
    from utils.extras.gen_figure_pareto3d import main as gen_pareto3d_main
    data_csv = _Path(args.data_csv) if args.data_csv else None
    gen_pareto3d_main(
        data_csv      = data_csv,
        pop_size      = args.pop_size,
        max_gen       = args.max_gen,
        copy          = args.copy,
        seasonal_only = args.seasonal_only,
        unified_only  = args.unified_only,
        elev          = args.elev,
        azim          = args.azim,
    )


def _run_table2(args) -> None:
    from utils.extras.run_calibration import main as calibration_main
    calibration_main()


def _run_update_tex(args) -> None:
    from utils.extras.update_tex import main as update_tex_main
    update_tex_main(dry_run=getattr(args, 'dry_run', False))


def _run_main_campaign(args) -> None:
    from utils.extras.run_main_campaign import main as main_campaign_main
    main_campaign_main()


def _run_ablation(args) -> None:
    from utils.extras.run_ablation import main as ablation_main
    ablation_main()


def _run_gen_tex(args) -> None:
    from utils.extras.gen_tex_hr05 import main as gen_tex_main
    gen_tex_main(dry_run=getattr(args, 'dry_run', False))


# =============================================================================
# CLI
# =============================================================================

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog='analysis.py',
        description=(
            "analysis.py — pós-processamento e análise de resultados.\n"
            "\n"
            "--- Modos (--analysis) -------------------------------------------------------\n"
            "\n"
            "  compare      — compara 2+ instâncias salvas em Results/.../generalization/\n"
            "                 Usa --scenario para selecionar a pasta e --instances para\n"
            "                 escolher as instâncias (ou menu interativo se omitido).\n"
            "\n"
            "  pareto3D     — gera dados CSV para a figura 3D da frente de Pareto.\n"
            "                 Executa dois passes (random init e LCVF init) e classifica\n"
            "                 todos os pontos históricos por sorting não-dominado.\n"
            "                 Use --pop-size / --max-gen para configurar (padrão: p=50, g=150).\n"
            "                 Use --skip-random para reutilizar dados random de execução anterior.\n"
            "                 Saída: Results/CampoGrande/NSGAIII/pareto3D/p{N}_g{N}/pareto3d_data.csv\n"
            "\n"
            "  gen_pareto3d — gera figuras 3D a partir de pareto3d_data.csv.\n"
            "                 Use --pop-size / --max-gen ou --data-csv para localizar os dados.\n"
            "                 Use --copy para copiar figuras para MDPI/figures/.\n"
            "                 Use --seasonal-only / --unified-only para gerar subconjunto.\n"
            "                 Use --elev / --azim para ajustar o ângulo de visão (padrão: 22/-55).\n"
            "\n"
            "  table2         — experimento de calibração de hiperparâmetros (tab:calibration).\n"
            "                   Roda 4 configs (p10/g50, p20/g100, p50/g150, p100/g500) com\n"
            "                   init_mode=random na instância de inverno (S6).\n"
            "                   Saídas: Results/CampoGrande/NSGAIII/calibration/\n"
            "\n"
            "  update_tex     — atualiza tab:calibration em MDPI/00-all-text.tex com os\n"
            "                   valores de calibration_results.csv. Use --dry-run para\n"
            "                   visualizar o diff sem modificar o arquivo.\n"
            "\n"
            "  main_campaign  — campanha principal hr=0.5: roda 4 instâncias sazonais com\n"
            "                   LCVF init (tab:comparison-pc). ~4–8 min.\n"
            "                   Saída: Results/CampoGrande/NSGAIII/main_campaign/\n"
            "\n"
            "  ablation       — ablação hr=0.5: roda 4 instâncias sazonais com random init\n"
            "                   (tab:ablation-init). ~4–8 min.\n"
            "                   Saída: Results/CampoGrande/NSGAIII/ablation_random/\n"
            "\n"
            "  gen_tex        — gera MDPI/00-all-text-v2.tex com tracked changes\n"
            "                   (\\textcolor{red}{antigo} \\textcolor{teal}{novo}) para os\n"
            "                   resultados hr=0.5. Atualiza tab:comparison-pc,\n"
            "                   tab:ablation-init, tab:generalization e texto inline.\n"
            "                   Use --dry-run para pré-visualizar sem escrever o arquivo.\n"
            "\n"
            "--- Exemplos -----------------------------------------------------------------\n"
            "\n"
            "  # Comparação interativa (menu para escolher instâncias)\n"
            "  python analysis.py --analysis compare\n"
            "\n"
            "  # Comparação direta entre duas instâncias\n"
            "  python analysis.py --analysis compare --scenario s6 --instances lcvf p10_g50/nsga3\n"
            "\n"
            "  # Gerar dados para figura 3D da frente de Pareto\n"
            "  python analysis.py --analysis pareto3D --pop-size 50 --max-gen 150\n"
            "\n"
            "  # Gerar figuras 3D (após pareto3D)\n"
            "  python analysis.py --analysis gen_pareto3d --pop-size 50 --max-gen 150\n"
            "\n"
            "  # Gerar figuras 3D com ângulo customizado e copiar para MDPI/figures/\n"
            "  python analysis.py --analysis gen_pareto3d --pop-size 50 --max-gen 150 --elev 30 --azim -60 --copy\n"
            "\n"
            "  # Calibração de hiperparâmetros\n"
            "  python analysis.py --analysis table2\n"
            "\n"
            "  # Atualizar tabela LaTeX (prévia sem alterar arquivo)\n"
            "  python analysis.py --analysis update_tex --dry-run\n"
            "\n"
            "  # Atualizar tabela LaTeX (aplica tracked changes no .tex)\n"
            "  python analysis.py --analysis update_tex\n"
            "\n"
            "  # Campanha principal hr=0.5 + ablação + gerar tex\n"
            "  python analysis.py --analysis main_campaign\n"
            "  python analysis.py --analysis ablation\n"
            "  python analysis.py --analysis gen_tex\n"
        ),
        formatter_class=argparse.RawTextHelpFormatter,
    )

    p.add_argument(
        '--analysis',
        choices=['compare', 'pareto3D', 'gen_pareto3d', 'table2', 'update_tex',
                 'main_campaign', 'ablation', 'gen_tex'],
        required=True,
        metavar='{compare,pareto3D,gen_pareto3d,table2,update_tex,main_campaign,ablation,gen_tex}',
        help=(
            "Tipo de análise:\n"
            "  compare       — comparação multi-instância\n"
            "  pareto3D      — gera dados CSV para figura 3D da frente de Pareto\n"
            "  gen_pareto3d  — gera figuras 3D a partir dos dados do pareto3D\n"
            "  table2        — calibração de hiperparâmetros\n"
            "  update_tex    — atualiza tab:calibration no .tex\n"
            "  main_campaign — campanha principal hr=0.5 (LCVF init, 4 estações)\n"
            "  ablation      — ablação hr=0.5 (random init, 4 estações)\n"
            "  gen_tex       — gera 00-all-text-v2.tex com resultados hr=0.5"
        ),
    )

    g_compare = p.add_argument_group(
        "Opções — compare",
        "Usadas apenas com --analysis compare.",
    )
    g_compare.add_argument(
        '--scenario',
        choices=['s1', 's2', 's3', 's4', 's5', 's6'],
        default='s6',
        metavar='{s1,...,s6}',
        help='Cenário EV para localizar a pasta de resultados. Padrão: s6.',
    )
    g_compare.add_argument(
        '--instances', nargs='+', default=None, metavar='ID',
        help=(
            'Instâncias a comparar. Cada valor é um índice (1, 2, ...) ou\n'
            'chave de pasta (ex.: lcvf  ou  p10_g50_mr.../nsga3).\n'
            'Prefixos são suportados. Se omitido, exibe menu interativo.'
        ),
    )

    g_pareto = p.add_argument_group(
        "Opções — pareto3D",
        "Usadas apenas com --analysis pareto3D.",
    )
    g_pareto.add_argument(
        '--pop-size', type=int, default=None, metavar='N',
        help='Tamanho da população. Padrão: valor definido em run_pareto3d.py (p=50).',
    )
    g_pareto.add_argument(
        '--max-gen', type=int, default=None, metavar='N',
        help='Gerações máximas. Padrão: valor definido em run_pareto3d.py (g=150).',
    )
    g_pareto.add_argument(
        '--skip-random', action='store_true',
        help='Reutiliza dados do passo random a partir do CSV existente.',
    )

    g_gen = p.add_argument_group(
        "Opções — gen_pareto3d",
        "Usadas apenas com --analysis gen_pareto3d.",
    )
    g_gen.add_argument(
        '--data-csv', default=None, metavar='PATH',
        help=(
            'Caminho explícito para pareto3d_data.csv.\n'
            'Se omitido, localiza automaticamente via --pop-size / --max-gen.'
        ),
    )
    g_gen.add_argument(
        '--copy', action='store_true',
        help='Copia as figuras geradas para MDPI/figures/.',
    )
    g_gen.add_argument(
        '--seasonal-only', action='store_true',
        help='Gera apenas as figuras sazonais (pula unified).',
    )
    g_gen.add_argument(
        '--unified-only', action='store_true',
        help='Gera apenas a figura unificada (pula sazonais).',
    )
    g_gen.add_argument(
        '--elev', type=float, default=22.0, metavar='GRAUS',
        help='Elevação do ângulo de visão 3D. Padrão: 22.',
    )
    g_gen.add_argument(
        '--azim', type=float, default=-55.0, metavar='GRAUS',
        help='Azimute do ângulo de visão 3D. Padrão: -55.',
    )

    g_tex = p.add_argument_group(
        "Opções — update_tex / gen_tex",
        "Usadas com --analysis update_tex ou --analysis gen_tex.",
    )
    g_tex.add_argument(
        '--dry-run', action='store_true',
        help='Exibe o diff/progresso sem modificar o arquivo .tex.',
    )

    return p


# =============================================================================
# Ponto de entrada
# =============================================================================

def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    if args.analysis == 'compare':
        _run_compare(args)
    elif args.analysis == 'pareto3D':
        _run_pareto3d(args)
    elif args.analysis == 'gen_pareto3d':
        _run_gen_pareto3d(args)
    elif args.analysis == 'table2':
        _run_table2(args)
    elif args.analysis == 'update_tex':
        _run_update_tex(args)
    elif args.analysis == 'main_campaign':
        _run_main_campaign(args)
    elif args.analysis == 'ablation':
        _run_ablation(args)
    elif args.analysis == 'gen_tex':
        _run_gen_tex(args)


if __name__ == '__main__':
    main()
