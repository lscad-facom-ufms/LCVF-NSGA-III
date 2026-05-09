import numpy as np

def niching_selection(front, population, F_values, ref_dirs, remaining,
                      already_selected_F=None):
    """
    Seleciona 'remaining' indivíduos de 'front' usando seleção nichada NSGA-III
    (Deb & Jain, 2014) com operações numpy para minimizar overhead Python.

    Algoritmo:
      1. Associa cada candidato à direção de referência mais próxima.
      2. Inicializa niche_count a partir dos fronts já aceitos.
      3. Itera 'remaining' vezes:
         - Direção com menor niche_count (desempate aleatório).
         - Primeiro ocupante: candidato de menor distância.
         - Ocupações seguintes: candidato aleatório.
    """
    n_dirs    = len(ref_dirs)
    front_arr = np.array(front)
    F_front   = F_values[front_arr]                           # (|front|, n_obj)

    # ── Distâncias e associações (vetorizados) ────────────────────
    diffs     = F_front[:, np.newaxis, :] - ref_dirs[np.newaxis, :, :]
    dists     = np.linalg.norm(diffs, axis=2)                 # (|front|, n_dirs)
    assoc     = np.argmin(dists, axis=1)                      # direção mais próxima
    min_dists = dists[np.arange(len(front_arr)), assoc]       # distância à direção

    # ── Niche count inicial (fronts já aceitos) ───────────────────
    niche_count = np.zeros(n_dirs, dtype=int)
    if already_selected_F is not None and len(already_selected_F) > 0:
        sel_F     = np.asarray(already_selected_F)
        d_sel     = np.linalg.norm(
            sel_F[:, np.newaxis, :] - ref_dirs[np.newaxis, :, :], axis=2
        )
        np.add.at(niche_count, np.argmin(d_sel, axis=1), 1)

    # ── Seleção iterativa (numpy em vez de listas Python) ────────
    available = np.ones(len(front_arr), dtype=bool)           # máscara O(1) update
    selected  = []

    for _ in range(remaining):
        if not np.any(available):
            break

        avail_assoc  = assoc[available]                       # direções disponíveis
        unique_dirs  = np.unique(avail_assoc)
        min_nc       = niche_count[unique_dirs].min()
        tied_dirs    = unique_dirs[niche_count[unique_dirs] == min_nc]
        chosen_dir   = tied_dirs[np.random.randint(len(tied_dirs))]

        cand_idx = np.where(available & (assoc == chosen_dir))[0]

        if niche_count[chosen_dir] == 0:
            pick = cand_idx[np.argmin(min_dists[cand_idx])]  # menor distância
        else:
            pick = cand_idx[np.random.randint(len(cand_idx))]  # aleatório

        selected.append(int(front_arr[pick]))
        available[pick]         = False
        niche_count[chosen_dir] += 1

    return selected
