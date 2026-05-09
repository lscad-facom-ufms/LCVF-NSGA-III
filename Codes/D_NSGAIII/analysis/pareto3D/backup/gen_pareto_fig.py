#!/usr/bin/env python3
"""
gen_pareto_fig.py — Gera figuras 2D e 3D da frente de Pareto de um experimento.

Lê os resultados de uma pasta de experimento (nsga3/ ou nsga3_random/) e produz:
  Fig_Pareto_2D.{png,pdf,eps}  -- tres projecoes 2D (f1xf2, f1xf3, f2xf3)
  Fig_Pareto_3D.{png,pdf}      -- visao 3D unificada

A frente de Pareto e determinada automaticamente por dominancia de Pareto
sobre todos os pontos encontrados na pasta do experimento.

Execucao (a partir de Codes/D_NSGAIII/):
  python analysis/gen_pareto_fig.py --exp-dir <pasta_experimento> [opcoes]

--- Exemplos ----------------------------------------------------------------

  # Experimento batch de 32 dias (tem nsga3_results.csv)
  python analysis/gen_pareto_fig.py \\
      --exp-dir ../../Results/CampoGrande/NSGAIII/generalization/s6/p48_g100_mr00002_hr095_rp8_cr09/nsga3

  # Ablacao com inicializacao aleatoria
  python analysis/gen_pareto_fig.py \\
      --exp-dir ../../Results/CampoGrande/NSGAIII/generalization/s6/p10_g50_mr0002_hr095_rp8_cr09/nsga3_random

  # Com marcadores de referencia (estrela = lcvf-init, filled-plus = LCVF K=15)
  python analysis/gen_pareto_fig.py \\
      --exp-dir ../../Results/.../nsga3 \\
      --lcvf-ref-csv ../../Results/.../lcvf_init_ref.csv \\
      --lcvf-k15-csv ../../Results/.../lcvf_objectives.csv

  # Apenas PNG, titulo personalizado, angulo 3D ajustado, salvar em pasta especifica
  python analysis/gen_pareto_fig.py \\
      --exp-dir ../../Results/.../nsga3 \\
      --out-dir ../../Results/.../nsga3/figures \\
      --formats png --title "Pareto -- p48 g100" --elev 30 --azim -60

  # Entrada alternativa: CSV pre-construido (retro-compatibilidade)
  python analysis/gen_pareto_fig.py \\
      --data-csv ../../Results/CampoGrande/NSGAIII/figures/pareto_front_data.csv

--- Fontes de dados detectadas automaticamente em --exp-dir -----------------

  Prioridade 1 -- nsga3_results.csv (ou nsga3_random_results.csv)
    Gerado por run_batch_32days.py --mode nsga3|nsga3_random.
    Colunas usadas: season, n3_f1_kW, n3_f2, n3_f3
                    (ou n3_rnd_f1_kW, n3_rnd_f2, n3_rnd_f3 para random)

  Prioridade 2 -- pastas YYYYMMDD/ com *_hybrid_stats.csv
    Gerado por main.py ou run_batch_32days.py por dia.
    Colunas usadas: best_f1, best_f2, best_f3
    Estacao inferida do arquivo inst_*.csv presente na mesma pasta.

--- Esquema do CSV alternativo (--data-csv) ---------------------------------

  season  : str   -- estacao ('winter', 'spring', 'summer', 'autumn')
  f1      : float -- pico de potencia (kW)
  f2      : float -- variacao de carga
  f3      : float -- penalidade de vale

  Uma linha por ponto; multiplas estacoes permitidas.
"""

import argparse
import glob
import os
import sys

# Garante saida UTF-8 no Windows
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np
import pandas as pd


# ---------------------------------------------------------------------------
# Estilos visuais
# ---------------------------------------------------------------------------

