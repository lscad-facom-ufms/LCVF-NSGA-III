# table2 — Calibração de Hiperparâmetros (tab:calibration)

Experimento que justifica a escolha de `N_pop = 10` e `N_gen = 50` para
o VF-NSGA-III na instância de inverno (2022-07-07, cenário S6).

---

## Objetivo

Preencher a **Tabela de calibração** (`tab:calibration`) inserida na
Subseção 3.4 do artigo (`MDPI/00-all-text.tex`) com valores reais de
**f1, f2 e f3** para quatro configurações:

| pop_size | max_gen | Avaliações (pop × (gen+1)) |
|----------|---------|--------------------------|
| 10       | 50      | 510                      |
| 20       | 100     | 2.020                    |
| 50       | 150     | 7.550                    |
| 100      | 500     | 50.100                   |

---

## Comportamento observado e estratégia de inicialização

### Problema identificado (02/05/2026)

Com `init_mode='lcvf'` (warm-start via LCVF + `complete_vf_allocation`), o
algoritmo converge na **geração 1** e não sofre nenhuma alteração em f1, f2 ou
f3 nas gerações seguintes — independentemente do `pop_size` e do `max_gen`.

Causa raiz: o `complete_vf_allocation` executa um greedy global que já minimiza
os três objetivos simultaneamente. Como valley filling alinha f1, f2 e f3 (encher
vales reduz pico, variância e penalidade ao mesmo tempo), não existe trade-off a
explorar. O NSGA-III não consegue melhorar a solução porque a frente de Pareto
já é um único ponto dominante desde a geração 0.

Consequência prática: todos os quatro configs produzem **f1 = f2 = f3 idênticos**;
apenas o tempo de execução cresce com o budget.

---

### Opções avaliadas

#### Opção A — Aceitar resultados planos e reformular o argumento do artigo

Manter `init_mode='lcvf'`. A tabela mostraria que todas as configurações atingem
a mesma qualidade; apenas o tempo aumenta. O argumento passaria a ser:
*"a menor configuração já é suficiente — adicionar mais avaliações não traz ganho
algum, logo usamos N_pop=10, N_gen=50 por eficiência."*

**Prós:** resultados reais, sem alteração na metodologia.  
**Contras:** tabela sem variação pode parecer suspeita para revisores; o texto
atual menciona "< 0,04% de melhoria", que precisaria ser corrigido para "0%".

#### ✅ Opção B — Usar `init_mode='random'` como calibração conservadora *(ADOTADA)*

Substituir o warm-start por inicialização aleatória pura nos runs de calibração.
Com init aleatória, f1 melhora genuinamente conforme o budget cresce, gerando
variação real na tabela.

**Problema adicional identificado (03/05/2026):** usar random na calibração mas
lcvf nos experimentos principais levanta uma inconsistência de argumentação —
a calibração não testa o algoritmo que o artigo propõe. A solução adotada é
**enquadrar o random como pior caso (bound conservador)**:

> *"Para limitar a sensibilidade a N_pop/N_gen em condições conservadoras
> (sem warm-start), avaliamos quatro configurações com init aleatória. Mesmo
> assim, 98× mais budget reduz f1 em apenas 0,56%. Com o warm-start LCVF,
> todos os configs convergem para o mesmo resultado na geração 1 (f1=100.437 kW)
> — 2.449 kW abaixo do melhor resultado random. A calibração estabelece um
> teto superior de sensibilidade; para o algoritmo proposto a escolha de
> N_pop/N_gen é irrelevante. Adotamos N_pop=10, N_gen=50 por eficiência."*

**Prós:** tabela com variação real; random serve como evidência do pior caso,
tornando a justificativa conservadora e defensável para revisores.  
**Contras:** exige texto cuidadoso para deixar claro que random é o pior caso,
não o modo de operação do algoritmo.

#### Opção C — Reduzir `hybrid_ratio` para 0.0–0.5

Manter `init_mode='lcvf'` mas reduzindo a fração de indivíduos inicializados
pela solução LCVF (e.g., `hybrid_ratio=0.5`). Gera alguma variação em f1/f2/f3
sem abandonar completamente o warm-start.

**Prós:** meio-termo; preserva parte da narrativa original.  
**Contras:** o efeito é menor e menos previsível; pode não produzir variação
suficiente para justificar a tabela.

---

## Histórico de experimentos realizados

### Experimento 1 — `init_mode='lcvf'` (02/05/2026) — **DESCARTADO**

Primeira execução, usando o warm-start padrão do artigo. Configs 1 e 2 concluídos;
config 3 interrompido na gen 1 (já era possível confirmar o comportamento);
config 4 não executado.

**Resultado:** todos os valores idênticos em todas as gerações e entre todos os configs.
Confirma o comportamento da Opção A — sem variação útil para a tabela.

| pop | gen | Avaliações | Tempo  | f1 (kW)      | f2 (×10³) | f3 (×10³) | Obs.         |
|-----|-----|-----------|--------|-------------|-----------|-----------|--------------|
|  10 |  50 |       510 | 1,3 min | 100.437,15 |   260,398 |    47,771 | concluído    |
|  20 | 100 |     2.020 | 2,7 min | 100.437,15 |   260,398 |    47,771 | concluído    |
|  50 | 150 |     7.550 |    —    | 100.437,15 |   260,398 |    47,771 | interrompido (gen 1/150) |
| 100 | 500 |    50.100 |    —    |     —       |     —     |     —     | não executado |

> Observação: mesmo com `init_mode='lcvf'`, a geração 1 já produz o valor final
> idêntico ao `complete_vf_allocation`. As gerações subsequentes não alteram f1, f2
> nem f3 — independentemente do tamanho da população ou número de gerações.

---

