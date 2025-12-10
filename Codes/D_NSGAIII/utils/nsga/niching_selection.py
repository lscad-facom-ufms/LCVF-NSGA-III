import numpy as np

def niching_selection(front, population, F_values, ref_dirs, remaining):
    """
    Seleciona 'remaining' indivíduos de 'front' usando seleção nichada.
    Retorna lista de índices selecionados.
    """
    assignments = []
    for idx in front:
        f = F_values[idx]
        dists = np.linalg.norm(f - ref_dirs, axis=1)
        closest = np.argmin(dists)
        assignments.append((idx, closest, dists[closest]))
    assignments.sort(key=lambda x: x[2])
    selected = [a[0] for a in assignments[:remaining]]
    return selected