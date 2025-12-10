# New Repository Organization


To run the experiments:

**Codes:**
- Valley Filling (power-charging-ves\Codes\C_ValleyFilling):
  - 01 - CVF Classic ValleyFilling.ipynb
  - 02 - OVF OptimisticValleyFilling.ipynb
  - 03 - LCVF LoadConservationValleyFilling.ipynb


**Datas:**
- Processed and Ready to use(power-charging-ves\Datasets\ProcessedData):
  - ***Cities***
    - CampoGrande
      - pc_cgr_20220611_baseline.csv
    - Tetuan
      - pc_tet_20170101_baseline.csv
  - ***Vehicles***
    - Boulder
      - evp_bld_minimum_10evs_extras_columns.csv
      - evp_bld_reduced_100evs.csv
      - evp_bld_s1_baseline.csv
      - evp_bld_s2_flexible.csv
      - evp_bld_s3_increased.csv
      - evp_bld_s4_8hours.csv
      - evp_bld_s5_24hours.csv
      - evp_bld_s6_baseline_increased.csv

**Results:**
 - Folder moved to the repository root directory
   - Previously, it was inside the C_ValleyFilling folder
   - Moved to the root to accommodate NSGA results as well
   - Separated by City (or power consumption scheme)
       ```
     - CampoGrande
     - Tetuan
       ```
     - Separated by City (or power consumption scheme)
       ```
       - VF   -> Valley Filling
       - NSGA -> Nondominated Sorting Genetic Algorithm 
       ```
       - Inside each technique, there is the instance folder
       ```
         - inst_bld_s1_cgr_20220611_baseline
            - bld      -> EVs de Boulder
            - s1       -> scenario 1
            - cgr      -> dados da cidade de Campo Grande
            - 20220611 -> data correspondente aos dados
            - baseline -> apelido para identificação. 
         ```

> **1.** To execute, simply run one of the code files.
> **2.** The city scheme and vehicle scenario are parameters to be chosen within the code itself.
> **3.** For new data that generated new experiments, insert them in the appropriate location in the ProcessedData folder.



