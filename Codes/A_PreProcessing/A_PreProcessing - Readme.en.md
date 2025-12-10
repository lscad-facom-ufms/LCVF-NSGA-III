[Guia Geral](./../../readme_geral.md)
[Codes — Guia](./../Codes%20Readme.md)

# A_PreProcessing — Notebook Usage Guide and Details

> **Directory**: `\power-charging-ves\Codes\A_PreProcessing`  
> **Purpose**: to prepare, clean, and standardize data (by city) to feed the baseline scenarios and subsequent simulation/optimization steps (including V2G).

---

## Pipeline Overview

Typical workflow followed across all notebooks:

1) **To read** raw data (by city)
2) **To clean and standardize** (column names, units, date/time formats)
3) **To perform feature engineering** (e.g.: *TimeSlots (TS)*, conventional power `Pconv`, EV demand `PEv`)  
4) **To conduct quick validations** (structures, dimensions, ranges)  
5) **To store** intermediate outputs and/or the **Base Scenario** for each city

> **Frequently Applied Standards**
> - `TS` (TimeSlots) with **144** positions per day when the daily base is **15 min** (e.g.: Campo Grande defines `TS = 1..145`, closing 144 intervals).  
> - Units: power in **kW**, energy in **kWh**.  
> - `Pmax_Tuc = Pconv + PEv` (instantaneous limit estimated for load + EV validation).
> - Creation/normalization of date–time columns and *splits* by day, month, or year when necessary.

---

## Recommended Data Folder Structure

- `Datasets/OriginalData/...` — **raw/original data** (as already used in the notebooks)
- `Datasets/PreparedData/...` — **prepared data** (cleaned/standardized) that serve as **input** for the subsequent phases 
  *(Alternatively, commonly used names include: `ProcessedData/` or `CleanData/`.)*

> **Tip:** keep the relative paths already used in the notebooks, and only adjust the destination of the final outputs to `PreparedData/` if you wish to clearly separate “raw” from “ready-to-use” data.
---

## Notebook Details (Inputs, Transformations, Outputs)

### 01 - AdaptationVF-Boulder (v1).ipynb — *Initial Adaptation (Boulder)*
**Objective:** to simplify and standardize the Boulder EV dataset for use in Valley Filling.

- **Base path:** `Datasets/OriginalData/ElectricVehicle/CityOfBoulder/`
- **Main input:** `00_EV_Charging_Station_Energy_Consumption.csv`
- **Relevant renamings:**
  - `ObjectId → Id`
  - `Start_Date___Time → StartDate`
  - `End_Date___Time → EndDate`
  - `End_Time → EndTime`
  - `Total_Duration__hh_mm_ss_ → TotalDuration (hh:mm:ss)`
  - `Charging_Time__hh_mm_ss_ → ChargingTime (hh:mm:ss)`
  - `Energy__kWh_ → Energy (kWh)`
- **Transformations:**
  - Removal of unused columns
  - Preliminary separation of date/time fields (when necessary)
  - Reorganization of columns to ensure a consistent *schema*
- **Generated outputs**
  - `01_EV_Charging_Station_Adapted.csv`
  - `02_Electric_Vehicle_DateSplit.csv` (variants with date-based *split*)
  - `03_EV_Charging_Jan_2018.csv` (example of monthly subset)
  - `04_EV_Charging_Input_VF.csv` (simplified input for VF)

---

### 02 - AdaptationVF-Boulder (v2).ipynb — *Enhancements (Boulder)*
**Objective:** to refine version 1 and generate artifacts already prepared for time-series analysis and Valley Filling.

- **Base path:** `Datasets/OriginalData/ElectricVehicle/CityOfBoulder/`
- **Main input:** `00_EV_Charging_Station_Energy_Consumption.csv`
- **Renamings:** same as in v1 (above)
- **Additional transformations:**
  - Robust *datetime* conversions (`pd.to_datetime(...)`)
  - Creation of **TimeSlots (TS)** and/or temporal index with reference frequency (mentions of `10T`, well as `H`, `min`, depending on available granularity)
- **Generated outputs:**
  - `05_EV_Charging_TS.csv` (with explicit **TS**)
  - `06_EV_Charging_Input_VF_v2.csv` (refined VF-ready input)

> **Practical use:** prioritize **v2** for scenario generation and algorithmic inputs. Version **v1** remains useful as "an initial cleaning/exploration step".

---

