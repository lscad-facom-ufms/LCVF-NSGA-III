# Diagnóstico: Incoerência entre Figuras Pareto 3D e Hiperparâmetros Documentados

**Data:** 2026-05-03  
**Arquivo LaTeX:** `MDPI/00-all-text.tex`  
**Figuras afetadas:** `MDPI/figures/Fig_Pareto_3D_lcvf_{winter,spring,summer,autumn}.{pdf,png}`  
**Script gerador:** `Codes/D_NSGAIII/analysis/pareto3D/run_pareto3d.py`  
**Script de figuras:** `Codes/D_NSGAIII/analysis/pareto3D/gen_figure_pareto3d.py`

---

## 1. Situação atual

### 1.1 O que está em `MDPI/figures/`

As quatro figuras da fronteira de Pareto 3D (`Fig_Pareto_3D_lcvf_*.pdf/png`) foram geradas
por `run_pareto3d.py` com os valores **default hardcoded** do script:

```python
POP_SIZE = 50
MAX_GEN  = 150
```

Cada figura mostra a **nuvem de todos os candidatos avaliados** (pontos laranja-avermelhados)
ao longo de toda a busca evolutiva. Com p=50, g=150, isso representa:

```
50 × (150 + 1) = 7.550 avaliações por estação × 4 estações = 30.200 pontos por passe
```

Confirmado pelo `pareto3d_data.csv` raiz (arquivo que originou as figuras atuais):

| point_type | Count |
|---|---|
| lcvf_dominated | 30.193 |
| lcvf_pareto_front | 7 |
| lcvf_ref | 4 |
| random_dominated | 29.881 |
| random_pareto_front | 319 |
| random_final_pf | 178 |
| lcvf_final_pf | 7 |

### 1.2 O que o paper documenta

`tab:nsga-hyper` (Materials and Methods, Hyperparameters) declara explicitamente:

```
Population size N_pop  = 10
Number of generations  = 50
```

Com esses parâmetros, o total de avaliações seria:

```
10 × (50 + 1) = 510 avaliações por estação × 4 estações = 2.040 pontos por passe
```

Confirmado pelo `results/p10_g50/pareto3d_data.csv`:

| point_type | Count |
|---|---|
| lcvf_dominated | 2.034 |
| lcvf_pareto_front | 6 |
| lcvf_ref | 4 |
| random_dominated | 1.906 |
| random_pareto_front | 134 |
| random_final_pf | 39 |
| lcvf_final_pf | 6 |

---

## 2. Incoerências identificadas no texto

### 2.1 [CRÍTICA] Número de pontos na nuvem contradiz os hiperparâmetros

**Localização:** `subsec:pareto-front`, linha ~526

**Trecho do paper:**
> *"Each subplot displays the **complete set of candidate solutions evaluated throughout
> the evolutionary search** (orange-red cloud) alongside the final non-dominated front
> (blue diamond markers)."*

**Problema:** A figura mostra ~7.550 pontos por estação (p50_g150). Qualquer leitor que
aplique os hiperparâmetros documentados calcula `10 × 51 = 510` avaliações por estação —
divergência de **14,7×** em relação ao que a figura exibe. A afirmação de que a nuvem
é o "conjunto completo de candidatos avaliados" é factualmente falsa para p=10, g=50.

**Tamanho das frontes random por configuração (evidência numérica):**

| Estação | random PF (p50_g150) | random PF (p10_g50) |
|---|---|---|
| winter | 57 pontos | 15 pontos |
| spring | 113 pontos | 46 pontos |
| summer | 36 pontos | 25 pontos |
| autumn | 113 pontos | 48 pontos |

---

### 2.2 [MÉDIA] Descrição visual "tightly concentrated" pode não se aplicar

**Localização:** `subsec:pareto-front`, linha ~526

**Trecho do paper:**
> *"The candidate cloud is **tightly concentrated** near the Pareto-optimal region
> across all four seasons, reflecting the strong guidance of the LCVF warm-start:
> the search is confined to a narrow, grid-compliant subspace from the first generation onward."*

**Problema:** Esta descrição foi escrita observando figuras com 7.550 pontos por estação.
Com 510 pontos (p10_g50), a nuvem é 14,7× mais esparsa. A percepção visual de
"concentração" pode ser diferente, dependendo do resultado gerado.

**Nota:** O argumento qualitativo (busca confinada à região grid-compliant pelo LCVF warm-start)
permanece válido independentemente de p/g. O risco é puramente visual/descritivo.

---

### 2.3 [BAIXA] Fator de hipervolume 1.39–1.49× pode estar incorreto

**Localização:** `subsec:pareto-front`, linha ~526

**Trecho do paper:**
> *"the hypervolume of the LCVF-initialized best solution (relative to the per-season nadir)
> exceeds that of the best-performing random-initialized solution by a factor of
> **1.39--1.49×** (average 1.46×)"*

**Problema:** Este fator foi calculado a partir das frontes do p50_g150 onde o random
tinha muito mais pontos (57–113 por estação). Com p10_g50, o random tem 15–48 pontos por
estação e f1_min pior (menos exploração). A tabela abaixo mostra que o random é mais fraco
em p10_g50, o que significa que o LCVF aparece com vantagem **ainda maior** — ou seja,
o fator 1.39–1.49× provavelmente está **subestimando** a vantagem real do p10_g50:

