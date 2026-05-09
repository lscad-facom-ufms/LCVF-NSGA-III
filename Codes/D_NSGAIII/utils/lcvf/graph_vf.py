import numpy as np
import matplotlib
import matplotlib.pyplot as plt
from pathlib import Path


def fmt_power(watts: float) -> str:
    abs_w = abs(watts)
    if abs_w >= 1_000_000:
        return f'{watts / 1_000_000:.2f} MW'
    elif abs_w >= 1_000:
        return f'{watts / 1_000:.2f} kW'
    return f'{watts:.2f} W'


def grafico_VF(df_en_backup, Pc, Pc_counter, remaining_charge, results_dir):
    """
    Generate per-iteration LCVF figure matching notebook 03 output.

    Called BEFORE the Flag check so both Flag=0 and Flag=1 iterations
    show the attempted allocation state:
      df_en_backup['Pconv']        — previous accumulated load (green base)
      df_en_backup['PHacc']        — this iteration's allocation (red on top)
      df_en_backup['Pconv_backup'] — original city load (blue)

    Saves Fig_03_{Pc_counter}_VF_exec.png in results_dir.
    PDF and EPS exports are available but commented out.
    """
    results_dir = Path(results_dir)
    results_dir.mkdir(parents=True, exist_ok=True)

    df = df_en_backup.sort_values('TS').reset_index(drop=True)

    title_text = (
        f'LCVF – Interaction #{Pc_counter} '
        f'| Unallocated EV loads: {fmt_power(remaining_charge)}'
    )
    categories  = list(df['TS'])
    values1     = df['Pconv']
    values2     = df['PHacc']
    values_orig = df['Pconv_backup']
    x           = np.arange(len(categories))

    FONT_TICK = 24; FONT_LABEL = 30; FONT_TITLE = 36; FONT_LEGEND = 24

    fig, ax = plt.subplots(figsize=(24, 13))

    ax.grid(color='#95a5a6', linestyle='--', linewidth=0.5, axis='y', zorder=0)
    ax.yaxis.grid(which='minor', color='#d3d3d3', linestyle='--', linewidth=0.2, zorder=0)
    ax.yaxis.set_minor_locator(plt.MultipleLocator(1000))

    y_ticks = np.arange(min(values_orig) * 0.9, max(values1 + values2) * 1.1, 6000)
    ax.set_yticks(y_ticks)
    ax.set_yticklabels([f'{int(y / 1000)}k' for y in y_ticks], fontsize=FONT_TICK)

    bars_prev = ax.bar(x, values1,               color='green', edgecolor='white', linewidth=0.3, hatch='\\\\', label='Previous EV Charging Allocation')
    bars_curr = ax.bar(x, values2, bottom=values1, color='red',   edgecolor='white', linewidth=0.3, hatch='xx',   label='Current EV Charging Allocation')
    bars_conv = ax.bar(x, values_orig,            color='blue',  edgecolor='white', linewidth=0.3, hatch='',     label='Power Consumption Conventional')

    max_conv = float(max(values_orig))
    min_conv = float(min(values_orig))
    line_max = ax.axhline(max_conv, color='blue',  linestyle='--',    linewidth=1.5, label=f'Max Conv: {max_conv / 1000:.1f} kW')
    line_min = ax.axhline(min_conv, color='black', linestyle='solid', linewidth=1.5, label=f'Min Conv: {min_conv / 1000:.1f} kW')
    line_pc  = ax.axhline(Pc,       color='green', linestyle='solid', linewidth=2.0, label=f'Pc: {Pc / 1000:.1f} kW')

    step = max(1, len(categories) // 24)
    ax.set_xticks(x[::step])
    ax.set_xticklabels([categories[i] for i in range(0, len(categories), step)], rotation=45, ha='right', fontsize=FONT_TICK)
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

    base = results_dir / f'Fig_03_{Pc_counter}_VF_exec'
    plt.savefig(base.with_suffix('.png'), format='png', dpi=100, bbox_inches='tight')
    # plt.savefig(base.with_suffix('.pdf'), format='pdf', bbox_inches='tight')
    # plt.savefig(base.with_suffix('.eps'), format='eps', bbox_inches='tight')

    plt.close('all')
