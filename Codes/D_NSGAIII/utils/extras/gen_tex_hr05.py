#!/usr/bin/env python3
r"""
gen_tex_hr05.py — Gera MDPI/00-all-text-v2.tex com resultados hr=0.5.

Lê os CSVs de resultados e aplica tracked changes (\textcolor{red}{antigo}
\textcolor{teal}{novo}) nas tabelas e parágrafos do paper:

  tab:comparison-pc    — campanha principal (4 estações, LCVF init)
  tab:ablation-init    — ablação (LCVF vs random init)
  tab:generalization   — generalização 32 dias (LCVF init)
  tab:generalization-init — generalização 32 dias (LCVF vs random)
  Texto inline         — parágrafos de resultados quantitativos

Fontes de dados (todas em Results/CampoGrande/NSGAIII/):
  main_campaign/main_campaign_results.csv        — gerado por: analysis.py --analysis main_campaign
  ablation_random/ablation_random_results.csv    — gerado por: analysis.py --analysis ablation
  calibration/calibration_results.csv            — gerado por: analysis.py --analysis table2
  generalization/generalization_merged.csv       — gerado por: main.py --mode batch
  generalization/generalization_season_summary.csv

Uso (a partir de Codes/D_NSGAIII/):
  python utils/extras/gen_tex_hr05.py
  python utils/extras/gen_tex_hr05.py --dry-run

Saída: MDPI/00-all-text-v2.tex
"""
from __future__ import annotations

import sys
import re
import numpy as np
import pandas as pd
from pathlib import Path

# ── Resolução de caminhos ─────────────────────────────────────────────────────
_EXTRAS_DIR      = Path(__file__).resolve().parent          # D_NSGAIII/utils/extras/
CODE_DIR         = _EXTRAS_DIR.parent.parent                # D_NSGAIII/
REPO_ROOT        = (CODE_DIR / '../../').resolve()          # power-charging-ves/

BASE_RESULTS_DIR = REPO_ROOT / 'Results' / 'CampoGrande' / 'NSGAIII'
MDPI_DIR         = REPO_ROOT / 'MDPI'
SRC_TEX          = MDPI_DIR / '00-all-text.tex'
DEST_TEX         = MDPI_DIR / '00-all-text-v2.tex'

# ── Baselines LCVF (K=15, campanha original hr=0.95) ─────────────────────────
LCVF_BASELINE = {
    'winter': 101_064.70,
    'spring': 138_158.55,
    'summer': 100_968.01,
    'autumn': 127_196.22,
}

SEASON_DATE = {
    'winter': '2022-07-07',
    'spring': '2022-10-05',
    'summer': '2023-01-04',
    'autumn': '2023-04-05',
}


# ── Formatação ────────────────────────────────────────────────────────────────

def f1_tex(v: float) -> str:
    """100437.93 → 100\\,437.93"""
    parts = f'{v:,.2f}'.split(',')
    return '\\,'.join(parts)


def f23_tex(v: float) -> str:
    return f'{v / 1e3:.2f}'


def track(old: str, new: str) -> str:
    if old.strip() == new.strip():
        return new
    return f'\\textcolor{{red}}{{{old}}}\\textcolor{{teal}}{{{new}}}'


# ── Carrega resultados ────────────────────────────────────────────────────────

def load_results() -> dict:
    d = {}

    def try_load(key: str, rel_path: str) -> None:
        p = BASE_RESULTS_DIR / rel_path
        if p.exists():
            d[key] = pd.read_csv(p)
            print(f"  [OK] {key}")
        else:
            print(f"  [AUSENTE] {key} — {p.relative_to(REPO_ROOT)}")

    try_load('main_campaign',   'main_campaign/main_campaign_results.csv')
    try_load('ablation_random', 'ablation_random/ablation_random_results.csv')
    try_load('calibration',     'calibration/calibration_results.csv')
    try_load('gen_merged',      'generalization/generalization_merged.csv')
    try_load('gen_summary',     'generalization/generalization_season_summary.csv')
    return d


# ── Motor de substituição ─────────────────────────────────────────────────────

