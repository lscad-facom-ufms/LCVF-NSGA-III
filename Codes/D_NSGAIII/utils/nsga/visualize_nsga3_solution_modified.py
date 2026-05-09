import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import os
from datetime import datetime

from utils.nsga.packets import unpack_individual


def visualize_nsga3_solution_modified(solution_packed, problem, df_en, results_dir, solution_id, objectives=None):
    """
    Visualiza uma solução do NSGA-III destacando veículos já alocados vs. remanescentes

    Args:
        solution_packed: Solução em formato empacotado
        problem: Instância de EVChargingProblemModified
        df_en: DataFrame com dados de energia
        solution_id: Identificador da solução
        objectives: Valores dos objetivos
    """

    os.makedirs(results_dir, exist_ok=True)

    # ── Desempacotar a solução ────────────────────────────────────
    n_var = problem.n_var
    solution_bool = unpack_individual(solution_packed, n_var)
    solution_matrix = solution_bool.reshape(problem.n_vehicles, problem.n_timeslots)

    # ── Consumos por categoria de veículo ─────────────────────────
    # O total respeita exatamente evaluate():
    #   total = timeslots + fixed_consumption + dynamic_consumption
    # Para manter distinção visual, dynamic_consumption é dividido em dois layers:
    #   partial_consumption  — veículos parcialmente alocados (partial ⊆ remaining)
    #   pure_dynamic         — veículos puramente remanescentes (remaining − partial)
    # A soma dos dois é igual a sum(solution_matrix[_rem_idx] * _rem_power), sem double-counting.

    fixed_consumption        = getattr(problem, 'fixed_consumption',        np.zeros(problem.n_timeslots)).copy()
    partial_lcvf_consumption = getattr(problem, 'partial_lcvf_consumption', np.zeros(problem.n_timeslots)).copy()

    partial_set = set(getattr(problem, 'partial_allocated_vehicles', []))

    partial_idx   = np.array([v for v in getattr(problem, 'remaining_vehicles', []) if v in partial_set], dtype=int)
    pure_rem_idx  = np.array([v for v in getattr(problem, 'remaining_vehicles', []) if v not in partial_set], dtype=int)

    if len(partial_idx) > 0:
        partial_power      = np.array([problem.vehicles[v]['Power'] for v in partial_idx]).reshape(-1, 1)
        partial_consumption = np.sum(solution_matrix[partial_idx] * partial_power, axis=0)
    else:
        partial_consumption = np.zeros(problem.n_timeslots)

    if len(pure_rem_idx) > 0:
        pure_power      = np.array([problem.vehicles[v]['Power'] for v in pure_rem_idx]).reshape(-1, 1)
        pure_dynamic    = np.sum(solution_matrix[pure_rem_idx] * pure_power, axis=0)
    else:
        pure_dynamic = np.zeros(problem.n_timeslots)

    # ── Dados base ────────────────────────────────────────────────
    conventional_load = df_en['Pconv'].values
    total_load        = conventional_load + fixed_consumption + partial_consumption + pure_dynamic
    peak_stack        = float(np.max(total_load))

    categories = list(range(1, problem.n_timeslots + 1))
    x          = np.arange(len(categories))

    # ── Figura ───────────────────────────────────────────────────
    fig, ax = plt.subplots(figsize=(30, 13))

    # ── Fontes ───────────────────────────────────────────────────
    FONT_TICK   = 24
    FONT_LABEL  = 30
    FONT_TITLE  = 34
    FONT_LEGEND = 24

    # ── Grids ────────────────────────────────────────────────────
    ax.grid(color='#95a5a6', linestyle='--',
            linewidth=0.5, axis='y', alpha=0.7, zorder=0)
    ax.yaxis.grid(which='minor', color='#d3d3d3',
                  linestyle='--', linewidth=0.2, zorder=0)
    ax.yaxis.set_minor_locator(plt.MultipleLocator(1000))

    # ── Eixo Y ───────────────────────────────────────────────────
    y_min            = min(conventional_load) * 0.9
    y_max            = max(total_load) * 1.1
    y_ticks_interval = 6000
    y_ticks          = np.arange(y_min, y_max, y_ticks_interval)
    ax.set_yticks(y_ticks)
    ax.set_yticklabels([f'{int(y/1000)}k' for y in y_ticks],
                       fontsize=FONT_TICK)

    # ── Barras ───────────────────────────────────────────────────
    bars_conv = ax.bar(x, conventional_load,
                       color='blue', edgecolor='white', linewidth=0.3,
                       hatch='', label='Conventional load')

    bars_fixed = None
    if np.any(fixed_consumption):
        bars_fixed = ax.bar(x, fixed_consumption,
                            bottom=conventional_load,
                            color='green', edgecolor='white', linewidth=0.3,
                            hatch='\\\\', label='Fully allocated EVs (LCVF)')

    bars_partial = None
    if np.any(partial_consumption):
        bars_partial = ax.bar(x, partial_consumption,
                              bottom=conventional_load + fixed_consumption,
                              color='pink', edgecolor='white', linewidth=0.3,
                              hatch='..', label='Partially allocated EVs (LCVF + NSGA-III)')

    bars_dynamic = None
    if np.any(pure_dynamic):
        bars_dynamic = ax.bar(x, pure_dynamic,
                              bottom=conventional_load + fixed_consumption + partial_consumption,
                              color='red', edgecolor='white', linewidth=0.3,
                              hatch='xx', label='Remaining EVs (NSGA-III)')

    # ── Linha de referência LCVF total (fully + partial pré-alocados) ───
    # Mostra a carga total que o LCVF comprometeu antes do NSGA-III.
    # NÃO altera o empilhamento das barras; serve apenas como referência visual.
    lcvf_reference = conventional_load + fixed_consumption + partial_lcvf_consumption
    line_lcvf = None
    if np.any(fixed_consumption) or np.any(partial_lcvf_consumption):
        line_lcvf = ax.plot(
            x, lcvf_reference,
            color='darkgreen', linestyle='--', linewidth=1.8,
            label=f'LCVF ref (fully+partial): peak {np.max(lcvf_reference)/1000:.1f} kW',
        )[0]

    # ── Linhas de referência ─────────────────────────────────────
    maxConv = max(conventional_load)
    minConv = min(conventional_load)

    line_peak = ax.axhline(peak_stack, color='darkred', linestyle='-.',
                           linewidth=2.0,
                           label=f'f1 – Peak total: {peak_stack/1000:.1f} kW')
    line_max  = ax.axhline(maxConv, color='blue', linestyle='--',
                           linewidth=1.5,
                           label=f'Max Conv: {maxConv/1000:.1f} kW')
    line_min  = ax.axhline(minConv, color='black', linestyle='solid',
                           linewidth=1.5,
                           label=f'Min Conv: {minConv/1000:.1f} kW')

    # ── Eixo X ───────────────────────────────────────────────────
    max_labels = 24
    step       = max(1, len(categories) // max_labels)
    ax.set_xticks(x[::step])
    ax.set_xticklabels([categories[i] for i in range(0, len(categories), step)],
                       rotation=45, ha='right', fontsize=FONT_TICK)

    # ── Rótulos de eixo ──────────────────────────────────────────
    ax.set_xlabel('Time slot', fontsize=FONT_LABEL, labelpad=10)
    ax.set_ylabel('Power (kW)', fontsize=FONT_LABEL, labelpad=10)
    ax.tick_params(axis='both', labelsize=FONT_TICK)

    # ── Legenda acima do gráfico ──────────────────────────────────
    # Matplotlib preenche a legenda coluna-a-coluna (top→bottom, left→right).
    # Para forçar linhas na linha 1 e barras na linha 2, é preciso intercalar
    # os handles: [linha0, barra0, linha1, barra1, ...] para que o preenchimento
    # coluna-a-coluna resulte em Row1=linhas, Row2=barras.
    line_handles = [h for h in [line_lcvf, line_peak, line_max, line_min] if h is not None]
    bar_handles  = [h for h in [bars_conv, bars_fixed, bars_partial, bars_dynamic]
                    if h is not None]

    ncol  = max(len(line_handles), len(bar_handles))
    blank = mpatches.Patch(color='none', label='')

    # Padeia ambas as listas até ncol com blanks
    row1 = line_handles + [blank] * (ncol - len(line_handles))
    row2 = bar_handles  + [blank] * (ncol - len(bar_handles))

    # Intercala col-a-col: [row1[0], row2[0], row1[1], row2[1], ...]
    legend_handles = [h for pair in zip(row1, row2) for h in pair]
    legend_labels  = [h.get_label() for h in legend_handles]

    ax.legend(legend_handles, legend_labels,
              loc='lower center',
              bbox_to_anchor=(0.5, 1.00),
              ncol=ncol,
              fontsize=FONT_LEGEND,
              framealpha=0.9,
              edgecolor='#cccccc',
              borderpad=0.7,
              handlelength=1.8,
              handletextpad=0.6,
              columnspacing=1.4)

    # ── Estatísticas de alocação ──────────────────────────────────
    total_veh   = problem.n_vehicles
    fixed_veh   = (len(problem.fully_allocated_vehicles)
                   if hasattr(problem, 'fully_allocated_vehicles') else 0)
    partial_veh = len(partial_idx)
    dynamic_veh = len(pure_rem_idx)

    all_vehicles_served = True
    unmet_vehicles      = 0
    if hasattr(problem, '_rem_idx') and len(problem._rem_idx) > 0:
        allocated_counts = np.sum(solution_matrix[problem._rem_idx], axis=1)
        unmet_mask = allocated_counts < problem._rem_ts_remaining
        unmet_vehicles = int(np.sum(unmet_mask))
        all_vehicles_served = unmet_vehicles == 0

    service_status = ("✓ All vehicles served"
                      if all_vehicles_served
                      else f"✗ {unmet_vehicles} vehicle(s) not fully served")

    # ── Título e subtítulo ────────────────────────────────────────
    main_title = f'NSGA-III Solution {solution_id} – {service_status}'

    if objectives is not None:
        subtitle = (
            f'f1 (peak): {objectives[0]:.2f}  |  '
            f'f2 (variance): {objectives[1]:.2f}  |  '
            f'f3 (valley): {objectives[2]:.2f}\n'
            f'Fully allocated (LCVF): {fixed_veh}/{total_veh} ({fixed_veh/total_veh*100:.1f}%)  |  '
            f'Partial (LCVF+NSGA-III): {partial_veh}/{total_veh} ({partial_veh/total_veh*100:.1f}%)  |  '
            f'Remaining (NSGA-III): {dynamic_veh}/{total_veh} ({dynamic_veh/total_veh*100:.1f}%)'
        )
    else:
        subtitle = (
            f'Fully allocated (LCVF): {fixed_veh}/{total_veh} ({fixed_veh/total_veh*100:.1f}%)  |  '
            f'Partial (LCVF+NSGA-III): {partial_veh}/{total_veh} ({partial_veh/total_veh*100:.1f}%)  |  '
            f'Remaining (NSGA-III): {dynamic_veh}/{total_veh} ({dynamic_veh/total_veh*100:.1f}%)'
        )

    # ── Ajuste de margens: reserva espaço compacto no topo para
    #    título + subtítulo + legenda, sem sobreposição ────────────
    plt.tight_layout(rect=(0.005, 0, 0.995, 0.88))

    # Título no topo absoluto da figura
    fig.suptitle(main_title, fontsize=FONT_TITLE, y=0.960, va='top')

    # Subtítulo logo abaixo do título
    fig.text(0.5, 0.925, subtitle,
             ha='center', va='top',
             fontsize=FONT_TITLE * 0.75,
             linespacing=1.4)

    # ── Limites ──────────────────────────────────────────────────
    plt.xlim(-2, len(categories) + 1)
    plt.ylim(y_min, y_max)

    # ── Exportação em três formatos ───────────────────────────────
    ts = datetime.now().strftime('%Y%m%d-%H%M%S')
    if objectives is not None:
        obj_tag = f'_{int(round(objectives[0]))}-{int(round(objectives[1]))}-{int(round(objectives[2]))}'
    else:
        obj_tag = ''
    base_name = f'{results_dir}/Fig_NSGA3_{solution_id}_{ts}{obj_tag}'

    EXPORTS = [
        (f'{base_name}.png', dict(format='png', dpi=100, bbox_inches='tight', pad_inches=0)),
        # (f'{base_name}.pdf', dict(format='pdf',            bbox_inches='tight')),
        # (f'{base_name}.eps', dict(format='eps',            bbox_inches='tight')),
    ]

    for path, kwargs in EXPORTS:
        plt.savefig(path, **kwargs)
        print(f"[salvo] {os.path.abspath(path)}")

    plt.close()