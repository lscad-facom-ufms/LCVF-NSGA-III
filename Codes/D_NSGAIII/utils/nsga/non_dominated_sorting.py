import numpy as np


def non_dominated_sorting(population, F_values, G_values):
    """
    Ordenação não-dominada vetorizada (sem duplo loop Python).

    Regras de dominância (constraint domination, Deb et al.):
      - feasível domina infeasível sempre
      - dois feasíveis: dominância de Pareto nos objetivos
      - dois infeasíveis: menor violação total domina
    """
    pop_size = len(population)

    total_violation = np.sum(np.maximum(G_values, 0), axis=1)
    is_feasible = total_violation <= 0

    # ── Matriz de dominância (n × n): dominates[p, q] = True se p domina q ──
    feas = is_feasible                          # (n,)
    viol = total_violation                      # (n,)

    # Caso 1: p feasível, q infeasível
    case_feas_infeas = feas[:, None] & ~feas[None, :]          # (n, n)

    # Caso 2: ambos feasíveis — dominância de Pareto
    both_feas = feas[:, None] & feas[None, :]                  # (n, n)
    Fp = F_values[:, None, :]                                   # (n, 1, m)
    Fq = F_values[None, :, :]                                   # (1, n, m)
    pareto = np.all(Fp <= Fq, axis=2) & np.any(Fp < Fq, axis=2)  # (n, n)

    # Caso 3: ambos infeasíveis — menor violação domina
    both_infeas = ~feas[:, None] & ~feas[None, :]              # (n, n)
    viol_dom = viol[:, None] < viol[None, :]                   # (n, n)

    dominates = case_feas_infeas | (both_feas & pareto) | (both_infeas & viol_dom)
    np.fill_diagonal(dominates, False)

    # domination_count[q] = nº de soluções que dominam q
    domination_count = dominates.sum(axis=0).astype(int)        # (n,)

    # ── Construção dos fronts ─────────────────────────────────────────
    fronts = []
    first_front = list(np.where(domination_count == 0)[0])
    fronts.append(first_front)

    current_front = 0
    while fronts[current_front]:
        next_front = []
        for p in fronts[current_front]:
            dominated_by_p = np.where(dominates[p])[0]
            domination_count[dominated_by_p] -= 1
            next_front.extend(dominated_by_p[domination_count[dominated_by_p] == 0].tolist())
        current_front += 1
        fronts.append(next_front)

    fronts.pop()
    return fronts