def replace_exact(tex: str, old_line: str, new_line: str) -> str:
    if old_line not in tex:
        print(f"  [AVISO] Padrão não encontrado:\n    {old_line[:120]!r}")
        return tex
    return tex.replace(old_line, new_line, 1)


# ── tab:comparison-pc ─────────────────────────────────────────────────────────

PC_ROWS_ORIG = {
    'winter': (
        '2022-07-07 (winter) & 101\\,064.70 & — & — & 100\\,437.93 & 260.40 & 47.77\n'
        '  & 0.62 \\\\'
    ),
    'spring': (
        '2022-10-05 (spring) & 138\\,158.55 & — & — & 137\\,028.72 & 370.40 & 111.79\n'
        '  & 0.82 \\\\'
    ),
    'summer': (
        '2023-01-04 (summer) & 100\\,968.01 & — & — & 100\\,376.81 & 220.97 & 53.39\n'
        '  & 0.59 \\\\'
    ),
    'autumn': (
        '2023-04-05 (autumn) & 127\\,196.22 & — & — & 126\\,154.98 & 309.86 & 96.45\n'
        '  & 0.82 \\\\'
    ),
}

PC_AVG_ORIG = (
    '\\textbf{Average} & 116\\,846.87 & — & — & 115\\,999.61 & 290.41 & 77.35\n'
    '  & \\textbf{0.71} \\\\'
)


def update_comparison_pc(tex: str, mc: pd.DataFrame) -> tuple[str, dict]:
    mc = mc.set_index('season')
    seasons = ['winter', 'spring', 'summer', 'autumn']
    f1s, f2s, f3s, deltas = [], [], [], []
    stats = {}

    for s in seasons:
        if s not in mc.index:
            continue
        r     = mc.loc[s]
        lcvf  = LCVF_BASELINE[s]
        nf1   = r['best_f1']; nf2 = r['best_f2']; nf3 = r['best_f3']
        delta = (lcvf - nf1) / lcvf * 100
        f1s.append(nf1); f2s.append(nf2); f3s.append(nf3); deltas.append(delta)
        stats[s] = {'f1': nf1, 'f2': nf2, 'f3': nf3, 'delta': delta}

        orig = PC_ROWS_ORIG[s]
        new  = (
            f'{SEASON_DATE[s]} ({s}) & {f1_tex(lcvf)} & --- & --- & '
            f'{track(orig.split("& ")[4].strip(), f1_tex(nf1))} & '
            f'{track(orig.split("& ")[5].strip(), f23_tex(nf2))} & '
            f'{track(orig.split("& ")[6].strip().split(chr(10))[0], f23_tex(nf3))}\n'
            f'  & {track(orig.split("& ")[7].strip().replace(chr(92)+chr(92), "").strip(), f"{delta:.2f}")} \\\\'
        )
        tex = replace_exact(tex, orig, new)

    if f1s:
        avg_f1 = np.mean(f1s); avg_d = np.mean(deltas)
        new_avg = (
            f'\\textbf{{Average}} & 116\\,846.87 & --- & --- & '
            f'{track("115\\,999.61", f1_tex(avg_f1))} & '
            f'{track("290.41", f23_tex(np.mean(f2s)))} & '
            f'{track("77.35", f23_tex(np.mean(f3s)))}\n'
            f'  & \\textbf{{{track("0.71", f"{avg_d:.2f}")}}} \\\\'
        )
        tex = replace_exact(tex, PC_AVG_ORIG, new_avg)
        stats['_overall'] = {
            'delta_mean': avg_d,
            'delta_min':  min(deltas),
            'delta_max':  max(deltas),
        }

    return tex, stats


# ── tab:ablation-init ─────────────────────────────────────────────────────────

ABL_ROWS_ORIG = {
    'winter': (
        '2022-07-07 (winter) & 101\\,064.70 & 100\\,437.93 & 103\\,380.31 & $+$0.62\n'
        '  & $-$2.29 \\\\'
    ),
    'spring': (
        '2022-10-05 (spring) & 138\\,158.55 & 137\\,028.72 & 143\\,418.24 & $+$0.82\n'
        '  & $-$3.81 \\\\'
    ),
    'summer': (
        '2023-01-04 (summer) & 100\\,968.01 & 100\\,376.81 & 103\\,748.44 & $+$0.59\n'
        '  & $-$2.75 \\\\'
    ),
    'autumn': (
        '2023-04-05 (autumn) & 127\\,196.22 & 126\\,154.98 & 131\\,875.50 & $+$0.82\n'
        '  & $-$3.68 \\\\'
    ),
}

