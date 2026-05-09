#!/usr/bin/env python3
"""
batch_compare.py — multi-instance comparison for the 32-day generalization study.

Exported:
  InstanceInfo
  discover_instances, _resolve_instances, _select_instances_interactive
  run_compare_multi
"""

from __future__ import annotations

from collections import namedtuple
from pathlib import Path

import pandas as pd


# Known f1 and time column names by result type, in priority order.
_F1_COLS   = ['n3_f1_kW', 'n3_rnd_f1_kW', 'lcvf_k15_kW']
_TIME_COLS = ['n3_time_s', 'n3_rnd_time_s', 'lcvf_time_s']
_SKIP_DIRS = {'compare'}

InstanceInfo = namedtuple('InstanceInfo', ['key', 'display', 'csv_path', 'f1_col', 'time_col'])


def _detect_columns(columns: list) -> tuple:
    """Return (f1_col, time_col) by scanning a known priority list."""
    f1_col   = next((c for c in _F1_COLS   if c in columns), None)
    time_col = next((c for c in _TIME_COLS if c in columns), None)
    return f1_col, time_col


def discover_instances(gen_dir: Path) -> list[InstanceInfo]:
    """
    Scan gen_dir for *_results.csv files up to 2 directory levels deep,
    skipping 'compare' folders. Returns a list of InstanceInfo sorted by key.

    Level-1 folders (e.g. lcvf/, lcvf_fast/) are listed directly.
    Level-2 sub-mode folders (e.g. p10_g50_.../nsga3/) are listed when the
    parent folder has no recognized results CSV of its own.
    """
    infos = []
    for child in sorted(gen_dir.iterdir()):
        if not child.is_dir() or child.name in _SKIP_DIRS:
            continue

        # Level-1: look for a recognized *_results.csv directly in child/
        level1_found = False
        for csv in sorted(child.glob('*_results.csv')):
            cols = pd.read_csv(csv, nrows=0).columns.tolist()
            f1, t = _detect_columns(cols)
            if f1:
                infos.append(InstanceInfo(child.name, child.name, csv, f1, t))
                level1_found = True
                break  # one entry per level-1 folder

        if level1_found:
            continue

        # Level-2: descend into sub-mode folders (nsga3/, nsga3_random/, …)
        for sub in sorted(child.iterdir()):
            if not sub.is_dir() or sub.name in _SKIP_DIRS:
                continue
            for csv in sorted(sub.glob('*_results.csv')):
                cols = pd.read_csv(csv, nrows=0).columns.tolist()
                f1, t = _detect_columns(cols)
                if f1:
                    key = f'{child.name}/{sub.name}'
                    infos.append(InstanceInfo(key, key, csv, f1, t))
                    break  # one entry per sub-mode folder

    return infos


def _short_label(key: str, used: set) -> str:
    """
    Derive a short unique column prefix from a folder key.

    Examples:
      'lcvf'                                        → 'lcvf'
      'p10_g50_mr0002_hr095_rp8_cr09/nsga3'        → 'p10_g50_nsga3'
      'p10_g50_mr0002_hr095_rp8_cr09/nsga3_random' → 'p10_g50_nsga3_random'
    """
    parts = key.split('/')
    if len(parts) == 1:
        label = parts[0]
    else:
        parent_short = '_'.join(parts[0].split('_')[:2])  # 'p10_g50'
        label = f'{parent_short}_{parts[1]}'

    base, n = label, 2
    while label in used:
        label = f'{base}_{n}'
        n += 1
    return label


def _select_instances_interactive(infos: list[InstanceInfo]) -> list[InstanceInfo] | None:
    """Display a numbered menu and prompt the user to pick 2+ instances."""
    print("\nInstâncias disponíveis em generalization/:")
    print()
    for i, info in enumerate(infos, 1):
        status = 'ok' if info.csv_path.exists() else 'sem CSV'
        print(f"  {i:2d}. {info.display}  [{status}]")

    print()
    print("Digite os índices das instâncias a comparar, separados por espaço ou vírgula.")
    print("Exemplo:  1 3   ou   1,3,4")
    try:
        raw = input("> ").strip()
    except (EOFError, KeyboardInterrupt):
        print()
        return None

    return _parse_index_specs(infos, raw.replace(',', ' ').split())


def _resolve_instances(infos: list[InstanceInfo], specs: list[str]) -> list[InstanceInfo] | None:
    """
    Resolve --instances specs against discovered infos.
    Each spec is an integer index (1-based) or a folder key / key prefix.
    """
    return _parse_index_specs(infos, specs)


