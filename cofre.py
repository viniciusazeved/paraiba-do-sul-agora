"""Fecha e abre o arquivo do mapa. O mesmo código roda no computador que publica e no app que mostra.

Formato: marca (4 bytes), hora da publicação (8), sal (16), número de uso único (12) e a página, comprimida e
cifrada com AES-256-GCM. A chave sai da senha por scrypt, que gasta 64 MB e uma fração de segundo por tentativa.
"""

from __future__ import annotations

import hashlib
import os
import re
import unicodedata
import zlib

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

MARCA = b"MPS1"
CABECALHO = 40


def limpa(senha: str) -> str:
    """Só letras e números, sem acento nem maiúscula: no celular, a senha vale do jeito que for digitada."""
    return re.sub("[^a-z0-9]", "", unicodedata.normalize("NFKD", senha[:100]).casefold())


def chave_da_senha(senha: str, sal: bytes) -> bytes:
    return hashlib.scrypt(limpa(senha).encode(), salt=sal, n=2**16, r=8, p=1, maxmem=2**27, dklen=32)


def fecha(pagina: str, chave: bytes, sal: bytes, quando: float) -> bytes:
    unico = os.urandom(12)
    cabecalho = MARCA + int(quando).to_bytes(8, "big") + sal + unico
    return cabecalho + AESGCM(chave).encrypt(unico, zlib.compress(pagina.encode("utf-8"), 9), cabecalho)


def parece_mapa(dado: bytes) -> bool:
    return len(dado) > CABECALHO + 16 and dado[:4] == MARCA


def quando(dado: bytes) -> int:
    """Hora da publicação, em segundos (UTC). Fica à vista: a tela da senha a mostra."""
    return int.from_bytes(dado[4:12], "big")


def sal_de(dado: bytes) -> bytes:
    return dado[12:28]


def abre(dado: bytes, chave: bytes) -> str | None:
    """A página, ou None se a chave não é a deste arquivo."""
    try:
        return zlib.decompress(AESGCM(chave).decrypt(dado[28:40], dado[40:], dado[:40])).decode("utf-8")
    except InvalidTag:
        return None