ABL_AVG_ORIG = (
    '\\textbf{Average} & 116\\,846.87 & 115\\,999.61 & 120\\,605.62 &\n'
    '  $\\boldsymbol{+0.71}$ & $\\boldsymbol{-3.13}$ \\\\'
)


def update_ablation(tex: str, mc: pd.DataFrame, ar: pd.DataFrame,
                    pc_stats: dict) -> str:
    mc = mc.set_index('season'); ar = ar.set_index('season')
    seasons = ['winter', 'spring', 'summer', 'autumn']
    dl_list, dr_list, lcvf_f1s, rnd_f1s = [], [], [], []

    for s in seasons:
        if s not in mc.index or s not in ar.index:
            continue
        lcvf_k15 = LCVF_BASELINE[s]
        nf1  = mc.loc[s, 'best_f1']
        rf1  = ar.loc[s, 'best_f1']
        dl   = (lcvf_k15 - nf1) / lcvf_k15 * 100
        dr   = (lcvf_k15 - rf1) / lcvf_k15 * 100
        dl_list.append(dl); dr_list.append(dr)
        lcvf_f1s.append(nf1); rnd_f1s.append(rf1)

        orig_parts = ABL_ROWS_ORIG[s].split('& ')
        orig_lcvf  = orig_parts[2].strip()
        orig_rnd   = orig_parts[3].strip()
        orig_dl    = orig_parts[4].strip()
        orig_dr    = orig_parts[5].replace('\\\\', '').replace('\n', '').strip()

        sl = '+' if dl >= 0 else ''; sr = '+' if dr >= 0 else ''
        new_dl = f'${sl}{dl:.2f}$'
        new_dr = f'${sr}{dr:.2f}$'
        new_row = (
            f'{SEASON_DATE[s]} ({s}) & {f1_tex(lcvf_k15)} & '
            f'{track(orig_lcvf, f1_tex(nf1))} & '
            f'{track(orig_rnd, f1_tex(rf1))} & '
            f'{track(orig_dl, new_dl)} &\n'
            f'  {track(orig_dr, new_dr)} \\\\'
        )
        tex = replace_exact(tex, ABL_ROWS_ORIG[s], new_row)

    if dl_list:
        avg_dl = np.mean(dl_list); avg_dr = np.mean(dr_list)
        avg_lf1 = np.mean(lcvf_f1s); avg_rf1 = np.mean(rnd_f1s)
        sl = '+' if avg_dl >= 0 else ''; sr = '+' if avg_dr >= 0 else ''
        new_avg = (
            f'\\textbf{{Average}} & 116\\,846.87 & '
            f'{track("115\\,999.61", f1_tex(avg_lf1))} & '
            f'{track("120\\,605.62", f1_tex(avg_rf1))} &\n'
            f'  $\\boldsymbol{{{track("+0.71", f"{sl}{avg_dl:.2f}")}}}$ & '
            f'$\\boldsymbol{{{track("-3.13", f"{sr}{avg_dr:.2f}")}}}$ \\\\'
        )
        tex = replace_exact(tex, ABL_AVG_ORIG, new_avg)

    return tex


# ── Texto inline — Peak-Load Reduction ───────────────────────────────────────

def update_inline_pc(tex: str, pc_stats: dict) -> str:
    if '_overall' not in pc_stats:
        return tex
    s = pc_stats['_overall']
    old = ('$\\Delta P_c(s)$ ranges from $0.59\\%$ to $0.82\\%$, with '
           '$\\overline{\\Delta P_c} \\approx 0.71\\%$')
    new = (
        '$\\Delta P_c(s)$ ranges from '
        f'\\textcolor{{red}}{{$0.59\\%$ to $0.82\\%$}}'
        f'\\textcolor{{teal}}{{${s["delta_min"]:.2f}\\%$ to ${s["delta_max"]:.2f}\\%$}}'
        ', with $\\overline{\\Delta P_c} \\approx '
        f'\\textcolor{{red}}{{0.71}}\\textcolor{{teal}}{{{s["delta_mean"]:.2f}}}\\%$'
    )
    return replace_exact(tex, old, new)