| Estação | f1_min lcvf (ambas) | f1_min random p50_g150 | f1_min random p10_g50 |
|---|---|---|---|
| winter | 100.437 kW | 103.103 kW | 103.485 kW |
| spring | 137.028 kW | 142.996 kW | 143.451 kW |
| summer | 100.377 kW | 103.424 kW | 103.730 kW |
| autumn | 126.154 kW | 131.277 kW | 131.922 kW |

O resultado lcvf é idêntico em ambas as configurações porque com `hybrid_ratio=0.95`
e `init_mode=lcvf` o algoritmo converge deterministicamente ao mesmo ponto (std=0 kW
nas 30 runs, confirmado na campanha principal). O que varia é a qualidade do random.

O fator de HV precisa ser **recalculado** usando os dados de p10_g50 para ser
consistente com os hiperparâmetros documentados.

---

## 3. Origem do problema

O `run_pareto3d.py` é um script de **análise/visualização** que roda o algoritmo com
parâmetros maiores (p=50, g=150) para produzir uma nuvem visualmente mais rica.
Ele não foi concebido para reproduzir exatamente o experimento documentado no paper.
Quando as figuras foram copiadas para `MDPI/figures/`, essa distinção não foi registrada,
gerando a incoerência atual.

O script `run_pareto3d.py` recebeu em 2026-05-03 os argumentos `--pop-size` e `--max-gen`
precisamente para permitir rodar com p10_g50. Os dados de p10_g50 já existem em
`results/p10_g50/pareto3d_data.csv` e as figuras correspondentes podem ser geradas.

---

## 4. Ação corretiva recomendada

**Opção A — Regenerar figuras com p10_g50** *(recomendada)*

Substitui as figuras em `MDPI/figures/` por versões consistentes com os hiperparâmetros
documentados. Requer verificação visual para confirmar que a nuvem de 510 pontos ainda
ilustra o argumento de confinamento da busca.

```bash
# Executar a partir de Codes/D_NSGAIII/

# Passo 1: já existe — dados p10_g50 em results/p10_g50/pareto3d_data.csv
# Verificar:
#   lcvf_dominated=2034, lcvf_pareto_front=6, random_dominated=1906, random_pareto_front=134

# Passo 2: gerar as figuras e copiar para MDPI/figures/
python analysis/pareto3D/gen_figure_pareto3d.py \
    --data-csv analysis/pareto3D/results/p10_g50/pareto3d_data.csv \
    --copy

# Figuras geradas em: analysis/pareto3D/results/p10_g50/lcvf_seasons/
# Copiadas para:      MDPI/figures/Fig_Pareto_3D_lcvf_{winter,spring,summer,autumn}.{pdf,png}
```

Após a geração, verificar visualmente se "tightly concentrated" ainda descreve
adequadamente as figuras. Se não, rever o parágrafo da `subsec:pareto-front`.

**Opção B — Declarar explicitamente no texto** *(alternativa)*

Manter as figuras p50_g150 e adicionar nota na legenda da figura explicando que
parâmetros maiores foram usados apenas para a visualização:

```latex
% Substituir a legenda atual por:
\caption{Three-dimensional Pareto fronts for VF--NSGA-III with LCVF initialization.
Orange-red cloud: candidate solutions evaluated during the search
($N_{\mathrm{pop}}=50$, $N_{\mathrm{gen}}=150$, for visualization density);
blue diamond markers~($\Diamond$): final non-dominated front.
All reported metrics use $N_{\mathrm{pop}}=10$, $N_{\mathrm{gen}}=50$.
Axis values of $f_2$ and $f_3$ are scaled to $\times10^3$.}
```

Desvantagem: cria uma discrepância metodológica explícita que revisores podem questionar.

---

## 5. Resumo das prioridades

| # | Incoerência | Severidade | Localização no tex | Ação |
|---|---|---|---|---|
| 1 | Nuvem mostra 7.550 pts/estação mas paper documenta 510 | **CRÍTICA** | `subsec:pareto-front` l.~526 | Regenerar figuras (Opção A) |
| 2 | "tightly concentrated" pode não se aplicar a 510 pts | **MÉDIA** | `subsec:pareto-front` l.~526 | Verificar visualmente após Opção A |
| 3 | Fator HV 1.39–1.49× calculado com dados p50_g150 | **BAIXA** | `subsec:pareto-front` l.~526 | Recalcular com dados p10_g50 |

---

## 6. Arquivos de referência

| Arquivo | Descrição |
|---|---|
| `analysis/pareto3D/results/pareto3d_data.csv` | CSV raiz — gerou figuras p50_g150 atualmente em MDPI |
| `analysis/pareto3D/results/p10_g50/pareto3d_data.csv` | CSV p10_g50 — pronto para gerar figuras corretas |
| `analysis/pareto3D/results/p50_g150/lcvf_seasons/` | Figuras p50_g150 arquivadas (não substituir) |
| `MDPI/figures/Fig_Pareto_3D_lcvf_*.{pdf,png}` | Figuras atuais no paper — geradas com p50_g150 |
| `analysis/pareto3D/run_pareto3d.py` | Script gerador (aceita `--pop-size` e `--max-gen`) |
| `analysis/pareto3D/gen_figure_pareto3d.py` | Script de figuras (aceita `--data-csv` e `--copy`) |
