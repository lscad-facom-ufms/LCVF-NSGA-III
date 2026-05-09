"""
subalgorithm1_original.py — Non-vectorized LCVF sub-algorithm 1.

Direct port of the original notebook implementation
(03 - LCVF LoadConservationValleyFilling.ipynb).

The key bottleneck that makes this ~16× slower than the vectorized version:
  - df_en.apply(calculate_Pdem, axis=1): invokes a pandas filter over all
    ~50 k EVs for each of the 144 remaining timeslots in the while loop.
  - Inner allocation loop: df_ev.at[n, ...] per vehicle in a Python for-loop
    over ~50 k iterations per while step.
  - Intervalos_Usados stored as sorted lists → O(len) membership check.

Used by run_valley_filling_original.py to reproduce paper Table 5 timings.
"""

import time
import numpy as np
import pandas as pd

from utils.lcvf.graph_vf import grafico_VF

DECIMAL_DIGITS = 5
TOLERANCE      = 1e-2


def subalgorithm1(df_en, df_ev, Pc, Pc_counter, tabela_resultados, results_dir):
    Start_time = time.time()

    df_en['Psup']    = 0.0
    df_en['Pdem']    = 0.0
    df_en['IndexTS'] = 0.0
    df_en['PHacc']   = 0.0

    df_en_backup = pd.DataFrame()
    len_df_en    = len(df_en['TS'])
    len_df_n     = len(df_ev['N'])

    df_ev_bkp = df_ev.copy()
    df_en_bkp = df_en.copy()

    while len_df_en > 0:
        df_en['Psup']    = 0.0
        df_en['Pdem']    = 0.0
        df_en['IndexTS'] = 0.0

        df_en['Psup'] = (Pc - df_en['Pconv']).astype(float).round(DECIMAL_DIGITS)

        def calculate_Pdem(row):
            return df_ev[
                (df_ev['Start2'] <= row['TS']) &
                (row['TS'] <= df_ev['End2']) &
                (df_ev['Energy'] > 0)
            ]['Power'].sum()

        df_en['Pdem'] = df_en.apply(calculate_Pdem, axis=1).round(DECIMAL_DIGITS)

        df_en['IndexTS'] = (df_en['Psup'] / df_en['Pdem']).round(DECIMAL_DIGITS)

        H = int(np.argmax(df_en['IndexTS'].values))

        for n in range(len_df_n):
            if (
                (df_en.at[H, 'TS']  >= df_ev.at[n, 'Start2']) and
                (df_en.at[H, 'TS']  <= df_ev.at[n, 'End2'])   and
                (df_ev.at[n, 'Energy'] > 0)                    and
                (df_ev.at[n, 'TSRemaining'] > 0)               and
                (df_en.loc[H, 'Psup'] - df_ev.at[n, 'Power'] > 0) and
                (df_en.at[H, 'TS'] not in df_ev.at[n, 'Intervalos_Usados'])
            ):
                df_ev.at[n, 'Intervalos_Usados'] = sorted(
                    df_ev.at[n, 'Intervalos_Usados'] + [df_en.at[H, 'TS']]
                )
                df_en.loc[H, 'PHacc'] += df_ev.at[n, 'Power']
                df_en.loc[H, 'Psup']  -= df_ev.at[n, 'Power']
                df_ev.at[n, 'Energy']      -= df_ev.at[n, 'Power']
                df_ev.at[n, 'TSRemaining'] -= 1

        df_ev = df_ev.sort_values(by='Start2', ascending=False).reset_index(drop=True)

        line_removed = df_en.iloc[H]
        df_en_backup = pd.concat(
            [df_en_backup, line_removed.to_frame().T], ignore_index=True
        )
        df_en = df_en.drop(df_en.index[H]).reset_index(drop=True)
        len_df_en -= 1

    df_en = df_en_backup.copy()
    if 'PHacc2' in df_en.columns:
        df_en['PHacc2'] += df_en['PHacc']

    df_ev.loc[df_ev['Energy'] < TOLERANCE, 'Energy'] = 0
    sum_energy = float(df_ev['Energy'].sum())

    grafico_VF(df_en, Pc, Pc_counter, sum_energy, str(results_dir))

    if abs(sum_energy) < TOLERANCE:
        Flag = 1
        df_ev = df_ev_bkp.copy()
        df_en = df_en_bkp.copy()
    else:
        Flag = 0
        df_en['Pconv'] += df_en['PHacc']

    tabela_resultados.at[Pc_counter - 1, 'ExecTime']        = round(time.time() - Start_time, 2)
    tabela_resultados.at[Pc_counter - 1, 'Pc']              = round(Pc, 2)
    tabela_resultados.at[Pc_counter - 1, 'UnallocatedLoad'] = round(sum_energy, 2)

    return Flag, df_en, df_ev, tabela_resultados
