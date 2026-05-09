import numpy as np


class EVChargingProblem:
    def __init__(self, timeslots, vehicles, valley_threshold):
        self.timeslots = timeslots
        self.vehicles = vehicles
        self.valley_threshold = valley_threshold
        self.n_vehicles = len(vehicles)
        self.n_timeslots = len(timeslots)
        self.n_var = self.n_vehicles * self.n_timeslots
        self.n_obj = 3

        # Pré-computados para evitar recálculo a cada evaluate()
        self._power_per_vehicle = np.array([v['Power'] for v in vehicles]).reshape(-1, 1)
        self._ts_remaining = np.array([v['TSRemaining'] for v in vehicles])
        self._start = np.array([max(0, v['Start2'] - 1) for v in vehicles])
        self._end = np.array([min(self.n_timeslots, v['End2']) for v in vehicles])

        is_valley = timeslots < valley_threshold
        self._valley_slots = []
        target_valley = []
        for v in vehicles:
            slots = np.arange(max(0, v['Start2'] - 1), min(v['End2'], self.n_timeslots))
            vs = slots[is_valley[slots]] if len(slots) > 0 else np.array([], dtype=int)
            self._valley_slots.append(vs)
            target_valley.append(min(v['TSRemaining'], len(vs)))
        self._target_valley = np.array(target_valley)

    def evaluate(self, X):
        if X.shape[1] > self.n_timeslots:
            X = X[:, :self.n_timeslots]

        total_power = self.timeslots + np.sum(X * self._power_per_vehicle, axis=0)
        f1 = np.max(total_power)
        mean_power = np.mean(total_power)
        f2 = np.sum(np.abs(total_power - mean_power)) / 10
        f3 = np.sum(np.maximum(self.valley_threshold - total_power, 0)) / 10

        # Restrição 1: vetorizada
        g1 = np.abs(np.sum(X, axis=1) - self._ts_remaining)

        # Restrição 2: valley_slots pré-computados
        g2 = np.array([
            max(0.0, self._target_valley[i] - (np.sum(X[i, vs]) if len(vs) > 0 else 0.0))
            for i, vs in enumerate(self._valley_slots)
        ])

        return np.array([f1, f2, f3]), np.concatenate([g1, g2])
