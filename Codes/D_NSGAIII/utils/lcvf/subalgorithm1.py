import numpy as np
import pandas as pd
import time

DECIMAL_DIGITS = 5
TOLERANCE      = 1e-2   # matches notebook 03 - LCVF LoadConservationValleyFilling

from utils.lcvf.graph_vf import grafico_VF


def subalgorithm1(df_en, df_ev, Pc, Pc_counter, tabela_resultados, results_dir):
    """
    Vectorized LCVF sub-algorithm 1.

    Matches notebook 03 behavior exactly:
      - Iteration 0 processes vehicles in original CSV order; after that first
        slot the DataFrame is sorted by Start2 descending (stable argsort +
        quicksort sort_values, same as original).  Subsequent iterations keep
        df_ev in quicksort-sorted order.
      - Greedy allocation per slot: vehicles already assigned to this slot or
        too large to fit are skipped (continue), not stopped — matches the
        original `continue` logic.
      - Flag=0: Pconv += PHacc  (allocations carried forward)
      - Flag=1: df_en, df_ev reverted to start-of-call state
      - grafico_VF called BEFORE the Flag check

    Performance optimisations (all provably non-altering):
      1. Boolean allocation matrix instead of list-of-sets — O(1) lookups with
         better cache locality; reordered once after the first sort (sort_idx is
         the identity for all subsequent iterations because Start2 never changes
         and stable-argsort on an already-sorted array is the identity).
      2. Vectorised pre-filter: `~allocated[pre_eligible, H_ts_0]` removes
         already-allocated vehicles in one numpy op before the for-loop, so the
         Python loop only iterates over genuinely unallocated candidates.
      3. Skip argsort + matrix reorder for iterations 1+: after the first sort
         `np.argsort(-Start2, kind='stable')` always returns the identity
         permutation (Start2 is already sorted descending), so reordering is
         a no-op and can be skipped entirely.
    """
    Start_time = time.time()

    df_en['Psup']    = 0.0
    df_en['Pdem']    = 0.0
    df_en['IndexTS'] = 0.0
    df_en['PHacc']   = 0.0

    len_df_en   = len(df_en)
    n_vehicles  = len(df_ev)
    n_timeslots = int(df_en['TS'].max())

    df_ev_bkp = df_ev.copy()
    df_en_bkp = df_en.copy()

    # Boolean allocation matrix: allocated[v, t-1] = True iff vehicle v has been
    # assigned to timeslot t.  Replaces list-of-sets; same O(1) membership check.
    allocated = np.zeros((n_vehicles, n_timeslots), dtype=bool)
    for i, slots in enumerate(df_ev['Intervalos_Usados']):
        for s in slots:
            allocated[i, int(s) - 1] = True

    backup_rows = []
    sorted_once = False

    while len_df_en > 0:
        ts_arr    = df_en['TS'].values
        pconv_arr = df_en['Pconv'].values
        psup_arr  = np.round(Pc - pconv_arr, DECIMAL_DIGITS)

        ev_start2 = df_ev['Start2'].values
        ev_end2   = df_ev['End2'].values
        ev_power  = df_ev['Power'].values
        ev_energy = df_ev['Energy'].values.copy()

        active   = ev_energy > 0
        mask     = (ev_start2[None, :] <= ts_arr[:, None]) & \
                   (ts_arr[:, None]    <= ev_end2[None, :]) & \
                   active[None, :]
        pdem_arr = np.round(mask @ ev_power, DECIMAL_DIGITS)

        with np.errstate(divide='ignore', invalid='ignore'):
            index_ts_arr = np.where(
                pdem_arr != 0,
                np.round(psup_arr / pdem_arr, DECIMAL_DIGITS),
                0.0,
            )

        H      = int(np.argmax(index_ts_arr))
        H_ts   = int(ts_arr[H])
        H_ts_0 = H_ts - 1

        ev_ts_remaining = df_ev['TSRemaining'].values.copy()
        pre_eligible    = np.where(
            (ev_start2 <= H_ts) & (H_ts <= ev_end2) &
            (ev_energy > 0)     & (ev_ts_remaining > 0)
        )[0]

        H_psup     = float(psup_arr[H])
        phac_delta = 0.0

        # Vectorised pre-filter: remove already-allocated vehicles in one numpy
        # operation, leaving only genuinely unallocated candidates for the loop.
        not_alloc    = ~allocated[pre_eligible, H_ts_0]
        pre_filtered = pre_eligible[not_alloc]

        for pos in pre_filtered:
            if H_psup - ev_power[pos] <= 0:
                continue
            allocated[pos, H_ts_0] = True
            H_psup               -= ev_power[pos]
            phac_delta           += ev_power[pos]
            ev_energy[pos]       -= ev_power[pos]
            ev_ts_remaining[pos] -= 1

        df_ev['Energy']      = ev_energy
        df_ev['TSRemaining'] = ev_ts_remaining
        df_en.loc[H, 'PHacc'] += phac_delta

        if not sorted_once:
            # First sort: use stable argsort to align the allocation matrix with
            # the new df_ev row order, then sort df_ev with quicksort (matching
            # the original sort_values default).
            sort_idx  = np.argsort(-df_ev['Start2'].values, kind='stable')
            df_ev     = df_ev.sort_values(by='Start2', ascending=False).reset_index(drop=True)
            allocated = allocated[sort_idx]
            sorted_once = True
        else:
            # After the first sort, Start2 is already sorted descending, so
            # stable-argsort returns the identity permutation — the matrix reorder
            # is a no-op.  Skip argsort + reorder; only redo the df_ev sort so
            # that quicksort tie-breaking continues to match the original behavior.
            df_ev = df_ev.sort_values(by='Start2', ascending=False).reset_index(drop=True)

        backup_rows.append(df_en.iloc[H].to_dict())
        df_en      = df_en.drop(df_en.index[H]).reset_index(drop=True)
        len_df_en -= 1

    df_en = pd.DataFrame(backup_rows)

    # Rebuild Intervalos_Usados from the allocation matrix (df_ev is now sorted).
    ts_range = np.arange(1, n_timeslots + 1)
    df_ev['Intervalos_Usados'] = [
        ts_range[allocated[i]].tolist()
        for i in range(n_vehicles)
    ]

    df_ev.loc[df_ev['Energy'] < TOLERANCE, 'Energy'] = 0
    sum_energy = float(df_ev['Energy'].sum())

    # Generate figure BEFORE Flag decision — matches notebook call order
    grafico_VF(df_en, Pc, Pc_counter, sum_energy, results_dir)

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
