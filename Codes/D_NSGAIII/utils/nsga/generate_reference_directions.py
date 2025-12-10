import numpy as np

#########################################
# 1. Função para Gerar Direções de Referência (Das–Dennis)
#########################################
def generate_reference_directions(num_objectives, p):
    """
    Gera direções de referência no simplex unitário usando o método Das-Dennis.
    Os vetores gerados terão soma igual a 1.
    """
    def recursive_combinations(n, p, prefix=[]):
        if n == 1:
            yield prefix + [p]
        else:
            for i in range(p + 1):
                yield from recursive_combinations(n - 1, p - i, prefix + [i])
                
    combos = list(recursive_combinations(num_objectives, p))
    directions = np.array(combos, dtype=float) / p
    return directions