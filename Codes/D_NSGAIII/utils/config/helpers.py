# helpers.py
# -*- coding: utf-8 -*-
"""
Helpers de logging simples para CLIs/scripts.

Mantém compatibilidade com:
    info(msg), ok(msg), warn(msg), err(msg)

Recursos extras:
- Verbosidade: INFO aparece apenas se VERBOSE >= 1
- Cores ANSI opcionais (padrão: ON se terminal suportar)
- Timestamp opcional (padrão: OFF)
- Prefixos padronizados: [info], [ok], [warn], [erro]

Uso típico:
    from helpers import info, ok, warn, err, set_verbosity, use_color, use_timestamp

    set_verbosity(1)     # habilita info()
    use_color(True)      # ativa cores ANSI
    use_timestamp(True)  # adiciona horário aos prefixos

    ok("Tudo certo.")
    info("Passo intermediário.")
    warn("Cuidado com X.")
    err("Falha em Y.")
"""

from __future__ import annotations

# ===== Stdlib =====
import os
import sys
from datetime import datetime
from typing import Final

# =============================================================================
# ============================== CONFIG GLOBAL ================================
# =============================================================================

_VERBOSITY: int = 0       # 0 = padrão (sem info), 1+ = mostra info
_USE_COLOR: bool | None = None  # None = autodecidir por TTY
_USE_TIMESTAMP: bool = False

# Paleta ANSI (ligável/desligável)
_COLORS: Final[dict[str, str]] = {
    "reset": "\033[0m",
    "info":  "\033[36m",  # ciano
    "ok":    "\033[32m",  # verde
    "warn":  "\033[33m",  # amarelo
    "err":   "\033[31m",  # vermelho
}

# =============================================================================
# ================================ SETUP/API ==================================
# =============================================================================

def set_verbosity(level: int) -> None:
    """Define a verbosidade global. INFO só aparece se level >= 1."""
    global _VERBOSITY
    _VERBOSITY = int(level)

def use_color(enable: bool | None) -> None:
    """
    Define uso de cores ANSI:
        True  -> sempre usa cores
        False -> nunca usa cores
        None  -> auto (usa cores se stdout/stderr forem TTYs)
    """
    global _USE_COLOR
    _USE_COLOR = enable

def use_timestamp(enable: bool) -> None:
    """Liga/desliga timestamp nos prefixos."""
    global _USE_TIMESTAMP
    _USE_TIMESTAMP = bool(enable)

# =============================================================================
# =============================== IMPLEMENTAÇÃO ===============================
# =============================================================================

def _should_color(stream) -> bool:
    if _USE_COLOR is True:
        return True
    if _USE_COLOR is False:
        return False
    # auto: usa cores se for TTY (e não estiver em Windows antigo sem ANSI)
    try:
        return stream.isatty()
    except Exception:
        return False

def _prefix(tag: str) -> str:
    ts = f"{datetime.now():%H:%M:%S} " if _USE_TIMESTAMP else ""
    return f"[{tag}] {ts}"

def _emit(stream, tag: str, msg: str, color_key: str) -> None:
    if _should_color(stream) and os.name != "nt":
        color = _COLORS[color_key]
        reset = _COLORS["reset"]
        stream.write(f"{color}{_prefix(tag)}{msg}{reset}\n")
    else:
        stream.write(f"{_prefix(tag)}{msg}\n")
    stream.flush()

# =============================================================================
# ================================ INTERFACE ==================================
# =============================================================================

def info(msg: str) -> None:
    """Mensagem informativa (mostrada apenas se VERBOSE >= 1)."""
    if _VERBOSITY >= 1:
        _emit(sys.stdout, "info", str(msg), "info")

def ok(msg: str) -> None:
    """Mensagem de sucesso/OK."""
    _emit(sys.stdout, "ok", str(msg), "ok")

def warn(msg: str) -> None:
    """Mensagem de alerta."""
    _emit(sys.stdout, "warn", str(msg), "warn")

def err(msg: str) -> None:
    """Mensagem de erro (vai para stderr)."""
    _emit(sys.stderr, "erro", str(msg), "err")
