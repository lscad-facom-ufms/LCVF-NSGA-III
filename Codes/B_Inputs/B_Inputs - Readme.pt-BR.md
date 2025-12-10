
[Codes — Guia](./../../readme_geral.md)
├─ [PowerConsumption — Guia](./PowerConsumption/PowerConsumption%20Readme.md)
└─ [ElectricVehicle — Guia](./ElectricVehicle/ElectricVehicle%20Readme.md)

# B_Inputs — Visão Geral & Guia de Consulta

> **Diretório**: `power-charging-ves\Codes\B_Inputs`  
> **Objetivo**: Centralizar **entradas base** do pipeline (perfis de **Veículos Elétricos** e **Consumo de Energia** por cidade/dia), já **padronizadas para 144 time slots (TS) de 10 min** e prontas para uso nos módulos seguintes (*Valley Filling*, V2G, NSGA-III).

---

## 📁 Estrutura do módulo

```
B_Inputs/
├─ ElectricVehicle/           # Perfis de EV (cenários S1–S6) a partir de Boulder
│  └─ ElectricVehicle Readme.md
└─ PowerConsumption/          # Perfis de consumo por cidade/dia (ex.: Campo Grande)
   └─ PowerConsumption Readme.md
```

- **Detalhes e passo a passo** estão nos *readmes específicos* de cada subpasta:  
  - **EV** → [`./ElectricVehicle/ElectricVehicle Readme.md`](./ElectricVehicle/ElectricVehicle%20Readme.md)  
  - **Consumo** → [`./PowerConsumption/PowerConsumption Readme.md`](./PowerConsumption/PowerConsumption%20Readme.md)

---

## 🧩 O que este módulo entrega (visão geral)

### 1) ElectricVehicle (EV Profiles)
- Geração de **cenários S1–S6** com variações de janelas de conexão (`Start2`/`End2`) e/ou escala de potência/energia.  
- **Saídas** (CSV) em `Datasets/ProcessedData/Vehicles/Boulder/evp_bld_s{N}_{slug}.csv`.  
- **Granularidade**: 144 TS/dia (10 min).  
- **Uso**: Alimenta os módulos de *Valley Filling*, estágios V2G e otimização.

### 2) PowerConsumption (Consumo por Cidade/Dia)
- Seleção de um **dia alvo** da série histórica da cidade (ex.: Campo Grande), normalizando para **10 min** com 144 TS.  
- **Saídas** (CSV) em `Datasets/ProcessedData/Cities/{CityName}/pc_{city3}_{yyyymmdd}_{season}_{dow}.csv` (ou `_baseline.csv`).  
- **Colunas**: `TS`, `Time`, `Pconv`, `PEv`(=0 na origem), `Pmax_Tuc = Pconv + PEv`.  
- **Uso**: Base de demanda da rede sobre a qual as cargas de EV serão alocadas.

> 💡 **Por que 144 TS?**  
> Padronização do passo para 10 min por dia (24×6), simplificando a integração entre consumo e perfis de EV.

---

## 🏷️ Convenções de nomenclatura (resumo)

### Vehicles
- **Padrão**: `evp_bld_s{N}_{slug}.csv`  
  Exemplos: `evp_bld_s1_baseline.csv`, `evp_bld_s4_8hours.csv`, `evp_bld_s6_baseline_increased.csv`.

### Power Consumption (Cities)
- **Padrão**: `pc_{city3}_{yyyymmdd}[_{season}_{dow}][_vN].csv`  
  Exemplos: `pc_cgr_20230405_autumn_wed.csv`, `pc_cgr_20220611_baseline.csv`, `pc_cgr_20230405_autumn_wed_v2.csv`.

> **city3**: código de 3 letras da cidade (ex.: Campo Grande → `cgr`).  
> **season**: `summer | autumn | winter | spring` — **dow**: `mon…sun`.

---

## 🔗 Integração com o pipeline

1. Escolha um **perfil de EV** (S1–S6) e um **dia de consumo** da cidade.  
2. Garanta que os arquivos estejam em `Datasets/ProcessedData/Vehicles/...` e `Datasets/ProcessedData/Cities/...`.  
3. A partir daqui, os módulos de **C_ValleyFilling**, **V2G** e **otimização (NSGA-III)** consomem esses CSVs diretamente.

Fluxo típico:
```
PowerConsumption (pc_*.csv) + ElectricVehicle (evp_*.csv)
                 └──> C_ValleyFilling / V2G / NSGA-III
```

---

## 🗂️ Exemplo de organização de dados (sugerido)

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

## ✅ Checklist rápido (antes de rodar módulos a jusante)

- [ ] **EV**: cenário escolhido (S1–S6) e CSV presente em `ProcessedData/Vehicles/Boulder/`  
- [ ] **Consumo**: dia selecionado e CSV presente em `ProcessedData/Cities/{City}/`  
- [ ] Ambos os arquivos com **144 linhas (TS=1..144)** e horários coerentes  
- [ ] Convenções de nome aplicadas (facilita scripts, logs e auditoria)

---

## 📘 Glossário mínimo

- **bld** → perfis de **EVs de Boulder**  
- **cgr** → cidade de **Campo Grande**  
- **s1…s6** → **cenários** de veículos  
- **TS** → *time slot* de 10 min (1..144)  
- **Pconv** → consumo convencional (kW)  
- **PEv** → carga de EV (origem=0; será preenchida nos módulos de alocação)  
- **Pmax_Tuc** → soma instantânea `Pconv + PEv`

---

> Para instruções detalhadas (parâmetros, scripts e decisões de modelagem), consulte os *readmes* abaixo:  
> - [`./ElectricVehicle/ElectricVehicle Readme.md`](./ElectricVehicle/ElectricVehicle%20Readme.md)  
> - [`./PowerConsumption/PowerConsumption Readme.md`](./PowerConsumption/PowerConsumption%20Readme.md)