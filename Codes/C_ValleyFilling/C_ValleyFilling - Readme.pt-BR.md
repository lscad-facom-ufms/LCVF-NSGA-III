# C_ValleyFilling

> Pasta do projeto `power-charging-ves\Codes\C_ValleyFilling` dedicada aos experimentos de Valley Filling para carregamentodescarga coordenada de frotas de EVs. Contém três variações do algoritmo — `clássica (CVF)`, `otimista (OVF)` e `conservação de carga (LCVF)` — aplicadas a diferentes cenários de consumo de energia e perfis de veículos.

---

## ✅ Conteúdo da pasta (versões atualizadas)

- `01 - CVF Classic ValleyFilling.ipynb`  
  Implementação clássica (CVF) do Valley Filling conforme literatura base. Equaliza o perfil de demanda deslocando carga para os vales, respeitando limites operacionais.

- `02 - OVF OptimisticValleyFilling.ipynb`  
  Variação otimista (OVF) com configuração de parâmetros voltada a maior alisamento da curva (aceita maior agressividade no preenchimento dos vales quando factível).

- `03 - LCVF LoadConservationValleyFilling.ipynb`  
  Versão LCVF que enfatiza conservação de carga (mesma energia total previstaconsumida), garantindo que redistribuições não alterem o balanço energético final.

---

## 📦 Estrutura esperada de dados (entradas)

```
Datasets/
  ProcessedData/
    Cities/
      CampoGrande/
        pc_cgr_YYYYMMDD_baseline.csv
        ... (outros perfis de cidade .csv)
      Tetuan/
        pc_tet_YYYYMMDD_baseline.csv
        ... (outros perfis de cidade .csv)
    Vehicles/
      Boulder/
        evp_bld_s1_baseline.csv
        evp_bld_s2_flexible.csv
        evp_bld_s3_increased.csv
        evp_bld_s4_8hours.csv
        evp_bld_s5_24hours.csv
        evp_bld_s6_baseline_increased.csv
        evp_bld_minimum_10evs_extras_columns.csv
        evp_bld_reduced_100evs.csv
      PaloAlto/
        ... (arquivos .csv equivalentes)
```


> **Padrões úteis**  
> Cidades: `pc_{city3}_{yyyymmdd}_{slug}.csv` (ex.: `pc_cgr_20220611_baseline.csv`)  
> Veículos (Boulder): `evp_bld_{token}.csv` (ex.: `evp_bld_s1_baseline.csv`)

---


## 🔧 Parâmetros principais (uniformizados nos 3 notebooks)

```python
# Raiz do repositório (ajuste conforme seu clone/local)
path_root = './../../'  # relativo a Codes/C_ValleyFilling

# Escolhas NÃO-INTERATIVAS (defina 0 ou None p/ modo interativo com menus)
SCENARIO_DIR_CHOICE  = 1    # 1=Boulder | 2=PaloAlto | 0/None=perguntar
SCENARIOFILE_CHOICE  = 0    # 1..N escolhe arquivo de veículos | 0/None=perguntar

CITY_DIR_CHOICE      = 1    # 1=CampoGrande | 2=Tetuan | 0/None=perguntar
CITYFILE_CHOICE      = 1    # 1..N escolhe arquivo de cidade | 0/None=perguntar

ITERATION_COUNT      = 15   # nº máx. de iterações da heurística
DECIMAL_DIGITS       = 5    # arredondamento numérico nas saídas

FILE_PATTERN         = "*.csv"  # filtro ao listar arquivos
HEURISTIC_ALIAS      = "CVF"    # ou "OVF" / "LCVF" conforme o notebook
```

**Modo interativo:** deixe `*_CHOICE = 0` ou `None` para aparecerem menus de seleção.  
**Modo não-interativo:** defina índices (`1..N`) para cada escolha e o fluxo roda sem perguntar.

---

## ▶️ Como executar (passo a passo)

