# Convenção de Nomes — Datasets e Instâncias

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


## 0) Regras gerais
- **Formato**: `snake_case`, **minúsculas** e **sem acentos**.
- **Separador**: `_` (underscore). Sem espaços ou hífens.
- **Datas**: `YYYYMMDD` (ano 4 dígitos, mês 2, dia 2).
- **Campos opcionais** devem ser **omitidos por completo** (nada de "none" ou `__` duplo).
- **Versão** (quando existir): `vN` (ex.: `v1`, `v2`) **no final**.
- **Cidades**: códigos de 3 letras (Tabela A).
- **Estações** e **dias da semana**: use códigos (Tabelas B e C) e **não misture idiomas**.
- **Cenários EV (S1..S6)**: `s{n}` + um **apelido curto** (`baseline`, `flexible`, `increased`, etc.).
- **Extensões**: dados tabulares `.csv` (ou `.parquet` com o mesmo prefixo); manifestos `.json`.

---

## 1) Tabelas de códigos

**Tabela A — Cidades**
- `cgr` = Campo Grande  
- `tet` = Tetuan  
> Novas cidades: 3 letras, sem acento (ex.: São Paulo → `spl`).

**Tabela B — Estações (PT-EN padronizado)**
- `summer` = verão  
- `autumn` = outono  
- `winter` = inverno  
- `spring` = primavera

**Tabela C — Dia da semana (abreviações em inglês)**
- `mon` `tue` `wed` `thu` `fri` `sat` `sun`

---

## 2) `Data/Cities/` — Perfis de cidade

**Padrão (com opcionais):**

`pc_{city3}_{yyyymmdd}_[{season}_{dow}][_vN].csv`

- `pc` = **p**ower/**c**ity (prefixo fixo)  
- `{city3}` = código Tabela A  
- `{yyyymmdd}` = data de referência  
- `{season}` + `{dow}` = opcionais (aparecem juntos)  
- `_vN` = versão (opcional)

**Regex de validação:**

`^pc_[a-z]{3}[0-9]{8}(?:(summer|autumn|winter|spring)_(mon|tue|wed|thu|fri|sat|sun))?(?:_v[0-9]+)?.csv$`


**Exemplos válidos:**
- `pc_cgr_20220611.csv`  
- `pc_cgr_20220707_winter_wed.csv`  
- `pc_cgr_20221005_spring_wed_v2.csv`  
- `pc_tet_20170101.csv`

---

## 3) `Data/Vehicles/` — Perfis/transformações de EV

**Padrão:**

`evp_bld_s{n}_{slug}[_vN].csv`

- `evp` = **e**lectric **v**ehicle **p**rofile  
- `bld` = família Boulder  
- `s{n}` = 1..6  
- `{slug}` = apelido curto descritivo (sem espaços)  
- `_vN` = versão (opcional)

**Regex:**

`^evp_bld_s[1-6]_[a-z0-9]+(?:_v[0-9]+)?.csv$`

**Mapeamento sugerido S1..S6:**

- S1: `baseline`  
- S2: `flexible`  
- S3: `increased` (opcional: `increased3p5x`)  
- S4: `8hours`  
- S5: `24hours`  
- S6: `baseline_increased` *(corrige o typo “incresead”)*

**Exemplos válidos:**

- `evp_bld_s1_baseline.csv`  
- `evp_bld_s2_flexible.csv`  
- `evp_bld_s3_increased.csv`  
- `evp_bld_s4_8hours.csv`  
- `evp_bld_s5_24hours.csv`  
- `evp_bld_s6_baseline_increased.csv`

---

## 4) `Data/Instances/` — Combinações

Organize por cidade legível (`CampoGrande/`, `Tetuan/`). 
Dentro, dois tipos de arquivos:

### 4.1 Manifesto da combinação

**Padrão de nome:**

- `{CityName}` = PascalCase, sem acentos (`CampoGrande`, `Tetuan`)  
- `{season?}` = opcional (`winter`, `summer`, ...)  
- `{sN}` = `s1`..`s6`

**Conteúdo exemplo:**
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

## 5) Resumo (para README)

### Cities (`Data/Cities/{CityName}/`)
- **Padrão:** `pc_{city3}_{yyyymmdd}[_{season}_{dow}][_vN].csv`
- **Regex:**
  - `^pc_[a-z]{3}_[0-9]{8}`
  - `(?:_(summer|autumn|winter|spring)_(mon|tue|wed|thu|fri|sat|sun))?`
  - `(?:_v[0-9]+)?\.csv$`

### Vehicles (`Data/Vehicles/{CityName}/`)
- **Padrão:** `evp_bld_s{n}_{slug}[_vN].csv`
- **Regex:**
  - `^evp_bld_s[1-6]_[a-z0-9]+`
  - `(?:_v[0-9]+)?\.csv$`

### Instances — Artefatos (CSV)
- **Padrão:** `inst_{city3}_{yyyymmdd}[_{season}_{dow}]__s{n}[_vN].csv`
- **Regex:**
  - `^inst_[a-z]{3}_[0-9]{8}`
  - `(?:_(summer|autumn|winter|spring)_(mon|tue|wed|thu|fri|sat|sun))?`
  - `__s[1-6] (?:_v[0-9]+)?\.csv$`
