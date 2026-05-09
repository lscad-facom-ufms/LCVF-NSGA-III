#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
run_nsga3.py — Híbrido VF-NSGA-III para carregamento coordenado de VEs.

Executa Valley Filling (warm-start) + NSGA-III em instância única ou lote
de 32 dias. Resultados salvos em Results/<Cidade>/NSGAIII/.

--- Inicialização (--init-mode) -------------------------------------------

  lcvf_fast — warm-start com Valley Filling vetorizado  [padrão]
  lcvf      — warm-start com Valley Filling original (K=n_vf_iterations)
  random    — população totalmente aleatória (ablação sem VF)

--- Configuração pop_size × max_gen (--exp-config) ------------------------

  1  pop= 10,  gen= 50   (~2 min)   ← padrão do artigo
  2  pop= 20,  gen=100   (~8 min)
  3  pop= 50,  gen=150   (~20 min)
  4  pop=100,  gen=200   (~45 min)
  5  todas as combinações sequencialmente
  Omitir = padrão do artigo (p=10, g=50).
  --pop-size / --max-gen sobrescrevem --exp-config.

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

  # padrão do artigo (p=10, g=50, init=lcvf_fast)
  python run_nsga3.py --schema-dir 1 --schema-file 2 --scenario-dir 1 --scenario-file 6

  # init LCVF clássico
  python run_nsga3.py --init-mode lcvf --schema-dir 1 --schema-file 3

  # ablação random init, config 2 (pop=20, gen=100)
  python run_nsga3.py --init-mode random --exp-config 2 --schema-dir 1 --schema-file 3

  # pop/gen customizados
  python run_nsga3.py --pop-size 30 --max-gen 120

--- Exemplos — lote 32 dias (--run-exec 32days) ---------------------------

  # NSGA-III com LCVF fast warm-start, cenário S6, padrão do artigo
  python run_nsga3.py --run-exec 32days --scenario s6

  # init LCVF clássico
  python run_nsga3.py --run-exec 32days --scenario s6 --init-mode lcvf

  # ablação random init
  python run_nsga3.py --run-exec 32days --scenario s6 --init-mode random
