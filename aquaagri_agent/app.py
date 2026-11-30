import time
import uuid

from dotenv import load_dotenv

load_dotenv()

import pandas as pd
import streamlit as st
from ui import dashboard, theme
from ui.client import get_client

st.set_page_config(page_title="AquaAgri Maroc", layout="wide")
theme.inject()

PAGES = {"assistant": "Assistant", "dashboard": "Tableau de bord"}

SUGGESTIONS = [
    "Quelles tables sont disponibles dans le dataset Gold ?",
    "Montre le schéma de mart_dam_status",
    "Donne un aperçu de rpt_dam_latest",
    "Quelles stations ont le plus grand déficit pluviométrique ?",
]

CARDS = [
    ("Barrages", "État et remplissage des barrages (mart_dam_status, rpt_dam_latest)."),
    ("Pluviométrie", "Anomalies et cumuls annuels (mart_rainfall_anomaly, rpt_annual_rainfall)."),
    ("Débits", "Débits mensuels des cours d'eau (mart_river_flow_monthly)."),
    ("Stations", "Référentiel et déficits par station (dim_station, rpt_station_deficit)."),
]

# ---------- État ----------
if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())
    st.session_state.messages = []
st.session_state.setdefault("page", "assistant")

client = get_client()


def render_trace(tools: list, tables: list) -> None:
    if not tools and not tables:
        return
    with st.expander("Détails d'exécution"):
        st.markdown('<div class="trace-title">Appels d\'outils</div>', unsafe_allow_html=True)
        for t in tools:
            args = ", ".join(f"{k}={v}" for k, v in t["args"].items()) or "sans argument"
            st.markdown(
                f'<div class="trace-line"><code>{t["outil"]}</code> &nbsp; {args}</div>',
                unsafe_allow_html=True,
            )
        for tb in tables:
            st.markdown(
                f'<div class="trace-title" style="margin-top:0.9rem">Données : {tb["titre"]}</div>',
                unsafe_allow_html=True,
            )
            st.dataframe(pd.DataFrame(tb["rows"]), use_container_width=True, hide_index=True)


def go(page: str) -> None:
    st.session_state.page = page


# ---------- Sidebar ----------
with st.sidebar:
    theme.brand()

    st.markdown('<div class="side-label">Navigation</div>', unsafe_allow_html=True)
    for key, label in PAGES.items():
        active = st.session_state.page == key
        st.button(
            label, key=f"nav_{key}", use_container_width=True,
            type="primary" if active else "secondary",
            on_click=go, args=(key,),
        )

    st.markdown('<div class="side-label">Source</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="side-meta">Projet <code>aquaagri-maroc-516021</code><br>'
        "Dataset <code>aquaagri_marts</code><br>Accès lecture seule</div>",
        unsafe_allow_html=True,
    )

    st.markdown('<div class="side-label">Requêtes suggérées</div>', unsafe_allow_html=True)
    for i, s in enumerate(SUGGESTIONS):
        if st.button(s, use_container_width=True, key=f"sugg_{i}"):
            st.session_state.pending = s
            st.session_state.page = "assistant"
            st.rerun()

    st.markdown('<div class="side-label">Session</div>', unsafe_allow_html=True)
    if st.button("Nouvelle conversation", use_container_width=True):
        st.session_state.session_id = str(uuid.uuid4())
        st.session_state.messages = []
        st.session_state.page = "assistant"
        st.rerun()


# ---------- Page : tableau de bord ----------
if st.session_state.page == "dashboard":
    theme.hero(
        "Royaume du Maroc | Ressources en eau",
        "Tableau de bord",
        "Explorez les indicateurs Gold : barrages, pluviométrie, débits et déficits par station.",
    )
    dashboard.render()
    st.stop()

# ---------- Page : assistant ----------
theme.hero(
    "Royaume du Maroc | Ressources en eau",
    "Assistant AquaAgri",
    "Posez vos questions en langage naturel : l'agent interroge directement les données Gold.",
)

if not st.session_state.messages:
    cols = st.columns(4)
    for i, (title, desc) in enumerate(CARDS):
        with cols[i]:
            st.markdown(
                f'<div class="card"><h4>{title}</h4><p>{desc}</p></div>',
                unsafe_allow_html=True,
            )

for m in st.session_state.messages:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])
        if m["role"] == "assistant":
            if m.get("elapsed") is not None:
                st.caption(
                    f"Temps de réponse : {m['elapsed']:.1f} s | "
                    f"appels d'outils : {len(m.get('tools', []))}"
                )
            render_trace(m.get("tools", []), m.get("tables", []))

prompt = st.chat_input("Posez votre question sur les données AquaAgri")
prompt = prompt or st.session_state.pop("pending", None)

if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        start = time.perf_counter()
        with st.spinner("Interrogation de BigQuery"):
            try:
                reply = client.ask(st.session_state.session_id, prompt)
            except Exception as exc: # noqa: BLE001
                st.error(f"Erreur agent : {exc}")
                st.stop()
        elapsed = time.perf_counter() - start
        st.markdown(reply.text)
        st.caption(f"Temps de réponse : {elapsed:.1f} s | appels d'outils : {len(reply.tools)}")
        render_trace(reply.tools, reply.tables)

    st.session_state.messages.append(
        {
            "role": "assistant",
            "content": reply.text,
            "tools": reply.tools,
            "tables": reply.tables,
            "elapsed": elapsed,
        }
    )