### 03 - Boulder - ScenarioBase.ipynb — *Base Scenario (Boulder)*
**Objective:** to consolidate the **Base Scenario** from the outputs of the Boulder adaptation stage.

- **Typical inputs:** `06_EV_Charging_Input_VF_v2.csv` (from version v2)
- **Transformations:**
  - Assembly of the final scenario *schema* (including standardized power/energy columns)
  - Integrity checks (e.g., TS count, date consistency)
- **Generated outputs:**
  - `07_Boulder_ev_base.csv` (**Base Scenario — Boulder**)

---

### 04 - AdaptationVF-TetuanCity.ipynb — *Adaptation/Standardization (Tetuan City)*
**Objective:** to apply the same standard used for Boulder to the Tetuan City dataset.

- **Base path:** `Datasets/RealData/PowerConsumption/TetuanCity/`
- **Main inputs/outputs:**
  - Input: `00_TetuanCity.csv`
  - Prepared output: `01_TetuanCity_base.csv`
- **Transformations:**
  - Explicit construction of **TimeSlots**
    - `TimeSlot = []` → assigned to `df_en['TS'] = TimeSlot`
  - Standardization of power/energy columns
  - Handling of date/time fields (tokens `H`, `min` indicate temporal normalization)

---

### 05 - Tetuan - ScenarioBase.ipynb — *Base Scenario (Tetuan City)*
**Objective:** to consolidate the **Base Scenario** for Tetuan City from the prepared base file.

- **Input:** `01_TetuanCity_base.csv`
- **Renamings and derived variables:**
  - `PconvTotal → Pconv`
  - Calculation of:
    - `Pmax_Tuc = Pconv + PEv`
- **Generated output:**
  - `pc_tet_20170101_baseline.csv` (**Base Scenario — Tetuan**)

---

### 06 - CampoGrande - ScenarioBase.ipynb — *Base Scenario (Campo Grande)*
**Objective:** to consolidate the **Base Scenario** from real (Campo Grande) measurements.

- **Sources:**
  - `Energisa/Datasets/energisaDemanda.csv` (measured demand)
  - Suggested output path: `Datasets/OriginalData/PowerConsumption/CampoGrande/`
- **Transformations:**
  - Conversion of `DateTime` to `datetime` and **filtering by the day** target (creation of **daily dataset**)
  - Construction of **TimeSlots (TS)**:  
    `adapted_dataset['TS'] = range(1, 145)`  → 144 *timeslots* of 15 minutes
  - Power calculations:
    - `Pconv = round(<measured demand>, 5)`
    - `Pmax_Tuc = round(Pconv + PEv, 5)`
- **Generated output:**
  - `pc_cgr_20220611_baseline.csv` (**Base Scenario — Campo Grande**)

---

## Recommended Execution Order

1) **Boulder**  
   a. `01 - AdaptationVF-Boulder (v1).ipynb` *(optional, for reference)*  
   b. **`02 - AdaptationVF-Boulder (v2).ipynb`** *(preferred)*  
   c. `03 - Boulder - ScenarioBase.ipynb`

2) **Tetuan City**  
   a. `04 - AdaptationVF-TetuanCity.ipynb`  
   b. `05 - Tetuan - ScenarioBase.ipynb`

3) **Campo Grande**  
   a. **Prepare** `Energisa/Datasets/energisaDemanda.csv`  
   b. `06 - CampoGrande - ScenarioBase.ipynb`

> **Note:** if the Boulder v2 dataset has been validated, use `06_EV_Charging_Input_VF_v2.csv` directly to generate `07_Boulder_ev_base.csv`.

---

## Standardization Conventions

- **Columns names:** use `snake_case` when applicable; preserve established technical names (`Pconv`, `PEv`, `Pmax_Tuc`, `TS`, etc.).  
- **Time/time zone:** normalize `datetime`; when combining cities or days, document the time zone and consider converting to the project’s standard time zone (e.g., UTC).
- **Frequency:** maintain *15-minute* resolution for daily scenarios (144 TS) when it is the default; if the source uses `10T` or irregular timestamps, explicitly **resample** and document the procedure.
- **Units:** power in **kW**; energy in **kWh**.  
- **Data quality:** record applied rules for *outlier* handling, missing-value imputation, and duplicate removal.

---

## Environment and Execution

- **Python** ≥ 3.10  
- **JupyterLab/Notebook**
- **Libraries:**: `pandas`, `numpy`, `pyarrow`(for Parquet output), `matplotlib`/`plotly` (optional)

### Optional Installation
```bash
pip install -r requirements.txt
```