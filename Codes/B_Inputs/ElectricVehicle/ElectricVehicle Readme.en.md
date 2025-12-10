[Codes — Guia](./../../../readme_geral.md)

# ElectricVehicle Readme

## Vehicles — City of Boulder (EV Profiles / Cenários S1–S6)

> **Suggested Directory**: `Codes/…/Vehicles/Boulder/`  
> **Base Input**: `Datasets/OriginalData/ElectricVehicle/CityOfBoulder/07_Boulder_ev_base.csv`  
> **Outputs (CSV)**: `Datasets/ProcessedData/Vehicles/Boulder/evp_bld_s{N}_*.csv`  
> **Temporal Granularity**: 144 *TimeSlots* (TS) per day (10 min windows)  
> **Window Columns**: `Start`, `End` (original) → `Start2`, `End2` (adjusted)  
> **Rounding**: numerical values are rounded to 5 decimal places

This directory contains six notebooks that generate electric vehicle (EV) consumption/occupancy profiles for the simulation pipeline. Each notebook reads the base Boulder dataset, applies specific transformations (schedule flexibilization and/or power/energy scaling), and saves a CSV ready for use in subsequent modules (e.g., *Valley Filling*, V2G, NSGA-*).

---

### Scenarios Overview

| Scenario | Notebook | Output (CSV) | What it does | Key Observations |
|---|---|---|---|---|
| **S1 — Baseline** | `evp_bld_s1_baseline.ipynb` | `evp_bld_s1_baseline.csv` | Replicates the dataset without TS modifications; creates `Start2`/`End2` equal to `Start`/`End`. | Useful as a **control group**. Maintains the original occupancy trace. |
| **S2 — Flexible (random)** | `evp_bld_s2_flexible.ipynb` | `evp_bld_s2_flexible.csv` | **Flexibilizes** the connection times(`Start`/`End`) using controlled randomness (fixed seed), saving the result in `Start2`/`End2`. | Introduces EV connection variability. *Seed* documented in the notebook (ex.: `42`) for reproducibility. |
| **S3 — Increased + Flexible** | `evp_bld_s3_increased.ipynb` | `evp_bld_s3_increased.csv` | **Increases consumption/power by 3.5×** and **flexibilizes** `Start`/`End` (random). | Combines increased demand with connection variability. |
| **S4 — 8h Shifts (3 shifts)** | `evp_bld_s4_8hours.ipynb` | `evp_bld_s4_8hours.csv` | **Increases 3,5×** and forces charging windows into **3 8-hour shifts**: **0–8h**, **9–17h**, **18–24h** (adjustments in `Start2`/`End2`). |Emulates per-shift operational policies/slots, useful for grid/operational constraints. |
| **S5 — 24h Full Occupancy** | `evp_bld_s5_24hours.ipynb.ipynb` | `evp_bld_s5_24hours.csv` | **Increases 3,5×** and sets **all vehicles to occupy all 144 TS** (i.e., `Start2=1`, `End2=144`). | **Full-day occupancy** edge case, for network/algorithm **stress tests**.|
| **S6 — Baseline Increased** | `evp_bld_s6_baseline_increased.ipynb` | `evp_bld_s6_baseline_increased.csv` | **Increases 3,5×** EV consumption **without altering** `Start`/`End` (just clones them into `Start2`/`End2`). | Maintains original schedules with higher energy demand. |

> **Notes**  
> - Where "3.5×" is indicated, the consumption/power fields (e.g., `Energy`, `Power`) are multiplied by **3.5**.  
> - The creation of `Start2` and `End2`preserves the originals (`Start`, `End`) and records the windows effectively used in the simulation.
> - In scenarios with randomness, the **seed** is fixed (documented in the notebook) to ensure **reproducibility**.  
> - All notebooks apply `round(5)`before saving.

---

### Expected Structure (paths)

Datasets/
├─ OriginalData/
│ └─ ElectricVehicle/
│ └─ CityOfBoulder/
│ └─ 07_Boulder_ev_base.csv
└─ ProcessedData/
└─ Vehicles/
└─ Boulder/
├─ evp_bld_s1_baseline.csv
├─ evp_bld_s2_flexible.csv
├─ evp_bld_s3_increased.csv
├─ evp_bld_s4_8hours.csv
├─ evp_bld_s5_24hours.csv
└─ evp_bld_s6_baseline_increased.csv


The notebooks assume a relative `path_root` (e.g.: `./../../../../`) to navigate from the codes directory to `Datasets/`. Adjust if your structure differs.

---

### How to Run

1. **Open** the desired scenario's notebook (`.ipynb`) in Jupyter/VS Code.
2. **Confirm** the input/output paths at the top (variables `path_root`, `path_boulder_base`, `path_boulder_scenarios` and `file_csv`).  
3. **Run all cells**.  
4. **Verify the output** that was generated `Datasets/ProcessedData/Vehicles/Boulder/`.  

> Typical dependencies: `pandas`, `numpy`, and, in some scenarios, `matplotlib`/`random`.

---

### Best Practices and Integration

- **Naming**: Files follow the `evp_bld_s{N}_{slug}.csv` pattern (e.g.: `evp_bld_s4_8hours.csv`), aligned with the repo's general standard for *Vehicles*.  
- **Versioning**: When changing parameters, consider suffixing with `_v2`, `_v3` etc., keeping the originals for traceability.
- **Pipeline**: The CSVs produced here fees directly into the simulation/optimization modules (e.g., *Valley Filling*, V2G and NSGA-* stages).  
- **Documentation**: Describe changes to seeds, flexibillization ranges, and shift rules (S4) int the *commit message*- this facilitates the reproduction of results.
---

### Quick Checklist

- [ ] `07_Boulder_ev_base.csv` available at the expected path.  
- [ ] `path_root` and output folders checked.  
- [ ] Seed fixed where randomness is present (S2, S3).  
- [ ] CSV generated with `round(5)` and correct `Start2`/`End2` columns. 
- [ ] File named according to the scenario pattern.

---