# ── Texto inline — Ablation ───────────────────────────────────────────────────

def update_inline_ablation(tex: str, mc: pd.DataFrame, ar: pd.DataFrame) -> str:
    mc = mc.set_index('season'); ar = ar.set_index('season')
    seasons = ['winter', 'spring', 'summer', 'autumn']
    dl_list, dr_list = [], []
    for s in seasons:
        if s not in mc.index or s not in ar.index:
            continue
        lcvf_k15 = LCVF_BASELINE[s]
        dl = (lcvf_k15 - mc.loc[s, 'best_f1']) / lcvf_k15 * 100
        dr = (lcvf_k15 - ar.loc[s, 'best_f1']) / lcvf_k15 * 100
        dl_list.append(dl); dr_list.append(dr)

    if not dl_list:
        return tex

    old = ('LCVF-initialized runs consistently improve upon the LCVF baseline '
           '($\\Delta_{\\mathrm{lcvf}} = 0.59\\%$--$0.82\\%$), whereas '
           'random-initialized runs degrade it in all four instances '
           '($\\Delta_{\\mathrm{rnd}} = -2.29\\%$ to $-3.81\\%$)')
    new = (
        'LCVF-initialized runs consistently improve upon the LCVF baseline '
        f'($\\Delta_{{\\mathrm{{lcvf}}}} = '
        f'\\textcolor{{red}}{{0.59\\%\\,--\\,0.82\\%}}'
        f'\\textcolor{{teal}}{{{min(dl_list):.2f}\\%\\,--\\,{max(dl_list):.2f}\\%}}$), whereas '
        'random-initialized runs '
        f'$\\Delta_{{\\mathrm{{rnd}}}} = '
        f'\\textcolor{{red}}{{-2.29\\%\\ \\text{{to}}\\ -3.81\\%}}'
        f'\\textcolor{{teal}}{{{min(dr_list):.2f}\\%\\ \\text{{to}}\\ {max(dr_list):.2f}\\%}}$'
    )
    return replace_exact(tex, old, new)


# ── Texto inline — Generalization ─────────────────────────────────────────────

