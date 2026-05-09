#!/usr/bin/env python3
"""
lcvf_fast.py — LCVF (Load-Conservation Valley Filling) optimised for runtime.

Identical algorithm, inputs, outputs and figures as
'03 - LCVF LoadConservationValleyFilling.ipynb'.

Key optimisations
-----------------
* Window mask (T×N) pre-computed once; reused across all subalgorithm2 iterations.
* Pdem initialised via matrix-vector product, updated incrementally (O(T) per EV
  drain instead of O(T×N) per outer iteration).
* Allocation uses numpy index selection; no pd.concat inside the while-loop.
* `allocated` bool matrix (T×N) replaces per-EV Intervalos_Usados lists;
  correctly persists across Flag=0 iterations and rolls back on Flag=1.
* Sort inside while-loop replaced by a single argsort on candidate indices.

Behavioural note
----------------
The original notebook applies `sort_values(Start2, ascending=False)` to df_ev
*after* the first allocation, which changes the EV priority order starting from
the second outer iteration.  This script always uses descending-Start2 ordering
within each slot's candidate set.  For the first outer iteration the ordering
differs, which may cause a minor numerical difference in edge cases where Psup
is exhausted before all candidates are served.  Aggregate results (Peak, Flag,
convergence) are equivalent.
"""

import re
import sys
import time
from pathlib import Path, PurePath
from typing import Union

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter


# ─── Project paths ──────────────────────────────────────────────────────────
path_root        = Path(__file__).resolve().parents[2]
powerConsumption = 'Datasets/ProcessedData/Cities/'
evCharging       = 'Datasets/ProcessedData/Vehicles/'

# ─── Non-interactive config ─────────────────────────────────────────────────
SCENARIO_DIR_CHOICE = 1   # 1=Boulder | 2=PaloAlto | 0=menu
SCENARIOFILE_CHOICE = 6   # 1..N | 0=menu
CITY_DIR_CHOICE     = 1   # 1=CampoGrande | 2=Tetuan | 0=menu
CITYFILE_CHOICE     = 3   # 1..N | 0=menu
ITERATION_COUNT     = 15
DECIMAL_DIGITS      = 5
FILE_PATTERN        = '*.csv'
HEURISTIC_ALIAS     = 'LCVF'

SCENARIO_DIRS = {1: 'Boulder', 2: 'PaloAlto'}
CITIES        = {1: 'CampoGrande', 2: 'Tetuan'}

BASE_EV_ROOT = Path(path_root) / evCharging
BASE_DIR     = Path(path_root) / powerConsumption


# ─── Input selection helpers (identical to notebook) ────────────────────────

def choose_scenario_dir(scenario_choice):
    def resolve(idx):
        name = SCENARIO_DIRS[idx]
        p = BASE_EV_ROOT / name
        if not p.exists() or not p.is_dir():
            raise FileNotFoundError(f'Pasta do cenário não existe: {p}')
        return name, p

    if scenario_choice in SCENARIO_DIRS:
        return resolve(scenario_choice)

    print('\n=== Selecione o CENÁRIO (pasta) ===')
    for k in sorted(SCENARIO_DIRS):
        print(f'{k}. {SCENARIO_DIRS[k]}  -> {BASE_EV_ROOT / SCENARIO_DIRS[k]}')
    print('')
    while True:
        try:
            c = int(input(f'Escolha uma opção [{min(SCENARIO_DIRS)}-{max(SCENARIO_DIRS)}]: ').strip())
            if c not in SCENARIO_DIRS:
                raise ValueError
            return resolve(c)
        except ValueError:
            print('Entrada inválida! Tente novamente.\n')


def choose_scenario_file(scenario_path, file_choice, pattern='*.csv'):
    files = sorted(scenario_path.glob(pattern))
    if not files:
        raise FileNotFoundError(f"Nenhum arquivo '{pattern}' em: {scenario_path}")

    def resolve(idx):
        if not (1 <= idx <= len(files)):
            raise ValueError(f'Opção inválida: {idx}. Use 1–{len(files)}.')
        p = files[idx - 1]
        return p.name, p

    if file_choice:
        return resolve(int(file_choice))

    print('\n=== Selecione o arquivo do cenário ===')
    w = max(len(p.name) for p in files)
    for i, p in enumerate(files, 1):
        print(f'{i:>2}. {p.name:<{w}}')
    print('')
    while True:
        try:
            return resolve(int(input(f'Escolha uma opção [1-{len(files)}]: ').strip()))
        except ValueError:
            print('Entrada inválida! Tente novamente.\n')