_SEASON_STYLE = {
    'winter': ('#1565C0', 'o'),
    'spring': ('#2E7D32', 's'),
    'summer': ('#E65100', '^'),
    'autumn': ('#6A1B9A', 'D'),
}
_SEASON_LABEL = {
    'winter': 'Winter', 'spring': 'Spring',
    'summer': 'Summer', 'autumn': 'Autumn',
}
_EXTRA_COLORS  = ['#00695C', '#BF360C', '#1A237E', '#F57F17', '#880E4F', '#33691E']
_EXTRA_MARKERS = ['v', 'p', 'h', 'X', '8', 'P']


def _style(season: str, cache: dict) -> tuple:
    if season in _SEASON_STYLE:
        return _SEASON_STYLE[season]
    if season not in cache:
        idx = len(cache)
        cache[season] = (
            _EXTRA_COLORS[idx % len(_EXTRA_COLORS)],
            _EXTRA_MARKERS[idx % len(_EXTRA_MARKERS)],
        )
    return cache[season]


# ---------------------------------------------------------------------------
# Carregamento de dados
# ---------------------------------------------------------------------------

def _season_from_inst_file(day_dir: str) -> str:
    """Extrai estacao do arquivo inst_*.csv em day_dir."""
    candidates = glob.glob(os.path.join(day_dir, 'inst_*.csv'))
    if not candidates:
        return 'unknown'
    name = os.path.basename(candidates[0]).rsplit('.', 1)[0]
    parts = name.split('_')
    # formato: inst_bld_sN_cgr_YYYYMMDD_season_dow
    # season = penultimo elemento
    if len(parts) >= 2:
        return parts[-2]
    return 'unknown'


def _load_day_folders(exp_dir: str) -> pd.DataFrame:
    """Varre YYYYMMDD/ e carrega resultados de cada dia.

    Prioridade por pasta:
      A. *_pareto_front.csv — múltiplas soluções não-dominadas (gerado por run_hybrid_optimization)
      B. *_hybrid_stats.csv — um único ponto best_f1/f2/f3 (fallback legado)
    """
    pattern = os.path.join(exp_dir, '[0-9]' * 8)
    day_dirs = sorted(glob.glob(pattern))
    if not day_dirs:
        return pd.DataFrame()

    rows = []
    for day_dir in day_dirs:
        date = os.path.basename(day_dir)

        # Prioridade A: pareto_front.csv (múltiplos pontos)
        pf_files = sorted(glob.glob(os.path.join(day_dir, '*_pareto_front.csv')))
        if pf_files:
            pf = pd.read_csv(pf_files[-1])
            season = (pf['season'].iloc[0] if 'season' in pf.columns
                      else _season_from_inst_file(day_dir))
            for _, r in pf.iterrows():
                rows.append({'date': date, 'season': season,
                             'f1': float(r['f1']), 'f2': float(r['f2']), 'f3': float(r['f3'])})
            continue

        # Prioridade B: hybrid_stats.csv (ponto único)
        stats_files = sorted(glob.glob(os.path.join(day_dir, '*_hybrid_stats.csv')))
        if not stats_files:
            continue
        stats = pd.read_csv(stats_files[-1])
        if stats.empty:
            continue
        row = stats.iloc[0]
        season = _season_from_inst_file(day_dir)
        rows.append({'date': date, 'season': season,
                     'f1': float(row['best_f1']), 'f2': float(row['best_f2']),
                     'f3': float(row['best_f3'])})

    return pd.DataFrame(rows)