def update_inline_gen(tex: str, gen: pd.DataFrame, gsum: pd.DataFrame) -> str:
    dl_mean = gen['delta_lcvf_pct'].mean()
    dl_std  = gen['delta_lcvf_pct'].std()
    dl_min  = gen['delta_lcvf_pct'].min()
    dl_max  = gen['delta_lcvf_pct'].max()
    du_mean = gen['delta_unc_pct'].mean()
    du_std  = gen['delta_unc_pct'].std()
    du_min  = gen['delta_unc_pct'].min()
    du_max  = gen['delta_unc_pct'].max()
    nr_mean = gen['delta_n3_vs_rnd_pct'].mean()
    nr_std  = gen['delta_n3_vs_rnd_pct'].std()
    nr_min  = gen['delta_n3_vs_rnd_pct'].min()
    nr_max  = gen['delta_n3_vs_rnd_pct'].max()

    old1 = ('a mean peak-load reduction of $0.91\\%$ (std $0.26\\%$, range '
            '$0.41\\%$--$1.49\\%$) relative to LCVF, and $3.89\\%$ (std $1.08\\%$, '
            'range $2.46\\%$--$7.93\\%$) relative to uncoordinated charging.')
    new1 = (
        f'a mean peak-load reduction of '
        f'\\textcolor{{red}}{{$0.91\\%$}}\\textcolor{{teal}}{{${dl_mean:.2f}\\%$}} '
        f'(std \\textcolor{{red}}{{$0.26\\%$}}\\textcolor{{teal}}{{${dl_std:.2f}\\%$}}, '
        f'range \\textcolor{{red}}{{$0.41\\%$--$1.49\\%$}}'
        f'\\textcolor{{teal}}{{${dl_min:.2f}\\%$--${dl_max:.2f}\\%$}}) '
        f'relative to LCVF, and '
        f'\\textcolor{{red}}{{$3.89\\%$}}\\textcolor{{teal}}{{${du_mean:.2f}\\%$}} '
        f'(std \\textcolor{{red}}{{$1.08\\%$}}\\textcolor{{teal}}{{${du_std:.2f}\\%$}}, '
        f'range \\textcolor{{red}}{{$2.46\\%$--$7.93\\%$}}'
        f'\\textcolor{{teal}}{{${du_min:.2f}\\%$--${du_max:.2f}\\%$}}) '
        f'relative to uncoordinated charging.'
    )
    tex = replace_exact(tex, old1, new1)

    seasons_order = ['winter', 'spring', 'summer', 'autumn']
    if gsum is not None:
        gsum = gsum.set_index('season')
        old2 = '($0.91\\%$, $0.88\\%$, $0.91\\%$, $0.95\\%$ for winter, spring, summer, and autumn, respectively)'
        new_means = ', '.join(
            f'${gsum.loc[s,"delta_lcvf_mean"]:.2f}\\%$'
            for s in seasons_order if s in gsum.index
        )
        new2 = (
            f'(\\textcolor{{red}}{{$0.91\\%$, $0.88\\%$, $0.91\\%$, $0.95\\%$}}'
            f'\\textcolor{{teal}}{{{new_means}}} '
            f'for winter, spring, summer, and autumn, respectively)'
        )
        tex = replace_exact(tex, old2, new2)

    old3 = 'mean of $4.07\\%$ ($\\sigma = 0.96\\%$, range $2.86\\%$--$7.90\\%$)'
    new3 = (
        f'mean of \\textcolor{{red}}{{$4.07\\%$ ($\\sigma = 0.96\\%$, range $2.86\\%$--$7.90\\%$)}}'
        f'\\textcolor{{teal}}{{${nr_mean:.2f}\\%$ ($\\sigma = {nr_std:.2f}\\%$, '
        f'range ${nr_min:.2f}\\%$--${nr_max:.2f}\\%$)}}'
    )
    return replace_exact(tex, old3, new3)


# ── tab:generalization e tab:generalization-init ──────────────────────────────

GEN_ROWS_ORIG = {
    'Winter': 'Winter & 8 & $100{,}007.76$ & $99{,}116.43$ & $0.91 \\pm 0.21$\n  & $3.34 \\pm 0.57$ \\\\',
    'Spring': 'Spring & 8 & $117{,}082.72$ & $116{,}096.07$ & $0.88 \\pm 0.29$\n  & $3.65 \\pm 0.80$ \\\\',
    'Summer': 'Summer & 8 & $128{,}637.71$ & $127{,}464.57$ & $0.91 \\pm 0.37$\n  & $4.78 \\pm 1.60$ \\\\',
    'Autumn': 'Autumn & 8 & $113{,}408.45$ & $112{,}341.34$ & $0.95 \\pm 0.17$\n  & $3.79 \\pm 0.53$ \\\\',
}

GEN_OVERALL_ORIG = (
    '\\textbf{Overall} & \\textbf{32} & --- & --- & $\\mathbf{0.91 \\pm 0.26}$ [0.41--1.49] &\n'
    '  $\\mathbf{3.89 \\pm 1.08}$ [2.46--7.93] \\\\'
)

GEN_INIT_ROWS_ORIG = {
    'Winter': 'Winter & 8 & $99{,}116$ & $102{,}801$ & $-0.24 \\pm 0.31$ & $3.71 \\pm 0.48$ \\\\',
    'Spring': 'Spring & 8 & $116{,}096$ & $120{,}470$ & $-0.04 \\pm 0.41$ & $3.84 \\pm 0.55$ \\\\',
    'Summer': 'Summer & 8 & $127{,}465$ & $133{,}622$ & $+0.22 \\pm 0.57$ & $4.81 \\pm 1.44$ \\\\',
    'Autumn': 'Autumn & 8 & $112{,}341$ & $116{,}713$ & $+0.03 \\pm 0.31$ & $3.91 \\pm 0.48$ \\\\',
}

