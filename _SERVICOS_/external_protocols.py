"""Validação de esquemas que podem ser encaminhados ao sistema operacional."""

import re


_SCHEME_PATTERN = re.compile(r"^[a-z][a-z0-9+.-]{0,31}$", re.IGNORECASE)
_BROWSER_SCHEMES = {
    "about",
    "blob",
    "chrome",
    "data",
    "devtools",
    "file",
    "hennave",
    "http",
    "https",
    "javascript",
    "qrc",
    "resource",
    "vbscript",
    "view-source",
}


def is_external_protocol_scheme(scheme: str) -> bool:
    """Retorna se um esquema não web pode ser entregue ao app padrão do SO.

    A função não executa comandos nem escolhe um programa. A abertura é feita
    pelo serviço de URLs do sistema operacional, após confirmação do usuário.
    """
    normalized = str(scheme or "").strip().lower()
    return bool(
        _SCHEME_PATTERN.fullmatch(normalized)
        and normalized not in _BROWSER_SCHEMES
    )