def load_from_exp_dir(exp_dir: str) -> pd.DataFrame:
    """
    Carrega (season, f1, f2, f3) da pasta de experimento.

    Prioridade:
      0. *_pareto_front.csv no próprio exp_dir (pasta de dia único, ex.: nsga3/YYYYMMDD/)
      1. nsga3_results.csv / nsga3_random_results.csv (gerado por run_batch_32days.py)
      2. Pastas YYYYMMDD/ com *_pareto_front.csv ou *_hybrid_stats.csv
    """
    # -- Prioridade 0: dia único (exp_dir é uma pasta YYYYMMDD ou instância) ----
    pf_files = sorted(glob.glob(os.path.join(exp_dir, '*_pareto_front.csv')))
    if pf_files:
        pf = pd.read_csv(pf_files[-1])
        if 'season' not in pf.columns:
            pf['season'] = _season_from_inst_file(exp_dir)
        out = pf[['season', 'f1', 'f2', 'f3']].copy()
        season_val = out['season'].iloc[0] if not out.empty else '?'
        print(f'[fonte] {pf_files[-1]}  ({len(out)} soluções, estação: {season_val})')
        return out.reset_index(drop=True)

    # -- Prioridade 1: CSV de resultados consolidado ----------------------------
    for fname, f1_col, f2_col, f3_col in [
        ('nsga3_results.csv',        'n3_f1_kW',     'n3_f2',     'n3_f3'),
        ('nsga3_random_results.csv', 'n3_rnd_f1_kW', 'n3_rnd_f2', 'n3_rnd_f3'),
    ]:
        path = os.path.join(exp_dir, fname)
        if os.path.isfile(path):
            df = pd.read_csv(path)
            if 'status' in df.columns:
                df = df[df['status'] == 'ok']
            out = df[['season']].copy()
            out['f1'] = df[f1_col].astype(float)
            out['f2'] = df[f2_col].astype(float)
            out['f3'] = df[f3_col].astype(float)
            if 'date' in df.columns:
                out['date'] = df['date'].astype(str)
            print(f'[fonte] {path}  ({len(out)} linhas)')
            return out.reset_index(drop=True)

    # -- Prioridade 2: pastas de dias -------------------------------------------
    df = _load_day_folders(exp_dir)
    if not df.empty:
        print(f'[fonte] {len(df)} pastas YYYYMMDD/ em {exp_dir}')
    return df


def load_ref_csv(path: str | None) -> dict:
    """Carrega CSV season,f1,f2,f3 em dict {season: (f1,f2,f3)}."""
    if not path or not os.path.isfile(path):
        return {}
    df = pd.read_csv(path)
    return {r['season']: (float(r['f1']), float(r['f2']), float(r['f3']))
            for _, r in df.iterrows()}


# ---------------------------------------------------------------------------
# Dominancia de Pareto
# ---------------------------------------------------------------------------

def non_dominated_mask(F: np.ndarray) -> np.ndarray:
    """Retorna mascara booleana: True se o ponto nao e dominado."""
    n = len(F)
    dominated = np.zeros(n, dtype=bool)
    for i in range(n):
        if dominated[i]:
            continue
        for j in range(n):
            if i == j or dominated[j]:
                continue
            if np.all(F[j] <= F[i]) and np.any(F[j] < F[i]):
                dominated[i] = True
                break
    return ~dominated


# ---------------------------------------------------------------------------
# Legenda
# ---------------------------------------------------------------------------

_COL_HEADERS = {
    'pareto':    'Pareto front',
    'dominated': 'Dominated',
    'all':       'Seasons',
    'ref':       'VF-NSGA-III (lcvf)',
    'k15':       'LCVF K=15',
}