GEN_INIT_OVERALL_ORIG = (
    '\\textbf{Overall} & \\textbf{32} & --- & --- & $\\mathbf{-0.007 \\pm 0.43}$ [$-0.56$--$+1.46$] &\n'
    '  $\\mathbf{4.07 \\pm 0.96}$ [$2.86$--$7.90$] \\\\'
)


def update_gen_table(tex: str, gen: pd.DataFrame, gsum: pd.DataFrame) -> str:
    if gsum is None:
        return tex
    gsum = gsum.set_index('season')
    seasons_map = {'Winter': 'winter', 'Spring': 'spring',
                   'Summer': 'summer', 'Autumn': 'autumn'}

    # tab:generalization
    for cap_s, s in seasons_map.items():
        if s not in gsum.index or cap_s not in GEN_ROWS_ORIG:
            continue
        r    = gsum.loc[s]
        orig = GEN_ROWS_ORIG[cap_s]
        parts   = orig.split('&')
        old_lk  = parts[2].strip()
        old_n3  = parts[3].strip()
        old_dl  = parts[4].strip()
        old_du  = parts[5].replace('\\\\ ', '').replace('\\\\', '').strip()
        new_lk  = '${:,.2f}$'.format(r['mean_lcvf_k15']).replace(',', '{,}')
        new_n3  = '${:,.2f}$'.format(r['mean_nsga_f1']).replace(',', '{,}')
        new_dl  = f'${r["delta_lcvf_mean"]:.2f} \\pm {r["delta_lcvf_std"]:.2f}$'
        new_du  = f'${r["delta_unc_mean"]:.2f} \\pm {r["delta_unc_std"]:.2f}$'
        new_row = (
            f'{cap_s} & 8 & {track(old_lk, new_lk)} & {track(old_n3, new_n3)} & '
            f'{track(old_dl, new_dl)}\n'
            f'  & {track(old_du, new_du)} \\\\'
        )
        tex = replace_exact(tex, orig, new_row)

    dl = gen['delta_lcvf_pct']; du = gen['delta_unc_pct']
    new_overall = (
        f'\\textbf{{Overall}} & \\textbf{{32}} & --- & --- & '
        f'$\\mathbf{{{track("0.91 \\pm 0.26", f"{dl.mean():.2f} \\pm {dl.std():.2f}")}}}$ '
        f'[{track("0.41--1.49", f"{dl.min():.2f}--{dl.max():.2f}")}] &\n'
        f'  $\\mathbf{{{track("3.89 \\pm 1.08", f"{du.mean():.2f} \\pm {du.std():.2f}")}}}$ '
        f'[{track("2.46--7.93", f"{du.min():.2f}--{du.max():.2f}")}] \\\\'
    )
    tex = replace_exact(tex, GEN_OVERALL_ORIG, new_overall)

    # tab:generalization-init
    for cap_s, s in seasons_map.items():
        if s not in gsum.index or cap_s not in GEN_INIT_ROWS_ORIG:
            continue
        r    = gsum.loc[s]
        orig = GEN_INIT_ROWS_ORIG[cap_s]
        parts   = orig.split('&')
        old_n3  = parts[2].strip()
        old_rnd = parts[3].strip()
        old_dur = parts[4].strip()
        old_nr  = parts[5].replace('\\\\', '').strip()

        sg       = gen[gen['season'] == s]
        mean_rnd = sg['rnd_nsga_f1'].mean()
        unc_rnd  = ((sg['unc_peak'] - sg['rnd_nsga_f1']) / sg['unc_peak'] * 100)
        dur_mean = unc_rnd.mean(); dur_std = unc_rnd.std()
        nr_mean  = sg['delta_n3_vs_rnd_pct'].mean()
        nr_std   = sg['delta_n3_vs_rnd_pct'].std()

        new_n3  = '${:,.0f}$'.format(r['mean_nsga_f1']).replace(',', '{,}')
        new_rnd = '${:,.0f}$'.format(mean_rnd).replace(',', '{,}')
        sign_ur = '+' if dur_mean >= 0 else ''
        new_dur = f'${sign_ur}{dur_mean:.2f} \\pm {dur_std:.2f}$'
        new_nr  = f'${nr_mean:.2f} \\pm {nr_std:.2f}$'
        new_row = (
            f'{cap_s} & 8 & {track(old_n3, new_n3)} & {track(old_rnd, new_rnd)} & '
            f'{track(old_dur, new_dur)} & {track(old_nr, new_nr)} \\\\'
        )
        tex = replace_exact(tex, orig, new_row)

    nr = gen['delta_n3_vs_rnd_pct']
    unc_rnd_all = ((gen['unc_peak'] - gen['rnd_nsga_f1']) / gen['unc_peak'] * 100)
    sign_ur = '+' if unc_rnd_all.mean() >= 0 else ''
    new_init_overall = (
        f'\\textbf{{Overall}} & \\textbf{{32}} & --- & --- & '
        f'$\\mathbf{{{track("-0.007 \\pm 0.43", f"{sign_ur}{unc_rnd_all.mean():.3f} \\pm {unc_rnd_all.std():.2f}")}}}$ '
        f'[{track("-0.56", f"{unc_rnd_all.min():.2f}")}--{track("+1.46", f"{unc_rnd_all.max():.2f}")}] &\n'
        f'  $\\mathbf{{{track("4.07 \\pm 0.96", f"{nr.mean():.2f} \\pm {nr.std():.2f}")}}}$ '
        f'[{track("2.86", f"{nr.min():.2f}")}--{track("7.90", f"{nr.max():.2f}")}] \\\\'
    )
    tex = replace_exact(tex, GEN_INIT_OVERALL_ORIG, new_init_overall)

    return tex


