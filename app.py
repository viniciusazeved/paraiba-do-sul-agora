"""Paraíba do Sul agora: abre, com senha, o mapa que o computador do projeto calcula e publica a cada hora.

O mapa chega aqui cifrado (ver cofre.py). Nem a senha nem a chave ficam neste repositório ou nas configurações do
app: sem a senha certa, não há o que mostrar.
"""

from __future__ import annotations

import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import streamlit as st

import cofre
import deposito

GUARDADO = "mapa_ps"  # nome, no navegador, da chave de quem pediu para lembrar do aparelho; a página do mapa a apaga
BRASILIA = timezone(timedelta(hours=-3))
TITULO = "Paraíba do Sul agora"

ESTILO = """<style>
.st-key-porta {max-width: 25rem; margin: 9vh auto 0;}
.st-key-porta h1 {font-size: 2.1rem; line-height: 1.1; font-weight: 600; padding: 0 0 .3rem;}
[data-testid="stHeader"] {background: none;}
[data-testid="InputInstructions"] {display: none;}
</style>"""
TELA_CHEIA = """<style>
[data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stStatusWidget"] {display: none !important;}
[data-testid="stMain"] {overflow: hidden;}
.st-key-porta {display: none;}
[data-testid="stMainBlockContainer"] {padding: 0; max-width: none;}
.st-key-mapa iframe {position: fixed; inset: 0; width: 100vw !important; height: 100vh !important;
  height: 100dvh !important; border: 0; background: #eef1ec;}
</style>"""
SEM_PRESSA = """<style>
.st-key-porta {animation: aparece 0s 2s both}
@keyframes aparece {from {visibility: hidden} to {visibility: visible}}
</style>"""

# Lê a chave guardada no navegador. O servidor não a recebe de outro jeito: a hospedagem retira os cookies dos pedidos.
# E devolve à moldura da hospedagem a altura da janela: em tela larga, com ?embed=true, a regra dela dá 150 pixels.
APARELHO = st.components.v2.component(
    "aparelho",
    js=f"""export default ({{ setStateValue }}) => {{
      let chave = "";
      try {{ chave = localStorage.getItem("{GUARDADO}") || ""; }} catch (e) {{}}
      try {{
        for (const q of parent.document.querySelectorAll("iframe"))
          if (q.contentWindow === window) q.parentElement.parentElement.style.minHeight = "100svh";
      }} catch (e) {{}}
      setStateValue("chave", chave);
    }}""",
)


def pagina(dado: bytes, chave: bytes) -> str | None:
    """A página aberta, guardada na sessão para não ser decifrada a cada passo; None se a chave não serve."""
    versao, texto = st.session_state.get("aberta", (None, None))
    if versao != dado[:cofre.CABECALHO]:
        texto = cofre.abre(dado, chave)
        if texto:
            st.session_state.aberta = (dado[:cofre.CABECALHO], texto)
    return texto


def chave_do_aparelho() -> tuple[bytes | None, bool]:
    """A chave guardada, se houver, e se o navegador já respondeu. A resposta dele roda o app de novo."""
    lida = APARELHO(key="aparelho", on_chave_change=lambda: None).chave
    try:
        chave = bytes.fromhex(lida or "")
    except ValueError:
        chave = b""
    return chave if len(chave) == 32 else None, lida is not None


def por_extenso(segundos: int) -> str:
    t, hoje = datetime.fromtimestamp(segundos, BRASILIA), datetime.now(BRASILIA).date()
    dia = {0: "hoje", 1: "ontem"}.get((hoje - t.date()).days, f"em {t:%d/%m}")
    return f"{dia}, às {t:%H:%M}"


def entra(dado: bytes) -> None:
    """Confere a senha digitada. Roda antes da tela, e por isso nada que chegue no meio desfaz a entrada."""
    s = st.session_state
    if not cofre.limpa(s.senha):
        s.aviso = "Digite a senha."
        return
    with deposito.porteiro:
        chave = cofre.chave_da_senha(s.senha, cofre.sal_de(dado))
    if pagina(dado, chave):
        s.update(chave=chave, guardar=s.lembrar, aviso=None)
    else:
        time.sleep(1)
        s.aviso = "Senha incorreta."


def porta(dado: bytes, aviso: str | None) -> None:
    with st.container(key="porta"):
        st.title(TITULO, anchor=False)
        st.write("Vazão calculada a cada hora no rio Paraíba do Sul e em 933 trechos dos seus afluentes.")
        with st.form("entrada", border=False):
            st.text_input("Senha", type="password", autocomplete="current-password", max_chars=100, key="senha")
            st.checkbox("Lembrar neste aparelho", value=True, key="lembrar")
            st.form_submit_button("Abrir o mapa", type="primary", width="stretch", on_click=entra, args=(dado,))
        if aviso:
            st.error(aviso)
        st.caption(f"Última atualização: {por_extenso(cofre.quando(dado))}.")


@st.fragment(run_every=1.5 * deposito.ESPERA_S)
def vigia(versao: bytes) -> None:
    """De tempos em tempos, vê se chegou hora nova; se chegou, mostra."""
    dado = deposito.mapa()
    if dado and dado[:cofre.CABECALHO] != versao:
        st.rerun()


def mapa(texto: str, chave: bytes, versao: bytes) -> None:
    guardar = st.session_state.get("guardar")
    if guardar is not None:
        ordem = f'setItem("{GUARDADO}","{chave.hex()}")' if guardar else f'removeItem("{GUARDADO}")'
        texto = texto.replace("<body>", f"<body>\n<script>try{{localStorage.{ordem}}}catch(e){{}}</script>", 1)
    st.html(TELA_CHEIA)
    with st.container(key="mapa"):
        st.iframe(texto, height=800, alt="Mapa da vazão calculada nesta hora, na bacia do Paraíba do Sul")
    st.session_state.guardar = None  # uma vez por entrada: quem mandar esquecer não volta a ser lembrado
    vigia(versao)


st.set_page_config(page_title=TITULO, page_icon=str(Path(__file__).parent / "icone.png"), layout="wide")
st.html(ESTILO)
with st.spinner("Baixando o mapa"):
    atual = deposito.mapa()
if atual is None:
    with st.container(key="porta"):
        st.title(TITULO, anchor=False)
        st.write("O mapa não pôde ser baixado agora.")
        st.button("Tentar de novo", type="primary")
else:
    chave, respondeu = st.session_state.get("chave"), True
    if not chave:
        chave, respondeu = chave_do_aparelho()
    texto = pagina(atual, chave) if chave else None
    if texto:
        st.session_state.chave = chave
        mapa(texto, chave, atual[: cofre.CABECALHO])
    else:
        if not respondeu:  # talvez o aparelho tenha a chave: por enquanto a porta não aparece
            st.html(SEM_PRESSA)
        porta(atual, st.session_state.get("aviso") or ("A senha mudou. Digite a nova." if chave else None))
