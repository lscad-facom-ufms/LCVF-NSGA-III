# Naming Convention — Datasets and Instances

```
ProcessedData/
├── Cities/
│  ├── CampoGrande/
│  │  ├── pc\_{city}\_{YYYYMMDD}\_{season}\_{dayofweek}.csv
│  │  ├── pc_cgr_20220611.csv
│  │  ├── pc_cgr_20220707_winter_wed.csv
│  │  ├── pc_cgr_20221005_spring_wed.csv
│  │  └── ... 
│  ├── Tetuan/
│  │  ├── pc_tet_20170101.csv
│  │  └── ... 
└── Vehicles/
   └── Boulder/
      ├── evp\_{city}\_s{n}\_{name}.csv
      ├── evp_bld_s1_baseline.csv
      ├── evp_bld_s2_flexible.csv
      ├── evp_bld_s3_increased.csv
      ├── evp_bld_s4_8hours.csv
      ├── evp_bld_s5_24hours.csv
      ├── evp_bld_s6_baseline_increased.csv
      └── ... 



└── 3_Instances/
│  ├── CampoGrande/
│  │  ├── inst_s{n}_{city}_{YYYYMMDD}_{season}_{dayofweek}.csv
│  │  ├── inst_cgr_20220707_winter_wed__s3.csv
│  │  └── ...
│  └── Tetuan/
│  │  ├── inst_s1_tetuan_20170101.csv
│  │  ├── inst_s2_tetuan_20170101.csv
│  │  ├── inst_s3_tetuan_20170101.csv
│  │  ├── inst_s4_tetuan_20170101.csv
│  │  ├── inst_s5_tetuan_20170101.csv
│  │  └── ...
```


## 0) General Rules
- **Format**: `snake_case`, **lowercase** and **no accents**.
- **Separator**: `_` (underscore). No spaces or hyphens.
- **Dates**: `YYYYMMDD` (4-digit year, 2-digit month, 2-digit day).
- **Optional Fields** must be **omitted entirely** (no "none" or double `__`).
- **Version** (when applicable): `vN` (e.g.: `v1`, `v2`) **at the end**.
- **Cities**: 3-letter codes (Table A).
- **Seasons* and **Days of the Week**: use codes (Tables B and C) and **do not mix languages**.
- **EV Scenarios (S1..S6)**: `s{n}` + a **short slug** (`baseline`, `flexible`, `increased`, etc.).
- **Extensions**: tabular data `.csv` (or `.parquet` with the same prefix); manifests `.json`.

---

## 1) Code Tables 

**Table A — Cities**
- `cgr` = Campo Grande  
- `tet` = Tetuan  
> New cities: 3 letters, no accents (e.g.: São Paulo → `spl`).

**Table B — Seasons (Stardardized PT-EN)**
- `summer` = verão  
- `autumn` = outono  
- `winter` = inverno  
- `spring` = primavera

**Table C — Days of the Week (English Abbreviations)**
- `mon` `tue` `wed` `thu` `fri` `sat` `sun`

---

## 2) `Data/Cities/` — City Profiles

**Pattern (with optional fields):**

`pc_{city3}_{yyyymmdd}_[{season}_{dow}][_vN].csv`

- `pc` = **p**ower/**c**ity (fixed prefix)  
- `{city3}` = Table A code 
- `{yyyymmdd}` = reference date 
- `{season}` + `{dow}` = optional fields (appear together)  
- `_vN` = version (optional)

**Validation Regex**

`^pc_[a-z]{3}[0-9]{8}(?:(summer|autumn|winter|spring)_(mon|tue|wed|thu|fri|sat|sun))?(?:_v[0-9]+)?.csv$`


**Valid Examples**
- `pc_cgr_20220611.csv`  
- `pc_cgr_20220707_winter_wed.csv`  
- `pc_cgr_20221005_spring_wed_v2.csv`  
- `pc_tet_20170101.csv`

---

## 3) `Data/Vehicles/` — EV Profiles/Transformations

**Pattern:**

`evp_bld_s{n}_{slug}[_vN].csv`

- `evp` = **e**lectric **v**ehicle **p**rofile  
- `bld` = Boulder family 
- `s{n}` = 1..6  
- `{slug}` = short descriptive alias (no spaces)
- `_vN` = version (optional)

**Regex:**

`^evp_bld_s[1-6]_[a-z0-9]+(?:_v[0-9]+)?.csv$`

**Suggested Mapping S1..S6:**

- S1: `baseline`  
- S2: `flexible`  
- S3: `increased` (optional: `increased3p5x`)  
- S4: `8hours`  
- S5: `24hours`  
- S6: `baseline_increased` *(corrects the typo "incresead")*

**Valid Examples**

- `evp_bld_s1_baseline.csv`  
- `evp_bld_s2_flexible.csv`  
- `evp_bld_s3_increased.csv`  
- `evp_bld_s4_8hours.csv`  
- `evp_bld_s5_24hours.csv`  
- `evp_bld_s6_baseline_increased.csv`

---

## 4) `Data/Instances/` — Combinations

Organize by human-readable city name (`CampoGrande/`, `Tetuan/`). 
Inside, two file types:

### 4.1 Combination Manifest

**Name Pattern**

- `{CityName}` = PascalCase, no accents (`CampoGrande`, `Tetuan`)  
- `{season?}` = optional (`winter`, `summer`, ...)  
- `{sN}` = `s1`..`s6`

**Example Content**
```json
{
  "city_dataset": "pc_cgr_20220707_winter_wed.csv",
  "vehicle_dataset": "evp_bld_s3_increased.csv",
  "metadata": {
    "description": "Campo Grande no inverno (quarta) com EVs 3.5x",
    "created_at": "2025-10-08"
  }
}
```

## 5) Summary (for README)

### Cities (`Data/Cities/{CityName}/`)
- **Pattern:** `pc_{city3}_{yyyymmdd}[_{season}_{dow}][_vN].csv`
- **Regex:**
  - `^pc_[a-z]{3}_[0-9]{8}`
  - `(?:_(summer|autumn|winter|spring)_(mon|tue|wed|thu|fri|sat|sun))?`
  - `(?:_v[0-9]+)?\.csv$`

### Vehicles (`Data/Vehicles/{CityName}/`)
- **Pattern:** `evp_bld_s{n}_{slug}[_vN].csv`
- **Regex:**
  - `^evp_bld_s[1-6]_[a-z0-9]+`
  - `(?:_v[0-9]+)?\.csv$`

### Instances — Artifacts (CSV)
- **Pattern:** `inst_{city3}_{yyyymmdd}[_{season}_{dow}]__s{n}[_vN].csv`
- **Regex:**
  - `^inst_[a-z]{3}_[0-9]{8}`
  - `(?:_(summer|autumn|winter|spring)_(mon|tue|wed|thu|fri|sat|sun))?`
  - `__s[1-6] (?:_v[0-9]+)?\.csv$`