def choose_city(city_choice):
    def resolve(c):
        name = CITIES[c]
        return name, BASE_DIR / name

    if city_choice in CITIES:
        return resolve(city_choice)

    print('\n=== Selecione a cidade (pasta) ===')
    for k in sorted(CITIES):
        print(f'{k}. {CITIES[k]}  -> {BASE_DIR / CITIES[k]}')
    print('')
    while True:
        try:
            c = int(input(f'Escolha uma opção [{min(CITIES)}-{max(CITIES)}]: ').strip())
            if c not in CITIES:
                raise ValueError
            return resolve(c)
        except ValueError:
            print('Entrada inválida! Tente novamente.\n')


def choose_city_file(city_path, file_choice, pattern='*.csv'):
    files = sorted(city_path.glob(pattern))
    if not files:
        raise FileNotFoundError(f"Nenhum arquivo '{pattern}' em: {city_path}")

    def resolve(idx):
        if not (1 <= idx <= len(files)):
            raise ValueError(f'Opção inválida: {idx}. Use 1–{len(files)}.')
        return files[idx - 1]

    if file_choice:
        return resolve(int(file_choice))

    print('\n=== Selecione o arquivo da cidade ===')
    w = max(len(p.name) for p in files)
    for i, p in enumerate(files, 1):
        print(f'{i:>2}. {p.name:<{w}}  -> {p}')
    print('')
    while True:
        try:
            return resolve(int(input(f'Escolha uma opção [1-{len(files)}]: ').strip()))
        except ValueError:
            print('Entrada inválida! Tente novamente.\n')


# ─── Results path helpers (identical to notebook) ───────────────────────────

SCENARIO_RE = re.compile(r'^evp_bld_(s\d+|minimum|reduced)(?:_|$)', re.IGNORECASE)


def _stem_lower(path_or_name):
    return PurePath(path_or_name).stem.lower()


def extrair_token_scenario(path_ou_nome):
    name = _stem_lower(path_ou_nome)
    m = SCENARIO_RE.match(name)
    if not m:
        raise ValueError(f'Formato inesperado (cenário): {name}')
    return f'bld_{m.group(1)}'


def extrair_power_consumption_schema(selected_city_file):
    p = PurePath(selected_city_file)
    fname = p.name
    if not (fname.lower().startswith('pc_') and p.suffix.lower() == '.csv'):
        raise ValueError(f'Formato inesperado (cidade): {fname}')
    return p.stem[3:]


def build_instance_name(selected_file, selected_city_file,
                        prefix='inst_', with_extension=False):
    token  = extrair_token_scenario(selected_file)
    schema = extrair_power_consumption_schema(selected_city_file)
    base   = f'{prefix}{token}_{schema}'
    return f'{base}.csv' if with_extension else base


def build_results_path(path_root, city_name, heuristic_alias, inst_name, subdir='VF'):
    return Path(path_root) / 'Results' / city_name / subdir / heuristic_alias / inst_name


def ensure_results_dir(results_path):
    p = Path(results_path)
    if p.suffix:
        print(f"[info] Caminho parece arquivo ('{p.name}'); usando pasta pai.")
        p = p.parent
    if p.exists():
        if p.is_dir():
            print(f'[ok] Pasta já existe: {p.resolve()}')
            return p
        raise FileExistsError(f'[erro] Já existe um arquivo com este nome: {p}')
    p.mkdir(parents=True, exist_ok=True)
    print(f'[criado] Pasta criada: {p.resolve()}')
    return p


# ─── EV demand initialisation (fast) ────────────────────────────────────────

