# PowerConsumption Readme


## Campo Grande (CG/MS)  

> **Directory**  
> `power-charging-ves\Codes\B_Inputs\PowerConsumption\CampoGrande`  
> **Target Readme**  
> `power-charging-ves\Codes\B_Inputs\PowerConsumption\PowerConsumption Readme.md`

This directory contains notebooks for preparing the Campo Grande (CG/MS) power consumption profile on a daily basis, already in the format expected by the next steps (Valley Filling, NSGA-III, etc.). Each notebook reads the original utility time series, selects a day (target_date), and generates a normalized CSV with 10-minute time slots (TS).

---

### 📦 What's in this directory

#### Notebooks by season & day of the week
| Notebook | Estação | Dia da semana | `target_date` |
|---|---|---:|---:|
| `pc_cgr_20220707_winter_thu.ipynb` | winter | thu | 2022-07-07 |
| `pc_cgr_20221005_spring_wed.ipynb` | spring | wed | 2022-10-05 |
| `pc_cgr_20230104_summer_wed.ipynb` | summer | wed | 2023-01-04 |
| `pc_cgr_20230405_autumn_wed.ipynb` | autumn | wed | 2023-04-05 |

> The notebooks above follow the same logic: they define `target_date`, `season` and `dow`,extract the corresponding day from the original dataset, and **save the adapted CSV** to `Datasets/ProcessedData/Cities/CampoGrande/`.

---

### 🧭 High-Level Workflow (per notebook)

1. **Path Definition**  
   - **Source (raw):** `Datasets/OriginalData/PowerConsumption/CampoGrande/energisaDemanda.csv`  
   - **Output (processed):** `Datasets/ProcessedData/Cities/CampoGrande/`

2. **Day Selection (target_date)**  
   - E.g.: `target_date = '2023-04-05'` → becomes the key `selected_day_display = '20230405'`.

3. **Adapted Dataset Construction**  
   - Creates `TS = 1..144` (10 min slots / 24h).  
   - Converts the original `DateTime` and **filters for the target day only** (`== target_date`).  
   - Alternating sample of the original (`index % 2 == 1`)to maintain a 10 min step (when the raw series is in 5 min).
   - Columns generated:
     - `TS`: index from 1 to 144 (10 min).
     - `Time`: string in `HH:MM` format.  
     - `Pconv`: conventional consumption of the day (kW) — derived from `SomaTotal P(kW)` from the original file. 
     - `PEv`: initialized to `0` (placeholder for EV loads).
     - `Pmax_Tuc`: `Pconv + PEv` (instantaneous total for subsequent steps).

4. **Saving the output CSV**  
   - Standard (option 1 — **baseline**):  
     `Datasets/ProcessedData/Cities/CampoGrande/pc_cgr_{yyyymmdd}_baseline.csv`  
   - Standard (option 2 — **season + day of the week**):  
     `Datasets/ProcessedData/Cities/CampoGrande/pc_cgr_{yyyymmdd}_{season}_{dow}.csv`

---

### 🧾 Naming convention (city files)

- **Recommended pattern:**:  
  `pc_{city3}_{yyyymmdd}[_{season}_{dow}][_vN].csv`

- **Examples**  
  - `pc_cgr_20230405_autumn_wed.csv`  
  - `pc_cgr_20220611_baseline.csv`  
  - `pc_cgr_20230405_autumn_wed_v2.csv`

- **Suggested Regex**  
  ```
  ^pc_[a-z]{3}_[0-9]{8}(?:_(summer|autumn|winter|spring)_(mon|tue|wed|thu|fri|sat|sun))?(?:_v[0-9]+)?\.csv$
  ```

> **city3** for Campo grande is `cgr`.

---

### ▶️ How to run

> **Prerequisite**: Python 3.x, Jupyter, pandas, numpy, matplotlib.  
> **Precondition**: the **original** file `energisaDemanda.csv` must exist in
> `Datasets/OriginalData/PowerConsumption/CampoGrande/`

1. **Open** the desired notebook (e.g., `pc_cgr_20230405_autumn_wed.ipynb`).
2. **Adjust** these parameters (if necessary):
   - `target_date = 'AAAA-MM-DD'` (target day's date)
   - `season = 'autumn' | 'winter' | 'spring' | 'summer'`
   - `dow = 'mon' | 'tue' | 'wed' | 'thu' | 'fri' | 'sat' | 'sun'`
3. **Run all cells**.
4. **Check the output** in:  
   `Datasets/ProcessedData/Cities/CampoGrande/pc_cgr_{yyyymmdd}_{season}_{dow}.csv`  
   *(or `_baseline.csv`, if using the baseline variant).*

---

### 📚 Generated CSV Schema

| Columns | Type | Description |
|---|---|---|
| `TS` | int | Time slot (1..144) in 10 min steps |
| `Time` | string | Time in `HH:MM` format |
| `Pconv` | float | Conventional consumption of the day (kW) |
| `PEv` | float | EV load (initially 0; filled in later)  |
| `Pmax_Tuc` | float | Sum `Pconv + PEv` (instantaneous total) |

---

### 🔧 Common questions (FAQ)

- **The original dataset is in 5 min intervals. Why only 144 rows in the adapted one?**  
  The notebook performs an **alternating sampling** (`index % 2 == 1`) to **10 min** intervals, resulting in 144 TS.

- **Where do I adjust the target date (target_date)?**  
  At the top of the notebook (configuration cells). E.g.: `target_date = '2023-04-05'`.

- **I want to save as `_baseline.csv` instead of `{season}_{dow}`.**  
  Use **option 1 (baseline)** in the "filename" block of the notebook.

- **What if I want another city?**  
  Create an analogous folder and replicate the structure, adjusting `city3`, the original CSV path, and the naming convention.

---

### 🗂️ Suggested organization in the data repository

```
Datasets/
 ├─ OriginalData/
 │   └─ PowerConsumption/
 │       └─ CampoGrande/
 │           └─ energisaDemanda.csv
 └─ ProcessedData/
     └─ Cities/
         └─ CampoGrande/
             ├─ pc_cgr_20220707_winter_thu.csv
             ├─ pc_cgr_20221005_spring_wed.csv
             ├─ pc_cgr_20230104_summer_wed.csv
             └─ pc_cgr_20230405_autumn_wed.csv
```

---

### ✅ Quick Checklist

- [ ] `energisaDemanda.csv` present in the original path  
- [ ] `target_date`, `season`, `dow` defined
- [ ] Execution completed without errors  
- [ ] CSV generated in `ProcessedData/Cities/CampoGrande/` with the standard name
- [ ] Columns (`TS`, `Time`, `Pconv`, `PEv`, `Pmax_Tuc`) checked

---

> **Note** This readme documents the **city of Campo Grande**. For other cities, adopt **the same convention** (`pc_{city3}_...`) and **the same pipeline** (day selection, normalization & saving).
