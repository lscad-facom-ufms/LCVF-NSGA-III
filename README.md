# LCVF-NSGA-III

Implementation of the hybrid **LCVF + NSGA-III** algorithm for coordinated electric vehicle (EV) charging. The repository contains three standalone Valley Filling heuristics (C) and the multi-objective VF-NSGA-III optimizer (D).

---

## Repository structure

```
LCVF-NSGA-III/
├── Codes/
│   ├── C_ValleyFilling/           # Standalone Valley Filling heuristics
│   │   ├── 01 - CVF Classic ValleyFilling.ipynb
│   │   ├── 02 - OVF OptimisticValleyFilling.ipynb
│   │   ├── 03 - LCVF LoadConservationValleyFilling.ipynb
│   │   └── 04 - lcvf_fast.py      # Vectorized LCVF script
│   └── D_NSGAIII/                 # VF-NSGA-III hybrid
│       ├── main.py                # Compatibility dispatcher
│       ├── run_lcvf.py            # Standalone LCVF via CLI
│       ├── run_nsga3.py           # VF-NSGA-III hybrid via CLI
│       ├── run_mdpi_experiments.py
│       ├── utils/
│       │   ├── config/            # Pipeline, CLI, I/O
│       │   ├── hybrid/            # Hybrid operators and hyperparameters
│       │   ├── lcvf/              # Sub-algorithms 1 and 2 (vectorized and original)
│       │   ├── nsga/              # NSGA-III implemented from scratch
│       │   └── extras/            # Batch, calibration, ablation, Pareto 3D
│       └── analysis/
│           ├── pareto3D/          # 3D Pareto front figures
│           └── table2/            # Calibration tables (LaTeX)
├── Datasets/
│   ├── OriginalData/              # Raw data (Boulder, PaloAlto, cities)
│   └── ProcessedData/
│       ├── Cities/
│       │   ├── CampoGrande/       # 5 CSV files (baseline + 4 seasons)
│       │   └── Tetuan/
│       └── Vehicles/
│           ├── Boulder/           # S1–S6 available
│           ├── PaloAlto/          # Raw data exists; processed files missing
│           └── Norway/            # Empty directory
└── Results/                       # Created automatically on first run
```

---

## Requirements

- **Python 3.10+** (notebooks use the native `int | None` union syntax)
- Install dependencies:

```bash
pip install -r requirements.txt
```

---

## Available data

| Source | City / Scenario | Status |
|---|---|---|
| Conventional load | CampoGrande, Brazil | Available — 5 CSV files |
| Conventional load | Tetuan, Morocco | Available |
| EVs | Boulder, Colorado (S1–S6) | Available — 6 scenarios |
| EVs | PaloAlto, California | **Missing** — raw data in `OriginalData/`, requires pre-processing |
| EVs | Norway | **Missing** — empty directory |

---

## C — Standalone Valley Filling (`Codes/C_ValleyFilling/`)

### Notebooks (01–03)

Open with Jupyter:

```bash
jupyter notebook "Codes/C_ValleyFilling/01 - CVF Classic ValleyFilling.ipynb"
```

Select city and EV scenario via the variables at the top of the notebook:

```python
CITY_DIR_CHOICE     = 1   # 1=CampoGrande | 2=Tetuan  | 0=interactive menu
CITYFILE_CHOICE     = 2   # 1=Baseline | 2=Winter | 3=Spring | 4=Summer | 5=Autumn
SCENARIO_DIR_CHOICE = 1   # 1=Boulder | 0=interactive menu
SCENARIOFILE_CHOICE = 6   # 1–6 (S1–S6) | 0=interactive menu
```

### Vectorized script (04)

```bash
# Run from any directory — the script resolves the repo root automatically
python "Codes/C_ValleyFilling/04 - lcvf_fast.py"
```

---

## D — VF-NSGA-III hybrid (`Codes/D_NSGAIII/`)

All commands below must be run **from `Codes/D_NSGAIII/`**:

```bash
cd Codes/D_NSGAIII
```

### Standalone LCVF

```bash
# Default: CampoGrande Winter + Boulder S6, vectorized implementation
python run_lcvf.py

# Explicit city and scenario selection
python run_lcvf.py --schema-dir 1 --schema-file 3 --scenario-dir 1 --scenario-file 6

# Original implementation (exact paper replica, ~1800 s/day)
python run_lcvf.py --impl original

# 32-day batch run
python run_lcvf.py --run-exec 32days --scenario s6
```

### VF-NSGA-III hybrid

```bash
# Paper default (pop=10, gen=50, LCVF fast warm-start)
python run_nsga3.py --schema-dir 1 --schema-file 2 --scenario-dir 1 --scenario-file 6

# Ablation: random initialization (no VF warm-start)
python run_nsga3.py --init-mode random --schema-dir 1 --schema-file 2

# Custom pop/gen configuration
python run_nsga3.py --pop-size 50 --max-gen 150

# 32-day batch run
python run_nsga3.py --run-exec 32days --scenario s6
```

### Common CLI arguments

| Argument | Options | Default |
|---|---|---|
| `--schema-dir` | `1`=CampoGrande, `2`=Tetuan, `0`=menu | `0` |
| `--schema-file` | `1`=Baseline, `2`=Winter, `3`=Spring, `4`=Summer, `5`=Autumn | `0` |
| `--scenario-dir` | `1`=Boulder, `0`=menu | `0` |
| `--scenario-file` | `1`–`6` (S1–S6), `0`=menu | `0` |
| `--init-mode` | `lcvf_fast`, `lcvf`, `random` | `lcvf_fast` |
| `--pop-size` | integer | `10` |
| `--max-gen` | integer | `50` |

### Analysis scripts

```bash
# 3D Pareto front figure (~32 min, 4 seasons)
python analysis/pareto3D/run_pareto3d.py
python analysis/pareto3D/gen_figure_pareto3d.py

# Calibration table
python analysis/table2/run_calibration.py
```

---

## Output

Results are saved automatically to:

```
Results/<City>/NSGAIII/<inst_name>/<timestamp>_lcvf_stats.csv
```

where `inst_name` encodes the scenario and city file, e.g.:
`inst_bld_s6_cgr_20220707_winter_thu`.

---

## References

> Souza, G. G., Santos, R. R., & Godoy, R. B. (2025). Optimizing power grids: A valley-filling heuristic for energy-efficient electric vehicle charging. *PLOS ONE*, 20(1), e0316677. https://doi.org/10.1371/journal.pone.0316677

> Jian, L., Zheng, Y., & Shao, Z. (2017). High efficient valley-filling strategy for centralized coordinated charging of large-scale electric vehicles. *Applied Energy*, 186, 46–55.
