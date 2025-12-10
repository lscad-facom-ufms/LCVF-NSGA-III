#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
main.py — ponto de entrada do pipeline.
Mantém:
  - VALORES PADRÃO (fáceis de editar aqui)
  - parse da CLI (via cli_args.build_parser)
  - chamada do pipeline (utils.run_pipeline_main.run_pipeline)
"""

import sys
from utils.config.cli_args import build_parser
from utils.config.run_pipeline_main import run_pipeline
from utils.hybrid.run_hybrid_optimization import run_hybrid_optimization

# ===== Defaults (edite aqui) =====

DECIMAL_DIGITS_DEFAULT       = 5
FILE_PATTERN_DEFAULT         = '*.csv'
SUBDIR_DEFAULT               = 'NSGAIII'

PATH_ROOT             = './../../'
EV_CHARGING_DIR       = 'Datasets/ProcessedData/Vehicles/'
POWER_CONSUMPTION_DIR = 'Datasets/ProcessedData/Cities/'

# ╔═══════════════════════════════════════════════════════════════════════════════════════╗
# ║ CONFIG ÚNICA (modo não interativo)                                                    ║
# ╟───────────────────────────────────────────────────────────────────────────────────────╢
# ║ Convenções:                                                                           ║
# ║   0  → exibe menu interativo                                                          ║
# ║   >0 → seleciona diretamente pelo índice mostrado nos quadros abaixo                  ║
# ╟───────────────────────────────────────────────────────────────────────────────────────╢
# ║ CIDADE (Power Consumption)                                                            ║
SCHEMA_DIR_CHOICE = 1  # 1=CampoGrande | 2=Tetuan                                         ║
SCHEMAFILE_CHOICE = 2  # 1..N (arquivo dentro da pasta)                                   ║
# ║   Arquivos (ordem por data):                                                          ║
# ║     1. 2022-06-11 — Baseline        → pc_cgr_20220611_baseline.csv                    ║
# ║     2. 2022-07-07 (Thu) — Winter    → pc_cgr_20220707_winter_thu.csv                  ║
# ║     3. 2022-10-05 (Wed) — Spring    → pc_cgr_20221005_spring_wed.csv                  ║
# ║     4. 2023-01-04 (Wed) — Summer    → pc_cgr_20230104_summer_wed.csv                  ║
# ║     5. 2023-04-05 (Wed) — Autumn    → pc_cgr_20230405_autumn_wed.csv                  ║
# ╟───────────────────────────────────────────────────────────────────────────────────────╢
# ║ CENÁRIO (EVs)                                                                         ║
SCENARIO_DIR_CHOICE = 1  # 1=Boulder | 2=PaloAlto                                         ║ 
SCENARIOFILE_CHOICE = 6  # 1..N (arquivo dentro da pasta)                                 ║
# ║   Arquivos (ordem alfabética):                                                        ║
# ║     1. S1 — Baseline                  → evp_bld_s1_baseline.csv                       ║
# ║     2. S2 — Flexible                  → evp_bld_s2_flexible.csv                       ║
# ║     3. S3 — Increased                 → evp_bld_s3_increased.csv                      ║
# ║     4. S4 — 8 hours                   → evp_bld_s4_8hours.csv                         ║
# ║     5. S5 — 24 hours                  → evp_bld_s5_24hours.csv                        ║
# ║     6. S6 — Baseline Increased        → evp_bld_s6_baseline_increased.csv             ║
# ║     7. Teste — Minimum 10 EVs (+cols) → evt_bld_evt_minimum_10evs_extras_columns.csv  ║
# ║     8. Teste — Reduced 100 EVs        → evt_bld_evt_reduced_100evs.csv                ║
# ╚═══════════════════════════════════════════════════════════════════════════════════════╝


# (opcional) choices dinâmicos pro help — se não tiver, deixe None
SCENARIO_DIRS   = {1: "Boulder", 2: "PaloAlto"}
SCHEMA_DIRS     = {1: "CampoGrande", 2: "Tetuan"}
SCEN_CHOICES    = [0] + sorted(SCENARIO_DIRS)   # [0,1,2]
SCHEMA_CHOICES  = [0] + sorted(SCHEMA_DIRS)     # [0,1,2]

def main() -> None:

    # monta parser a partir dos defaults da main (nada hardcoded no cli_args)
    parser = build_parser(
        description=(
            "Executa o pipeline EV + Cidade e salva a figura de resultados.\n\n"
            "Exemplos:\n"
            "  python main.py --scenario-dir 1 --scenario-file 3 --schema-dir 1 --schema-file 5\n"
            "  python main.py --scenario-dir 0 --scenario-file 0 --schema-dir 0 --schema-file 0"
        ),
        epilog="Passe 0 para abrir menus interativos; valores >0 pulam a interação.",
        defaults={
            "path_root":            PATH_ROOT,
            "ev_dir":               EV_CHARGING_DIR,
            "pc_dir":               POWER_CONSUMPTION_DIR,
            "scenario_dir_choice":  SCENARIO_DIR_CHOICE,
            "scenario_file_choice": SCENARIOFILE_CHOICE,
            "schema_dir_choice":    SCHEMA_DIR_CHOICE,
            "schema_file_choice":   SCHEMAFILE_CHOICE,
            "file_pattern":         FILE_PATTERN_DEFAULT,
            "decimal_digits":       DECIMAL_DIGITS_DEFAULT,
            "subdir":               SUBDIR_DEFAULT,
        },
        scen_choices=SCEN_CHOICES,
        schema_choices=SCHEMA_CHOICES,
    )

    args = parser.parse_args()

    try:
        data_en, data_ev, inst_name, results_dir= run_pipeline(
            path_root=args.path_root,
            ev_dir=args.ev_dir,
            pc_dir=args.pc_dir,
            schema_dir_choice=args.schema_dir,
            schema_file_choice=args.schema_file,
            scenario_dir_choice=args.scenario_dir,
            scenario_file_choice=args.scenario_file,
            file_pattern=args.pattern,
            decimal_digits=args.digits,
            # se sua run_pipeline aceitar subdir, acrescente:
            # subdir=args.subdir,
        )
        print("[ok]   Execução concluída.")
    except Exception as e:
        print(f"[erro] {e}", file=sys.stderr)
        sys.exit(1)


    print(data_en.head())
    print('\n')
    print(data_ev.head())

    print(f'results_dir: {results_dir}')

    for i in range(1):
        # Executar algoritmo híbrido e salvar resultados
        results = run_hybrid_optimization(
            data_en, 
            data_ev, 
            inst_name,
            results_dir=results_dir,
            output_dir='results'
        )
        
        # Mostrar estatísticas finais
        print("\nEstatísticas finais:")
        for key, value in results['stats'].items():
            print(f"{key}: {value}")


if __name__ == "__main__":
    main()
