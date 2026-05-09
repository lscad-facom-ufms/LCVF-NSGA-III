# pareto3D — Figura 3D da Frente de Pareto (melhorada)

Melhoria da `Fig_Pareto_3D` existente, motivada pela revisão do
Prof. Ricardo Santos (02/05/2026). Gera figuras 3D que mostram a
**população completa** (pontos dominados + frente de Pareto) e a
**referência LCVF warm-start** por estação.

---

## Motivação

Na conversa de 02/05/2026, o Prof. Ricardo Santos identificou dois problemas
na figura anterior e propôs a solução:

> *"O ideal era que a gente mostrasse um conjunto de pontos e mostrasse onde
> está a frente de Pareto retornada pelo algoritmo. Talvez a gente faria um
> gráfico por estação, mostrando o conjunto de pontos da estação e aqui está
> a frente Pareto retornada pelo algoritmo."*

**Problema da figura anterior (`Fig_Pareto_3D.png` em `MDPI/figures/`):**
- Mostrava apenas os 10 pontos da frente de Pareto (random init) + estrela LCVF
- Não mostrava a população completa (pontos dominados)
- Combinava todas as 4 estações num único gráfico, dificultando a leitura

**O que esta versão adiciona:**
- Pontos dominados (cinza, semi-transparente): mostra o espaço de busca explorado
- Frente de Pareto destacada (cor por estação): o que o algoritmo selecionou
- Referência LCVF (estrela dourada): domina todos os pontos da frente random
- Figura `seasonal`: 4 subplots (2×2), um por estação — **formato recomendado**
- Figura `unified`: todas as estações em um único plot — alternativa compacta

---

## Estado atual da figura original

| Arquivo | Local | Gerado por |
|---------|-------|-----------|
| `Fig_Pareto_3D.png` | `MDPI/figures/` | `analysis/fig_pareto.ipynb` |
| `Fig_Pareto_3D.pdf` | `MDPI/figures/` | `analysis/fig_pareto.ipynb` |

A figura original mostra: random init Pareto front (10 pts/estação) + LCVF star.
**Limitação:** não mostra pontos dominados; todas as estações num único gráfico.

---

## Figuras geradas por este módulo

| Figura | Formato | Descrição |
|--------|---------|-----------|
| `Fig_Pareto_3D_seasonal.pdf/.png` | 2×2 subplots | **Recomendado** — um painel por estação |
| `Fig_Pareto_3D_unified.pdf/.png`  | 1 plot único  | Compacto — todas as estações sobrepostas |

Ambas são copiadas automaticamente para `MDPI/figures/`.

---

## Como executar

Todos os comandos a partir de **`Codes/D_NSGAIII/`**:

### 1. Gerar os dados (4 estações, ~32 min)

```bash
python analysis/pareto3D/run_pareto3d.py
```

Executa VF-NSGA-III com `init_mode='random'`, `pop_size=50`, `max_gen=150`
para cada uma das 4 estações. Salva toda a população final (pontos dominados
+ frente de Pareto) + a referência LCVF em:

```
analysis/pareto3D/results/pareto3d_data.csv
```

Tempo estimado por estação (AMD Ryzen 7 5700G):

| Estação | Tempo |
|---------|-------|
| winter | ~8 min |
| spring | ~8 min |
| summer | ~8 min |
| autumn | ~8 min |
| **Total** | **~32 min** |

Os dados são salvos incrementalmente — se interrompido, re-execute e o CSV
será sobrescrito com a execução completa.

### 2. Gerar as figuras (~10 s)

```bash
# Gera ambas as figuras e copia para MDPI/figures/
python analysis/pareto3D/gen_figure_pareto3d.py

# Apenas a figura seasonal (2x2 subplots):
python analysis/pareto3D/gen_figure_pareto3d.py --seasonal-only

# Apenas a figura unificada:
python analysis/pareto3D/gen_figure_pareto3d.py --unified-only

# Sem copiar para MDPI/figures/:
python analysis/pareto3D/gen_figure_pareto3d.py --no-copy

# Ajustar ângulo de visão:
python analysis/pareto3D/gen_figure_pareto3d.py --elev 30 --azim -60
```

