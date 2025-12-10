# PowerConsumption Readme


## Campo Grande (CG/MS)  

> **Diretório**  
> `power-charging-ves\Codes\B_Inputs\PowerConsumption\CampoGrande`  
> **Readme alvo**  
> `power-charging-ves\Codes\B_Inputs\PowerConsumption\PowerConsumption Readme.md`

Este diretório contém **notebooks de preparação do perfil de consumo de energia da cidade de Campo Grande (CG/MS)** em base diária, já no **formato esperado pelas próximas etapas** (valley-filling, NSGA-III, etc.).  
Cada notebook lê a série histórica original da concessionária, **seleciona um dia (target_date)** e gera um **CSV normalizado** com _time slots_ (TS) de 10 minutos.

---

### 📦 O que há aqui

#### Notebooks por estação & dia da semana
| Notebook | Estação | Dia da semana | `target_date` |
|---|---|---:|---:|
| `pc_cgr_20220707_winter_thu.ipynb` | winter | thu | 2022-07-07 |
| `pc_cgr_20221005_spring_wed.ipynb` | spring | wed | 2022-10-05 |
| `pc_cgr_20230104_summer_wed.ipynb` | summer | wed | 2023-01-04 |
| `pc_cgr_20230405_autumn_wed.ipynb` | autumn | wed | 2023-04-05 |

> Os notebooks acima seguem a mesma lógica: definem `target_date`, `season` e `dow`, extraem o dia correspondente do dataset original e **salvam o CSV adaptado** em `Datasets/ProcessedData/Cities/CampoGrande/`.

---

### 🧭 Fluxo em alto nível (por notebook)

1. **Definição de caminhos**  
   - **Origem (bruta):** `Datasets/OriginalData/PowerConsumption/CampoGrande/energisaDemanda.csv`  
   - **Saída (processada):** `Datasets/ProcessedData/Cities/CampoGrande/`

2. **Seleção do dia (target_date)**  
   - Ex.: `target_date = '2023-04-05'` → vira chave `selected_day_display = '20230405'`.

3. **Construção do dataset adaptado**  
   - Cria `TS = 1..144` (slots de 10 min / 24h).  
   - Converte `DateTime` original e **filtra somente o dia** (`== target_date`).  
   - Amostra alternada do original (`index % 2 == 1`) para manter passo de 10 min (quando a série bruta estiver em 5 min).  
   - Colunas geradas:
     - `TS`: índice de 1 a 144 (10 min).  
     - `Time`: string no formato `HH:MM`.  
     - `Pconv`: consumo convencional do dia (kW) — derivado de `SomaTotal P(kW)` do arquivo original.  
     - `PEv`: inicializado em `0` (lugar reservado às cargas de EV).  
     - `Pmax_Tuc`: `Pconv + PEv` (total instantâneo para etapas seguintes).

4. **Gravação do CSV de saída**  
   - Padrão (opção 1 — **baseline**):  
     `Datasets/ProcessedData/Cities/CampoGrande/pc_cgr_{yyyymmdd}_baseline.csv`  
   - Padrão (opção 2 — **estação + dia da semana**):  
     `Datasets/ProcessedData/Cities/CampoGrande/pc_cgr_{yyyymmdd}_{season}_{dow}.csv`

---

### 🧾 Convenção de nomes (arquivos de cidade)

- **Padrão recomendado**:  
  `pc_{city3}_{yyyymmdd}[_{season}_{dow}][_vN].csv`

- **Exemplos**  
  - `pc_cgr_20230405_autumn_wed.csv`  
  - `pc_cgr_20220611_baseline.csv`  
  - `pc_cgr_20230405_autumn_wed_v2.csv`

- **Regex sugerida**  
  ```
  ^pc_[a-z]{3}_[0-9]{8}(?:_(summer|autumn|winter|spring)_(mon|tue|wed|thu|fri|sat|sun))?(?:_v[0-9]+)?\.csv$
  ```

> **city3** para Campo Grande é `cgr`.

---

### ▶️ Como executar

> **Pré-requisitos**: Python 3.x, Jupyter, pandas, numpy, matplotlib.  
> **Pré-condição**: o arquivo **original** `energisaDemanda.csv` deve existir em  
> `Datasets/OriginalData/PowerConsumption/CampoGrande/`

1. **Abra** o notebook desejado (por exemplo, `pc_cgr_20230405_autumn_wed.ipynb`).
2. **Ajuste** estes parâmetros (se necessário):
   - `target_date = 'AAAA-MM-DD'` (data do dia alvo)
   - `season = 'autumn' | 'winter' | 'spring' | 'summer'`
   - `dow = 'mon' | 'tue' | 'wed' | 'thu' | 'fri' | 'sat' | 'sun'`
3. **Execute todas as células**.
4. **Verifique a saída** em:  
   `Datasets/ProcessedData/Cities/CampoGrande/pc_cgr_{yyyymmdd}_{season}_{dow}.csv`  
   *(ou `_baseline.csv`, se usar a variante baseline).*

---

### 📚 Esquema do CSV gerado

| Coluna | Tipo | Descrição |
|---|---|---|
| `TS` | int | Time slot (1..144) em passos de 10 min |
| `Time` | string | Horário no formato `HH:MM` |
| `Pconv` | float | Consumo convencional do dia (kW) |
| `PEv` | float | Carga de EV (inicialmente 0; preenchida posteriormente) |
| `Pmax_Tuc` | float | Soma `Pconv + PEv` (total instantâneo) |

---

### 🔧 Dúvidas comuns (FAQ)

- **O dataset original está em 5 min. Por que só 144 linhas no adaptado?**  
  O notebook faz uma **amostragem alternada** (`index % 2 == 1`) para **10 min**, resultando em 144 TS.

- **Onde ajusto a data do dia (target_date)?**  
  No topo do notebook (células de configuração). Ex.: `target_date = '2023-04-05'`.

- **Quero salvar como `_baseline.csv` em vez de `{season}_{dow}`.**  
  Use a **opção 1 (baseline)** no bloco de “nome de arquivo” do notebook.

- **E se eu quiser outra cidade?**  
  Crie uma pasta análoga e replique a estrutura, ajustando `city3`, caminho do CSV original e convenção de nomes.

---

### 🗂️ Organização sugerida no repositório de dados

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

### ✅ Checklist rápido

- [ ] `energisaDemanda.csv` presente no caminho original  
- [ ] `target_date`, `season`, `dow` definidos  
- [ ] Execução completa sem erros  
- [ ] CSV gerado em `ProcessedData/Cities/CampoGrande/` com nome no padrão  
- [ ] Colunas (`TS`, `Time`, `Pconv`, `PEv`, `Pmax_Tuc`) conferidas

---

> **Observação:** Este readme documenta a **cidade Campo Grande**. Para outras cidades, adotar **a mesma convenção** (`pc_{city3}_...`) e **o mesmo pipeline** (seleção de dia, normalização & salvamento).
