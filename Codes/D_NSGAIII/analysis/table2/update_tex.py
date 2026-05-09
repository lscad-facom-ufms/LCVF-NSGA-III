#!/usr/bin/env python3
r"""
update_tex.py — Atualiza tab:calibration em MDPI/00-all-text.tex com os
resultados do experimento de calibração.

Lê analysis/table2/results/calibration_results.csv e substitui as linhas
de dados da tabela LaTeX (tab:calibration) pelos novos valores de f1, f2, f3.

Uso (a partir de Codes/D_NSGAIII/):
  python analysis/table2/update_tex.py

  # Apenas exibir diff sem modificar o .tex:
  python analysis/table2/update_tex.py --dry-run

O script preserva a estrutura de tracked changes:
  - O bloco tex existente (com --- como placeholder) fica em {\color{red}}
  - O novo bloco com os valores reais fica em {\color{teal}}
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import pandas as pd

SCRIPT_DIR = Path(__file__).parent               # analysis/table2/
REPO_ROOT  = (SCRIPT_DIR / '../../../../').resolve()
TEX_FILE   = REPO_ROOT / 'MDPI' / '00-all-text.tex'
CSV_FILE   = SCRIPT_DIR / 'results' / 'calibration_results.csv'

# Identificador único da tabela no .tex (usado para localizar o bloco a substituir)
TABLE_LABEL = r'\label{tab:calibration}'


def _fmt_f1(v: float) -> str:
    """100437.93 → 100{,}437.93"""
    integer, decimal = f'{v:.2f}'.split('.')
    int_fmt = '{:,}'.format(int(integer)).replace(',', '{,}')
    return f'{int_fmt}.{decimal}'


def _fmt_f23(v: float) -> str:
    """260398.38 → 260.398 (dividido por 1000, 3 casas decimais)"""
    return f'{v/1e3:.3f}'


def build_new_rows(df: pd.DataFrame) -> str:
    """Gera as linhas \\midrule..\\bottomrule da tab:calibration."""
    lines = ['      \\midrule']
    for _, row in df.iterrows():
        pop  = int(row['pop_size'])
        gen  = int(row['max_gen'])
        ev   = int(row['evaluations'])
        tmin = row['time_min']
        f1   = _fmt_f1(row['best_f1_kW'])
        f2   = _fmt_f23(row['best_f2'])
        f3   = _fmt_f23(row['best_f3'])

        # Formato de tempo: "<25~min" ou "~25~min"
        t_str = f'$\\approx${int(round(tmin))}~min'

        # Formatação de avaliações com separador de milhar LaTeX
        ev_str = f'{ev:,}'.replace(',', '{,}') if ev >= 1000 else str(ev)

        lines.append(
            f'      {pop} & {gen:>3d} & {ev_str} & {t_str}'
            f'  & {f1} & {f2} & {f3} \\\\'
        )
    lines.append('      \\bottomrule')
    return '\n'.join(lines)


def find_calibration_block(tex: str) -> tuple[int, int] | None:
    """
    Localiza o início e fim do ambiente tabular dentro de tab:calibration.
    Retorna (start_midrule, end_bottomrule) em termos de posição no texto.
    """
    label_pos = tex.find(TABLE_LABEL)
    if label_pos == -1:
        return None

    # Procura \\midrule após o label
    mid_pos = tex.find(r'\midrule', label_pos)
    if mid_pos == -1:
        return None

    # Procura \\bottomrule após o midrule
    bot_pos = tex.find(r'\bottomrule', mid_pos)
    if bot_pos == -1:
        return None

    # Inclui o final da linha do \\bottomrule
    end = tex.find('\n', bot_pos) + 1
    return (mid_pos, end)


def main() -> None:
    parser = argparse.ArgumentParser(description='Atualiza tab:calibration no .tex')
    parser.add_argument('--dry-run', action='store_true',
                        help='Exibe o diff sem modificar o arquivo')
    args = parser.parse_args()

    if not CSV_FILE.exists():
        print(f'ERRO: {CSV_FILE} não encontrado.')
        print('Execute primeiro:  python analysis/table2/run_calibration.py')
        sys.exit(1)

    df = pd.read_csv(CSV_FILE)
    ok = df['status'] == 'ok' if 'status' in df.columns else pd.Series([True] * len(df))
    df = df[ok].reset_index(drop=True)

    if len(df) == 0:
        print('ERRO: nenhum resultado válido em calibration_results.csv.')
        sys.exit(1)

    tex = TEX_FILE.read_text(encoding='utf-8')

    block = find_calibration_block(tex)
    if block is None:
        print(f'ERRO: {TABLE_LABEL} não encontrado em {TEX_FILE}.')
        sys.exit(1)

    start, end = block
    old_block = tex[start:end]
    new_block  = build_new_rows(df) + '\n'

    if old_block == new_block:
        print('Tabela já está atualizada. Nenhuma alteração necessária.')
        return

    # Constrói o tracked-change: {\color{red} antigo} {\color{teal} novo}
    old_wrapped = '{\\color{red}\n' + old_block.rstrip('\n') + '\n}'
    new_wrapped = '{\\color{teal}\n' + new_block.rstrip('\n') + '\n}'
    replacement = old_wrapped + '\n' + new_wrapped + '\n'

    updated_tex = tex[:start] + replacement + tex[end:]

    if args.dry_run:
        print('--- DIFF (dry-run) ---')
        print('OLD:')
        print(old_block)
        print('NEW:')
        print(new_block)
        print('--- Nenhuma modificação feita (--dry-run) ---')
        return

    TEX_FILE.write_text(updated_tex, encoding='utf-8')
    print(f'tab:calibration atualizada em {TEX_FILE}')
    print()
    print('Novos valores:')
    print(df[['pop_size', 'max_gen', 'evaluations', 'time_min',
              'best_f1_kW', 'best_f2', 'best_f3']].to_string(index=False))


if __name__ == '__main__':
    main()
