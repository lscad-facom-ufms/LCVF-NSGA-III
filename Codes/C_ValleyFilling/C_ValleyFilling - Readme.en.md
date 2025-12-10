# C_ValleyFilling

> Project folder `power-charging-ves\Codes\C_ValleyFilling` dedicated to Valley Filling experiments for coordinated charging/discharging of EV fleets. It contains three variations of the algorithm — `classic (CVF)`, `optimistic (OVF)` and `Load Conservation (LCVF)` — applied to different energy consumption scenarios and vehicle profiles.

---

## ✅ Folder Contents (Updated Versions)

- `01 - CVF Classic ValleyFilling.ipynb`  
  Classic implementation (CVF) of Valley Filling according to the base literature. Equalizes the demand profile by shifting load to the valleys, respecting operational limits.

- `02 - OVF OptimisticValleyFilling.ipynb`  
  Optimistic variation (OVF) with parameter configuration aimed at greater curve smoothing (accepts higher aggressiveness in filling the valleys when feasible).

- `03 - LCVF LoadConservationValleyFilling.ipynb`  
  LCVF version that emphasizes load conservation (same total energy predicted/consumed), ensuring that redistributions do not alter the final energy balance.

---

## 📦 Expected Data Structure (Inputs)

```
Datasets/
  ProcessedData/
    Cities/
      CampoGrande/
        pc_cgr_YYYYMMDD_baseline.csv
        ... (other city profiles .csv)
      Tetuan/
        pc_tet_YYYYMMDD_baseline.csv
        ... (other city profiles .csv)
    Vehicles/
      Boulder/
        evp_bld_s1_baseline.csv
        evp_bld_s2_flexible.csv
        evp_bld_s3_increased.csv
        evp_bld_s4_8hours.csv
        evp_bld_s5_24hours.csv
        evp_bld_s6_baseline_increased.csv
        evp_bld_minimum_10evs_extras_columns.csv
        evp_bld_reduced_100evs.csv
      PaloAlto/
        ... (files .csv equivalentes)
```


> **Useful Patterns**  
> Cities: `pc_{city3}_{yyyymmdd}_{slug}.csv` (e.g.: `pc_cgr_20220611_baseline.csv`)  
> Vehicles (Boulder): `evp_bld_{token}.csv` (e.g.: `evp_bld_s1_baseline.csv`)

---


## 🔧 Main Parameters (Uniform across the 3 notebooks)

```python
# Repository root (adjust according to your clone/local setup)
path_root = './../../'  # relative to Codes/C_ValleyFilling

# NON-INTERACTIVE Choices (set to 0 or None for interactive mode with menus)
SCENARIO_DIR_CHOICE  = 1    # 1=Boulder | 2=PaloAlto | 0/None=ask
SCENARIOFILE_CHOICE  = 0    # 1..N chooses vehicles file | 0/None=ask

CITY_DIR_CHOICE      = 1    # 1=CampoGrande | 2=Tetuan | 0/None=ask
CITYFILE_CHOICE      = 1    # 1..N chooses city file | 0/None=ask

ITERATION_COUNT      = 15   # max number of heuristic iterations
DECIMAL_DIGITS       = 5    # numerical rounding in outputs

FILE_PATTERN         = "*.csv"  # filter when listing files
HEURISTIC_ALIAS      = "CVF"    # or "OVF" / "LCVF" as per the notebook
```

**Interactive Mode:** leave `*_CHOICE = 0` or `None` for selection menus to appear.
**Non-Interactive Mode:** define indices (`1..N`) for each choice, and the flow runs without prompting.
---

## ▶️ How to Execute (Step-by-Step)

1. **Open** the desired notebook:
   - `01 - CVF Classic ValleyFilling.ipynb` (CVF)  
   - `02 - OVF OptimisticValleyFilling.ipynb` (OVF)  
   - `03 - LCVF LoadConservationValleyFilling.ipynb` (LCVF)

2. **Adjust `path_root`** to point to the repository root.  
   - If you are in `Codes/C_ValleyFilling`, `./../../` usually works.

3. **Select the input files** (Vehicles and City):
   - **Interactive:** set `SCENARIO_DIR_CHOICE=0`, `SCENARIOFILE_CHOICE=0`, `CITY_DIR_CHOICE=0`, `CITYFILE_CHOICE=0`. The notebook will list folders/files, and you choose from the menu.
   - **Non-Interactive:** set the indices (`1..N`) corresponding to the desired options for each list.

4. (Optional) Adjust `ITERATION_COUNT` (more iterations ⇒ potentially greater smoothing) and `DECIMAL_DIGITS` (comparability between modules).

5. **Execute all cells** (Kernel → Restart & Run All / Run All).

6. **Check the outputs** in the results folder (details below).
---

## 📁 Output Organization

The instance name (**inst_name**) is constructed from the input files, e.g.
`inst_bld_s1_cgr_20220611_baseline`

Artifacts are saved in:

```
Results/<CityName>/VF/<HEURISTIC_ALIAS>/<inst_name>/
```

**Example:**
```
Results/CampoGrande/VF/CVF/inst_bld_s1_cgr_20220611_baseline/
  ├─ Fig_*.png          # generated plots (original vs. smoothed profile, etc.)
  ├─ *.csv              # resulting time series/tabless
  └─ log_*.txt          # (if applicable) execution/diagnostic log
```

> **CityName** comes from the `pc_*.csv` file (e.g.: `CampoGrande`, `Tetuan`).  
> **HEURISTIC_ALIAS** ∈ {`CVF`, `OVF`, `LCVF`} according to the notebook.

---

## 🧠 Differences Between Variations

- **CVF:** Fills *valleys* by shifting load and minimizing peaks (classic balancing).
- **OVF:** Maintains the CVF idea but attempts to **smooth more aggressively** when constraints allow.
- **LCVF:** **Conserves the total energy**; changes **when** to consume, not **how much** enregy to consume overall.

---

## 🛠️ Tips and Diagnostics

- **Path/File Errors** (`FileNotFoundError`): Check `path_root`, the existence of `Datasets/ProcessedData/Cities` e `.../Vehicles`, and the names of the chosen `.csv` files.
- **Instance Check** The printed `inst_name` should reflect the chosen files; use it to navigate to the correct folder in `Results/`.  
- **Interactive vs. Automation:** For reproducible *pipelines* (CI/execução em lote), prefer **non-interactive** mode by fixing indices. For manual exploration, use **interactive** mode.  
- **Iterations:** Increasing `ITERATION_COUNT` can improve smoothing but also execution time.
- **Rounding:** Adjust `DECIMAL_DIGITS` to facilitate diffs between modules (A_PreProcessing → C_ValleyFilling → …).

---

## 🔗 Pipeline Integration

The outputs in `Results/<City>/VF/<Heuristic>/<inst>/` feed the subsequent steps (simulations/optimization). Maintain the naming convention to facilitate tracking across modules.

---

## 📚 Reference

Jian, L.; Zheng, Y.; Shao, Z. *High Efficient Valley-Filling Strategy for Smart Charging of Electric Vehicles*.
