"""Pontes desacopladas entre o app core e apps de domínio (ex.: financeiro).

O core nao importa diretamente modulos do financeiro. O app financeiro registra
seus adaptadores em ``AppConfig.ready()``, mantendo o grafo de dependencias em
uma unica direcao (financeiro -> core).
"""

from typing import Callable, Optional

_resumo_ultima_prestacao_fn: Optional[Callable[..., dict]] = None
_unidade_inadimplente_fn: Optional[Callable[..., bool]] = None


def register_financeiro_hooks(
    *,
    resumo_ultima_prestacao_fn: Callable[..., dict],
    unidade_inadimplente_fn: Callable[..., bool],
) -> None:
    """Registra os adaptadores do app financeiro usados pelo core."""
    global _resumo_ultima_prestacao_fn, _unidade_inadimplente_fn
    _resumo_ultima_prestacao_fn = resumo_ultima_prestacao_fn
    _unidade_inadimplente_fn = unidade_inadimplente_fn


def obter_resumo_ultima_prestacao(*, condos, pode_ver_nao_publicada: bool):
    """Retorna o resumo da ultima prestacao ou ``None`` se o hook nao estiver registrado."""
    if _resumo_ultima_prestacao_fn is None:
        return None
    return _resumo_ultima_prestacao_fn(
        condos=condos,
        pode_ver_nao_publicada=pode_ver_nao_publicada,
    )


def unidade_possui_inadimplencia(unidade) -> bool:
    """Retorna se a unidade possui inadimplencia ou ``False`` se o hook nao estiver registrado."""
    if _unidade_inadimplente_fn is None:
        return False
    return bool(_unidade_inadimplente_fn(unidade))
