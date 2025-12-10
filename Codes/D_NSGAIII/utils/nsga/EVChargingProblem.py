import numpy as np


#########################################
# 2. Definição do Problema: EVChargingProblem
#########################################

class EVChargingProblem:
    def __init__(self, timeslots, vehicles, valley_threshold):
        """
        timeslots: numpy array com o consumo convencional (T timeslots)
        vehicles: lista de dicionários com:
                  "Power": potência de carregamento,
                  "TSRemaining": número de timeslots necessários,
                  "Start2": início da disponibilidade (índice)
                  "End2": fim da disponibilidade (índice, exclusivo)
        valley_threshold: limiar para identificar timeslots de vale
        """
        self.timeslots = timeslots
        self.vehicles = vehicles
        self.valley_threshold = valley_threshold
        self.n_vehicles = len(vehicles)
        self.n_timeslots = len(timeslots)
        self.n_var = self.n_vehicles * self.n_timeslots
        self.n_obj = 3

    def evaluate(self, X):
        """
        X: array booleano de shape (n_vehicles, n_timeslots)
        Retorna:
          F: vetor com [f1, f2, f3]
          G: vetor com as violações de restrição
          
        Objetivos:
          - f1: pico de carga na rede (consumo convencional + carga EV)
          - f2: variação da carga em relação à média (escala dividida por 10)
          - f3: penalização para timeslots com carga abaixo de valley_threshold (dividido por 10)
        
        Restrições:
          (1) Para cada veículo, a soma das alocações deve ser igual a TSRemaining.
          (2) Para cada veículo, dentro do intervalo permitido, o número de alocações em timeslots
              com consumo < valley_threshold deve, idealmente, atingir:
                target_valley = min(TSRemaining, número de timeslots de vale disponíveis)
        """
        # Verificar e ajustar dimensões se necessário
        if X.shape[1] > self.n_timeslots:
            X = X[:, :self.n_timeslots]
        
        # X é do formato (n_vehicles, n_timeslots)
        power_per_vehicle = np.array([v['Power'] for v in self.vehicles]).reshape(self.n_vehicles, 1)
        total_power = self.timeslots + np.sum(X * power_per_vehicle, axis=0)

        f1 = np.max(total_power)
        mean_power = np.mean(total_power)
        f2 = np.sum(np.abs(total_power - mean_power)) / 10
        f3 = np.sum(np.maximum(self.valley_threshold - total_power, 0)) / 10

        # Restrições
        g = []
        # (1) Restrição para cada veículo: soma das alocações deve ser igual a TSRemaining.
        for i, v in enumerate(self.vehicles):
            allocated = np.sum(X[i, :])
            g.append(np.abs(allocated - v["TSRemaining"]))
        # (2) Restrição para maximizar o uso dos vales
        for i, v in enumerate(self.vehicles):
            allowed_slots = np.arange(v["Start2"], min(v["End2"], self.n_timeslots))
            valley_slots = [t for t in allowed_slots if t < self.n_timeslots and self.timeslots[t] < self.valley_threshold]
            target_valley = min(v["TSRemaining"], len(valley_slots))
            actual_valley = np.sum(X[i, valley_slots]) if valley_slots else 0
            g.append(target_valley - actual_valley)

        F = np.array([f1, f2, f3])
        G = np.array(g)
        return F, G