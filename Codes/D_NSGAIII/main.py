#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
main.py — dispatcher de compatibilidade.

Os modos foram separados em scripts independentes com --help simplificado:

  python run_lcvf.py  --help   — LCVF standalone (original ou vetorizado)
  python run_nsga3.py --help   — Híbrido VF-NSGA-III

Mapeamento de --mode para os novos scripts:

  --mode lcvf_standalone      → run_lcvf.py --impl original
  --mode lcvf_standalone_fast → run_lcvf.py --impl fast
  --mode nsga3                → run_nsga3.py          [padrão]

  --mode lcvf_only            → run_lcvf.py --impl original  (compat legado)
  --mode lcvf_only_fast       → run_lcvf.py --impl fast      (compat legado)

Todos os outros argumentos (--schema-dir, --scenario-file, --init-mode,
--pop-size, --run-exec, etc.) são passados diretamente ao script destino.
"""

import sys
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

_LCVF_MODES = {
    'lcvf_standalone':      'original',
    'lcvf_standalone_fast': 'fast',
    'lcvf_only':            'original',
    'lcvf_only_fast':       'fast',
}


def _extract_mode() -> str:
    for i, a in enumerate(sys.argv[1:], 1):
        if a == '--mode' and i < len(sys.argv):
            return sys.argv[i + 1]
        if a.startswith('--mode='):
            return a.split('=', 1)[1]
    return 'nsga3'


def _strip_mode(argv: list) -> list:
    """Remove --mode X (ou --mode=X) da lista."""
    out = [argv[0]]
    i = 1
    while i < len(argv):
        if argv[i] == '--mode' and i + 1 < len(argv):
            i += 2
        elif argv[i].startswith('--mode='):
            i += 1
        else:
            out.append(argv[i])
            i += 1
    return out


def main() -> None:
    if '--help' in sys.argv[1:] or '-h' in sys.argv[1:]:
        print(__doc__)
        sys.exit(0)

    mode = _extract_mode()
    new_argv = _strip_mode(sys.argv)

    if mode in _LCVF_MODES:
        impl = _LCVF_MODES[mode]
        sys.argv = new_argv + ['--impl', impl]
        import run_lcvf
        run_lcvf.main()
    else:
        sys.argv = new_argv
        import run_nsga3
        run_nsga3.main()


if __name__ == '__main__':
    main()