1. **Abra** o notebook desejado:  
   - `01 - CVF Classic ValleyFilling.ipynb` (CVF)  
   - `02 - OVF OptimisticValleyFilling.ipynb` (OVF)  
   - `03 - LCVF LoadConservationValleyFilling.ipynb` (LCVF)

2. **Ajuste `path_root`** para apontar à raiz do repositório.  
   - Se você está em `Codes/C_ValleyFilling`, normalmente `./../../` funciona.

3. **Selecione os arquivos de entrada** (Veículos e Cidade):  
   - **Interativo:** defina `SCENARIO_DIR_CHOICE=0`, `SCENARIOFILE_CHOICE=0`, `CITY_DIR_CHOICE=0`, `CITYFILE_CHOICE=0`. O notebook listará pastas/arquivos e você escolherá pelo menu.  
   - **Não-interativo:** defina os índices (`1..N`) correspondentes às opções desejadas para cada lista.

4. (Opcional) Ajuste `ITERATION_COUNT` (mais iterações ⇒ alisamento potencialmente maior) e `DECIMAL_DIGITS` (comparabilidade entre módulos).

5. **Execute todas as células** (Kernel → Restart & Run All / Run All).

6. **Verifique as saídas** na pasta de resultados (detalhes abaixo).

---

## 📁 Organização das saídas

O nome da instância (**inst_name**) é construído a partir dos arquivos de entrada, ex.:  
`inst_bld_s1_cgr_20220611_baseline`

Os artefatos são gravados em:

```
Results/<CityName>/VF/<HEURISTIC_ALIAS>/<inst_name>/
```

**Exemplo:**
```
Results/CampoGrande/VF/CVF/inst_bld_s1_cgr_20220611_baseline/
  ├─ Fig_*.png          # gráficos gerados (perfil original x alisado etc.)
  ├─ *.csv              # séries/tabelas resultantes
  └─ log_*.txt          # (se aplicável) registro de execução/diagnóstico
```

> **CityName** vem do `pc_*.csv` (ex.: `CampoGrande`, `Tetuan`).  
> **HEURISTIC_ALIAS** ∈ {`CVF`, `OVF`, `LCVF`} conforme o notebook.

---

## 🧠 Diferenças entre as variações

- **CVF:** preenche *vales* deslocando carga e minimizando picos (balanceamento clássico).  
- **OVF:** mantém a ideia do CVF, mas tenta alisar **mais agressivamente** quando as restrições permitem.  
- **LCVF:** **conserva a energia total**; altera **quando** consumir, não **quanto**.

---

## 🛠️ Dicas e diagnóstico

- **Erros de caminho/arquivo** (`FileNotFoundError`): verifique `path_root`, a existência de `Datasets/ProcessedData/Cities` e `.../Vehicles`, e os nomes dos `.csv` escolhidos.  
- **Conferência de instância:** o `inst_name` impresso deve refletir os arquivos escolhidos; use-o para navegar até a pasta correta em `Results/`.  
- **Interativo vs. Automação:** para *pipelines* reprodutíveis (CI/execução em lote), prefira **não-interativo** fixando índices. Para exploração manual, use **interativo**.  
- **Iterações:** aumentar `ITERATION_COUNT` pode melhorar o alisamento, mas também o tempo de execução.  
- **Arredondamento:** ajuste `DECIMAL_DIGITS` para facilitar diffs entre módulos (A_PreProcessing → C_ValleyFilling → …).

---

## 🔗 Integração no pipeline

As saídas em `Results/<City>/VF/<Heuristic>/<inst>/` alimentam as etapas seguintes (simulações/otimização). Mantenha a convenção de nomes para facilitar o *tracking* entre módulos.

---

## 📚 Referência

Jian, L.; Zheng, Y.; Shao, Z. *High Efficient Valley-Filling Strategy for Smart Charging of Electric Vehicles*.
