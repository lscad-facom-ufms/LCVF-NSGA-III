import numpy as np

from utils.nsga.EVChargingProblem import (
    EVChargingProblem
)

#########################################
# 2. Definição do Problema: EVChargingProblem
#########################################


class EVChargingProblemModified(EVChargingProblem):
    def __init__(self, timeslots, vehicles, valley_threshold, fully_allocated_matrix=None, partially_allocated_matrix=None):
        """
        Versão modificada que considera veículos já alocados pelo Valley Filling
        
        Args:
            timeslots: numpy array com o consumo convencional
            vehicles: lista de dicionários com dados dos veículos
            valley_threshold: limiar para identificar timeslots de vale
            fully_allocated_matrix: matriz com alocações dos veículos já completos
        """
        self.n_vehicles = len(vehicles)
        
        super().__init__(timeslots, vehicles, valley_threshold)
        
        self.fully_allocated_vehicles = [i for i, v in enumerate(vehicles) if v.get('FullyAllocated', False)]
        self.partial_allocated_vehicles = [i for i, v in enumerate(vehicles) if v.get('PartiallyAllocated', False)]
        self.remaining_vehicles = [i for i, v in enumerate(vehicles) if not v.get('FullyAllocated', False)]
        
        # Matriz com alocações fixas (veículos já alocados, parcialmente ou não)
        self.fully_allocated_matrix = fully_allocated_matrix
        self.partially_allocated_matrix = partially_allocated_matrix
        
        # Pré-calcular o consumo dos veículos já alocados
        if self.fully_allocated_matrix is not None:
            power_per_vehicle = np.array([v['Power'] for v in self.vehicles if v.get('FullyAllocated', False)]).reshape(-1, 1)
            if power_per_vehicle.shape[0] > 0:
                self.fixed_consumption = np.sum(self.fully_allocated_matrix * power_per_vehicle, axis=0)
            else:
                self.fixed_consumption = np.zeros(self.n_timeslots)
        else:
            self.fixed_consumption = np.zeros(self.n_timeslots)

    def enforce_fixed_allocations(self, X):
        """
        Enforces that all fully allocated vehicles maintain their fixed allocations from Valley Filling.
        This method should be called at every evaluation to ensure consistency.
        
        Args:
            X: Matrix of shape (n_vehicles, n_timeslots)
            
        Returns:
            Corrected matrix with fixed allocations enforced
        """
        result = X.copy()
        
        # If we have a fully allocated matrix, enforce it for fully allocated vehicles
        if hasattr(self, 'fully_allocated_matrix') and self.fully_allocated_matrix is not None:
            for i, v in enumerate(self.fully_allocated_vehicles):
                if i < len(self.fully_allocated_matrix):
                    # Copy the allocation pattern from fully_allocated_matrix
                    result[v] = self.fully_allocated_matrix[i].copy()
        
        return result

    def evaluate(self, X):
        """
        Avalia a solução considerando veículos já alocados
        
        Args:
            X: array booleano de shape (n_vehicles, n_timeslots)
                
        Returns:
            F: vetor com valores dos objetivos
            G: vetor com violações de restrição
        """
        X = self.enforce_fixed_allocations(X)

        # Adicionar consumo dos veículos remanescentes
        dynamic_consumption = np.zeros(self.n_timeslots)
        if len(self.remaining_vehicles) > 0:
            power_per_vehicle = np.array([v['Power'] for v in self.vehicles if not v.get('FullyAllocated', False)]).reshape(-1, 1)
            dynamic_part = X[np.ix_(self.remaining_vehicles)] if len(self.remaining_vehicles) > 1 else X.reshape(1, -1)
            if dynamic_part.shape[1] > self.n_timeslots:
                dynamic_part = dynamic_part[:, :self.n_timeslots]
            dynamic_consumption = np.sum(dynamic_part * power_per_vehicle, axis=0)
        
        # Consumo total: convencional + fixo + dinâmico
        total_power = self.timeslots + self.fixed_consumption + dynamic_consumption
        
        # Calcular os objetivos
        f1 = np.max(total_power)  # Pico de consumo
        mean_power = np.mean(total_power)
        f2 = np.sum(np.abs(total_power - mean_power)) / 10  # Variação de carga
        f3 = np.sum(np.maximum(self.valley_threshold - total_power, 0)) / 10  # Penalização vale
        
        # Restrições - verificar apenas para veículos remanescentes
        g = []
        
        # Restrição 1: cada veículo tem sua cota de slots
        for i in self.remaining_vehicles:
            allocated = np.sum(X[i, :])
            g.append(np.abs(allocated - self.vehicles[i]["TSRemaining"]))
        
        # Restrição 2: usar timeslots de vale quando possível
        for i in self.remaining_vehicles:
            allowed_slots = np.arange(self.vehicles[i]["Start2"], min(self.vehicles[i]["End2"], self.n_timeslots))
            valley_slots = [t for t in allowed_slots if t < self.n_timeslots and self.timeslots[t] < self.valley_threshold]
            target_valley = min(self.vehicles[i]["TSRemaining"], len(valley_slots))
            actual_valley = np.sum(X[i, valley_slots]) if valley_slots else 0
            g.append(target_valley - actual_valley)
        
        # Para veículos completamente alocados, não há restrições
        # Adicionar zeros para manter a dimensão correta de G
        for i in self.fully_allocated_vehicles:
            g.append(0.0)  # Restrição 1
            g.append(0.0)  # Restrição 2
        
        return np.array([f1, f2, f3]), np.array(g)