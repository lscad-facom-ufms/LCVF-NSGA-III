[Codes — Guia](./../../../readme_geral.md)

# ElectricVehicle Readme

## Vehicles — City of Boulder (EV Profiles / Cenários S1–S6)

> **Diretório sugerido**: `Codes/…/Vehicles/Boulder/`  
> **Entrada base**: `Datasets/OriginalData/ElectricVehicle/CityOfBoulder/07_Boulder_ev_base.csv`  
> **Saídas (CSV)**: `Datasets/ProcessedData/Vehicles/Boulder/evp_bld_s{N}_*.csv`  
> **Granularidade temporal**: 144 *TimeSlots* (TS) por dia (janelas de 10 min)  
> **Colunas de janela**: `Start`, `End` (originais) → `Start2`, `End2` (ajustadas)  
> **Arredondamento**: valores numéricos são arredondados a 5 casas decimais

Este diretório contém seis notebooks que geram perfis de consumo/ocupação de veículos elétricos (EV) para o pipeline de simulação. Cada notebook lê o dataset base de Boulder, aplica transformações específicas (flexibilização de horários e/ou escalonamento de potência/energia) e salva um CSV pronto para uso nos módulos seguintes (p. ex., *Valley Filling*, V2G, NSGA-*).

---

### Visão Geral dos Cenários

| Cenário | Notebook | Saída (CSV) | O que faz | Observações principais |
|---|---|---|---|---|
| **S1 — Baseline** | `evp_bld_s1_baseline.ipynb` | `evp_bld_s1_baseline.csv` | Replica o dataset sem modificações de TS; cria `Start2`/`End2` iguais a `Start`/`End`. | Útil como **controle**. Mantém o traçado original de ocupação. |
| **S2 — Flexible (random)** | `evp_bld_s2_flexible.ipynb` | `evp_bld_s2_flexible.csv` | **Flexibiliza** os horários de conexão (`Start`/`End`) de forma aleatória controlada (seed fixa), gravando o resultado em `Start2`/`End2`. | Introduz variabilidade de conexão dos EVs. *Seed* documentada no notebook (ex.: `42`) para reprodutibilidade. |
| **S3 — Increased + Flexible** | `evp_bld_s3_increased.ipynb` | `evp_bld_s3_increased.csv` | **Aumenta o consumo/ potência em 3,5×** e **flexibiliza** `Start`/`End` (random). | Combina aumento de demanda com variabilidade de conexão. |
| **S4 — 8h Shifts (3 turnos)** | `evp_bld_s4_8hours.ipynb` | `evp_bld_s4_8hours.csv` | **Aumenta 3,5×** e força janelas de recarga em **3 turnos de 8h**: **0–8h**, **9–17h**, **18–24h** (ajustes em `Start2`/`End2`). | Emula políticas/slots operacionais por turno, úteis para restrições de rede/operacionais. |
| **S5 — 24h Full Occupancy** | `evp_bld_s5_24hours.ipynb.ipynb` | `evp_bld_s5_24hours.csv` | **Aumenta 3,5×** e define **todos os veículos ocupando os 144 TS** (ou seja, `Start2=1`, `End2=144`). | Caso-limite de **ocupação integral** do dia, para *stress tests* de rede/algoritmo. |
| **S6 — Baseline Increased** | `evp_bld_s6_baseline_increased.ipynb` | `evp_bld_s6_baseline_increased.csv` | **Aumenta 3,5×** o consumo dos EVs **sem alterar** `Start`/`End` (apenas clona em `Start2`/`End2`). | Mantém horários originais com maior demanda energética. |

> **Notas**  
> - Onde indicado “3,5×”, os campos de consumo/ potência (p. ex., `Energy`, `Power`) são multiplicados por **3.5**.  
> - A criação de `Start2` e `End2` preserva os originais (`Start`, `End`) e grava as janelas efetivamente usadas em simulação.  
> - Em cenários com aleatoriedade, o **seed** é fixado (documentado no notebook) para garantir **reprodutibilidade**.  
> - Todos os notebooks aplicam `round(5)` antes de salvar.

---

### Estrutura esperada (paths)

Datasets/
├─ OriginalData/
│ └─ ElectricVehicle/
│ └─ CityOfBoulder/
│ └─ 07_Boulder_ev_base.csv
└─ ProcessedData/
└─ Vehicles/
└─ Boulder/
├─ evp_bld_s1_baseline.csv
├─ evp_bld_s2_flexible.csv
├─ evp_bld_s3_increased.csv
├─ evp_bld_s4_8hours.csv
├─ evp_bld_s5_24hours.csv
└─ evp_bld_s6_baseline_increased.csv


Os notebooks assumem um `path_root` relativo (ex.: `./../../../../`) para navegar do diretório dos códigos até `Datasets/`. Ajuste se a sua estrutura diferir.

---

### Como executar

1. **Abra** o notebook do cenário desejado (`.ipynb`) no Jupyter/VS Code.  
2. **Confirme os caminhos** de entrada/saída no topo (variáveis `path_root`, `path_boulder_base`, `path_boulder_scenarios` e `file_csv`).  
3. **Execute todas as células**.  
4. **Verifique a saída** gerada em `Datasets/ProcessedData/Vehicles/Boulder/`.  

> Dependências típicas: `pandas`, `numpy` e, em alguns cenários, `matplotlib`/`random`.

---

### Boas práticas e integração

- **Naming**: os arquivos seguem o padrão `evp_bld_s{N}_{slug}.csv` (ex.: `evp_bld_s4_8hours.csv`), alinhado ao padrão geral do repo para *Vehicles*.  
- **Versionamento**: em alterações de parâmetros, considere sufixar `_v2`, `_v3` etc., mantendo os originais para rastreabilidade.  
- **Pipeline**: os CSVs aqui produzidos alimentam diretamente os módulos de simulação/otimização (p. ex., *Valley Filling*, estágios V2G e NSGA-*).  
- **Documentação**: descreva no *commit message* mudanças de seed, faixas de flexibilização e regras de turnos (S4) — isso facilita a reprodução de resultados.

---

### Checklist rápido

- [ ] `07_Boulder_ev_base.csv` disponível no caminho esperado.  
- [ ] `path_root` e pastas de saída conferidos.  
- [ ] Seed fixada onde houver aleatoriedade (S2, S3).  
- [ ] CSV gerado com `round(5)` e colunas `Start2`/`End2` corretas.  
- [ ] Arquivo nomeado conforme padrão do cenário.

---