"""

import sys
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

from pathlib import Path

from utils.config.cli_args import build_base_parser
from utils.config.run_pipeline_main import run_pipeline
from utils.hybrid.run_hybrid_optimization import run_hybrid_optimization
from utils.config.experiment_pop_gen import EXPERIMENT_CONFIGS, run_experiments_with_data
from utils.hybrid.const_hiperparameters import (
    POP_SIZE as _DEFAULT_POP_SIZE,
    MAX_GEN  as _DEFAULT_MAX_GEN,
    MUTATION_RATE  as _DEFAULT_MR,
    CROSSOVER_RATE as _DEFAULT_CR,
    HYBRID_RATIO   as _DEFAULT_HR,
    REF_PARTITIONS as _DEFAULT_RP,
)

# ===== Defaults (edite aqui) =====

DECIMAL_DIGITS_DEFAULT = 5
FILE_PATTERN_DEFAULT   = '*.csv'
SUBDIR_DEFAULT         = 'NSGAIII'

INIT_MODE_DEFAULT = 'lcvf_fast'

# Configuração de pop_size × max_gen para execução direta
# 1  → pop=10,  gen=50  (padrão do artigo)
EXP_CHOICE = 1

PATH_ROOT             = './../../'
EV_CHARGING_DIR       = 'Datasets/ProcessedData/Vehicles/'
POWER_CONSUMPTION_DIR = 'Datasets/ProcessedData/Cities/'

# CONFIG ÚNICA (modo não interativo)
# 0  → exibe menu interativo
# >0 → seleciona pelo índice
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


# =============================================================================
# Menu interativo — pop_size × max_gen
# =============================================================================

def _choose_experiment_config(choice: int):
    """
    Retorna (pop_size, max_gen) ou 'all'.
    Se choice==0, exibe menu interativo.
    """
    if 1 <= choice <= len(EXPERIMENT_CONFIGS):
        cfg = EXPERIMENT_CONFIGS[choice - 1]
        return cfg['pop_size'], cfg['max_gen']
    if choice == len(EXPERIMENT_CONFIGS) + 1:
        return 'all'

    print("\n=== Configuração do Experimento (pop_size × max_gen) ===")
    for i, cfg in enumerate(EXPERIMENT_CONFIGS, start=1):
        marker = '  ← padrão do artigo' if i == 1 else ''
        est = cfg.get('est_time', '')
        print(f"  {i}. pop_size={cfg['pop_size']:>3},  max_gen={cfg['max_gen']:>3}  ({est}){marker}")
    n = len(EXPERIMENT_CONFIGS)
    print(f"  {n + 1}. Todas  — executa as {n} combinações sequencialmente")

    while True:
        raw = input(f"Escolha [1-{n + 1}]: ").strip()
        if raw.isdigit():
            opt = int(raw)
            if 1 <= opt <= n:
                cfg = EXPERIMENT_CONFIGS[opt - 1]
                return cfg['pop_size'], cfg['max_gen']
            if opt == n + 1:
                return 'all'
        print(f"  Opção inválida. Digite um número entre 1 e {n + 1}.")


# =============================================================================
# Execução — lote 32 dias
# =============================================================================

def _run_batch_mode(args) -> None:
    _analysis = str(Path(__file__).parent / 'analysis')
    if _analysis not in sys.path:
        sys.path.insert(0, _analysis)

    import importlib
    b = importlib.import_module('run_batch_32days')

    pop_size = args.pop_size if args.pop_size is not None else _DEFAULT_POP_SIZE
    max_gen  = args.max_gen  if args.max_gen  is not None else _DEFAULT_MAX_GEN
    scenario = args.scenario if args.scenario is not None else 's6'

    b.POP_SIZE     = pop_size
    b.MAX_GEN      = max_gen
    b.SCENARIO_TAG = scenario
    b.EV_FILE      = b.BOULDER_DIR / b.SCENARIO_MAP[scenario]

    effective_gen_dir  = b.GEN_DIR / scenario
    effective_lcvf_dir = b.LCVF_DIR

    nsga3_kwargs = {}
    if args.init_mode       is not None: nsga3_kwargs['init_mode']       = args.init_mode
    if args.mutation_rate   is not None: nsga3_kwargs['mutation_rate']   = args.mutation_rate
    if args.crossover_rate  is not None: nsga3_kwargs['crossover_rate']  = args.crossover_rate
    if args.hybrid_ratio    is not None: nsga3_kwargs['hybrid_ratio']    = args.hybrid_ratio
    if args.ref_partitions  is not None: nsga3_kwargs['ref_partitions']  = args.ref_partitions
    if args.n_vf_iterations is not None: nsga3_kwargs['n_vf_iterations'] = args.n_vf_iterations

    def _f(v): return str(v).replace('.', '')
    eff_mr = args.mutation_rate  if args.mutation_rate  is not None else _DEFAULT_MR
    eff_hr = args.hybrid_ratio   if args.hybrid_ratio   is not None else _DEFAULT_HR
    eff_rp = args.ref_partitions if args.ref_partitions is not None else _DEFAULT_RP
    eff_cr = args.crossover_rate if args.crossover_rate is not None else _DEFAULT_CR

    exp_name = (
        f'p{pop_size}_g{max_gen}'
        f'_mr{_f(eff_mr)}_hr{_f(eff_hr)}'
        f'_rp{eff_rp}_cr{_f(eff_cr)}'
    )
    mode_dir = effective_gen_dir / exp_name / 'nsga3'
    mode_dir.mkdir(parents=True, exist_ok=True)

    init_mode_arg = args.init_mode or INIT_MODE_DEFAULT
    nsga3_kwargs['init_mode'] = init_mode_arg

    print(f"Scenario: {scenario}  ({b.EV_FILE.name})")

    if init_mode_arg == 'random':
        print(f"Mode: VF-NSGA-III random  (p={pop_size}, g={max_gen})  |  exp: {exp_name}/nsga3\n")
        b.run_random_batch(exp_dir=mode_dir, **nsga3_kwargs)
    else:
        print(f"Mode: VF-NSGA-III  (p={pop_size}, g={max_gen}, init={init_mode_arg})  |  exp: {exp_name}/nsga3\n")
        b.run_nsga3_batch(exp_dir=mode_dir, **nsga3_kwargs)


# =============================================================================
# Ponto de entrada
# =============================================================================

def main() -> None:
    parser = build_base_parser(
        description=__doc__,
        epilog=(
            "Saída (por execução):\n"
            "  Results/<Cidade>/NSGAIII/<inst>/<ts>_hybrid_stats.csv\n"
            "  Results/<Cidade>/NSGAIII/<inst>/<ts>_hybrid_gen_history.csv\n"
            "  Results/<Cidade>/NSGAIII/<inst>/<ts>_hybrid_pareto_front.csv\n"
            "  Results/<Cidade>/NSGAIII/<inst>/<ts>_hybrid_convergence.png\n"
            "  Results/<Cidade>/NSGAIII/<inst>/Fig_NSGA3_best_f*.png\n"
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

    # ── Inicialização e hiperparâmetros ────────────────────────────────────────
    g_nsga = parser.add_argument_group("NSGA-III — Inicialização e hiperparâmetros")
    g_nsga.add_argument(
        '--init-mode', default=INIT_MODE_DEFAULT,
        choices=['lcvf', 'lcvf_fast', 'random'],
        help=(
            'Modo de inicialização da população (padrão: lcvf_fast):\n'
            '  lcvf_fast — warm-start com Valley Filling vetorizado\n'
            '  lcvf      — warm-start com Valley Filling original (K=n_vf_iterations)\n'
            '  random    — população totalmente aleatória (sem VF)'
        ),
    )
    g_nsga.add_argument(
        '--exp-config', type=int, default=None, metavar='N',
        help=(
            'Configuração pop_size × max_gen:\n'
            '  1  pop= 10,  gen= 50  (~2 min)   ← padrão do artigo\n'
            '  2  pop= 20,  gen=100  (~8 min)\n'
            '  3  pop= 50,  gen=150  (~20 min)\n'
            '  4  pop=100,  gen=200  (~45 min)\n'
            '  5  todas as combinações sequencialmente\n'
            'Omitir = padrão do artigo. Sobrescrito por --pop-size / --max-gen.'
        ),
    )
    g_nsga.add_argument('--pop-size',       type=int,   default=None, metavar='N',
                        help=f'Tamanho da população. Padrão: {_DEFAULT_POP_SIZE}.')
    g_nsga.add_argument('--max-gen',        type=int,   default=None, metavar='N',
                        help=f'Gerações máximas. Padrão: {_DEFAULT_MAX_GEN}.')
    g_nsga.add_argument('--mutation-rate',  type=float, default=None, metavar='F',
                        help=f'Taxa de mutação por veículo. Padrão: {_DEFAULT_MR}.')
    g_nsga.add_argument('--crossover-rate', type=float, default=None, metavar='F',
                        help=f'Taxa de crossover. Padrão: {_DEFAULT_CR}.')
    g_nsga.add_argument('--hybrid-ratio',   type=float, default=None, metavar='F',
                        help=f'Fração de indivíduos VF. Padrão: {_DEFAULT_HR}.')
    g_nsga.add_argument('--ref-partitions', type=int,   default=None, metavar='N',
                        help=f'Partições de referência NSGA-III (H). Padrão: {_DEFAULT_RP}.')
    g_nsga.add_argument('--n-vf-iterations', type=int,  default=None, metavar='K',
                        help='Iterações de Valley Filling (warm-up). Padrão: N_VF_ITERATIONS (const_hiperparameters.py).')

    # ── Escopo de execução ─────────────────────────────────────────────────────
    g_exec = parser.add_argument_group("Execução")
    g_exec.add_argument(
        '--run-exec', choices=['single', '32days'], default='single',
        help=(
            'Escopo de execução (padrão: single):\n'
            '  single — instância única. Usa --schema-* e --scenario-*.\n'
            '  32days — lote de 32 dias (amostra estratificada por estação). Usa --scenario.'
        ),
    )
    g_exec.add_argument(
        '--scenario',
        choices=list(_BATCH_SCENARIO_MAP),
        default='s6',
        metavar='{' + ','.join(_BATCH_SCENARIO_MAP) + '}',
        help='Cenário EV para --run-exec 32days. Padrão: s6.',
    )

    args = parser.parse_args()

    # ── Modo lote (32 dias) ────────────────────────────────────────────────────
    if args.run_exec == '32days':
        _run_batch_mode(args)
        return

    # ── Modo instância única ───────────────────────────────────────────────────
    if args.pop_size is not None or args.max_gen is not None:
        _pop = args.pop_size if args.pop_size is not None else _DEFAULT_POP_SIZE
        _gen = args.max_gen  if args.max_gen  is not None else _DEFAULT_MAX_GEN
        exp_config = (_pop, _gen)
    else:
        _exp_choice = args.exp_config if args.exp_config is not None else EXP_CHOICE
        exp_config = _choose_experiment_config(_exp_choice)

    try:
        _pop = exp_config[0] if exp_config != 'all' else _DEFAULT_POP_SIZE
        _gen = exp_config[1] if exp_config != 'all' else _DEFAULT_MAX_GEN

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
            init_mode=args.init_mode,
            pop_size=_pop,
            max_gen=_gen,
        )
        print("[ok]   Execução concluída.")
    except Exception as e:
        print(f"[erro] {e}", file=sys.stderr)
        sys.exit(1)

    print(data_en.head())
    print('\n')
    print(data_ev.head())
    print(f'results_dir: {results_dir}')

    if exp_config == 'all':
        all_configs = [{'pop_size': _DEFAULT_POP_SIZE, 'max_gen': _DEFAULT_MAX_GEN}] + EXPERIMENT_CONFIGS
        run_experiments_with_data(
            data_en, data_ev, inst_name, results_dir,
            init_mode=args.init_mode,
            configs=all_configs,
            n_vf_iterations=args.n_vf_iterations,
        )
    else:
        pop_size, max_gen = exp_config
        results = run_hybrid_optimization(
            data_en,
            data_ev,
            inst_name,
            results_dir=results_dir,
            output_dir='results',
            init_mode=args.init_mode,
            pop_size=pop_size,
            max_gen=max_gen,
            mutation_rate=args.mutation_rate,
            crossover_rate=args.crossover_rate,
            hybrid_ratio=args.hybrid_ratio,
            ref_partitions=args.ref_partitions,
            n_vf_iterations=args.n_vf_iterations,
        )

        print("\nEstatísticas finais:")
        for key, value in results['stats'].items():
            print(f"  {key}: {value}")


if __name__ == '__main__':
    main()
