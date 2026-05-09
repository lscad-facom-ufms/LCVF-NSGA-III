#!/usr/bin/env python3
"""
gen_figure_pareto3d.py — Gera figuras 3D da frente de Pareto

Le Results/CampoGrande/NSGAIII/pareto3D/p{N}_g{N}/pareto3d_data.csv
(gerado por run_pareto3d.py) e produz as figuras:

  Fig_Pareto_3D_seasonal.{pdf,png}    4 subplots (2x2), um por estacao
  Fig_Pareto_3D_seasonal_pf.{pdf,png} idem, apenas frentes finais (sem nuvem)
  Fig_Pareto_3D_random.{pdf,png}      apenas inicializacao aleatoria
  Fig_Pareto_3D_lcvf.{pdf,png}        apenas LCVF warm-start
  Fig_Pareto_3D_unified.{pdf,png}     todas as 4 estacoes num unico plot 3D
  lcvf_seasons/Fig_Pareto_3D_lcvf_{season}.{pdf,png}  figuras individuais por estacao

Uso (a partir de Codes/D_NSGAIII/):
  python utils/extras/gen_figure_pareto3d.py --pop-size 50 --max-gen 150
  python utils/extras/gen_figure_pareto3d.py --data-csv /path/to/pareto3d_data.csv
  python utils/extras/gen_figure_pareto3d.py --pop-size 50 --max-gen 150 --copy
  python utils/extras/gen_figure_pareto3d.py --pop-size 50 --max-gen 150 --seasonal-only
  python utils/extras/gen_figure_pareto3d.py --pop-size 50 --max-gen 150 --unified-only
  python utils/extras/gen_figure_pareto3d.py --pop-size 50 --max-gen 150 --elev 30 --azim -60
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401
import numpy as np
import pandas as pd

# ── Resolucao de caminhos ─────────────────────────────────────────────────────
_EXTRAS_DIR      = Path(__file__).resolve().parent
CODE_DIR         = _EXTRAS_DIR.parent.parent
REPO_ROOT        = (CODE_DIR / '../../').resolve()

BASE_RESULTS_DIR = REPO_ROOT / 'Results' / 'CampoGrande' / 'NSGAIII' / 'pareto3D'
MDPI_FIG         = REPO_ROOT / 'MDPI' / 'figures'

# ── Constantes visuais ────────────────────────────────────────────────────────
SEASONS = ['winter', 'spring', 'summer', 'autumn']
SEASON_LABELS = {
    'winter': 'Winter (2022-07-07)',
    'spring': 'Spring (2022-10-05)',
    'summer': 'Summer (2023-01-04)',
    'autumn': 'Autumn (2023-04-05)',
}
SEASON_COLORS = {
    'winter': '#1565C0',
    'spring': '#2E7D32',
    'summer': '#C62828',
    'autumn': '#E65100',
}
LCVF_CLOUD_COLOR = '#BF360C'
LCVF_PF_COLOR    = '#0D47A1'
LCVF_REF_COLOR   = '#37474F'

DPI     = 300
FORMATS = ['pdf', 'png']


# ── Helpers ────────────────────────────────────────────────────────────────────

def _load_data(csv_path: Path) -> pd.DataFrame:
    df = pd.read_csv(csv_path)
    df['f2_k'] = df['f2'] / 1e3
    df['f3_k'] = df['f3'] / 1e3
    return df


def _draw_season(ax, df_s: pd.DataFrame, season: str,
                 elev: float, azim: float) -> None:
    r_dom  = df_s[df_s['point_type'] == 'random_dominated']
    r_pf   = df_s[df_s['point_type'] == 'random_pareto_front']
    l_dom  = df_s[df_s['point_type'] == 'lcvf_dominated']
    l_pf   = df_s[df_s['point_type'] == 'lcvf_pareto_front']
    ref    = df_s[df_s['point_type'] == 'lcvf_ref']
    color  = SEASON_COLORS[season]

    handles, labels = [], []

    if len(r_dom) > 0:
        sc = ax.scatter(r_dom['f1'], r_dom['f2_k'], r_dom['f3_k'],
                        c='#9E9E9E', s=8, alpha=0.25, zorder=1,
                        depthshade=True, edgecolors='none')
        handles.append(sc); labels.append(f'Random — candidates (n={len(r_dom)})')

    if len(r_pf) > 0:
        sc = ax.scatter(r_pf['f1'], r_pf['f2_k'], r_pf['f3_k'],
                        c=color, s=55, alpha=0.92, zorder=3,
                        depthshade=True, edgecolors='black', linewidths=0.5)
        handles.append(sc); labels.append(f'Random — Pareto front (n={len(r_pf)})')

    if len(l_dom) > 0:
        sc = ax.scatter(l_dom['f1'], l_dom['f2_k'], l_dom['f3_k'],
                        c=LCVF_CLOUD_COLOR, s=8, alpha=0.25, zorder=2,
                        depthshade=True, edgecolors='none')
        handles.append(sc); labels.append(f'LCVF — candidates (n={len(l_dom)})')

    if len(l_pf) > 0:
        sc = ax.scatter(l_pf['f1'], l_pf['f2_k'], l_pf['f3_k'],
                        c=LCVF_PF_COLOR, s=55, alpha=0.92, zorder=4,
                        depthshade=True, marker='D',
                        edgecolors='black', linewidths=0.5)
        handles.append(sc); labels.append(f'LCVF — Pareto front (n={len(l_pf)})')

    if len(ref) > 0:
        sc = ax.scatter(ref['f1'].iloc[0], ref['f2_k'].iloc[0], ref['f3_k'].iloc[0],
                        c=LCVF_REF_COLOR, s=120, marker='*', zorder=5,
                        depthshade=False, edgecolors='white', linewidths=0.8)
        handles.append(sc); labels.append('LCVF ref (hr=0.95)')

    ax.set_xlabel('$f_1$ (kW)', fontsize=7.5, labelpad=4)
    ax.set_ylabel('$f_2\\ (\\times10^3)$', fontsize=7.5, labelpad=4)
    ax.set_zlabel('$f_3\\ (\\times10^3)$', fontsize=7.5, labelpad=4)
    ax.tick_params(axis='both', labelsize=6)
    ax.view_init(elev=elev, azim=azim)
    ax.grid(True, alpha=0.3)
    ax.legend(handles, labels, loc='upper right', fontsize=6,
              framealpha=0.85, edgecolor='#BDBDBD', bbox_to_anchor=(1.02, 1.02))


# ── Figura seasonal (2x2) ─────────────────────────────────────────────────────

def gen_seasonal(df: pd.DataFrame, out_dir: Path,
                 elev: float = 22, azim: float = -55) -> dict[str, Path]:
    fig = plt.figure(figsize=(14, 11))
    for i, season in enumerate(SEASONS, start=1):
        ax = fig.add_subplot(2, 2, i, projection='3d')
        _draw_season(ax, df[df['season'] == season], season, elev, azim)
        ax.set_title(SEASON_LABELS[season], fontsize=9, fontweight='bold', pad=8)
    fig.suptitle(
        'Pareto Front — Random init vs. LCVF warm-start\n'
        'Scenario S6, Campo Grande, Brazil',
        fontsize=10, fontweight='bold', y=1.00,
    )
    fig.tight_layout(rect=[0, 0, 1, 0.97])
    paths = {}
    for fmt in FORMATS:
        p = out_dir / f'Fig_Pareto_3D_seasonal.{fmt}'
        fig.savefig(p, dpi=DPI, bbox_inches='tight', format=fmt)
        paths[fmt] = p
        print(f'  [salvo] {p.name}')
    plt.close(fig)
    return paths


# ── Figuras separadas: random-only e lcvf-only ────────────────────────────────

def _draw_season_random(ax, df_s: pd.DataFrame, season: str,
                        elev: float, azim: float) -> None:
    dom   = df_s[df_s['point_type'] == 'random_dominated']
    pf    = df_s[df_s['point_type'] == 'random_pareto_front']
    color = SEASON_COLORS[season]
    handles, labels = [], []

    if len(dom) > 0:
        sc = ax.scatter(dom['f1'], dom['f2_k'], dom['f3_k'],
                        c='#9E9E9E', s=8, alpha=0.25, zorder=1,
                        depthshade=True, edgecolors='none')
        handles.append(sc); labels.append(f'Candidates (n={len(dom)})')

    if len(pf) > 0:
        sc = ax.scatter(pf['f1'], pf['f2_k'], pf['f3_k'],
                        c=color, s=55, alpha=0.92, zorder=2,
                        depthshade=True, edgecolors='black', linewidths=0.5)
        handles.append(sc); labels.append(f'Pareto front (n={len(pf)})')

    ax.set_xlabel('$f_1$ (kW)', fontsize=7.5, labelpad=4)
    ax.set_ylabel('$f_2\\ (\\times10^3)$', fontsize=7.5, labelpad=4)
    ax.set_zlabel('$f_3\\ (\\times10^3)$', fontsize=7.5, labelpad=4)
    ax.tick_params(axis='both', labelsize=6)
    ax.view_init(elev=elev, azim=azim)
    ax.grid(True, alpha=0.3)
    ax.legend(handles, labels, loc='upper right', fontsize=6,
              framealpha=0.85, edgecolor='#BDBDBD', bbox_to_anchor=(1.02, 1.02))


def _draw_season_lcvf(ax, df_s: pd.DataFrame, season: str,
                      elev: float, azim: float,
                      label_fs: float = 7.5, tick_fs: float = 6,
                      legend_fs: float = 9):
    dom   = df_s[df_s['point_type'] == 'lcvf_dominated']
    pf    = df_s[df_s['point_type'] == 'lcvf_pareto_front']
    handles, labels = [], []

    if len(dom) > 0:
        sc = ax.scatter(dom['f1'], dom['f2_k'], dom['f3_k'],
                        c=LCVF_CLOUD_COLOR, s=8, alpha=0.25, zorder=1,
                        depthshade=True, edgecolors='none')
        handles.append(sc); labels.append(f'Candidates (n={len(dom)})')

    if len(pf) > 0:
        for _, row in pf.iterrows():
            ax.plot([row['f1']], [row['f2_k']], [row['f3_k']],
                    marker='D', color=LCVF_PF_COLOR, markersize=7,
                    markeredgecolor='white', markeredgewidth=0.8,
                    linestyle='none', zorder=100)
        dummy = ax.scatter([], [], [], c=LCVF_PF_COLOR, s=40, marker='D',
                           edgecolors='white', linewidths=0.8,
                           depthshade=False, alpha=1.0)
        handles.append(dummy); labels.append(f'Pareto front (n={len(pf)})')

    ax.set_xlabel('$f_1$ (kW)', fontsize=label_fs, labelpad=4)
    ax.set_ylabel('$f_2\\ (\\times10^3)$', fontsize=label_fs, labelpad=4)
    ax.set_zlabel('$f_3\\ (\\times10^3)$', fontsize=label_fs, labelpad=4)
    ax.tick_params(axis='both', labelsize=tick_fs)
    ax.view_init(elev=elev, azim=azim)
    ax.grid(True, alpha=0.3)
    ax.legend(handles, labels, loc='upper right', fontsize=legend_fs,
              framealpha=0.85, edgecolor='#BDBDBD', bbox_to_anchor=(1.02, 1.02))
    return handles, labels


def gen_seasonal_random(df: pd.DataFrame, out_dir: Path,
                        elev: float = 22, azim: float = -55) -> dict[str, Path]:
    fig = plt.figure(figsize=(13, 10))
    for i, season in enumerate(SEASONS, start=1):
        ax = fig.add_subplot(2, 2, i, projection='3d')
        _draw_season_random(ax, df[df['season'] == season], season, elev, azim)
        ax.set_title(SEASON_LABELS[season], fontsize=9, fontweight='bold', pad=8)
    fig.suptitle('Pareto Front — Random init (VF-NSGA-III)\nScenario S6, Campo Grande, Brazil',
                 fontsize=10, fontweight='bold', y=1.00)
    fig.tight_layout(rect=[0, 0, 1, 0.97])
    paths = {}
    for fmt in FORMATS:
        p = out_dir / f'Fig_Pareto_3D_random.{fmt}'
        fig.savefig(p, dpi=DPI, bbox_inches='tight', format=fmt)
        paths[fmt] = p
        print(f'  [salvo] {p.name}')
    plt.close(fig)
    return paths


def gen_seasonal_lcvf(df: pd.DataFrame, out_dir: Path,
                      elev: float = 22, azim: float = -55) -> dict[str, Path]:
    fig = plt.figure(figsize=(13, 10))
    for i, season in enumerate(SEASONS, start=1):
        ax = fig.add_subplot(2, 2, i, projection='3d')
        _draw_season_lcvf(ax, df[df['season'] == season], season, elev, azim)
        ax.set_title(SEASON_LABELS[season], fontsize=9, fontweight='bold', pad=8)
    fig.suptitle('Pareto Front — LCVF warm-start (VF-NSGA-III)\nScenario S6, Campo Grande, Brazil',
                 fontsize=10, fontweight='bold', y=1.00)
    fig.tight_layout(rect=[0, 0, 1, 0.97])
    paths = {}
    for fmt in FORMATS:
        p = out_dir / f'Fig_Pareto_3D_lcvf.{fmt}'
        fig.savefig(p, dpi=DPI, bbox_inches='tight', format=fmt)
        paths[fmt] = p
        print(f'  [salvo] {p.name}')
    plt.close(fig)
    return paths


def gen_lcvf_per_season(df: pd.DataFrame, out_dir: Path,
                        elev: float = 22, azim: float = -55) -> list[Path]:
    season_dir = out_dir / 'lcvf_seasons'
    season_dir.mkdir(parents=True, exist_ok=True)
    all_paths: list[Path] = []
    for season in SEASONS:
        fig = plt.figure(figsize=(8, 7))
        ax  = fig.add_subplot(111, projection='3d')
        handles, labels = _draw_season_lcvf(
            ax, df[df['season'] == season], season,
            elev, azim, label_fs=10, tick_fs=8, legend_fs=10)
        ax.get_legend().remove()
        fig.legend(handles, labels,
                   loc='lower center', ncols=2,
                   fontsize=10, framealpha=0.85, edgecolor='#BDBDBD',
                   bbox_to_anchor=(0.5, 0.03))
        ax.set_title(SEASON_LABELS[season], fontsize=11, fontweight='bold', y=0.98)
        fig.tight_layout(rect=[0, 0.06, 1, 1])
        for fmt in FORMATS:
            p = season_dir / f'Fig_Pareto_3D_lcvf_{season}.{fmt}'
            fig.savefig(p, dpi=DPI, bbox_inches='tight', pad_inches=0, format=fmt)
            all_paths.append(p)
            print(f'  [salvo] {p.name}')
        plt.close(fig)
    return all_paths


# ── Figura seasonal — apenas frentes de Pareto finais ─────────────────────────

def _draw_season_pf(ax, df_s: pd.DataFrame, season: str,
                    elev: float, azim: float) -> None:
    r_pf  = df_s[df_s['point_type'] == 'random_final_pf']
    l_pf  = df_s[df_s['point_type'] == 'lcvf_final_pf']
    ref   = df_s[df_s['point_type'] == 'lcvf_ref']
    color = SEASON_COLORS[season]

    handles, labels = [], []

    if len(r_pf) > 0:
        sc = ax.scatter(r_pf['f1'], r_pf['f2_k'], r_pf['f3_k'],
                        c=color, s=55, alpha=0.92, zorder=2,
                        depthshade=True, edgecolors='black', linewidths=0.5)
        handles.append(sc); labels.append(f'Random — Pareto front (n={len(r_pf)})')

    if len(l_pf) > 0:
        sc = ax.scatter(l_pf['f1'], l_pf['f2_k'], l_pf['f3_k'],
                        c=LCVF_PF_COLOR, s=55, alpha=0.92, zorder=3,
                        depthshade=True, marker='D',
                        edgecolors='black', linewidths=0.5)
        handles.append(sc); labels.append(f'LCVF — Pareto front (n={len(l_pf)})')

    if len(ref) > 0:
        sc = ax.scatter(ref['f1'].iloc[0], ref['f2_k'].iloc[0], ref['f3_k'].iloc[0],
                        c=LCVF_REF_COLOR, s=120, marker='*', zorder=4,
                        depthshade=False, edgecolors='white', linewidths=0.8)
        handles.append(sc); labels.append('LCVF ref (hr=0.95)')

    ax.set_xlabel('$f_1$ (kW)', fontsize=7.5, labelpad=4)
    ax.set_ylabel('$f_2\\ (\\times10^3)$', fontsize=7.5, labelpad=4)
    ax.set_zlabel('$f_3\\ (\\times10^3)$', fontsize=7.5, labelpad=4)
    ax.tick_params(axis='both', labelsize=6)
    ax.view_init(elev=elev, azim=azim)
    ax.grid(True, alpha=0.3)
    ax.legend(handles, labels, loc='upper right', fontsize=6,
              framealpha=0.85, edgecolor='#BDBDBD', bbox_to_anchor=(1.02, 1.02))


def gen_seasonal_pf(df: pd.DataFrame, out_dir: Path,
                    elev: float = 22, azim: float = -55) -> dict[str, Path]:
    has_random = 'random_final_pf' in df['point_type'].values
    has_lcvf   = 'lcvf_final_pf'   in df['point_type'].values
    if not has_random and not has_lcvf:
        print('  [aviso] Nenhum dado *_final_pf encontrado -- pulando fig PF-only.')
        return {}

    fig = plt.figure(figsize=(14, 11))
    for i, season in enumerate(SEASONS, start=1):
        ax = fig.add_subplot(2, 2, i, projection='3d')
        _draw_season_pf(ax, df[df['season'] == season], season, elev, azim)
        ax.set_title(SEASON_LABELS[season], fontsize=9, fontweight='bold', pad=8)
    fig.suptitle(
        'Pareto Front (final generation) — Random init vs. LCVF warm-start\n'
        'Scenario S6, Campo Grande, Brazil',
        fontsize=10, fontweight='bold', y=1.00,
    )
    fig.tight_layout(rect=[0, 0, 1, 0.97])
    paths = {}
    for fmt in FORMATS:
        p = out_dir / f'Fig_Pareto_3D_seasonal_pf.{fmt}'
        fig.savefig(p, dpi=DPI, bbox_inches='tight', format=fmt)
        paths[fmt] = p
        print(f'  [salvo] {p.name}')
    plt.close(fig)
    return paths


# ── Figura unificada ──────────────────────────────────────────────────────────

def gen_unified(df: pd.DataFrame, out_dir: Path,
                elev: float = 22, azim: float = -55) -> dict[str, Path]:
    fig = plt.figure(figsize=(11, 9))
    ax  = fig.add_subplot(111, projection='3d')
    handles, labels = [], []

    r_dom_all = df[df['point_type'] == 'random_dominated']
    if len(r_dom_all) > 0:
        sc = ax.scatter(r_dom_all['f1'], r_dom_all['f2_k'], r_dom_all['f3_k'],
                        c='#BDBDBD', s=6, alpha=0.20, zorder=1,
                        depthshade=True, edgecolors='none')
        handles.append(sc); labels.append(f'Random — candidates (n={len(r_dom_all)})')

    for season in SEASONS:
        df_s = df[(df['season'] == season) & (df['point_type'] == 'random_pareto_front')]
        if len(df_s) == 0:
            continue
        sc = ax.scatter(df_s['f1'], df_s['f2_k'], df_s['f3_k'],
                        c=SEASON_COLORS[season], s=35, alpha=0.85, zorder=3,
                        depthshade=True, edgecolors='black', linewidths=0.4)
        handles.append(sc); labels.append(f'{season.capitalize()} — Random PF (n={len(df_s)})')

    l_dom_all = df[df['point_type'] == 'lcvf_dominated']
    if len(l_dom_all) > 0:
        sc = ax.scatter(l_dom_all['f1'], l_dom_all['f2_k'], l_dom_all['f3_k'],
                        c=LCVF_CLOUD_COLOR, s=6, alpha=0.20, zorder=2,
                        depthshade=True, edgecolors='none')
        handles.append(sc); labels.append(f'LCVF — candidates (n={len(l_dom_all)})')

    for season in SEASONS:
        df_s = df[(df['season'] == season) & (df['point_type'] == 'lcvf_pareto_front')]
        if len(df_s) == 0:
            continue
        sc = ax.scatter(df_s['f1'], df_s['f2_k'], df_s['f3_k'],
                        c=LCVF_PF_COLOR, s=40, alpha=0.90, zorder=4,
                        depthshade=True, marker='D',
                        edgecolors='black', linewidths=0.4)
        handles.append(sc); labels.append(f'{season.capitalize()} — LCVF PF (n={len(df_s)})')

    for season in SEASONS:
        ref = df[(df['season'] == season) & (df['point_type'] == 'lcvf_ref')]
        if len(ref) == 0:
            continue
        sc = ax.scatter(ref['f1'].iloc[0], ref['f2_k'].iloc[0], ref['f3_k'].iloc[0],
                        c=LCVF_REF_COLOR, s=120, marker='*', zorder=5,
                        depthshade=False, edgecolors='white', linewidths=0.8)
        handles.append(sc); labels.append(f'{season.capitalize()} — LCVF ref (hr=0.95)')

    ax.set_xlabel('$f_1$ (kW)', fontsize=9, labelpad=6)
    ax.set_ylabel('$f_2\\ (\\times10^3)$', fontsize=9, labelpad=6)
    ax.set_zlabel('$f_3\\ (\\times10^3)$', fontsize=9, labelpad=6)
    ax.view_init(elev=elev, azim=azim)
    ax.grid(True, alpha=0.3)
    ax.legend(handles, labels, loc='upper left', fontsize=7,
              framealpha=0.85, edgecolor='#BDBDBD', bbox_to_anchor=(-0.02, 1.02))
    fig.suptitle(
        'Pareto Front — Random init vs. LCVF warm-start\n'
        'Scenario S6, Campo Grande, Brazil — All Seasons',
        fontsize=10, fontweight='bold',
    )
    fig.tight_layout()
    paths = {}
    for fmt in FORMATS:
        p = out_dir / f'Fig_Pareto_3D_unified.{fmt}'
        fig.savefig(p, dpi=DPI, bbox_inches='tight', format=fmt)
        paths[fmt] = p
        print(f'  [salvo] {p.name}')
    plt.close(fig)
    return paths


# ── Main ───────────────────────────────────────────────────────────────────────

def main(data_csv: Path | None = None,
         pop_size: int | None = None,
         max_gen: int | None = None,
         copy: bool = False,
         seasonal_only: bool = False,
         unified_only: bool = False,
         elev: float = 22.0,
         azim: float = -55.0) -> None:

    # Resolve o CSV de entrada
    if data_csv is None:
        if pop_size is not None and max_gen is not None:
            data_csv = BASE_RESULTS_DIR / f'p{pop_size}_g{max_gen}' / 'pareto3d_data.csv'
        else:
            data_csv = BASE_RESULTS_DIR / 'pareto3d_data.csv'

    if not data_csv.exists():
        print(f'ERRO: {data_csv} nao encontrado.')
        print('Execute primeiro:  python analysis.py --analysis pareto3D '
              f'--pop-size {pop_size or 50} --max-gen {max_gen or 150}')
        sys.exit(1)

    results_dir = data_csv.parent
    results_dir.mkdir(parents=True, exist_ok=True)

    df = _load_data(data_csv)
    print(f'Dados carregados: {len(df)} pontos')
    for pt in sorted(df['point_type'].unique()):
        cnt = len(df[df['point_type'] == pt])
        print(f'  {pt:25s}: {cnt} pontos')
    print(f'  elev={elev}, azim={azim}\n')

    all_paths: list[Path] = []

    if not unified_only:
        print('Gerando Fig_Pareto_3D_seasonal (historico completo, random+lcvf)...')
        all_paths.extend(gen_seasonal(df, results_dir, elev, azim).values())

        print('\nGerando Fig_Pareto_3D_random (apenas inicializacao aleatoria)...')
        all_paths.extend(gen_seasonal_random(df, results_dir, elev, azim).values())

        print('\nGerando Fig_Pareto_3D_lcvf (apenas LCVF warm-start)...')
        all_paths.extend(gen_seasonal_lcvf(df, results_dir, elev, azim).values())

        print('\nGerando figuras LCVF individuais por estacao...')
        all_paths.extend(gen_lcvf_per_season(df, results_dir, elev, azim))

        print('\nGerando Fig_Pareto_3D_seasonal_pf (apenas frentes finais)...')
        all_paths.extend(gen_seasonal_pf(df, results_dir, elev, azim).values())

    if not seasonal_only:
        print('\nGerando Fig_Pareto_3D_unified (todas estacoes)...')
        all_paths.extend(gen_unified(df, results_dir, elev, azim).values())

    if copy:
        if MDPI_FIG.exists():
            print(f'\nCopiando para {MDPI_FIG}...')
            for p in all_paths:
                dest = MDPI_FIG / p.name
                shutil.copy2(p, dest)
                print(f'  [copiado] {dest.name}')
        else:
            print(f'\n[AVISO] {MDPI_FIG} nao encontrado -- figuras nao copiadas.')
    else:
        print('\n[info] Copia para MDPI desabilitada. Use --copy para copiar.')

    print('\nFiguras geradas com sucesso.')
    for p in all_paths:
        print(f'  {p}')


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description='Gera figuras 3D da frente de Pareto')
    parser.add_argument('--pop-size', type=int, default=None)
    parser.add_argument('--max-gen',  type=int, default=None)
    parser.add_argument('--data-csv', type=Path, default=None)
    parser.add_argument('--copy', action='store_true')
    parser.add_argument('--seasonal-only', action='store_true')
    parser.add_argument('--unified-only',  action='store_true')
    parser.add_argument('--elev', type=float, default=22.0)
    parser.add_argument('--azim', type=float, default=-55.0)
    a = parser.parse_args()
    main(data_csv=a.data_csv, pop_size=a.pop_size, max_gen=a.max_gen,
         copy=a.copy, seasonal_only=a.seasonal_only, unified_only=a.unified_only,
         elev=a.elev, azim=a.azim)