def _legend_handles(seasons: list, has_pf: bool,
                    lcvf_ref: dict, lcvf_k15: dict,
                    cache: dict) -> tuple:
    """
    Constroi handles organizados em colunas para a legenda.

    Estrutura (ncol colunas, n_rows linhas):
      - 1 linha de cabecalho por coluna (texto puro, sem marcador)
      - 1 linha por estacao em cada coluna

    Ordem das colunas:
      Pareto front | Dominated  [| VF-NSGA-III ref]  [| LCVF K=15]
      (se --no-pareto: apenas "Seasons" [| ref] [| k15])

    matplotlib preenche a grade coluna por coluna, portanto os handles
    de cada coluna sao empilhados contiguamente na lista.

    Retorna: (handles, ncol, n_rows)
    """
    # Definir quais colunas existem
    col_types = []
    if has_pf:
        col_types += ['pareto', 'dominated']
    else:
        col_types += ['all']
    if lcvf_ref:
        col_types.append('ref')
    if lcvf_k15:
        col_types.append('k15')

    n_s    = len(seasons)
    n_rows = n_s + 1  # cabecalho + estacoes

    handles = []
    for ct in col_types:
        # -- cabecalho da coluna (sem marcador) ---------------------------------
        handles.append(Line2D([], [], color='none', label=_COL_HEADERS[ct]))

        # -- uma entrada por estacao --------------------------------------------
        for s in seasons:
            color, marker = _style(s, cache)
            lbl = _SEASON_LABEL.get(s, s.capitalize())

            if ct == 'pareto':
                h = Line2D([0], [0], marker=marker, color='w',
                           markerfacecolor=color, markersize=9,
                           markeredgecolor='black', markeredgewidth=0.6,
                           label=lbl)
            elif ct == 'dominated':
                h = Line2D([0], [0], marker=marker, color='w',
                           markerfacecolor=color, markersize=7,
                           alpha=0.45, label=lbl)
            elif ct == 'all':
                h = Line2D([0], [0], marker=marker, color='w',
                           markerfacecolor=color, markersize=7,
                           label=lbl)
            elif ct == 'ref':
                if s in lcvf_ref:
                    h = Line2D([0], [0], marker='*', color='w',
                               markerfacecolor=color, markersize=11,
                               markeredgecolor='black', markeredgewidth=0.5,
                               label=lbl)
                else:
                    h = Line2D([], [], color='none', label='')
            else:  # 'k15'
                if s in lcvf_k15:
                    h = Line2D([0], [0], marker='P', color='w',
                               markerfacecolor=color, markersize=8,
                               markeredgecolor='black', markeredgewidth=0.5,
                               label=lbl)
                else:
                    h = Line2D([], [], color='none', label='')
            handles.append(h)

    return handles, len(col_types), n_rows


# ---------------------------------------------------------------------------
# Figuras
# ---------------------------------------------------------------------------

def _build_title(title: str | None, exp_dir: str | None, data_csv: str | None) -> str:
    if title:
        return title
    path = exp_dir or data_csv or ''
    # usa os dois ultimos componentes do caminho
    parts = os.path.normpath(path).split(os.sep)
    if len(parts) >= 2:
        return '/'.join(parts[-2:])
    return parts[-1] if parts else path


def plot_pareto_2d(df: pd.DataFrame,
                   seasons: list,
                   lcvf_ref: dict,
                   lcvf_k15: dict,
                   title: str) -> plt.Figure:

    cache: dict = {}
    pairs   = [('f1', 'f2'), ('f1', 'f3'), ('f2', 'f3')]
    xlabels = {
        'f1': r'$f_1$ — Peak load ($\times10^3$ kW)',
        'f2': r'$f_2$ — Load variation ($\times10^3$)',
        'f3': r'$f_3$ — Valley penalty ($\times10^3$)',
    }
    idx_map  = {'f1': 0, 'f2': 1, 'f3': 2}
    has_pf   = 'is_pareto' in df.columns
    has_ref  = bool(lcvf_ref)
    has_k15  = bool(lcvf_k15)

    fig, axes = plt.subplots(1, 3, figsize=(13, 4.2))

    for ax, (xa, ya) in zip(axes, pairs):
        for s in seasons:
            color, marker = _style(s, cache)
            sub = df[df['season'] == s]

            if has_pf:
                dominated = sub[~sub['is_pareto']]
                pareto    = sub[sub['is_pareto']]
                if not dominated.empty:
                    ax.scatter(dominated[xa] / 1e3, dominated[ya] / 1e3,
                               c=color, marker=marker, s=35, alpha=0.30, zorder=3)
                if not pareto.empty:
                    ax.scatter(pareto[xa] / 1e3, pareto[ya] / 1e3,
                               c=color, marker=marker, s=90, alpha=0.90,
                               edgecolors='black', linewidths=0.6, zorder=4)
            else:
                ax.scatter(sub[xa] / 1e3, sub[ya] / 1e3,
                           c=color, marker=marker, s=50, alpha=0.85, zorder=3)

            if has_ref and s in lcvf_ref:
                xv = lcvf_ref[s][idx_map[xa]] / 1e3
                yv = lcvf_ref[s][idx_map[ya]] / 1e3
                ax.scatter(xv, yv, c=color, marker='*', s=220,
                           edgecolors='black', linewidths=0.5, zorder=5)

            if has_k15 and s in lcvf_k15:
                xk = lcvf_k15[s][idx_map[xa]] / 1e3
                yk = lcvf_k15[s][idx_map[ya]] / 1e3
                ax.scatter(xk, yk, c=color, marker='P', s=110,
                           edgecolors='black', linewidths=0.5, zorder=5)

        ax.set_xlabel(xlabels[xa], fontsize=9)
        ax.set_ylabel(xlabels[ya], fontsize=9)
        ax.grid(True, linestyle='--', alpha=0.35)
        ax.tick_params(labelsize=8)
        ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f'{v:.1f}'))
        ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f'{v:.1f}'))

    handles, ncol, n_rows = _legend_handles(seasons, has_pf, lcvf_ref, lcvf_k15, cache)

    n_total  = len(df)
    n_pareto = int(df['is_pareto'].sum()) if has_pf else n_total
    subtitle = f'{n_pareto}/{n_total} non-dominated' if has_pf else f'{n_total} points'
    fig.suptitle(f'{title}\n{subtitle}', fontsize=9.5, y=1.03)
    plt.tight_layout()
    # Legend placed below the figure (negative y); bbox_inches='tight' captures it.
    # Avoids any overlap with axis labels, which stay inside the figure area.
    # Row height at fontsize=9 on 4.2" figure ≈ 0.050 fig-units; 0.03 = small visual gap.
    bot_pad = -(0.03 + n_rows * 0.050)   # n_rows=5 → -0.28
    fig.legend(handles=handles, loc='lower center', ncol=ncol,
               fontsize=9, bbox_to_anchor=(0.5, bot_pad), frameon=True)
    return fig