# ── Main ──────────────────────────────────────────────────────────────────────

def main(dry_run: bool = False) -> None:
    if not SRC_TEX.exists():
        raise FileNotFoundError(f"Source tex not found: {SRC_TEX}")

    print("Carregando resultados hr05...")
    d = load_results()

    mc   = d.get('main_campaign')
    ar   = d.get('ablation_random')
    gen  = d.get('gen_merged')
    gsum = d.get('gen_summary')

    if mc is None and ar is None and gen is None:
        print("\nERRO: nenhum resultado encontrado. Execute os experimentos antes:")
        print("  python analysis.py --analysis main_campaign")
        print("  python analysis.py --analysis ablation")
        sys.exit(1)

    print(f"\nLendo: {SRC_TEX.name}")
    tex = SRC_TEX.read_text(encoding='utf-8')

    print("Aplicando tracked substitutions...")
    pc_stats = {}

    if mc is not None:
        tex, pc_stats = update_comparison_pc(tex, mc)
        tex = update_inline_pc(tex, pc_stats)
        print("  tab:comparison-pc atualizada")

    if mc is not None and ar is not None:
        tex = update_ablation(tex, mc, ar, pc_stats)
        tex = update_inline_ablation(tex, mc, ar)
        print("  tab:ablation-init atualizada")

    if gen is not None and gsum is not None:
        tex = update_gen_table(tex, gen, gsum)
        tex = update_inline_gen(tex, gen, gsum)
        print("  tab:generalization atualizada")

    if dry_run:
        print(f"\n--- Dry-run: nenhuma modificação em {DEST_TEX.name} ---")
        return

    DEST_TEX.write_text(tex, encoding='utf-8')
    print(f"\nGerado: {DEST_TEX}")
    print("  \\textcolor{red}{...} = valor original (hr=0.95)")
    print("  \\textcolor{teal}{...} = resultado hr=0.5")

    missing = [k for k in ['main_campaign', 'ablation_random', 'gen_merged', 'gen_summary']
               if k not in d]
    if missing:
        print(f"\nAinda ausentes: {missing} — re-execute gen_tex após completar os experimentos.")


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description='Gera 00-all-text-v2.tex com resultados hr05')
    parser.add_argument('--dry-run', action='store_true',
                        help='Exibe progresso sem escrever o arquivo')
    args = parser.parse_args()
    main(dry_run=args.dry_run)