**power-charging-ves**
├─ 📂 **Codes/**
│--├─ [A_PreProcessing - Readme.md](./Codes/A_PreProcessing/A_PreProcessing%20-%20Readme.md)
│--├─ [B_Inputs - Readme.md](./Codes/B_Inputs/B_Inputs%20-%20Readme.md)
│--│--├─ [ElectricVehicle - Readme.md](./Codes/B_Inputs/ElectricVehicle/ElectricVehicle%20Readme.md)
│--│--└─ [PowerConsumption - Readme.md](./Codes/B_Inputs/PowerConsumption/PowerConsumption%20Readme.md)
│--├─ [C_ValleyFilling - Readme.md](./Codes/C_ValleyFilling/C_ValleyFilling%20-%20Readme.md)
│--└─ [Codes - Readme.md](./Codes/Codes%20Readme.md)
├─ 📂 **Datasets/**
├─ 📂 **Energisa/**
│--├─ [Energisa - Readme.md](./Energisa/Energisa%20-%20Readme.md)
└─ 📂 **Results/**





```
🔀🛜power-charging-ves/
├── .git/
├──📂🟨Codes/
│  ├──📂🟩A_PreProcessing/
│  │  ├──📚✅01 - AdaptationVF-Boulder (v1).ipynb 
│  │  ├──📚✅02 - AdaptationVF-Boulder (v2).ipynb 
│  │  ├──📚✅03 - Boulder - ScenarioBase.ipynb
│  │  ├──📚✅04 - AdaptationVF-TetuanCity.ipynb
│  │  ├──📚✅05 - Tetuan - ScenarioBase.ipynb
│  │  ├──📚✅06 - CampoGrande - ScenarioBase.ipynb
│  │  └──📝✅A_PreProcessing - Readme.md
│  ├──📂🟩B_Inputs/ <- [FROM THE BASE SCENARIOS, GENERATE THE MODIFIED SCENARIOS]
│  │  ├──📂🟩ElectricVehicle/ 
│  │  │  ├──📂🟩Boulder/ 
│  │  │  │  ├──📝✅Boulder Readme.md
│  │  │  │  ├──📚✅evp_bld_minimum_10evs_extras_columns.ipynb
│  │  │  │  ├──📚✅evp_bld_reduced_100evs.ipynb
│  │  │  │  ├──📚✅evp_bld_s1_baseline.ipynb
│  │  │  │  ├──📚✅evp_bld_s2_flexible.ipynb
│  │  │  │  ├──📚✅evp_bld_s3_increased.ipynb
│  │  │  │  ├──📚✅evp_bld_s4_8hours.ipynb
│  │  │  │  ├──📚✅evp_bld_s5_24hours.ipynb.ipynb
│  │  │  │  ├──📚✅evp_bld_s6_baseline_increased.ipynb
│  │  │  └──📝✅ElectricVehicle Readme.md
│  │  ├──📂🟩PowerConsumption/
│  │  │  ├──📂🟩CampoGrande/
│  │  │  │  ├──📚✅pc_cgr_20220707_winter_thu.ipynb 
│  │  │  │  ├──📚✅pc_cgr_20221005_spring_wed.ipynb 
│  │  │  │  ├──📚✅pc_cgr_20230104_summer_wed.ipynb 
│  │  │  │  └──📚✅pc_cgr_20230405_autumn_wed.ipynb 
│  │  │  └──📝✅PowerConsumption Readme.md
│  │  └──📝✅B_Inputs - Readme.md
│  ├──📂🟩C_ValleyFilling/
│  │  ├──📚✅01 - CVF Classic ValleyFilling.ipynb
│  │  ├──📚✅02 - OVF OptimisticValleyFilling.ipynb
│  │  ├──📚✅03 - LCVF LoadConservationValleyFilling.ipynb
│  │  └──📝✅C_ValleyFilling - Readme.md
│  ├──📂🟥C_NSGA/
│  ├──📂🟥E_V2G/
│  └──📝⚠️Codes Readme.md
├──📂🟨Datasets/
│  ├──📂🟨OriginalData/ 
│  │  ├──📂🟨ElectricVehicle/ 
│  │  │  ├──📂🟩CityOfBoulder/ 
│  │  │  │  ├──🎲✅00_EV_Charging_Station_Energy_Consumption.csv
│  │  │  │  ├──🎲✅01_EV_Charging_Station_Adapted.csv
│  │  │  │  ├──🎲✅01_EV_Charging_Station_Adapted_v2.csv
│  │  │  │  ├──🎲✅02_Electric_Vehicle_DateSplit.csv
│  │  │  │  ├──🎲✅02_Electric_Vehicle_DateSplit_v2.csv
│  │  │  │  ├──🎲✅03_EV_Charging_Jan_2018.csv
│  │  │  │  ├──🎲✅04_EV_Charging_Input_VF.csv
│  │  │  │  ├──🎲✅05_EV_Charging_TS.csv
│  │  │  │  ├──🎲✅06_EV_Charging_Input_VF_v2.csv
│  │  │  │  ├──🎲✅07_Boulder_ev_base.csv
│  │  │  │  └──📝✅read_me.md 
│  │  │  ├──📂🟥DundeeCity/ 
│  │  │  └──📂🟥PaloAlto/
│  │  └──📂✅PowerConsumtion/ 
│  │  │  │  ├──📂✅CampoGrande/ 
│  │  │  │  │  └──🎲✅energisaDemanda.csv 
│  │  │  │  └──📂✅TetuanCity/ 
│  │  │  │  │  ├──🎲✅00_TetuanCity.csv
│  │  │  │  │  ├──🎲✅01_TetuanCity_base.csv
│  │  │  │  │  └──📝✅readme.md
│  ├──📂🟩ProcessedData/
│  │  ├──📂✅Cities/
│  │  │  ├──📂✅CampoGrande/
│  │  │  │  ├──🎲✅pc_cgr_20220611_baseline.csv
│  │  │  │  ├──🎲✅pc_cgr_20220707_winter_thu.csv
│  │  │  │  ├──🎲✅pc_cgr_20221005_spring_wed.csv
│  │  │  │  ├──🎲✅pc_cgr_20230104_summer_wed.csv
│  │  │  │  └──🎲✅pc_cgr_20230405_autumn_wed.csv
│  │  │  └──📂✅Tetuan/
│  │  │  │  └──🎲✅pc_tet_20170101_baseline.csv
│  │  ├──📂✅Vehicles/
│  │  │  │  └──📂✅Boulder/
│  │  │  │  │  ├──🎲✅evp_bld_minimum_10evs_extras_columns.csv
│  │  │  │  │  ├──🎲✅evp_bld_reduced_100evs.csv
│  │  │  │  │  ├──🎲✅evp_bld_s1_baseline.csv
│  │  │  │  │  ├──🎲✅evp_bld_s2_flexible.csv
│  │  │  │  │  ├──🎲✅evp_bld_s3_increased.csv
│  │  │  │  │  ├──🎲✅evp_bld_s4_8hours.csv
│  │  │  │  │  ├──🎲✅evp_bld_s5_24hours.csv
│  │  │  │  │  └──🎲✅evp_bld_s6_baseline_increased.csv
│  │  └──📝⚠️Padronização dos Arquivos.md
├──📂⚠️Energisa/
│  ├──📂🟥Datasets/
│  ├──📂🟥experiments/
│  ├──📂🟥Figures/
│  ├──📚✅01_energisaDatasets.ipynb
│  ├──📚⚠️02_energisaAnalysis.ipynb
│  ├──📚⚠️03_energisaPlosts_Max_MVA.ipynb
│  ├──🖼️⚠️distribuição_se.png 
│  ├──📝✅Readme - Energisa.md 
│  └──📚⚠️energisaDatasets copy.ipynb
├──📂⚠️Results/
│  ├──📂⚠️CampoGrande/
│  │  ├──📂⚠️VF/
│  │  │  ├──📂⚠️CVF/ [Perform Remaining Experiments s2, s3, s4, s5, s6]
│  │  │  │  ├──📂✅inst_bld_s1_cgr_20220611_baseline/
│  │  │  │  │  └──🖼️✅Fig_*.png
│  │  │  │  ├──📂❓OUTRAS INSTANCIAS
│  │  │  │  │  └──🖼️❓FIGURES
│  │  │  │  ├──🎲✅inst_bld_s1_cgr_20220611_baseline.csv
│  │  │  │  └──🎲❓inst_*.csv
│  │  │  ├──📂⚠️LCVF
│  │  │  │  ├──📂✅inst_bld_s1_cgr_20220611_baseline/
│  │  │  │  │  └──🖼️✅Fig_*.png
│  │  │  │  ├──📂❓OUTRAS INSTANCIAS
│  │  │  │  │  └──🖼️❓FIGURES
│  │  │  │  ├──🎲✅inst_bld_s1_cgr_20220611_baseline.csv
│  │  │  │  └──🎲❓inst_*.csv
│  │  │  └──📂⚠️OVF
│  │  │  │  ├──📂✅inst_bld_s1_cgr_20220611_baseline/
│  │  │  │  │  └──🖼️✅Fig_*.png
│  │  │  │  ├──📂❓OUTRAS INSTANCIAS
│  │  │  │  │  └──🖼️❓FIGURES 
│  │  │  │  ├──🎲✅inst_bld_s1_cgr_20220611_baseline.csv
│  │  │  │  └──🎲❓inst_*.csv
│  │  └──📂❓NSGA 
│  │  │  │  ├──
│  │  │  │  ├──
│  │  │  │  └──
│  └──📂❓Tetuan/
│  │  ├──📂⚠️VF/
│  │  │  ├──📂⚠️CVF/ [Perform Remaining Experiments s2, s3, s4, s5, s6]
│  │  │  │  ├──📂✅inst_bld_s1_tet_20170101_baseline/
│  │  │  │  │  └──🖼️✅Fig_*.png
│  │  │  │  ├──📂❓OUTRAS INSTANCIAS
│  │  │  │  │  └──🖼️❓FIGURES
│  │  │  │  ├──🎲✅inst_bld_s1_tet_20170101_baseline.csv
│  │  │  │  └──🎲❓inst_*.csv
│  │  │  ├──📂⚠️LCVF
│  │  │  │  ├──📂✅inst_bld_s1_tet_20170101_baseline/
│  │  │  │  │  └──🖼️✅Fig_*.png
│  │  │  │  ├──📂❓OUTRAS INSTANCIAS
│  │  │  │  │  └──🖼️❓FIGURES
│  │  │  │  ├──🎲✅inst_bld_s1_tet_20170101_baseline.csv
│  │  │  │  └──🎲❓inst_*.csv
│  │  │  └──📂⚠️OVF
│  │  │  │  ├──📂✅inst_bld_s1_tet_20170101_baseline/
│  │  │  │  │  └──🖼️✅Fig_*.png
│  │  │  │  ├──📂❓OUTRAS INSTANCIAS
│  │  │  │  │  └──🖼️❓FIGURES
│  │  │  │  ├──🎲✅inst_bld_s1_tet_20170101_baseline.csv
│  │  │  │  └──🎲❓inst_*.csv
│  │  └──📂❓NSGA 
│  │  │  │  ├──
│  │  │  │  ├──
│  │  │  │  └──
│  │  └──📂✅Minimum_10_EVs/
│  │  │  └──🖼️✅evp_bld_minimum_10_EVs.png
│  │  └──📂✅Reduced_100_EVs/
│  │  │  └── 🚧🛠️[s]
├── .gitignore
├── 09-AdaptationVF-CampoGrande
├── energisaDomingo.csv
├── genDataset.py
└── readme_geral.md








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


















## 1. 2024 - July (Backup)

Files that were used in experiments up to the period of July/2024.


## 2. 2025 - April (Backup)

Files that were used in experiments up to the period of April/2025.


## AAAAAAA


## BBBBBBB


## CCCCCCC


## Datasets

Directory responsible for storing ALL datasets used in experiments.

> **ATTENTION:** Only Datasets should be placed in this folder

### ArtificialData

Stores artificial data that were generated for initial experiments.


### RealData

Stores real data (from electric vehicle load demand and conventional energy consumption). This folder also contains the base EN and EV files for performing ValleyFilling experiments.

#### A. EletricVehicle

Real data collected from some cities:
- CityOfBoulder
- DundeeCity
- PaloAlto

Each folder describes the origin of the data via a readme file.

#### B. PowerConsumption

Real data obtained from the cities:
- TetuanCity

Each folder describes the origin of the data via a readme file.


### Scenarios

#### A. EletricVehicle_scenarios

##### A.1. Boulder

Electric vehicle scenarios for the city of Boulder (+50k EVs).



##### A.2. Reduced_ev

Data referring to the Boulder scenario, with a reduced quantity of EVs.


#### B. PowerConsumption_scenarios

##### B.1. CampoGrande

> The data stored in this folder needs to be reviewed.
> For now, I don't know how they are generated.


##### B.2. Reduced_en

Electrical energy data, using reduced quantities of EVs.

##### B.3. Tetuan

Consumption Scenarios created for Tetuan City.










<details open>
<summary>📂 <strong>power-charging-ves/</strong></summary>
<ul>
<code>.git/</code><br>
<code>.gitignore</code><br>
<code>09-AdaptationVF-CampoGrande</code><br>
<code>energisaDomingo.csv</code><br>
<code>genDataset.py</code><br>
<code>readme_geral.md</code><br>
<details>
<summary>📂⚠️ <strong>Codes/</strong></summary>
<ul>
<details open>
<summary>📂✅ <strong>A_PreProcessing/</strong></summary>
<ul>
📚✅ 01 - AdaptationVF-Boulder (v1).ipynb<br>
📚✅ 02 - AdaptationVF-Boulder (v2).ipynb<br>
📚✅ 03 - Boulder - ScenarioBase.ipynb<br>
📚✅ 04 - AdaptationVF-TetuanCity.ipynb<br>
📚✅ 05 - Tetuan - ScenarioBase.ipynb<br>
📚✅ 06 - CampoGrande - ScenarioBase.ipynb<br>
📝✅ A_PreProcessing - Readme.md<br>
</ul>
</details>
<details>
<summary>📂⚠️ <strong>B_Inputs/</strong> <em>← a partir dos cenários base, gera cenários modificados</em></summary>
<ul>
<details>
<summary>📂⚠️ <strong>ElectricVehicle/</strong></summary>
<ul>
<details>
<summary>📂✅ <strong>Boulder/</strong></summary>
<ul>
📝✅ Boulder Readme.md<br>
📚✅ evp_bld_minimum_10evs_extras_columns.ipynb<br>
📚✅ evp_bld_reduced_100evs.ipynb<br>
📚✅ evp_bld_s1_baseline.ipynb<br>
📚✅ evp_bld_s2_flexible.ipynb<br>
📚✅ evp_bld_s3_increased.ipynb<br>
📚✅ evp_bld_s4_8hours.ipynb<br>
📚✅ evp_bld_s5_24hours.ipynb.ipynb<br>
📚✅ evp_bld_s6_baseline_increased.ipynb<br>
</ul>
</details>
📝⚠️ ElectricVehicle Readme.md<br>
</ul>
</details>
<details>
<summary>📂❓ <strong>PowerConsumption/</strong></summary>
<ul>
<details>
<summary>📂❓ <strong>CampoGrande/</strong></summary>
<ul>
🚧🛠️ [sem arquivos]<br>
</ul>
</details>
<details>
<summary>📂❓ <strong>Tetuan/</strong></summary>
<ul>
📚❌‼️ PowerConsumption - Scenarios.ipynb <em>[verificar se mantém]</em><br>
</ul>
</details>
📝❌ PowerConsumption Readme.md<br>
</ul>
</details>
📝⚠️ B_Inputs - Readme.md<br>
</ul>
</details>
<details>
<summary>📂❓ <strong>C_ValleyFilling/</strong></summary>
<ul>
📚⚠️ 01 - CVF Classic ValleyFilling.ipynb<br>
📚❌ 02 - OVF OptimisticValleyFilling.ipynb<br>
📚❌ 03 - LCVF LoadConservationValleyFilling.ipynb<br>
📝❌ C_ValleyFilling - Readme.md<br>
</ul>
</details>
<details>
<summary>📂❓ <strong>E_V2G/</strong></summary>
<ul>
<!-- add when there is content --><br>
</ul>
</details>
📝⚠️ Codes Readme.md<br>
</ul>
</details>
<details>
<summary>📂 <strong>Datasets/</strong></summary>
<ul>
<details>
<summary>📂⚠️ <strong>OriginalData/</strong></summary>
<ul>
<details>
<summary>📂⚠️ <strong>ElectricVehicle/</strong></summary>
<ul>
<details>
<summary>📂✅ <strong>CityOfBoulder/</strong></summary>
<ul>
🎲✅ 00_EV_Charging_Station_Energy_Consumption.csv<br>
🎲✅ 01_EV_Charging_Station_Adapted.csv<br>
🎲✅ 01_EV_Charging_Station_Adapted_v2.csv<br>
🎲✅ 02_Electric_Vehicle_DateSplit.csv<br>
🎲✅ 02_Electric_Vehicle_DateSplit_v2.csv<br>
🎲✅ 03_EV_Charging_Jan_2018.csv<br>
🎲✅ 04_EV_Charging_Input_VF.csv<br>
🎲✅ 05_EV_Charging_TS.csv<br>
🎲✅ 06_EV_Charging_Input_VF_v2.csv<br>
🎲✅ 07_Boulder_ev_base.csv<br>
📝✅ read_me.md<br>
</ul>
</details>
<details>
<summary>📂⚠️ <strong>DundeeCity/</strong></summary>
<ul>
<!-- vazio --><br>
</ul>
</details>
<details>
<summary>📂⚠️ <strong>PaloAlto/</strong></summary>
<ul>
<!-- vazio --><br>
</ul>
</details>
</ul>
</details>
<details>
<summary>📂✅ <strong>PowerConsumtion/</strong></summary>
<ul>
<details>
<summary>📂✅ <strong>CampoGrande/</strong></summary>
<ul>
🎲✅ energisaDemanda.csv<br>
</ul>
</details>
<details>
<summary>📂✅ <strong>TetuanCity/</strong></summary>
<ul>
🎲✅ 00_TetuanCity.csv<br>
🎲✅ 01_TetuanCity_base.csv<br>
📝✅ readme.md<br>
</ul>
</details>
</ul>
</details>
</ul>
</details>
<details>
<summary>📂 <strong>ProcessedData/</strong></summary>
<ul>
<details>
<summary>📂✅ <strong>Cities/</strong></summary>
<ul>
<details>
<summary>📂✅ <strong>CampoGrande/</strong></summary>
<ul>
🎲✅ pc_cgr_20220611_baseline.csv<br>
</ul>
</details>
<details>
<summary>📂✅ <strong>Tetuan/</strong></summary>
<ul>
🎲✅ pc_tet_20170101_baseline.csv<br>
</ul>
</details>
</ul>
</details>
<details>
<summary>📂✅ <strong>Vehicles/</strong></summary>
<ul>
<details>
<summary>📂✅ <strong>Boulder/</strong></summary>
<ul>
🎲✅ evp_bld_minimum_10evs_extras_columns.csv<br>
🎲✅ evp_bld_reduced_100evs.csv<br>
🎲✅ evp_bld_s1_baseline.csv<br>
🎲✅ evp_bld_s2_flexible.csv<br>
🎲✅ evp_bld_s3_increased.csv<br>
🎲✅ evp_bld_s4_8hours.csv<br>
🎲✅ evp_bld_s5_24hours.csv<br>
🎲✅ evp_bld_s6_baseline_increased.csv<br>
</ul>
</details>
</ul>
</details>
📝⚠️ Padronização dos Arquivos.md<br>
</ul>
</details>
</ul>
</details>
<details>
<summary>📂⚠️ <strong>Energisa/</strong></summary>
<ul>
📂❓ Datasets/<br>
📂❓ experiments/<br>
📂❓ Figures/<br>
📚✅ 01_energisaDatasets.ipynb<br>
📚⚠️ 02_energisaAnalysis.ipynb<br>
📚⚠️ 03_energisaPlosts_Max_MVA.ipynb<br>
🖼️⚠️ distribuição_se.png<br>
📝✅ Readme - Energisa.md<br>
📚⚠️ energisaDatasets copy.ipynb<br>
</ul>
</details>
<details>
<summary>📂❓ <strong>Results/</strong></summary>
<ul>
<details>
<summary>📂❓ <strong>CampoGrande/</strong></summary>
<ul>
<!-- fill when there are artifacts --><br>
</ul>
</details>
<details>
<summary>📂❓ <strong>Tetuan/</strong></summary>
<ul>
<details>
<summary>📂❓ <strong>ClassicValleyFilling/</strong></summary>
<ul>
<!-- fill --><br>
</ul>
</details>
<details>
<summary>📂❓ <strong>LoadConservationValleyFilling/</strong></summary>
<ul>
<!-- fill --><br>
</ul>
</details>
<details>
<summary>📂❓ <strong>OptimisticValleyFilling/</strong></summary>
<ul>
<!-- fill --><br>
</ul>
</details>
<details>
<summary>📂✅ <strong>Minimum_10_EVs/</strong></summary>
<ul>
🖼️✅ evp_bld_minimum_10_EVs.png<br>
</ul>
</details>
<details>
<summary>📂✅ <strong>Reduced_100_EVs/</strong></summary>
<ul>
🚧🛠️ [no files]<br>
</ul>
</details>
</ul>
</details>
</ul>
</details>