def plot_pareto_3d(df: pd.DataFrame,
                   seasons: list,
                   lcvf_ref: dict,
                   lcvf_k15: dict,
                   title: str,
                   elev: float = 22,
                   azim: float = -55) -> plt.Figure:

    from mpl_toolkits.mplot3d import Axes3D  # noqa: F401
    cache: dict = {}
    has_pf  = 'is_pareto' in df.columns
    has_ref = bool(lcvf_ref)
    has_k15 = bool(lcvf_k15)

    fig3d = plt.figure(figsize=(9, 7))
    ax3d  = fig3d.add_subplot(111, projection='3d')
    ax3d.view_init(elev=elev, azim=azim)

    for s in seasons:
        color, marker = _style(s, cache)
        sub = df[df['season'] == s]

        if has_pf:
            dominated = sub[~sub['is_pareto']]
            pareto    = sub[sub['is_pareto']]
            if not dominated.empty:
                ax3d.scatter(dominated['f1'] / 1e3, dominated['f2'] / 1e3,
                             dominated['f3'] / 1e3,
                             c=color, marker=marker, s=35, alpha=0.30,
                             depthshade=True, zorder=3)
            if not pareto.empty:
                ax3d.scatter(pareto['f1'] / 1e3, pareto['f2'] / 1e3,
                             pareto['f3'] / 1e3,
                             c=color, marker=marker, s=90, alpha=0.90,
                             edgecolors='black', linewidths=0.6,
                             depthshade=True, zorder=4)
        else:
            ax3d.scatter(sub['f1'] / 1e3, sub['f2'] / 1e3, sub['f3'] / 1e3,
                         c=color, marker=marker, s=55, alpha=0.85,
                         depthshade=True, zorder=3)

        if has_ref and s in lcvf_ref:
            f1v, f2v, f3v = (v / 1e3 for v in lcvf_ref[s])
            ax3d.scatter(f1v, f2v, f3v, c=color, marker='*', s=260,
                         edgecolors='black', linewidths=0.5,
                         depthshade=False, zorder=5)
        if has_k15 and s in lcvf_k15:
            f1k, f2k, f3k = (v / 1e3 for v in lcvf_k15[s])
            ax3d.scatter(f1k, f2k, f3k, c=color, marker='P', s=130,
                         edgecolors='black', linewidths=0.5,
                         depthshade=False, zorder=5)

    ax3d.set_xlabel(r'$f_1$ — Peak load ($\times10^3$ kW)',   fontsize=8.5, labelpad=10)
    ax3d.set_ylabel(r'$f_2$ — Load variation ($\times10^3$)', fontsize=8.5, labelpad=10)
    ax3d.set_zlabel(r'$f_3$ — Valley penalty ($\times10^3$)', fontsize=8.5, labelpad=10)
    ax3d.tick_params(labelsize=7)

    handles, ncol, n_rows = _legend_handles(seasons, has_pf, lcvf_ref, lcvf_k15, cache)
    # Reserve bottom margin for legend + f1/f2 axis labels.
    # tight_layout() is skipped for 3D (breaks subplots_adjust); subplots_adjust handles layout.
    bot_margin = 0.06 + n_rows * 0.030   # n_rows=5 → 0.21
    fig3d.subplots_adjust(bottom=bot_margin, top=0.93)
    # Place legend inside the bottom margin (y=0.01 = 1% from figure bottom).
    fig3d.legend(handles=handles, loc='lower center', ncol=ncol,
                 fontsize=8, bbox_to_anchor=(0.5, 0.01), frameon=True)

    n_total  = len(df)
    n_pareto = int(df['is_pareto'].sum()) if has_pf else n_total
    subtitle = f'{n_pareto}/{n_total} non-dominated' if has_pf else f'{n_total} points'
    fig3d.suptitle(f'{title}\n{subtitle}', fontsize=9.5, y=0.99)
    return fig3d