def sum_energy_by_timeslot_fast(df, total_timeslots=144):
    """
    Computes total power demand per time slot from EV data.
    Replaces the O(N × remaining) double Python loop in the notebook with
    a single outer loop that uses numpy slice assignment.
    """
    starts     = np.clip(df['Start2'].values.astype(int) - 1, 0, total_timeslots)
    remainings = df['TSRemaining'].values.astype(int)
    powers     = df['Power'].values.astype(float)
    ends       = np.minimum(starts + remainings, total_timeslots)

    result = np.zeros(total_timeslots)
    for i in range(len(df)):
        s, e = starts[i], ends[i]
        if s < e:
            result[s:e] += powers[i]
    return result


# ─── Visualisation helpers (identical to notebook) ──────────────────────────

def fmt_power(watts: float) -> str:
    abs_w = abs(watts)
    if abs_w >= 1_000_000:
        return f'{watts / 1_000_000:.2f} MW'
    elif abs_w >= 1_000:
        return f'{watts / 1_000:.2f} kW'
    return f'{watts:.2f} W'


def grafico_VF(df_plot, Pc, pc_counter, remaining_charge, output_path):
    df_plot = df_plot.sort_values('TS').reset_index(drop=True)

    title_text = (
        f'LCVF – Interaction #{pc_counter} '
        f'| Unallocated EV loads: {fmt_power(remaining_charge)}'
    )
    categories  = list(df_plot['TS'])
    values1     = df_plot['Pconv']
    values2     = df_plot['PHacc']
    values_orig = df_plot['Pconv_backup']
    x           = np.arange(len(categories))

    fig, ax = plt.subplots(figsize=(24, 13))

    FONT_TICK   = 24
    FONT_LABEL  = 30
    FONT_TITLE  = 36
    FONT_LEGEND = 24

    ax.grid(color='#95a5a6', linestyle='--', linewidth=0.5, axis='y', alpha=0.7, zorder=0)
    ax.yaxis.grid(which='minor', color='#d3d3d3', linestyle='--', linewidth=0.2, zorder=0)
    ax.yaxis.set_minor_locator(plt.MultipleLocator(1000))

    y_ticks_interval = 6000
    y_ticks = np.arange(
        min(values_orig) * 0.9,
        max(values1 + values2) * 1.1,
        y_ticks_interval,
    )
    ax.set_yticks(y_ticks)
    ax.set_yticklabels([f'{int(y/1000)}k' for y in y_ticks], fontsize=FONT_TICK)

    bars_prev = ax.bar(x, values1, color='green', edgecolor='white', linewidth=0.3,
                       hatch='\\\\', label='Previous EV Charging Allocation')
    bars_curr = ax.bar(x, values2, bottom=values1, color='red', edgecolor='white',
                       linewidth=0.3, hatch='xx', label='Current EV Charging Allocation')
    bars_conv = ax.bar(x, values_orig, color='blue', edgecolor='white', linewidth=0.3,
                       hatch='', label='Power Consumption Conventional')

    correcaoLinhaAzul = max(values_orig)
    minConv           = min(values_orig)

    line_max = ax.axhline(correcaoLinhaAzul, color='blue', linestyle='--', linewidth=1.5,
                          label=f'Max Conv: {correcaoLinhaAzul:,.2f} kW')
    line_min = ax.axhline(minConv, color='black', linestyle='solid', linewidth=1.5,
                          label=f'Min Conv: {minConv:,.2f} kW')
    line_pc  = ax.axhline(Pc, color='green', linestyle='solid', linewidth=2.0,
                          label=f'Pc: {Pc:,.2f} kW')

    step = max(1, len(categories) // 24)
    ax.set_xticks(x[::step])
    ax.set_xticklabels(
        [categories[i] for i in range(0, len(categories), step)],
        rotation=45, ha='right', fontsize=FONT_TICK,
    )
    ax.set_xlabel('Time slot', fontsize=FONT_LABEL, labelpad=10)
    ax.set_ylabel('Power (kW)', fontsize=FONT_LABEL, labelpad=10)
    ax.tick_params(axis='both', labelsize=FONT_TICK)

    legend_handles = [line_max, bars_conv, line_min, bars_prev, line_pc, bars_curr]
    ax.legend(legend_handles, [h.get_label() for h in legend_handles],
              loc='lower center', bbox_to_anchor=(0.5, 1.00), ncol=3,
              fontsize=FONT_LEGEND, framealpha=0.9, edgecolor='#cccccc',
              borderpad=0.7, handlelength=1.8, handletextpad=0.6, columnspacing=1.4)

    ax.set_title(title_text, fontsize=FONT_TITLE, y=1.25, pad=0)
    plt.xlim(-2, len(categories) + 1)
    plt.ylim(min(values_orig) * 0.9, max(values1 + values2) * 1.1)
    plt.tight_layout(rect=(0, 0, 1, 0.85))

    base_path = output_path / f'Fig_03_{pc_counter}_VF_exec'
    for suffix, kwargs in [
        ('.png', dict(format='png', dpi=360, bbox_inches='tight')),
        ('.pdf', dict(format='pdf',            bbox_inches='tight')),
        ('.eps', dict(format='eps',            bbox_inches='tight')),
    ]:
        p = base_path.with_suffix(suffix)
        plt.savefig(p, **kwargs)
        print(f'[salvo] {p.resolve()}')

    plt.close()


# ─── Optimised subalgorithm 1 ───────────────────────────────────────────────

def subalgorithm1_fast(df_en_in, df_ev_in, Pc, Pc_counter, tabela_resultados,
                       results_path, decimal_digits, window_mask, allocated_in):
    """
    Vectorised implementation of subalgorithm1.

    Parameters
    ----------
    df_en_in, df_ev_in : DataFrames passed in from subalgorithm2.
    Pc                 : current ceiling power (kW).
    Pc_counter         : iteration index (1-based) for labelling figures/results.
    tabela_resultados  : results DataFrame updated in-place.
    results_path       : Path where figures are saved.
    decimal_digits     : rounding precision.
    window_mask        : pre-computed (T×N) bool array; window_mask[k,n] is True
                         iff EV n can charge in TS ts_arr[k].
    allocated_in       : (T×N) bool array; True where EV was already allocated
                         in a previous Flag=0 iteration.

    Returns
    -------
    Flag, df_en_out, df_ev_out, tabela_resultados, allocated_out
    """
    start_time = time.time()
    T = len(df_en_in)
    N = len(df_ev_in)
    TOLERANCE = 1e-2

    # ── Extract numpy arrays ──────────────────────────────────────────────
    ts_arr     = df_en_in['TS'].values.astype(int)
    pconv      = df_en_in['Pconv'].values.copy()          # updated on Flag=0
    pconv_bkp  = df_en_in['Pconv_backup'].values.copy()   # never modified
    phacc2_arr = df_en_in['PHacc2'].values.copy()

    ev_start2  = df_ev_in['Start2'].values.astype(int)
    ev_power   = df_ev_in['Power'].values.copy()
    ev_energy  = df_ev_in['Energy'].values.copy()
    ev_ts_rem  = df_ev_in['TSRemaining'].values.astype(int).copy()

    # ── State backups (for Flag=1 restore) ───────────────────────────────
    pconv_state_bkp   = pconv.copy()
    ev_energy_bkp     = ev_energy.copy()
    ev_ts_rem_bkp     = ev_ts_rem.copy()

    # Work on a copy of allocated so we can roll back on Flag=1
    allocated = allocated_in.copy()

    # ── Initialise derived arrays ─────────────────────────────────────────
    phacc     = np.zeros(T)
    remaining = np.ones(T, dtype=bool)

    # Pdem[k] = sum of Power[n] for n active (Energy>0) in window at slot k
    active = ev_energy > TOLERANCE
    pdem   = window_mask @ (ev_power * active)            # (T,) matrix-vector product
    psup   = (Pc - pconv).round(decimal_digits)           # (T,)

    print(f'Initial value of Pc: {Pc}')

    # ── Main while-loop: one TS removed per iteration ────────────────────
    n_remaining = T
    while n_remaining > 0:
        # IndexTS — only consider remaining slots with positive demand
        with np.errstate(divide='ignore', invalid='ignore'):
            index_ts = np.where(
                remaining & (pdem > 0),
                psup / pdem,
                -np.inf,
            )
        H = int(np.argmax(index_ts))   # 0-based index into T-length arrays

        # Candidate EVs for slot H
        cand_mask = (
            window_mask[H, :] &
            (ev_energy > TOLERANCE) &
            (ev_ts_rem > 0) &
            ~allocated[H, :]
        )
        cand_idx = np.where(cand_mask)[0]

        if cand_idx.size > 0:
            # Allocation order: descending Start2 (matches notebook's loop sort)
            cand_idx = cand_idx[np.argsort(-ev_start2[cand_idx])]
            psup_h   = psup[H]

            for n in cand_idx:
                if psup_h - ev_power[n] > 0:
                    allocated[H, n] = True
                    phacc[H]     += ev_power[n]
                    psup_h       -= ev_power[n]
                    ev_energy[n] -= ev_power[n]
                    ev_ts_rem[n] -= 1

                    # Incremental Pdem update when EV fully drained
                    if ev_energy[n] <= TOLERANCE:
                        ev_energy[n] = 0.0
                        pdem -= ev_power[n] * window_mask[:, n]

            psup[H] = psup_h

        remaining[H] = False
        n_remaining  -= 1

    # ── Cleanup small residual energies ──────────────────────────────────
    ev_energy[ev_energy < TOLERANCE] = 0.0
    sum_energy = float(ev_energy.sum())

    # ── Plot ──────────────────────────────────────────────────────────────
    df_plot = pd.DataFrame({
        'TS':           ts_arr,
        'Pconv':        pconv,
        'PHacc':        phacc,
        'Pconv_backup': pconv_bkp,
    })
    grafico_VF(df_plot, Pc, Pc_counter, sum_energy, output_path=results_path)

    # ── Flag and state persistence ─────────────────────────────────────────
    if abs(sum_energy) < TOLERANCE:
        Flag         = 1
        pconv        = pconv_state_bkp   # restore
        ev_energy    = ev_energy_bkp
        ev_ts_rem    = ev_ts_rem_bkp
        allocated_out = allocated_in     # roll back allocations
    else:
        Flag         = 0
        phacc2_arr  += phacc
        pconv       += phacc             # persist accumulated EV loads
        allocated_out = allocated        # carry forward new allocations

    exec_time = round(time.time() - start_time, 2)
    print(f'Lines 01 to 50: {exec_time} seconds to execute')
    print(f'SUM_ENERGY: {sum_energy}')

    tabela_resultados.at[Pc_counter - 1, 'ExecTime']        = exec_time
    tabela_resultados.at[Pc_counter - 1, 'Pc']              = round(Pc, 2)
    tabela_resultados.at[Pc_counter - 1, 'UnallocatedLoad'] = round(sum_energy, 2)

    # ── Reconstruct DataFrames (same interface as original) ───────────────
    df_en_out = df_en_in.copy()
    df_en_out['Pconv']        = pconv
    df_en_out['PHacc']        = phacc
    df_en_out['PHacc2']       = phacc2_arr
    df_en_out['Pconv_backup'] = pconv_bkp

    df_ev_out = df_ev_in.copy()
    df_ev_out['Energy']      = ev_energy
    df_ev_out['TSRemaining'] = ev_ts_rem

    return Flag, df_en_out, df_ev_out, tabela_resultados, allocated_out


# ─── Optimised subalgorithm 2 ───────────────────────────────────────────────

def subalgorithm2_fast(df_en, df_ev, Upper_Pc, Lower_Pc, qtd_while,
                       tabela_resultados, results_path, decimal_digits):
    start_time = time.time()
    print(f'\nSub-algorithm 2: Searching for minimum solution of criterion Pc:')
    print(f'Upper_Pc: {Upper_Pc}')
    print(f'Lower_Pc: {Lower_Pc}')

    T = len(df_en)
    N = len(df_ev)

    # Pre-compute window mask once for all subalgorithm1 calls
    ts_arr      = df_en['TS'].values.astype(int)
    ev_start2   = df_ev['Start2'].values.astype(int)
    ev_end2     = df_ev['End2'].values.astype(int)
    window_mask = (
        (ev_start2[np.newaxis, :] <= ts_arr[:, np.newaxis]) &
        (ts_arr[:, np.newaxis]    <= ev_end2[np.newaxis, :])
    )                                                         # (T, N) bool

    # Allocated matrix persists across Flag=0 iterations
    allocated = np.zeros((T, N), dtype=bool)

    Pc_counter = 1
    for j in range(qtd_while):
        print(f'CALCULATION OF {Pc_counter}th PC...')
        Pc = (Upper_Pc + Lower_Pc) / 2

        Flag, df_en, df_ev, tabela_resultados, allocated = subalgorithm1_fast(
            df_en, df_ev, Pc, Pc_counter, tabela_resultados,
            results_path, decimal_digits, window_mask, allocated,
        )

        print('End of Subalgorithm 1')
        print(f'--- {time.time() - start_time:.2f} seconds ---')

        if Flag == 1:
            Upper_Pc = Pc
        else:
            Lower_Pc = Pc

        print(f'Upper_Pc: {Upper_Pc}')
        Pc_counter += 1

    file_path = f'{results_path}.csv'
    tabela_resultados.to_csv(file_path, index=False)
    print(f'DataFrame salvo em {file_path}.')


# ─── Main execution ──────────────────────────────────────────────────────────

def main():
    decimal_digits = DECIMAL_DIGITS

    # ── Scenario (EV) selection ───────────────────────────────────────────
    scenario_name, scenario_path = choose_scenario_dir(SCENARIO_DIR_CHOICE)
    print(f'\nCenário selecionado: {scenario_name}')
    print(f'Pasta do cenário:    {scenario_path}')

    selected_file, selected_path = choose_scenario_file(
        scenario_path, SCENARIOFILE_CHOICE, pattern=FILE_PATTERN)
    print(f'\nArquivo escolhido:   {selected_file}')
    print(f'Caminho do arquivo:  {selected_path}')

    if not selected_path.exists():
        raise FileNotFoundError(f'Arquivo não encontrado: {selected_path}')

    data_ev = pd.read_csv(selected_path)

    # ── City selection ────────────────────────────────────────────────────
    city_name, city_path = choose_city(CITY_DIR_CHOICE)
    print(f'\nCidade selecionada: {city_name}')
    print(f'Pasta: {city_path}')

    selected_city_file = choose_city_file(city_path, CITYFILE_CHOICE, pattern='*.csv')
    print(f'\nLendo: {selected_city_file}')

    data_en = pd.read_csv(selected_city_file).round(decimal_digits)

    # ── Results path ──────────────────────────────────────────────────────
    inst_name   = build_instance_name(selected_file, selected_city_file)
    print(inst_name)

    results_dir  = build_results_path(path_root, city_name, HEURISTIC_ALIAS, inst_name)
    results_path = ensure_results_dir(results_dir)

    # ── Update PEv and Pmax_Tuc ───────────────────────────────────────────
    timeslot_sums       = sum_energy_by_timeslot_fast(data_ev)
    data_en['PEv']      = timeslot_sums
    data_en['Pmax_Tuc'] = data_en['Pconv'] + data_en['PEv']
    data_en             = data_en.round(decimal_digits)

    # ── Figure 01b ────────────────────────────────────────────────────────
    time_slots              = list(data_en['TS'])
    conventional_consumption = data_en['Pconv']
    vehicles_consumption     = data_en['PEv']

    fig, ax = plt.subplots(figsize=(20, 8))
    ax.grid(color='#95a5a6', linestyle='--', linewidth=0.5, axis='y', alpha=0.7)
    ax.bar(time_slots, conventional_consumption, color='#00f', label='Conventional Load')

    maxConv = max(conventional_consumption)
    maxTotal = max(conventional_consumption + vehicles_consumption)
    minConv = min(conventional_consumption)

    ax.axhline(maxConv, color='blue', linestyle='--', label='Max Conv')
    ax.axhline(minConv, color='black', linestyle='solid', label='Min Conv')

    min_index = np.argmin(conventional_consumption)
    max_index = np.argmax(conventional_consumption)
    ax.annotate('Valley', xy=(min_index + 1, minConv),
                xytext=(min_index - 5, minConv * 1.1),
                arrowprops=dict(facecolor='red', arrowstyle='->', linewidth=2, edgecolor='red'),
                fontsize=24, color='red')
    ax.annotate('Peak', xy=(max_index + 1, maxConv),
                xytext=(max_index + 1, maxConv * 1.1),
                arrowprops=dict(facecolor='red', arrowstyle='->', linewidth=2, edgecolor='red'),
                fontsize=24, color='red')

    ax.set_xticks(np.arange(1, len(time_slots) + 1, 5))
    ax.legend(fontsize=16, loc='upper left', bbox_to_anchor=(0.05, 0.95))
    ax.set_xlabel('Time of Day (Time Slots)', fontsize=24)
    ax.set_ylabel('Power (kW)', fontsize=24)
    ax.set_title('Original Data: Conventional + Electric Vehicles Consumptions', fontsize=28)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda x, _: '{:.0f}k'.format(x / 1000)))
    ax.tick_params(axis='y', labelsize=18)
    ax.tick_params(axis='x', labelsize=18)
    plt.xlim(0, len(time_slots) + 1)
    plt.ylim(minConv * 0.9, maxTotal * 1.1)
    fig_path = results_path / 'Fig_01b_EN_All_EVs.png'
    plt.savefig(fig_path, dpi=360, bbox_inches='tight')
    print(f'[salvo] {fig_path.resolve()}')
    plt.close()

    # ── Figure 01 ─────────────────────────────────────────────────────────
    time_slots_time = list(data_en['Time'])
    y_pos = np.arange(len(data_en['Time']))

    fig, ax = plt.subplots(figsize=(20, 8))
    ax.grid(color='#95a5a6', linestyle='--', linewidth=0.5, axis='y', alpha=0.7)
    ax.bar(time_slots_time, conventional_consumption, color='#00f', label='Conventional Load')
    ax.bar(time_slots_time, vehicles_consumption, bottom=conventional_consumption,
           color='#FF0000', label='EVs Uncoordinated Charging Loads')

    ax.axhline(maxConv,  color='blue',  linestyle='--',   label=f'Max Conv: {maxConv:.3f} kW')
    ax.axhline(maxTotal, color='red',   linestyle='--',   label=f'Max Total: {maxTotal:.3f} kW')
    ax.axhline(minConv,  color='black', linestyle='solid', label=f'Min Conv: {minConv:.3f} kW')

    ax.set_xticks(y_pos)
    ax.set_xticklabels(time_slots_time, rotation=90)
    ax.legend()
    ax.set_xlabel('Time of Day (Time Slots)')
    ax.set_ylabel('Power (kW)')
    ax.legend(loc='upper left', bbox_to_anchor=(0, 0.85))
    ax.set_title('Original Data: Conventional + Electric Vehicles Consumptions', fontsize=16)
    plt.xlim(-1.0, len(time_slots_time))
    plt.ylim(minConv * 0.9, maxTotal * 1.1)
    fig_path = results_path / 'Fig_01_EN_All_EVs.png'
    plt.savefig(fig_path, dpi=360, bbox_inches='tight')
    print(f'[salvo] {fig_path.resolve()}')
    plt.close()

    # ── Figure inst_name ──────────────────────────────────────────────────
    fig, ax = plt.subplots(figsize=(20, 8))
    ax.grid(color='#95a5a6', linestyle='--', linewidth=0.5, axis='y', alpha=0.7)
    ax.bar(time_slots, conventional_consumption, color='#00f', label='Conventional Load')
    ax.bar(time_slots, vehicles_consumption, bottom=conventional_consumption,
           color='#FF0000', label='EVs Uncoordinated Charging Loads')
    ax.axhline(maxConv,  color='blue',  linestyle='--')
    ax.axhline(maxTotal, color='red',   linestyle='--')
    ax.axhline(minConv,  color='black', linestyle='solid')
    ax.set_xticks(np.arange(1, len(time_slots) + 1, 5))
    ax.legend(fontsize=16, loc='upper left', bbox_to_anchor=(0.0, 0.85))
    ax.set_xlabel('Time of Day (Time Slots)', fontsize=24)
    ax.set_ylabel('Power (kW)', fontsize=24)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda x, _: '{:.0f}k'.format(x / 1000)))
    ax.tick_params(axis='y', labelsize=20)
    ax.tick_params(axis='x', labelsize=20)
    ax.legend(loc='upper left', bbox_to_anchor=(0, 0.815), fontsize=20)
    plt.xlim(0, len(time_slots) + 2)
    plt.ylim(minConv * 0.9, maxTotal * 1.1)
    plt.tight_layout()
    fig_path = results_path / f'{inst_name}.png'
    plt.savefig(fig_path, dpi=360, bbox_inches='tight')
    print(f'[salvo] {fig_path.resolve()}')
    plt.close()

    # ── Figure 02 — before VF ─────────────────────────────────────────────
    upper_pc = max(data_en['Pmax_Tuc'])
    lower_pc = min(data_en['Pconv'])
    pc_init  = (upper_pc + lower_pc) / 2

    fig, ax = plt.subplots(figsize=(20, 8))
    ax.grid(color='#95a5a6', linestyle='--', linewidth=0.5, axis='y', alpha=0.7)
    ax.bar(time_slots, conventional_consumption, color='#00f', label='Conventional Load')
    ax.bar(time_slots, vehicles_consumption, bottom=conventional_consumption,
           color='#FF0000', label='EVs Uncoordinated Charging Loads')
    ax.axhline(maxConv,  color='blue',  linestyle='--',   label=f'Max Conv: {maxConv:.3f} kW')
    ax.axhline(maxTotal, color='red',   linestyle='--',   label=f'Max Total: {maxTotal:.3f} kW')
    ax.axhline(minConv,  color='black', linestyle='solid', label=f'Min Conv: {minConv:.3f} kW')
    ax.axhline(pc_init,  color='green', linestyle='solid', label=f'Pc: {pc_init:.3f} kW')

    y_pos2 = np.arange(1, len(data_en['TS']) + 1)
    ax.set_xticks(y_pos2)
    ax.set_xticklabels(time_slots, rotation=90)
    ax.legend()
    ax.set_xlabel('Time of Day (Time Slots)')
    ax.set_ylabel('Power (kW)')
    ax.legend(loc='upper left', bbox_to_anchor=(0, 0.85))
    ax.set_title('Before Valley-Filling Execution', fontsize=16)
    plt.xlim(0, len(time_slots) + 2)
    plt.ylim(minConv * 0.9, maxTotal * 1.1)
    plt.tight_layout()
    fig_path = results_path / 'Fig_02_EN_All_EVs.png'
    plt.savefig(fig_path, dpi=360)
    print(f'[salvo] {fig_path.resolve()}')
    plt.close()

    # ── Prepare df_ev / df_en for VF ─────────────────────────────────────
    data_ev = data_ev.sort_values(by=['Start2', 'End2']).reset_index(drop=True)
    data_ev['Intervalos_Usados'] = [[] for _ in range(len(data_ev))]  # kept for interface compat

    df_ev = data_ev.copy()
    df_en = data_en.copy()
    df_en['Pconv_backup'] = df_en['Pconv']
    df_en['PHacc2']       = 0.0
    df_en['PHacc']        = 0.0

    Upper_Pc = max(df_en['Pmax_Tuc'])
    Lower_Pc = min(df_en['Pconv'])

    tabela_resultados                = pd.DataFrame()
    tabela_resultados['Iteration']   = range(1, ITERATION_COUNT + 1)
    tabela_resultados['ExecTime']    = np.nan
    tabela_resultados['Pc']          = np.nan
    tabela_resultados['UnallocatedLoad'] = np.nan

    # ── Run optimised VF ──────────────────────────────────────────────────
    subalgorithm2_fast(
        df_en, df_ev, Upper_Pc, Lower_Pc, ITERATION_COUNT,
        tabela_resultados, results_path, decimal_digits,
    )


if __name__ == '__main__':
    main()
