# resolve_repo_root.py
# -*- coding: utf-8 -*-
"""
Resolução robusta da **raiz do projeto** a partir do arquivo atual.

Ordem de resolução (primeira que funcionar):
1) VARIÁVEL DE AMBIENTE `PROJECT_ROOT` (ou nome customizável via parâmetro)
2) `path_root` absoluto fornecido
3) Busca ascendente por uma pasta com nome `project_dir_name` (default: "power-charging-ves")
4) Fallback: interpreta `path_root` como caminho **relativo ao diretório deste arquivo** (não ao CWD)

Parâmetros extras:
- `project_dir_name`: nome da pasta "marcador" do repositório (ex.: "power-charging-ves").
- `env_var`: nome da variável de ambiente para sobrescrever o root (ex.: "PROJECT_ROOT").
- `must_exist`: se True, lança erro se o diretório apurado não existir.

Uso:
    from resolve_repo_root import resolve_repo_root
    repo_root = resolve_repo_root("../../..")
    data_dir  = repo_root / "Datasets" / "ProcessedData" / "Cities"
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional, Union
import os


# Caminho deste arquivo (absoluto)
_HERE: Path = Path(__file__).resolve()
_SCRIPT_DIR: Path = _HERE.parent


def _find_parent_with_name(start: Path, name: str) -> Optional[Path]:
    """
    Sobe na hierarquia de `start` procurando um diretório com o nome `name`.
    Retorna o Path encontrado ou None se não achar.
    """
    for p in (start, *start.parents):
        if p.name == name:
            return p
    return None


def resolve_repo_root(
    path_root: Union[str, Path],
    *,
    project_dir_name: str = "power-charging-ves",
    env_var: str = "PROJECT_ROOT",
    must_exist: bool = False,
) -> Path:
    """
    Resolve a raiz do projeto de forma robusta.

    Args
    ----
    path_root       : str | Path
        Caminho sugerido (absoluto ou relativo). Se relativo, é interpretado
        em relação ao diretório **deste arquivo** (não ao CWD) no fallback.
    project_dir_name: str
        Nome da pasta "marcador" do repositório para detecção ascendente.
    env_var         : str
        Nome da variável de ambiente que, se definida, *sobrescreve* a raiz.
    must_exist      : bool
        Se True, valida que o caminho final existe (Directory). Caso contrário,
        lança FileNotFoundError.

    Retorna
    -------
    Path
        Caminho absoluto para a raiz do projeto, resolvido.

    Estratégia
    ----------
    1) Se `env_var` estiver definida → usa-a.
    2) Se `path_root` for absoluto → usa-o.
    3) Busca ascendente por `project_dir_name` a partir deste arquivo.
    4) Fallback: `_SCRIPT_DIR / path_root`, resolvido.
    """
    # 1) Override via variável de ambiente
    env_val = os.getenv(env_var)
    if env_val:
        root = Path(env_val).expanduser().resolve()
    else:
        p = Path(path_root).expanduser()

        # 2) Se for absoluto, retorna direto
        if p.is_absolute():
            root = p.resolve()
        else:
            # 3) Tenta detectar o diretório do repositório pelo nome
            detected = _find_parent_with_name(_SCRIPT_DIR, project_dir_name)
            if detected is not None:
                root = detected.resolve()
            else:
                # 4) Fallback: relativo ao diretório deste arquivo (não ao CWD)
                root = (_SCRIPT_DIR / p).resolve()

    # Validação opcional de existência
    if must_exist and not root.exists():
        raise FileNotFoundError(f"Raiz do projeto não existe: {root}")

    return root