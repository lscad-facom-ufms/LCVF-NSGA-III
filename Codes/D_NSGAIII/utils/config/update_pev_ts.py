
# ===== Stdlib =====
import argparse
import sys
from pathlib import Path, PurePath
from typing import Union, Tuple, Dict

# ===== Third-party =====
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
import re


# =============================================================================
# ============================ CÁLCULO DE PEv =================================
# =============================================================================

def sum_energy_by_timeslot(df: pd.DataFrame, total_timeslots: int = 144) -> np.ndarray:
    """
    Soma potência por timeslot a partir do dataset de EVs.
    Supõe colunas: Start2 (1-index), End2 (fim exclusivo), Power, TSRemaining.
    Retorna um vetor de tamanho 'total_timeslots' com as somas.
    """
    timeslot_energy = np.zeros(total_timeslots)

    for row in df.itertuples(index=False):
        start = max(int(getattr(row, 'Start2', 1)) - 1, 0)
        end   = min(int(getattr(row, 'End2', total_timeslots)), total_timeslots)
        power = float(getattr(row, 'Power', 0.0))
        remaining = int(getattr(row, 'TSRemaining', 0))

        for t in range(start, end):
            if remaining <= 0:
                break
            timeslot_energy[t] += power
            remaining -= 1

    return timeslot_energy