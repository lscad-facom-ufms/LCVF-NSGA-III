# Nova Organização do Repositório


Para rodar os experimentos:

**Códigos:**
- Valley Filling (power-charging-ves\Codes\C_ValleyFilling):
  - 01 - CVF Classic ValleyFilling.ipynb
  - 02 - OVF OptimisticValleyFilling.ipynb
  - 03 - LCVF LoadConservationValleyFilling.ipynb


**Dados:**
- Processsados e Prontos para uso (power-charging-ves\Datasets\ProcessedData):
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

**Resultados:**
 - Pasta movida para o diretório raiz do repositório
   - Antes estava dentro da pasta C_ValleyFilling
   - Movi para a raiz, para acomodar os resultados do NSGA também
   - Separada por Cidade (ou esquema de power consumption)
       ```
     - CampoGrande
     - Tetuan
       ```
     - Dentro de cada esquema, tem a pasta da técnica 
       ```
       - VF   -> Valley Filling
       - NSGA -> Nondominated Sorting Genetic Algorithm 
       ```
       - Dentro de cada técnica, existe a instância
       ```
         - inst_bld_s1_cgr_20220611_baseline
            - bld      -> EVs de Boulder
            - s1       -> scenario 1
            - cgr      -> dados da cidade de Campo Grande
            - 20220611 -> data correspondente aos dados
            - baseline -> apelido para identificação. 
         ```

> **1.** Para executar, basta rodar algum dos códigos.
> **2.** O esquema da cidade e o cenário do veículo, são parâmetros a ser escolhidos no próprio código.
> **3.** Para novos dados que geraram novos experimentos, inserir no local adequado na pasta ProcessedData.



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
│  ├──📂🟩B_Inputs/ <- [A PARTIR DOS CENÁRIOS BASE, GERA OS CENARIOS MODIFICADOS]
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
│  │  │  ├──📂⚠️CVF/ [REALIZAR DEMAIS EXPERIMENTOS s2, s3, s4, s5, s6]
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
│  │  │  ├──📂⚠️CVF/ [REALIZAR DEMAIS EXPERIMENTOS s2, s3, s4, s5, s6]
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
│  │  │  └── 🚧🛠️[sem arquivos]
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

Arquivos que foram utilizados em experimentos até o período de Julho/2024



## 2. 2025 - April (Backup)

Arquivos que foram utilizados em experimentos até o período de Abril/2025.



## AAAAAAA


## BBBBBBB


## CCCCCCC


## Datasets

Diretório responsável por armazenador TODOS datasets realizados em experimentos.

> **ATENÇÃO:** Apenas Datasets devem ser colocados nesta pasta


### ArtificialData

Armazena dados artificiais que foram gerados para os experimentos iniciais.


### RealData

Armazena os dados reais (de demanda de carga dos veículos elétricos e consumo de energia convencional).
Nesta pasta também estão os arquivos base de EN e EV para realização dos experimentos com o ValleyFilling.

#### A. EletricVehicle

Dados reais coletados de algumas cidades:
- CityOfBoulder
- DundeeCity
- PaloAlto

Cada pasta descreve a origem dos dados através de um arquivo readme.

#### B. PowerConsumption

Dados reais obtidos das cidades:
- TetuanCity

Cada pasta descreve a origem dos dados através de um arquivo readme.



### Scenarios

#### A. EletricVehicle_scenarios

##### A.1. Boulder

Cenários de veículos elétricos da cidade de Boulder (+50k EVs).



##### A.2. Reduced_ev

Dados referentes ao cenário de Boulder, com uma quantidade reduzida de EVs.


#### B. PowerConsumption_scenarios

##### B.1. CampoGrande

> Os dados armazenados nesta pasta precisam ser revistos.
> Por enquanto, não sei como eles são gerados.


##### B.2. Reduced_en

Dados de energia elétrica, utilizando quantidades reduzidas de EVs.

##### B.3. Tetuan

Cenários de Consumo criado para a Cidade de Tetuan.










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
<!-- adicionar quando houver conteúdo --><br>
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
<!-- preencher quando houver artefatos --><br>
</ul>
</details>
<details>
<summary>📂❓ <strong>Tetuan/</strong></summary>
<ul>
<details>
<summary>📂❓ <strong>ClassicValleyFilling/</strong></summary>
<ul>
<!-- preencher --><br>
</ul>
</details>
<details>
<summary>📂❓ <strong>LoadConservationValleyFilling/</strong></summary>
<ul>
<!-- preencher --><br>
</ul>
</details>
<details>
<summary>📂❓ <strong>OptimisticValleyFilling/</strong></summary>
<ul>
<!-- preencher --><br>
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
🚧🛠️ [sem arquivos]<br>
</ul>
</details>
</ul>
</details>
</ul>
</details>
