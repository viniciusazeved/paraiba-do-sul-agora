"""O mapa mais novo que se conseguiu baixar do GitHub, um só para todos os visitantes.

Mora num módulo, e não no cache do Streamlit, porque qualquer visitante consegue mandar limpar aquele cache.
"""

from __future__ import annotations

import os
import threading
import time

import httpx

import cofre

ORIGEM = os.environ.get(
    "MAPA_ORIGEM", "https://github.com/viniciusazeved/paraiba-do-sul-agora/releases/download/dados/"
)
NOMES = ("mapa.bin", "novo.bin")  # enquanto um substitui o outro, por instantes só existe o segundo
ESPERA_S = float(os.environ.get("MAPA_ESPERA", 60))  # tempo mínimo entre duas buscas

porteiro = threading.Semaphore(2)  # senhas conferidas ao mesmo tempo: cada uma gasta 64 MB
_trava = threading.Lock()
_busca: threading.Thread | None = None
_dado: bytes | None = None
_etag: dict[str, str] = {}
_vence = 0.0


def mapa() -> bytes | None:
    """O mapa que se tem. Se já passou o tempo, busca outro antes; com o GitHub lento, não espera muito por ele."""
    global _busca
    with _trava:
        if time.monotonic() >= _vence and not (_busca and _busca.is_alive()):
            _busca = threading.Thread(target=_atualiza, daemon=True)
            _busca.start()
        busca = _busca
    if busca:
        busca.join(4 if _dado else 40)
    return _dado


def _atualiza() -> None:
    global _vence
    try:
        for espera in (0, 1.5, 3) if _dado is None else (0,):
            time.sleep(espera)
            if any(_baixa(nome) for nome in NOMES):
                break
    finally:
        _vence = time.monotonic() + (ESPERA_S if _dado else 5)


def _baixa(nome: str) -> bool:
    global _dado, _etag
    cabecalhos = {"If-None-Match": _etag[nome]} if nome in _etag else {}
    novo = f"?h={int(time.time())}"  # endereço sempre novo: no meio de uma troca, o GitHub guarda por um tempo o "não existe"
    try:
        r = httpx.get(ORIGEM + nome + novo, headers=cabecalhos, follow_redirects=True, timeout=5)
    except httpx.HTTPError:
        return False
    if r.status_code == 304:
        return True
    if r.status_code != 200 or not cofre.parece_mapa(r.content):
        return False
    _dado, _etag = r.content, {nome: r.headers["etag"]} if "etag" in r.headers else {}
    return True
