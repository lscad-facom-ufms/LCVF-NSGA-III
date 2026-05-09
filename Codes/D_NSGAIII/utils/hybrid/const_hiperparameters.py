N_VF_ITERATIONS= 2        # Número de iterações para Valley Filling
POP_SIZE= 10              # Valor experimental reportado no paper
MAX_GEN= 50               # Valor experimental reportado no paper
CROSSOVER_RATE= 0.9       # Taxa de crossover
MUTATION_RATE= 0.006      # Taxa efetiva de mutação por veículo (equivalente a 0.002 × 3 anterior)
REF_PARTITIONS= 8         # H=8 → 45 direções de referência (Das & Dennis, M=3)
HYBRID_RATIO= 0.50        # hr=0.50: melhor cobertura da fronteira de Pareto
INIT_MODE= 'lcvf'         # Modo de inicialização: 'lcvf' ou 'random'
VISUALIZE_INITIAL= False