def _parse_index_specs(infos: list[InstanceInfo], tokens: list[str]) -> list[InstanceInfo] | None:
    """Shared parsing logic for both interactive and CLI instance selection."""
    selected: list[InstanceInfo] = []
    seen: set = set()

    for token in tokens:
        token = token.strip()
        if not token:
            continue

        # Try integer index first
        try:
            idx = int(token)
            if 1 <= idx <= len(infos):
                if idx not in seen:
                    selected.append(infos[idx - 1])
                    seen.add(idx)
            else:
                print(f"  Aviso: índice {idx} fora do intervalo [1–{len(infos)}], ignorado.")
            continue
        except ValueError:
            pass

        # Try exact key match, then prefix match
        match = next((info for info in infos if info.key == token), None)
        if match is None:
            candidates = [info for info in infos if info.key.startswith(token)]
            if len(candidates) == 1:
                match = candidates[0]
            elif len(candidates) > 1:
                print(f"  Aviso: '{token}' é ambíguo — correspondências: {[i.key for i in candidates]}")
                continue

        if match is None:
            print(f"  Aviso: '{token}' não encontrado em generalization/, ignorado.")
        elif match.key not in seen:
            selected.append(match)
            seen.add(match.key)

    if len(selected) < 2:
        print("ERRO: selecione ao menos 2 instâncias para comparação.")
        return None
    return selected


def run_compare_multi(selected: list[InstanceInfo], gen_dir: Path) -> None:
    """
    Compare 2+ instances: join their result CSVs by date/season/dow, compute
    delta vs uncoordinated for each, and save compare_results.csv + summary.

    Output directory: generalization/compare/<label1>_vs_<label2>_vs_.../
    """
    for info in selected:
        if not info.csv_path.exists():
            print(f"ERRO: {info.csv_path} não encontrado.")
            return

    # Compute labels first so they drive both column names and the output path.
    labels_used: set  = set()
    label_map:   dict = {}  # key → label
    for info in selected:
        label = _short_label(info.key, labels_used)
        labels_used.add(label)
        label_map[info.key] = label

    compare_name = '_vs_'.join(label_map[info.key] for info in selected)
    out_dir = gen_dir / 'compare' / compare_name
    out_dir.mkdir(parents=True, exist_ok=True)

    # Base columns from the first CSV that has them
    base_cols_candidates = ['date', 'season', 'dow', 'base_peak_kW', 'unc_peak_kW']
    first_df = pd.read_csv(selected[0].csv_path).assign(date=lambda d: d['date'].astype(str))
    base_cols = [c for c in base_cols_candidates if c in first_df.columns]
    merged = first_df[base_cols].copy()

    for info in selected:
        df = pd.read_csv(info.csv_path).assign(date=lambda d: d['date'].astype(str))
        label = label_map[info.key]

        keep = ['date', 'season', 'dow', info.f1_col]
        rename = {info.f1_col: f'{label}_f1_kW'}
        if info.time_col and info.time_col in df.columns:
            keep.append(info.time_col)
            rename[info.time_col] = f'{label}_time_s'

        merged = merged.merge(df[keep].rename(columns=rename),
                              on=['date', 'season', 'dow'], how='outer')

    # Delta vs uncoordinated for each instance
    if 'unc_peak_kW' in merged.columns:
        for col in [c for c in merged.columns if c.endswith('_f1_kW')]:
            pfx = col.replace('_f1_kW', '')
            merged[f'{pfx}_delta_unc_pct'] = (
                (merged['unc_peak_kW'] - merged[col]) / merged['unc_peak_kW'] * 100
            ).round(4)

    out_csv = out_dir / 'compare_results.csv'
    merged.to_csv(out_csv, index=False)

    _print_multi_summary(merged, selected, label_map, out_csv)


def _print_multi_summary(merged: pd.DataFrame, selected: list[InstanceInfo],
                         label_map: dict, out_csv: Path) -> None:
    lines = [
        '=' * 60,
        'MULTI-INSTANCE COMPARISON — SUMMARY',
        '=' * 60,
        '',
        'Instâncias selecionadas:',
    ]
    for info in selected:
        label = label_map[info.key]
        lines.append(f'  [{label:30s}]  {info.key}')
    lines.append('')

    f1_cols    = [c for c in merged.columns if c.endswith('_f1_kW')]
    delta_cols = {c.replace('_f1_kW', '_delta_unc_pct'): c for c in f1_cols}

    for f1_col in f1_cols:
        pfx       = f1_col.replace('_f1_kW', '')
        delta_col = f'{pfx}_delta_unc_pct'
        ok        = merged[f1_col].notna()
        lines.append(f'--- {pfx} (n={ok.sum()}) ---')
        if ok.sum() > 0:
            lines.append('  f1 (kW) por estação:')
            lines.append(merged[ok].groupby('season')[f1_col].describe().round(2).to_string())
            if delta_col in merged.columns:
                d = merged.loc[ok, delta_col]
                lines.append(f'  delta vs unc:  mean={d.mean():.4f}%  std={d.std():.4f}%'
                              f'  min={d.min():.4f}%  max={d.max():.4f}%')
        lines.append('')

    lines.append(f'Salvo em: {out_csv}')
    summary = '\n'.join(lines)
    print('\n' + summary)
    (out_csv.parent / 'compare_summary.txt').write_text(summary + '\n', encoding='utf-8')
