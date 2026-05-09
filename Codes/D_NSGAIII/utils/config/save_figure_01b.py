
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
# ========================= CHAMADA DE FUNÇÕES ================================
# =============================================================================



from utils.config.results_function_save import (ensure_results_dir)
from utils.config.helpers import (info, ok, warn, err)

# =============================================================================
# =============================== VARIÁVEIS ===================================
# =============================================================================




# =============================================================================
# ============================ PLOT / FIGURA ==================================
# =============================================================================

def plot_and_save_en(
    data_en: pd.DataFrame,
    vehicles_consumption: pd.Series | np.ndarray,
    results_dir: Path,
    decimal_digits: int = 5,
    filename: str = "Fig_01b_EN_All_EVs.png",
) -> Path:
    """
    Gera o gráfico stacked (Pconv + PEv) com linhas de pico/vale e salva em 'results_dir/filename'.
    Requisitos em data_en: colunas 'TS' (x), 'Pconv' (base).
    """
    # Preparação
    df = data_en.copy()
    df['PEv'] = np.asarray(vehicles_consumption)
    df['Pmax_Tuc'] = df['Pconv'] + df['PEv']
    df = df.round(decimal_digits)

    # Dados
    time_slots = list(df['TS'])
    conventional_consumption = df['Pconv'].to_numpy()
    vehicles_consumption = df['PEv'].to_numpy()

    # Figura
    fig, ax = plt.subplots(figsize=(20, 8))
    ax.grid(color='#95a5a6', linestyle='--', linewidth=0.5, axis='y', alpha=0.7)

    # Barras (stacked)
    ax.bar(time_slots, conventional_consumption, color='#00f', label='Conventional Load')

    # Métricas
    maxConv = float(np.max(conventional_consumption))
    maxTotal = float(np.max(conventional_consumption + vehicles_consumption))
    minConv = float(np.min(conventional_consumption))

    # Linhas horizontais
    ax.axhline(maxConv, color='blue', linestyle='--', label='Max Conv')
    ax.axhline(minConv, color='black', linestyle='solid', label='Min Conv')

    # Anotações de pico/vale
    min_index = int(np.argmin(conventional_consumption))
    max_index = int(np.argmax(conventional_consumption))
    ax.annotate('Valley',
                xy=(min_index + 1, minConv),
                xytext=(min_index - 5, minConv * 1.1),
                arrowprops=dict(facecolor='red', arrowstyle='->', linewidth=2, edgecolor='red'),
                fontsize=24, color='red')
    ax.annotate('Peak',
                xy=(max_index + 1, maxConv),
                xytext=(max_index + 1, maxConv * 1.1),
                arrowprops=dict(facecolor='red', arrowstyle='->', linewidth=2, edgecolor='red'),
                fontsize=24, color='red')

    # Eixos e rótulos
    interval = 5
    ax.set_xticks(np.arange(1, len(time_slots) + 1, interval))
    ax.set_xlabel('Time of Day (Time Slots)', fontsize=24)
    ax.set_ylabel('Power (kW)', fontsize=24)
    ax.set_title('Original Data: Conventional + Electric Vehicles Consumptions', fontsize=28)

    # Y em kW (com "k" para mil)
    formatter = FuncFormatter(lambda x, _: '{:.0f}k'.format(x / 1000))
    ax.yaxis.set_major_formatter(formatter)

    ax.tick_params(axis='y', labelsize=18)
    ax.tick_params(axis='x', labelsize=18)
    ax.legend(fontsize=16, loc='upper left', bbox_to_anchor=(0.05, 0.95))

    # Limites e salvamento
    plt.xlim(0, len(time_slots) + 1)
    plt.ylim(minConv * 0.9, maxTotal * 1.1)

    results_dir = ensure_results_dir(results_dir)
    fig_path = results_dir / filename
    plt.savefig(fig_path, dpi=100, bbox_inches="tight")
    ok(f"Figura salva em: {fig_path.resolve()}\n")
    # plt.show()  # opcional: descomente para exibir durante execução local
    plt.close(fig)

    return fig_path