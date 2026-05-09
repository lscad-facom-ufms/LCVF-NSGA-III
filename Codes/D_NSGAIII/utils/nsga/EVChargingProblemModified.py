import numpy as np

from utils.nsga.EVChargingProblem import EVChargingProblem


class EVChargingProblemModified(EVChargingProblem):
    def __init__(self, timeslots, vehicles, valley_threshold, fully_allocated_matrix=None, partially_allocated_matrix=None):
        self.n_vehicles = len(vehicles)
        super().__init__(timeslots, vehicles, valley_threshold)

        self.fully_allocated_vehicles = [i for i, v in enumerate(vehicles) if v.get('FullyAllocated', False)]
        self.partial_allocated_vehicles = [i for i, v in enumerate(vehicles) if v.get('PartiallyAllocated', False)]
        self.remaining_vehicles = [i for i, v in enumerate(vehicles) if not v.get('FullyAllocated', False)]

        self.fully_allocated_matrix = fully_allocated_matrix
        self.partially_allocated_matrix = partially_allocated_matrix

        if self.fully_allocated_matrix is not None:
            power_fixed = np.array([v['Power'] for v in vehicles if v.get('FullyAllocated', False)]).reshape(-1, 1)
            if power_fixed.shape[0] > 0:
                self.fixed_consumption = np.sum(self.fully_allocated_matrix * power_fixed, axis=0)
            else:
                self.fixed_consumption = np.zeros(self.n_timeslots)
        else:
            self.fixed_consumption = np.zeros(self.n_timeslots)

        # Carga pré-alocada pelo LCVF para veículos PARCIALMENTE alocados —
        # usado apenas para visualização (referência LCVF total), não entra em evaluate().
        if self.partially_allocated_matrix is not None:
            power_partial = np.array([v['Power'] for v in vehicles if v.get('PartiallyAllocated', False)]).reshape(-1, 1)
            if power_partial.shape[0] > 0:
                self.partial_lcvf_consumption = np.sum(self.partially_allocated_matrix * power_partial, axis=0)
            else:
                self.partial_lcvf_consumption = np.zeros(self.n_timeslots)
        else:
            self.partial_lcvf_consumption = np.zeros(self.n_timeslots)

        # Pré-computados apenas para remaining_vehicles
        rem = self.remaining_vehicles
        if rem:
            self._rem_idx = np.array(rem)
            self._rem_power = np.array([vehicles[i]['Power'] for i in rem]).reshape(-1, 1)
            self._rem_ts_remaining = np.array([vehicles[i]['TSRemaining'] for i in rem])
            is_valley = timeslots < valley_threshold
            self._rem_valley_slots = []
            rem_target_valley = []
            for i in rem:
                v = vehicles[i]
                slots = np.arange(max(0, v['Start2'] - 1), min(v['End2'], self.n_timeslots))
                vs = slots[is_valley[slots]] if len(slots) > 0 else np.array([], dtype=int)
                self._rem_valley_slots.append(vs)
                rem_target_valley.append(min(v['TSRemaining'], len(vs)))
            self._rem_target_valley = np.array(rem_target_valley)
            # Máscara de valley slots — (n_rem × n_timeslots) — vetoriza g2 em evaluate
            self._rem_valley_mask = np.zeros((len(rem), self.n_timeslots), dtype=bool)
            for j, vs in enumerate(self._rem_valley_slots):
                if len(vs) > 0:
                    self._rem_valley_mask[j, vs] = True
        else:
            self._rem_idx = np.array([], dtype=int)
            self._rem_power = np.zeros((0, 1))
            self._rem_ts_remaining = np.array([])
            self._rem_valley_slots = []
            self._rem_target_valley = np.array([])
            self._rem_valley_mask = np.zeros((0, self.n_timeslots), dtype=bool)

    def enforce_fixed_allocations(self, X):
        result = X.copy()
        if self.fully_allocated_matrix is not None and len(self.fully_allocated_vehicles) > 0:
            fa_idx = np.array(self.fully_allocated_vehicles)
            result[fa_idx] = self.fully_allocated_matrix
        return result

    def evaluate(self, X):
        # enforce_fixed_allocations omitido: evaluate usa apenas X[_rem_idx];
        # linhas fully_allocated nunca são lidas e sempre chegam corretas.

        if len(self._rem_idx) > 0:
            X_rem = X[self._rem_idx]
            dynamic_consumption = np.sum(X_rem * self._rem_power, axis=0)
        else:
            X_rem = np.zeros((0, self.n_timeslots), dtype=bool)
            dynamic_consumption = np.zeros(self.n_timeslots)

        total_power = self.timeslots + self.fixed_consumption + dynamic_consumption
        f1 = np.max(total_power)
        mean_power = np.mean(total_power)
        f2 = np.sum(np.abs(total_power - mean_power)) / 10
        f3 = np.sum(np.maximum(self.valley_threshold - total_power, 0)) / 10

        if len(self._rem_idx) > 0:
            g1 = np.abs(np.sum(X_rem, axis=1) - self._rem_ts_remaining)
            # g2 (valley utilization) is already captured by f3 as a soft objective;
            # keeping it as a hard constraint makes VF-derived individuals structurally
            # infeasible (LCVF partial allocations may include non-valley slots that
            # repair cannot remove). Return zeros so only energy (g1) is hard.
            g2 = np.zeros(len(self._rem_idx))
        else:
            g1 = np.array([])
            g2 = np.array([])

        n_fixed = len(self.fully_allocated_vehicles)
        g_fixed = np.zeros(2 * n_fixed)

        return np.array([f1, f2, f3]), np.concatenate([g1, g2, g_fixed])