def save_fig(fig: plt.Figure, stem: str, out_dir: str, formats: list) -> None:
    for ext in formats:
        path = os.path.join(out_dir, f'{stem}.{ext}')
        fig.savefig(path, dpi=300, bbox_inches='tight', format=ext)
        print(f'[salvo] {os.path.abspath(path)}')


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog='gen_pareto_fig.py',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        description=__doc__,
    )

    # Entrada (mutuamente exclusiva, um obrigatorio)
    inp = parser.add_mutually_exclusive_group(required=True)
    inp.add_argument(
        '--exp-dir', metavar='DIR',
        help=(
            'Pasta do experimento (nsga3/ ou nsga3_random/). '
            'O script busca automaticamente nsga3_results.csv, '
            'nsga3_random_results.csv ou pastas YYYYMMDD/ com '
            '*_hybrid_stats.csv. A frente de Pareto e determinada '
            'por dominancia sobre todos os pontos encontrados.'
        ),
    )
    inp.add_argument(
        '--data-csv', metavar='PATH',
        help=(
            'CSV pre-construido com colunas season, f1, f2, f3. '
            'Uma linha por ponto. A frente de Pareto e determinada '
            'por dominancia sobre os pontos do CSV.'
        ),
    )

    parser.add_argument(
        '--out-dir', default=None, metavar='DIR',
        help=(
            'Diretorio onde as figuras serao salvas. '
            'Padrao: mesmo diretorio de --exp-dir ou --data-csv.'
        ),
    )
    parser.add_argument(
        '--lcvf-ref-csv', default=None, metavar='PATH',
        help=(
            'CSV de referencia VF-NSGA-III (init lcvf). '
            'Schema: season, f1, f2, f3 -- uma linha por estacao. '
            'Exibe marcadores estrela (*) por estacao.'
        ),
    )
    parser.add_argument(
        '--lcvf-k15-csv', default=None, metavar='PATH',
        help=(
            'CSV de objetivos LCVF K=15 standalone. '
            'Schema: season, f1, f2, f3 -- uma linha por estacao. '
            'Exibe marcadores filled-plus (+) por estacao.'
        ),
    )
    parser.add_argument(
        '--formats', default='png,pdf', metavar='EXT[,EXT...]',
        help=(
            'Formatos de saida separados por virgula. '
            'Opcoes: png, pdf, eps. Padrao: png,pdf. '
            'Nota: eps nao suporta transparencia.'
        ),
    )
    parser.add_argument(
        '--title', default=None, metavar='TEXTO',
        help='Titulo das figuras. Padrao: derivado do caminho de entrada.',
    )
    parser.add_argument(
        '--elev', type=float, default=22.0, metavar='GRAUS',
        help='Elevacao da camera 3D em graus. Padrao: 22.',
    )
    parser.add_argument(
        '--azim', type=float, default=-55.0, metavar='GRAUS',
        help='Azimute da camera 3D em graus. Padrao: -55.',
    )
    parser.add_argument(
        '--no-3d', action='store_true',
        help='Nao gera a figura 3D (apenas 2D).',
    )
    parser.add_argument(
        '--no-pareto', action='store_true',
        help=(
            'Nao aplica filtragem por dominancia. '
            'Mostra todos os pontos com estilo uniforme.'
        ),
    )
    return parser


