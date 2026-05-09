#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
run_lcvf.py — LCVF standalone (sem NSGA-III).

Executa Valley Filling em instância única ou lote de 32 dias.

--- Implementações (--impl) -----------------------------------------------

  fast     — vetorizada, para experimentos rápidos (~108 s/dia)  [padrão]
  original — não-vetorizada, réplica exata do paper (~1800 s/dia)

--- Cidades (--schema-dir / --schema-file) ---------------------------------

  --schema-dir 1  CampoGrande
    1  Baseline        pc_cgr_20220611_baseline.csv
    2  Winter  (qui)   pc_cgr_20220707_winter_thu.csv   ← padrão
    3  Spring  (qua)   pc_cgr_20221005_spring_wed.csv
    4  Summer  (qua)   pc_cgr_20230104_summer_wed.csv
    5  Autumn  (qua)   pc_cgr_20230405_autumn_wed.csv

  --schema-dir 2  Tetuan (Marrocos)
    Use --schema-file 0 para menu interativo.

--- Cenários de VEs (--scenario-dir / --scenario-file) --------------------

  --scenario-dir 1  Boulder
    1  S1  Baseline             evp_bld_s1_baseline.csv
    2  S2  Flexible             evp_bld_s2_flexible.csv
    3  S3  Increased            evp_bld_s3_increased.csv
    4  S4  8 hours              evp_bld_s4_8hours.csv
    5  S5  24 hours             evp_bld_s5_24hours.csv
    6  S6  Baseline Increased   evp_bld_s6_baseline_increased.csv   ← padrão

--- Exemplos — instância única (--run-exec single, padrão) ----------------

  # padrão: cgr winter, S6, fast
  python run_lcvf.py

  # spring, implementação original
  python run_lcvf.py --schema-dir 1 --schema-file 3 --impl original

  # K=5 iterações (convergência parcial)
  python run_lcvf.py --n-vf-iterations 5

--- Exemplos — lote 32 dias (--run-exec 32days) ---------------------------

  python run_lcvf.py --run-exec 32days --scenario s6
  python run_lcvf.py --run-exec 32days --scenario s6 --impl original