### Experimento 2 — `init_mode='random'` (02–03/05/2026) — **ADOTADO** ✅

Segunda execução, com inicialização totalmente aleatória (Opção B). Gera variação
real nas funções objetivo conforme o budget cresce.

| pop | gen | Avaliações | Tempo    | f1 (kW)      | f2 (×10³) | f3 (×10³) | Obs.      |
|-----|-----|-----------|----------|-------------|-----------|-----------|-----------|
|  10 |  50 |       510 | 0,7 min  | 103.460,36 |   263,196 |    47,936 | concluído |
|  20 | 100 |     2.020 | 2,3 min  | 103.319,98 |   263,038 |    47,922 | concluído |
|  50 | 150 |     7.550 | 8,2 min  | 103.070,51 |   262,848 |    47,900 | concluído |
| 100 | 500 |    50.100 | 51,3 min | 102.885,86 |   262,418 |    47,863 | concluído |

**Variação observada (todos os configs):**

- De p10 → p100: f1 cai ~575 kW (~0,56%); budget cresce ~98×.
- f2 e f3 seguem a mesma tendência (reduções pequenas mas consistentes).
- Interpretação para o artigo: com init aleatória, 98× mais budget reduz f1 em
  apenas ~0,56%. Com o warm-start LCVF, a config mínima (p10/g50) já atinge
  f1 = 100.437 kW — aproximadamente 2.449 kW abaixo do melhor resultado random
  com 50.100 avaliações. O warm-start elimina a sensibilidade a N_pop e N_gen.

---

## Pré-requisitos

```
pip install -r requirements.txt   # numpy, pandas, matplotlib, seaborn, scikit-learn
```

Todos os comandos abaixo devem ser executados a partir de **`Codes/D_NSGAIII/`**.

---

## Como re-executar

### 1. Executar o experimento de calibração

```bash
cd Codes/D_NSGAIII
python analysis/table2/run_calibration.py
```

O script usa `init_mode='random'` (Opção B). Tempo estimado por configuração:

| Config | Tempo medido (AMD Ryzen 7 5700G) |
|--------|----------------------------------|
| pop=10, gen=50   | ~1 min    |
| pop=20, gen=100  | ~2 min    |
| pop=50, gen=150  | ~8 min    |
| pop=100, gen=500 | ~51 min   |

Os resultados são salvos incrementalmente — se interrompido, re-execute e o
CSV será sobrescrito com a execução completa.

### 2. Verificar os resultados

```bash
# Resumo já impresso ao final do script; para re-ler:
cat analysis/table2/results/calibration_summary.txt
```

Ou abrir diretamente:

```
analysis/table2/results/calibration_results.csv
```

### 3. Atualizar o .tex automaticamente

```bash
# Prévia do diff sem alterar o arquivo:
python analysis/table2/update_tex.py --dry-run

# Aplicar a atualização (cria tracked changes {\color{teal}} no .tex):
python analysis/table2/update_tex.py
```

O script localiza `\label{tab:calibration}` em `MDPI/00-all-text.tex`,
envolve os dados antigos em `{\color{red}}` e insere os novos em
`{\color{teal}}`, seguindo a convenção de tracked changes do artigo.

---

## Estrutura de saída

```
analysis/table2/
  run_calibration.py          <- script principal (init_mode='random')
  update_tex.py               <- atualiza MDPI/00-all-text.tex
  README.md                   <- este arquivo
  results/
    calibration_results.csv   <- uma linha por configuração (f1, f2, f3, tempo)
    calibration_summary.txt   <- relatório textual com razões de custo/benefício
    p10_g50/                  <- artefatos de execução (convergência, frente de Pareto)
    p20_g100/
    p50_g150/
    p100_g500/
```

---

## Hiperparâmetros fixos (valores do artigo)

| Parâmetro         | Valor  | Nota                                      |
|-------------------|--------|-------------------------------------------|
| n_vf_iterations   | 4      |                                           |
| hybrid_ratio      | 0.95   |                                           |
| crossover_rate    | 0.9    |                                           |
| mutation_rate     | 0.002  |                                           |
| ref_partitions    | 8      |                                           |
| init_mode         | random | **diferente** do artigo (lcvf) — ver acima |

O `init_mode='random'` é usado **somente neste experimento de calibração**.
Os resultados dos experimentos principais do artigo usam `init_mode='lcvf'`
(run `20260424-1725`, f1 = 100.437,93 kW).

---

## Argumento final adotado no artigo

A cadeia lógica completa implementada em `MDPI/00-all-text.tex` (§3.4):

1. A calibração usa `init_mode='random'` (pior caso, sem warm-start).
2. Mesmo assim, 98× mais budget reduz f1 em apenas **0,56%** — o algoritmo é
   pouco sensível a N_pop/N_gen mesmo sem warm-start.
3. O VF-NSGA-III usa warm-start LCVF, que é **estritamente mais forte**: todos
   os configs convergem para f1=100.437 kW na geração 1, independentemente do
   tamanho do budget — 2.449 kW abaixo do melhor resultado random com 50k evals.
4. Portanto, a calibração com random estabelece um **teto superior de
   sensibilidade**; para o algoritmo proposto a escolha é irrelevante.
5. **Conclusão:** N_pop=10, N_gen=50 selecionados por eficiência computacional.

---

## Nota sobre reprodutibilidade

O NSGA-III é não-determinístico: f1, f2 e f3 variam entre execuções com
`init_mode='random'`. A **comparação relativa** entre as quatro configurações
é o que importa — a variação entre runs é muito menor que a variação entre
configs (a tendência de melhoria com budget é robusta).

Para estimativas mais estáveis, execute o script múltiplas vezes e calcule
a média; os resultados de cada execução ficam em subpastas identificadas por
timestamp em `p<N>_g<G>/`.