---

## Estrutura dos dados (`pareto3d_data.csv`)

| Coluna | Tipo | Descrição |
|--------|------|-----------|
| `season` | string | `winter` / `spring` / `summer` / `autumn` |
| `f1` | float | Pico de potência (kW) — objetivo 1 |
| `f2` | float | Variação de carga — objetivo 2 |
| `f3` | float | Penalidade de vale — objetivo 3 |
| `point_type` | string | `dominated` / `pareto_front` / `lcvf_ref` |

### Tipos de ponto

| `point_type` | Cor na figura | Significado |
|--------------|---------------|-------------|
| `dominated`  | Cinza (●) | Indivíduos da população final dominados por algum outro |
| `pareto_front` | Cor da estação (◆) | Indivíduos não-dominados — frente de Pareto retornada |
| `lcvf_ref`   | Dourado (★) | Resultado da campanha principal com `init_mode='lcvf'` (20260424-1725) |

---

## Estrutura de saída

```
analysis/pareto3D/
  run_pareto3d.py            <- gera pareto3d_data.csv (4 estações, ~32 min)
  gen_figure_pareto3d.py     <- gera as figuras a partir do CSV
  README.md                  <- este arquivo
  results/
    pareto3d_data.csv        <- dados: dominated / pareto_front / lcvf_ref
    winter/                  <- artefatos de execução (convergência, etc.)
    spring/
    summer/
    autumn/
    Fig_Pareto_3D_seasonal.pdf/.png  <- figura 2x2 (gerada por gen_figure_pareto3d.py)
    Fig_Pareto_3D_unified.pdf/.png   <- figura unificada
```

Após geração, as figuras são copiadas automaticamente para `MDPI/figures/`.

---

## Hiperparâmetros do experimento de dados

| Parâmetro | Valor | Nota |
|-----------|-------|------|
| `pop_size` | 50 | |
| `max_gen` | 150 | |
| `init_mode` | `random` | Sem warm-start — mostra espaço de busca real |
| `n_vf_iterations` | 4 | Mesmo do artigo |
| `crossover_rate` | 0.9 | Mesmo do artigo |
| `mutation_rate` | 0.002 | Mesmo do artigo |
| `ref_partitions` | 8 | Mesmo do artigo |
| `hybrid_ratio` | 0.95 | Mesmo do artigo |

A referência LCVF (`lcvf_ref`) vem da campanha principal (`20260424-1725`),
com `init_mode='lcvf'` — **não** é re-executada por este script.

---

## Decisão pendente

A inclusão destas figuras no `.tex` depende de decisão com o Prof. Ricardo
Santos sobre qual formato adotar:

- **`Fig_Pareto_3D_seasonal`** (4 subplots) — mais detalhado, ocupa mais espaço
- **`Fig_Pareto_3D_unified`** (1 plot) — mais compacto, comparação entre estações

Após a decisão, atualizar `MDPI/00-all-text.tex` com o `\includegraphics`
apropriado (substituindo ou complementando `Fig_Pareto_2D`).

---

## Referência LCVF (`lcvf_ref`)

Valores da campanha principal (run `20260424-1725`, `init_mode='lcvf'`):

| Estação | f1 (kW) | f2 | f3 |
|---------|---------|----|----|
| winter | 100.437,93 | 260.398,38 | 47.771,34 |
| spring | 137.028,72 | 370.398,82 | 111.790,80 |
| summer | 100.376,81 | 220.966,78 | 53.388,70 |
| autumn | 126.154,98 | 309.864,89 | 96.447,49 |

Estes pontos dominam a frente de Pareto random em **todos os objetivos** e em
**todas as estações** — o que justifica o warm-start LCVF como contribuição
central do artigo.
