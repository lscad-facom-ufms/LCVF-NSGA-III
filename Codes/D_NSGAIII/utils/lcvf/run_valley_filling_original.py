"""
run_valley_filling_original.py — LCVF orchestrator using the original
non-vectorized subalgorithm1 from notebook 03.

Same return contract as run_valley_filling.py so that run_batch_32days.py
can swap implementations with a single import change.
"""

import time
import numpy as np
import pandas as pd

DECIMAL_DIGITS = 5

from utils.lcvf.subalgorithm1_original import subalgorithm1


def run_valley_filling_original(data_en, data_ev, results_dir, iterations, ev_sums=None):
    """
    Run LCVF with the original non-vectorized subalgorithm1.

    Args / Returns: same contract as run_valley_filling.run_valley_filling.
    """
    start_time = time.time()

    df_en = data_en.copy()
    df_ev = data_ev.copy()

    if ev_sums is not None:
        df_en['PEv']      = ev_sums
        df_en['Pmax_Tuc'] = df_en['Pconv'] + df_en['PEv']
        df_en             = df_en.round(DECIMAL_DIGITS)

    if 'Pconv_backup' not in df_en.columns:
        df_en['Pconv_backup'] = df_en['Pconv'].copy()

    # PHacc2 is an accumulator used by subalgorithm1_original (mirrors notebook)
    df_en['PHacc2'] = 0.0

    if 'Energy' not in df_ev.columns and 'Power' in df_ev.columns and 'TSRemaining' in df_ev.columns:
        df_ev['Energy'] = df_ev['Power'] * df_ev['TSRemaining']

    if 'Intervalos_Usados' not in df_ev.columns:
        df_ev['Intervalos_Usados'] = [[] for _ in range(len(df_ev))]

    # Notebook sorts ascending by [Start2, End2] before the binary search
    df_ev = df_ev.sort_values(by=['Start2', 'End2']).reset_index(drop=True)

    Upper_Pc = float(df_en['Pmax_Tuc'].max())
    Lower_Pc = float(df_en['Pconv'].min())

    tabela_resultados = pd.DataFrame({
        'Iteration':       range(1, iterations + 1),
        'ExecTime':        float('nan'),
        'Pc':              float('nan'),
        'UnallocatedLoad': float('nan'),
    })

    # Binary search (subalgorithm2 logic)
    Pc_counter = 1
    Flag       = 0
    for _ in range(iterations):
        Pc = (Upper_Pc + Lower_Pc) / 2

        Flag, df_en, df_ev, tabela_resultados = subalgorithm1(
            df_en, df_ev, Pc, Pc_counter, tabela_resultados, results_dir,
        )

        pc_val    = tabela_resultados.at[Pc_counter - 1, 'Pc']
        unalloc   = tabela_resultados.at[Pc_counter - 1, 'UnallocatedLoad']
        exec_time = tabela_resultados.at[Pc_counter - 1, 'ExecTime']
        flag_str  = 'OK ' if Flag == 1 else 'low'
        print(f'  k={Pc_counter:2d}  Pc={pc_val:>12,.2f}  unalloc={unalloc:>10,.2f}  [{flag_str}]  ({exec_time:.1f}s)')

        if Flag == 1:
            Upper_Pc = Pc
        else:
            Lower_Pc = Pc
        Pc_counter += 1

    lcvf_peak = float(tabela_resultados['Pc'].iloc[iterations - 1])

    return {
        'df_en':             df_en,
        'df_ev':             df_ev,
        'tabela_resultados': tabela_resultados,
        'lcvf_peak':         lcvf_peak,
        'elapsed_time':      time.time() - start_time,
        'flag':              Flag,
    }
