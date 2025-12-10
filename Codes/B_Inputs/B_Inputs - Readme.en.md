
[Codes — Guia](./../../readme_geral.md)
├─ [PowerConsumption — Guia](./PowerConsumption/PowerConsumption%20Readme.md)
└─ [ElectricVehicle — Guia](./ElectricVehicle/ElectricVehicle%20Readme.md)

# B_Inputs — Overview & Query Guide

> **Directory**: `power-charging-ves\Codes\B_Inputs`  
> **Objective**: To centralize the pipeline's **base inputs**  (profiles for **Electric Vehicles** andd **Power Consumption** per city/day), already **standardizes to 144 time slots (TS) of 10 min** and ready for use in subsequent modules (*Valley Filling*, V2G, NSGA-III).

---

## 📁 Module Structure

```
B_Inputs/
├─ ElectricVehicle/           # EV profiles (Scenarios S1–S6) derived from the Boulder dataset
│  └─ ElectricVehicle Readme.md
└─ PowerConsumption/          # Consume profiles per city/day (e.g.: Campo Grande)
   └─ PowerConsumption Readme.md
```

- **Details and step-by-step** are in the *specific readmes* for each subfolder:  
  - **EV** → [`./ElectricVehicle/ElectricVehicle Readme.md`](./ElectricVehicle/ElectricVehicle%20Readme.md)  
  - **Consumption** → [`./PowerConsumption/PowerConsumption Readme.md`](./PowerConsumption/PowerConsumption%20Readme.md)

---

## 🧩 What This Module Delivers (Overview)

### 1) ElectricVehicle (EV Profiles)
- Generation of **S1–S6 scenarios** with variations in connection windows (`Start2`/`End2`) and/or power/energy scaling.  
- **Outputs** (CSV) in `Datasets/ProcessedData/Vehicles/Boulder/evp_bld_s{N}_{slug}.csv`.  
- **Granularity**: 144 TS/day (10 min).  
- **Usage**: Feeds the *Valley Filling*, V2G stages e optimization modules.

### 2) PowerConsumption (Consumption by City/Day)
- Selection of a **target day** from the city's time series data (e.g.: Campo Grande), normalizing it to **10 min** with 144 TS.  
- **Outputs** (CSV) in `Datasets/ProcessedData/Cities/{CityName}/pc_{city3}_{yyyymmdd}_{season}_{dow}.csv` (or `_baseline.csv`).  
- **Columns**: `TS`, `Time`, `Pconv`, `PEv`(=0 at origin), `Pmax_Tuc = Pconv + PEv`.  
- **Usage**: Grid demand baseline upon which EV loads will be allocated.

> 💡 **Why 144 TS?**  
> Standardizing the time step to 10 min per day (24×6) simplifies the integration between consumption and EV profiles.

---

## 🏷️ Naming Conventions (Summary)

### Vehicles
- **Pattern**: `evp_bld_s{N}_{slug}.csv`  
  Examples: `evp_bld_s1_baseline.csv`, `evp_bld_s4_8hours.csv`, `evp_bld_s6_baseline_increased.csv`.

### Power Consumption (Cities)
- **Pattern**: `pc_{city3}_{yyyymmdd}[_{season}_{dow}][_vN].csv`  
  Examples: `pc_cgr_20230405_autumn_wed.csv`, `pc_cgr_20220611_baseline.csv`, `pc_cgr_20230405_autumn_wed_v2.csv`.

> **city3**: 3-letter city code (e.g.: Campo Grande → `cgr`).  
> **season**: `summer | autumn | winter | spring` — **dow**: `mon…sun`.

---

## 🔗 Pipeline Integration

1. Choose an **EV profile** (S1–S6) and a city **consumption day**. 
2. Ensure the files are in `Datasets/ProcessedData/Vehicles/...` and `Datasets/ProcessedData/Cities/...`.  
3. From this point on, the **C_ValleyFilling**, **V2G** and **optimization (NSGA-III)** modules consume these CSVs directly.

Typical flow:
```
PowerConsumption (pc_*.csv) + ElectricVehicle (evp_*.csv)
                 └──> C_ValleyFilling / V2G / NSGA-III
```

---

## 🗂️ Example Data Organization (Suggested)

```
Datasets/
├─ OriginalData/
│  ├─ ElectricVehicle/CityOfBoulder/07_Boulder_ev_base.csv
│  └─ PowerConsumption/CampoGrande/energisaDemanda.csv
└─ ProcessedData/
   ├─ Vehicles/Boulder/
   │  ├─ evp_bld_s1_baseline.csv
   │  ├─ evp_bld_s4_8hours.csv
   │  └─ evp_bld_s6_baseline_increased.csv
   └─ Cities/CampoGrande/
      ├─ pc_cgr_20220707_winter_thu.csv
      ├─ pc_cgr_20230104_summer_wed.csv
      └─ pc_cgr_20230405_autumn_wed.csv
```

---

## ✅ Quick Checklist (Before running downstream modules)

- [ ] **EV**: Chosen scenario (S1–S6) and CSV present in `ProcessedData/Vehicles/Boulder/`  
- [ ] **Consumption**: Selected day and CSV present in `ProcessedData/Cities/{City}/`  
- [ ] Both files have **144 rows (TS=1..144)** and consistent timestamps
- [ ] Naming conventions applied (facilitates scripts, logs, and auditing)

---

## 📘 Minimal Glossary

- **bld** → **Boulder EV** profiles 
- **cgr** → city of **Campo Grande**  
- **s1…s6** → vehicles **scenarios** 
- **TS** → *time slot* of 10 min (1..144)  
- **Pconv** → conventional consumption (kW)  
- **PEv** → EV load (origin=0; will be filled by allocation modules)
- **Pmax_Tuc** → instantaneous sum `Pconv + PEv`

---

> For detailed instructions (parameters, scripts, and modeling decisions), consult the *readmes* below: 
> - [`./ElectricVehicle/ElectricVehicle Readme.md`](./ElectricVehicle/ElectricVehicle%20Readme.md)  
> - [`./PowerConsumption/PowerConsumption Readme.md`](./PowerConsumption/PowerConsumption%20Readme.md)