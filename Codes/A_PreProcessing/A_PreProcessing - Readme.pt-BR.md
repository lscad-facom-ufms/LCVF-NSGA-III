### Em Português:

[Guia Geral](./../../readme_geral.md)
[Codes — Guia](./../Codes%20Readme.md)

# A_PreProcessing — Guia de Uso e Detalhes por Notebook

> **Diretório**: `\power-charging-ves\Codes\A_PreProcessing`  
> **Propósito**: preparar, limpar e **padronizar** dados (por cidade) para alimentar os cenários-base e as etapas seguintes de simulação/otimização (incluindo V2G).

---

## Visão Geral do Pipeline

Fluxo típico em todos os notebooks:

1) **Leitura** de dados brutos (por cidade)  
2) **Limpeza e padronização** (nomes de colunas, unidades, datas/horas)  
3) **Engenharia de variáveis** (ex.: *TimeSlots (TS)*, potência agregada `Pconv`, demanda EV `PEv`)  
4) **Validações rápidas** (estruturas, tamanhos, intervalos)  
5) **Gravação** de saídas intermediárias e/ou **Cenário Base** por cidade

> **Padrões aplicados frequentemente**
> - `TS` (TimeSlots) com **144** posições/dia quando a base diária é de **15 min** (ex.: Campo Grande define `TS = 1..145`, fechando 144 intervalos).  
> - Unidades: potência em **kW**, energia em **kWh**.  
> - `Pmax_Tuc = Pconv + PEv` (limite instantâneo estimado para validação de carga+EV).  
> - Criação/normalização de colunas de data/hora e *splits* por dia, mês, ano quando necessário.

---

## Estrutura Recomendada de Pastas de Dados

- `Datasets/OriginalData/...` — **dados brutos originais** (como já utilizado nos notebooks)
- `Datasets/PreparedData/...` — **dados preparados** (limpos/padronizados) que já servem de **entrada** para as próximas fases  
  *(Se preferir, nomes alternativos comuns: `ProcessedData/` ou `CleanData/`.)*

> **Dica:** mantenha caminhos relativos já usados nos notebooks e apenas ajuste o “destino” das saídas finais para `PreparedData/` caso queira separar claramente “bruto” vs “pronto para uso”.

---

## Detalhes por Notebook (Entradas, Transformações, Saídas)

### 01 - AdaptationVF-Boulder (v1).ipynb — *Adaptação inicial (Boulder)*
**Objetivo:** simplificar e padronizar a base de EVs de Boulder para uso no Valley Filling.

- **Caminho base**: `Datasets/OriginalData/ElectricVehicle/CityOfBoulder/`
- **Leitura principal:** `00_EV_Charging_Station_Energy_Consumption.csv`
- **Renomeações relevantes:**
  - `ObjectId → Id`
  - `Start_Date___Time → StartDate`
  - `End_Date___Time → EndDate`
  - `End_Time → EndTime`
  - `Total_Duration__hh_mm_ss_ → TotalDuration (hh:mm:ss)`
  - `Charging_Time__hh_mm_ss_ → ChargingTime (hh:mm:ss)`
  - `Energy__kWh_ → Energy (kWh)`
- **Transformações:**
  - Remoção de colunas não utilizadas
  - Separação preliminar de campos de data/hora (quando necessário)
  - Reorganização de colunas para um *schema* consistente
- **Saídas geradas:**
  - `01_EV_Charging_Station_Adapted.csv`
  - `02_Electric_Vehicle_DateSplit.csv` (variações com *split* por data)
  - `03_EV_Charging_Jan_2018.csv` (exemplo de subset por mês)
  - `04_EV_Charging_Input_VF.csv` (entrada simplificada para VF)

---

### 02 - AdaptationVF-Boulder (v2).ipynb — *Aprimoramentos (Boulder)*
**Objetivo:** refinar a v1 e produzir artefatos já prontos para *time-series* e Valley Filling.

- **Caminho base**: `Datasets/OriginalData/ElectricVehicle/CityOfBoulder/`
- **Leitura principal:** `00_EV_Charging_Station_Energy_Consumption.csv`
- **Renomeações:** mesmas da v1 (acima)
- **Transformações adicionais:**
  - Conversões robustas de *datetime* (`pd.to_datetime(...)`)
  - Criação de **TimeSlots (TS)** e/ou index temporal com frequência de referência (há menções a `10T`, além de tokens `H`, `min`, conforme a granularidade disponível)
- **Saídas geradas:**
  - `05_EV_Charging_TS.csv` (com **TS** explícito)
  - `06_EV_Charging_Input_VF_v2.csv` (entrada VF já refinada)

> **Uso prático:** priorize a **v2** para alimentar cenários/algoritmos. A v1 permanece útil como “primeira limpeza/exploração”.

---

