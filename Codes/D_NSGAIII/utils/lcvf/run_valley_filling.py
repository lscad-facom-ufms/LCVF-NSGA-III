import numpy as np
import pandas as pd
import time

DECIMAL_DIGITS = 5

from utils.lcvf.subalgorithm2 import subalgorithm2


def run_valley_filling(data_en, data_ev, results_dir, iterations, ev_sums=None):
    """
    Run the LCVF binary-search Valley Filling algorithm.

    Args:
        data_en      DataFrame  city load profile (columns: TS, Pconv, PEv, Pmax_Tuc, ...)
        data_ev      DataFrame  EV fleet (columns: Start2, End2, Power, Energy, TSRemaining, ...)
        results_dir  str|Path   directory for per-iteration figures
        iterations   int        number of binary-search iterations (K)
        ev_sums      ndarray|None
                     If provided, sets PEv = ev_sums and Pmax_Tuc = Pconv + PEv before the
                     binary search.  Required when the CSV has PEv=0 (raw all_days files) so
                     that Upper_Pc = max(Pconv + PEv) covers the full EV-load range.
                     Leave None when data_en already has correct Pmax_Tuc (e.g. hybrid warmup).

    Returns dict with:
        df_en              updated city load DataFrame
        df_ev              updated EV DataFrame
        tabela_resultados  per-iteration stats (Iteration, ExecTime, Pc, UnallocatedLoad)
        lcvf_peak          Pc at the last iteration (correct LCVF K peak)
        elapsed_time       total wall time (s)
        flag               Flag from the last subalgorithm1 call
    """
    start_time = time.time()

    df_en = data_en.copy()
    df_ev = data_ev.copy()

    # ── Set EV load and search bounds ────────────────────────────────────────
    if ev_sums is not None:
        df_en['PEv']      = ev_sums
        df_en['Pmax_Tuc'] = df_en['Pconv'] + df_en['PEv']
        df_en             = df_en.round(DECIMAL_DIGITS)

    if 'Pconv_backup' not in df_en.columns:
        df_en['Pconv_backup'] = df_en['Pconv'].copy()

    if 'Energy' not in df_ev.columns and 'Power' in df_ev.columns and 'TSRemaining' in df_ev.columns:
        df_ev['Energy'] = df_ev['Power'] * df_ev['TSRemaining']

    if 'Intervalos_Usados' not in df_ev.columns:
        df_ev['Intervalos_Usados'] = [[] for _ in range(len(df_ev))]

    Upper_Pc = float(df_en['Pmax_Tuc'].max())
    Lower_Pc = float(df_en['Pconv'].min())

    # ── Tabela de resultados ─────────────────────────────────────────────────
    tabela_resultados = pd.DataFrame({
        'Iteration':       range(1, iterations + 1),
        'ExecTime':        float('nan'),
        'Pc':              float('nan'),
        'UnallocatedLoad': float('nan'),
    })

    # ── Execute binary search ────────────────────────────────────────────────
    Flag, df_en, df_ev, tabela_resultados = subalgorithm2(
        df_en, df_ev,
        Upper_Pc, Lower_Pc,
        iterations,
        tabela_resultados,
        results_dir,
    )

    lcvf_peak = float(tabela_resultados['Pc'].iloc[iterations - 1])

    return {
        'df_en':             df_en,
        'df_ev':             df_ev,
        'tabela_resultados': tabela_resultados,
        'lcvf_peak':         lcvf_peak,
        'elapsed_time':      time.time() - start_time,
        'flag':              Flag,
    }