"""

import sys
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

import os
import time
from datetime import datetime
from pathlib import Path

from utils.config.cli_args import build_base_parser
from utils.config.run_pipeline_main import run_pipeline
from utils.hybrid.const_hiperparameters import POP_SIZE as _DEFAULT_POP_SIZE, MAX_GEN as _DEFAULT_MAX_GEN

# ===== Defaults (edite aqui) =====

DECIMAL_DIGITS_DEFAULT = 5
FILE_PATTERN_DEFAULT   = '*.csv'
SUBDIR_DEFAULT         = 'NSGAIII'

PATH_ROOT             = './../../'
EV_CHARGING_DIR       = 'Datasets/ProcessedData/Vehicles/'
POWER_CONSUMPTION_DIR = 'Datasets/ProcessedData/Cities/'

SCENARIO_DIR_CHOICE = 0   # 0=menu interativo | 1=Boulder | 2=PaloAlto | 3=Norway
# Boulder: 1=S1 baseline-orig | 2=S2 flexible(rand,seed=42) | 3=S3 increased(3.5×+flex)
#          4=S4 3-turnos-8h   | 5=S5 24h-disponível         | 6=S6 increased(3.5×)+sched-orig
SCENARIOFILE_CHOICE = 0   # 0=menu interativo
SCHEMA_DIR_CHOICE   = 0   # 0=menu interativo | 1=CampoGrande | 2=Tetuan
SCHEMAFILE_CHOICE   = 0   # 0=menu interativo | 1=Baseline 2=Winter 3=Spring 4=Summer 5=Autumn

SCENARIO_DIRS  = {1: "Boulder", 2: "PaloAlto", 3: "Norway"}
SCHEMA_DIRS    = {1: "CampoGrande", 2: "Tetuan"}
SCEN_CHOICES   = [0] + sorted(SCENARIO_DIRS)
SCHEMA_CHOICES = [0] + sorted(SCHEMA_DIRS)

_BATCH_SCENARIO_MAP = {
    's1': 'evp_bld_s1_baseline.csv',
    's2': 'evp_bld_s2_flexible.csv',
    's3': 'evp_bld_s3_increased.csv',
    's4': 'evp_bld_s4_8hours.csv',
    's5': 'evp_bld_s5_24hours.csv',
    's6': 'evp_bld_s6_baseline_increased.csv',
}

_DEFAULT_N_VF_ITERATIONS = 15  # standalone precisa de convergência completa


# =============================================================================
# Execução — instância única
# =============================================================================

def _run_single(data_en, data_ev, inst_name, results_dir, impl: str, n_vf_iterations: int) -> None:
    if impl == 'original':
        from utils.lcvf.run_valley_filling_original import run_valley_filling_original as _vf
    else:
        from utils.lcvf.run_valley_filling import run_valley_filling as _vf

    print(f"\nModo LCVF standalone ({impl}) — instância: {inst_name}")
    os.makedirs(str(results_dir), exist_ok=True)

    t0 = time.time()
    vf_result = _vf(data_en, data_ev, str(results_dir), iterations=n_vf_iterations)
    total_time = time.time() - t0

    prefix = f"{results_dir}/{datetime.now().strftime('%Y%m%d_%H%M')}_lcvf"
    vf_result['tabela_resultados'].to_csv(f"{prefix}_stats.csv", index=False)
    print(f"[lcvf_stats]  {os.path.abspath(prefix + '_stats.csv')}")

    lcvf_peak = vf_result['lcvf_peak']
    print(f"\nLCVF concluído em {total_time:.2f}s  |  Pc final = {lcvf_peak:,.2f} kW")
    print("\nEstatísticas finais:")
    print(f"  impl:               {impl}")
    print(f"  n_vf_iterations:    {n_vf_iterations}")
    print(f"  total_time_seconds: {total_time:.2f}")
    print(f"  lcvf_peak:          {lcvf_peak:.5f}")


# =============================================================================
# Execução — lote 32 dias
# =============================================================================

def _run_batch_mode(args, n_vf_iterations: int) -> None:
    _analysis = str(Path(__file__).parent / 'analysis')
    if _analysis not in sys.path:
        sys.path.insert(0, _analysis)

    import importlib
    b = importlib.import_module('run_batch_32days')

    scenario = getattr(args, 'scenario', 's6') or 's6'
    b.EV_FILE = b.BOULDER_DIR / b.SCENARIO_MAP[scenario]

    gen_dir  = b.GEN_DIR / scenario
    lcvf_dir = b.LCVF_DIR
    subdir   = 'lcvf_standalone' if args.impl == 'original' else 'lcvf_standalone_fast'
    mode_dir = gen_dir / subdir
    mode_dir.mkdir(parents=True, exist_ok=True)

    print(f"Scenario: {scenario}  ({b.EV_FILE.name})")
    print(f"Mode: LCVF K={n_vf_iterations} ({args.impl})  |  exp: generalization/{subdir}\n")
    b.run_lcvf_batch(impl=args.impl, exp_dir=mode_dir, lcvf_dir=lcvf_dir)


# =============================================================================
# Ponto de entrada
# =============================================================================

def main() -> None:
    parser = build_base_parser(
        description=__doc__,
        epilog=(
            "Saída (por execução):\n"
            "  Results/<Cidade>/NSGAIII/<inst>/<ts>_lcvf_stats.csv\n"
            "\n"
            "Execute a partir de Codes/D_NSGAIII/. Passe 0 em qualquer índice para menu."
        ),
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

    parser.add_argument(
        '--impl', choices=['original', 'fast'], default='fast',
        help=(
            'Implementação LCVF (padrão: fast):\n'
            '  original — não-vetorizado, réplica exata do paper (~1800 s/dia)\n'
            '  fast     — vetorizado, para experimentos rápidos (~108 s/dia)'
        ),
    )
    parser.add_argument(
        '--n-vf-iterations', type=int, default=None, metavar='K',
        help=f'Iterações de Valley Filling K. Padrão: {_DEFAULT_N_VF_ITERATIONS} (convergência completa).',
    )

    g_exec = parser.add_argument_group("Execução")
    g_exec.add_argument(
        '--run-exec', choices=['single', '32days'], default='single',
        help='single = instância única (padrão);  32days = lote de 32 dias.',
    )
    g_exec.add_argument(
        '--scenario',
        choices=list(_BATCH_SCENARIO_MAP),
        default='s6',
        metavar='{' + ','.join(_BATCH_SCENARIO_MAP) + '}',
        help='Cenário EV para --run-exec 32days. Padrão: s6.',
    )

    args = parser.parse_args()
    n_vf = args.n_vf_iterations if args.n_vf_iterations is not None else _DEFAULT_N_VF_ITERATIONS

    if args.run_exec == '32days':
        _run_batch_mode(args, n_vf)
        return

    # ── Instância única ────────────────────────────────────────────────────────
    try:
        data_en, data_ev, inst_name, results_dir = run_pipeline(
            path_root=args.path_root,
            ev_dir=args.ev_dir,
            pc_dir=args.pc_dir,
            schema_dir_choice=args.schema_dir,
            schema_file_choice=args.schema_file,
            scenario_dir_choice=args.scenario_dir,
            scenario_file_choice=args.scenario_file,
            file_pattern=args.pattern,
            decimal_digits=args.digits,
            init_mode='lcvf_only',
            pop_size=_DEFAULT_POP_SIZE,
            max_gen=_DEFAULT_MAX_GEN,
        )
        print("[ok]   Dados carregados.")
    except Exception as e:
        print(f"[erro] {e}", file=sys.stderr)
        sys.exit(1)

    print(data_en.head())
    print('\n')
    print(data_ev.head())
    print(f'results_dir: {results_dir}')

    _run_single(data_en, data_ev, inst_name, results_dir, args.impl, n_vf)


if __name__ == '__main__':
    main()