def main() -> None:
    parser = build_parser()
    args   = parser.parse_args()

    # -- Formatos ---------------------------------------------------------------
    formats = [f.strip().lower() for f in args.formats.split(',') if f.strip()]
    unknown = set(formats) - {'png', 'pdf', 'eps'}
    if unknown:
        parser.error(f'Formato(s) invalido(s): {unknown}. Use: png, pdf, eps')

    # -- Carregamento -----------------------------------------------------------
    if args.exp_dir:
        exp_dir = os.path.abspath(args.exp_dir)
        if not os.path.isdir(exp_dir):
            parser.error(f'--exp-dir nao encontrado: {exp_dir}')
        df = load_from_exp_dir(exp_dir)
        if df.empty:
            parser.error(
                f'Nenhum dado encontrado em {exp_dir}.\n'
                'Esperado: nsga3_results.csv, nsga3_random_results.csv, '
                'ou subpastas YYYYMMDD/ com *_hybrid_stats.csv.'
            )
        out_dir = args.out_dir or exp_dir

    else:  # --data-csv
        data_csv = os.path.abspath(args.data_csv)
        if not os.path.isfile(data_csv):
            parser.error(f'--data-csv nao encontrado: {data_csv}')
        df = pd.read_csv(data_csv)
        for col in ('season', 'f1', 'f2', 'f3'):
            if col not in df.columns:
                parser.error(f'--data-csv nao contem a coluna "{col}".')
        print(f'[fonte] {data_csv}  ({len(df)} linhas)')
        out_dir = args.out_dir or os.path.dirname(data_csv)

    os.makedirs(out_dir, exist_ok=True)

    # -- Filtragem por dominancia -----------------------------------------------
    if not args.no_pareto:
        F = df[['f1', 'f2', 'f3']].values
        df = df.copy()
        df['is_pareto'] = non_dominated_mask(F)
        n_pf = int(df['is_pareto'].sum())
        print(f'Pontos carregados: {len(df)}  |  Frente de Pareto: {n_pf}')
    else:
        print(f'Pontos carregados: {len(df)}  (sem filtragem por dominancia)')

    seasons = list(df['season'].unique())
    print(f'Estacoes: {seasons}')

    lcvf_ref = load_ref_csv(args.lcvf_ref_csv)
    lcvf_k15 = load_ref_csv(args.lcvf_k15_csv)

    title = _build_title(args.title,
                         args.exp_dir if args.exp_dir else None,
                         args.data_csv if args.data_csv else None)
    print(f'Saida: {out_dir}  |  Formatos: {formats}')

    # -- Gera figuras -----------------------------------------------------------
    fig2d = plot_pareto_2d(df, seasons, lcvf_ref, lcvf_k15, title)
    save_fig(fig2d, 'Fig_Pareto_2D', out_dir, formats)
    plt.close(fig2d)

    if not args.no_3d:
        formats_3d = [f for f in formats if f != 'eps']
        fig3d = plot_pareto_3d(df, seasons, lcvf_ref, lcvf_k15, title,
                               elev=args.elev, azim=args.azim)
        save_fig(fig3d, 'Fig_Pareto_3D', out_dir, formats_3d)
        plt.close(fig3d)

    print('Concluido.')


if __name__ == '__main__':
    main()