### 03 - Boulder - ScenarioBase.ipynb — *Cenário Base (Boulder)*
**Objetivo:** consolidar o **Cenário Base** a partir das saídas da adaptação de Boulder.

- **Entradas usuais:** `06_EV_Charging_Input_VF_v2.csv` (proveniente da v2)
- **Transformações:**
  - Montagem do *schema* final do cenário (incluindo colunas de potência/energia padronizadas)
  - Checagens de integridade (ex.: contagem de TS, consistência de datas)
- **Saídas geradas:**
  - `07_Boulder_ev_base.csv` (**Cenário Base — Boulder**)

---

### 04 - AdaptationVF-TetuanCity.ipynb — *Adaptação/Padronização (Tetuan City)*
**Objetivo:** aplicar o mesmo padrão usado em Boulder para Tetuan City.

- **Caminho base:** `Datasets/RealData/PowerConsumption/TetuanCity/`
- **Entradas/saídas principais:**
  - Leitura: `00_TetuanCity.csv`
  - Saída preparada: `01_TetuanCity_base.csv`
- **Transformações:**
  - Construção explícita de **TimeSlots**
    - `TimeSlot = []` → atribuição a `df_en['TS'] = TimeSlot`
  - Padronização de colunas de potência/energia
  - Tratamento de datas/horas (tokens `H`, `min` indicam normalização temporal)

---

### 05 - Tetuan - ScenarioBase.ipynb — *Cenário Base (Tetuan City)*
**Objetivo:** consolidar o **Cenário Base** de Tetuan a partir do arquivo base.

- **Entradas:** `01_TetuanCity_base.csv`
- **Renomeações e derivadas:**
  - `PconvTotal → Pconv`
  - Cálculo de:
    - `Pmax_Tuc = Pconv + PEv`
- **Saídas geradas:**
  - `pc_tet_20170101_baseline.csv` (**Cenário Base — Tetuan**)

---

### 06 - CampoGrande - ScenarioBase.ipynb — *Cenário Base (Campo Grande)*
**Objetivo:** consolidar o **Cenário Base** local (Campo Grande) a partir de medição real.

- **Fontes:**
  - `Energisa/Datasets/energisaDemanda.csv` (demanda medida)
  - Caminho de saída sugerido: `Datasets/OriginalData/PowerConsumption/CampoGrande/`
- **Transformações:**
  - Conversão de `DateTime` para `datetime` e **filtro por dia** alvo (criação de **dataset diário**)
  - Construção de **TimeSlots (TS)**:  
    `adapted_dataset['TS'] = range(1, 145)`  → 144 *timeslots* de 15 min
  - Cálculos de potência:
    - `Pconv = round(<medida de demanda>, 5)`
    - `Pmax_Tuc = round(Pconv + PEv, 5)`
- **Saída gerada:**
  - `pc_cgr_20220611_baseline.csv` (**Cenário Base — Campo Grande**)

---

## Ordem de Execução Recomendada

1) **Boulder**  
   a. `01 - AdaptationVF-Boulder (v1).ipynb` *(opcional para referência)*  
   b. **`02 - AdaptationVF-Boulder (v2).ipynb`** *(preferida)*  
   c. `03 - Boulder - ScenarioBase.ipynb`

2) **Tetuan City**  
   a. `04 - AdaptationVF-TetuanCity.ipynb`  
   b. `05 - Tetuan - ScenarioBase.ipynb`

3) **Campo Grande**  
   a. **Preparar** `Energisa/Datasets/energisaDemanda.csv`  
   b. `06 - CampoGrande - ScenarioBase.ipynb`

> **Nota:** se a v2 de Boulder estiver validada, use diretamente `06_EV_Charging_Input_VF_v2.csv` para montar o `07_Boulder_ev_base.csv`.

---

## Convenções de Padronização

- **Nomes de colunas:** `snake_case` quando aplicável; preservar nomes técnicos já consolidados (`Pconv`, `PEv`, `Pmax_Tuc`, `TS`, etc.).  
- **Tempo/fuso:** normalizar `datetime`; quando combinar cidades/dias, documentar fuso e considerar converter para fuso padrão do projeto (ex.: UTC).  
- **Frequência:** manter **15 min** para cenários diários (144 TS) quando for o padrão; se a fonte vier em `10T` ou horários irregulares, **resample** explícito e documentado.  
- **Unidades:** potência **kW**; energia **kWh**.  
- **Qualidade:** registrar regras de *outlier*, preenchimento de faltantes e remoção de duplicatas quando aplicadas.

---

## Ambiente e Execução

- **Python** ≥ 3.10  
- **JupyterLab/Notebook**
- **Bibliotecas**: `pandas`, `numpy`, `pyarrow` (se gravar parquet), `matplotlib`/`plotly` (opcional)

### Instalação (opcional)
```bash
pip install -r requirements.txt
```