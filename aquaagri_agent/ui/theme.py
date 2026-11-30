import base64

import streamlit as st

INK = "#0F172A"
BLUE = "#2A3FBF"        # bleu Majorelle, couleur d'accent unique
BLUE_LIGHT = "#B8C3F3"
TERRA = "#C8553D"       # terracotta, repere ponctuel
GOLD = "#D69A2D"
TEAL = "#0F8A5F"
PALETTE = [BLUE, BLUE_LIGHT, TERRA, GOLD, TEAL, INK]


def _uri(svg: str) -> str:
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode("utf-8")).decode("ascii")


# Logo : goutte d'eau blanche, etoile a 8 branches (motif zellige) decoupee dedans
LOGO_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" width="__S__" height="__S__" viewBox="0 0 48 48">'
    '<rect width="48" height="48" rx="12" fill="#2A3FBF"/>'
    '<path d="M24 8C24 8 12.5 20.5 12.5 29.2a11.5 11.5 0 0 0 23 0C35.5 20.5 24 8 24 8Z" fill="#FFFFFF"/>'
    '<rect x="19" y="24" width="10" height="10" fill="#2A3FBF"/>'
    '<rect x="19" y="24" width="10" height="10" fill="#2A3FBF" transform="rotate(45 24 29)"/>'
    "</svg>"
)


def logo_img(size: int = 40) -> str:
    uri = _uri(LOGO_SVG.replace("__S__", str(size)))
    return f'<img src="{uri}" width="{size}" height="{size}" alt="AquaAgri Maroc"/>'


CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

:root {
    --bg: #F6F7F9;
    --surface: #FFFFFF;
    --line: #E6E8EC;
    --text: #0F172A;
    --muted: #64748B;
    --blue: #2A3FBF;
    --blue-soft: #EEF1FD;
    --terra: #C8553D;
    --green: #0F8A5F;
}

html, body, [class*="css"], .stMarkdown, button, input, textarea {
    font-family: 'Inter', sans-serif !important;
    font-feature-settings: "cv11", "ss01";
}
.stApp { background: var(--bg); }
#MainMenu, footer, header [data-testid="stToolbar"] { visibility: hidden; }
header[data-testid="stHeader"] { background: transparent; }
.block-container { max-width: 1180px; padding-top: 2.2rem; padding-bottom: 6rem; }

/* ---------- En-tete de page ---------- */
.ph { margin-bottom: 1.6rem; padding-bottom: 1.3rem; border-bottom: 1px solid var(--line); }
.ph-top { display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.7rem; }
.crumb { font-size: 0.72rem; font-weight: 600; letter-spacing: 0.1em; text-transform: uppercase; color: var(--muted); }
.ph-title { font-size: 1.9rem; font-weight: 700; color: var(--text); letter-spacing: -0.03em; line-height: 1.15; margin: 0; }
.ph-sub { color: var(--muted); font-size: 0.94rem; margin: 0.45rem 0 0; max-width: 640px; line-height: 1.55; }
.status {
    display: inline-flex; align-items: center; gap: 7px; white-space: nowrap;
    font-size: 0.73rem; font-weight: 600; color: #067647;
    background: #ECFDF3; border: 1px solid #ABEFC6; padding: 4px 11px; border-radius: 999px;
}
.status::before { content: ""; width: 6px; height: 6px; border-radius: 50%; background: #12B76A; }

/* ---------- Sidebar ---------- */
section[data-testid="stSidebar"] { background: #FFFFFF; border-right: 1px solid var(--line); }
section[data-testid="stSidebar"] * { color: #334155; }
.brand-row { display: flex; align-items: center; gap: 0.7rem; padding-bottom: 1rem; border-bottom: 1px solid var(--line); }
.brand-row img { border-radius: 10px; }
.brand { font-size: 1.05rem; font-weight: 700; color: var(--text) !important; letter-spacing: -0.02em; line-height: 1.2; }
.brand-sub { font-size: 0.74rem; color: var(--muted) !important; }
.side-label {
    font-size: 0.66rem; font-weight: 600; letter-spacing: 0.1em; text-transform: uppercase;
    color: #94A3B8 !important; margin: 1.5rem 0 0.5rem;
}
.side-meta { font-size: 0.8rem; line-height: 1.75; color: var(--muted) !important; }
.side-meta code { background: #F1F3F7; color: #334155; padding: 1px 7px; border-radius: 6px; }
section[data-testid="stSidebar"] .stButton > button {
    background: transparent; border: 1px solid var(--line); color: #334155;
    text-align: left; justify-content: flex-start;
    font-size: 0.82rem; font-weight: 500; border-radius: 10px; padding: 0.5rem 0.8rem;
}
section[data-testid="stSidebar"] .stButton > button:hover { background: #F3F5F9; border-color: #CBD2DC; }
section[data-testid="stSidebar"] .stButton > button[kind="primary"],
section[data-testid="stSidebar"] .stButton > button[data-testid="stBaseButton-primary"] {
    background: var(--blue-soft); border-color: transparent; font-weight: 600;
}
section[data-testid="stSidebar"] .stButton > button[kind="primary"] *,
section[data-testid="stSidebar"] .stButton > button[data-testid="stBaseButton-primary"] * { color: var(--blue) !important; }

/* ---------- Champs ---------- */
[data-baseweb="select"] > div, [data-baseweb="input"] > div { border-radius: 10px !important; }
[data-testid="stChatInput"] { border-radius: 14px; }

/* ---------- Accueil assistant et chat ---------- */
.card {
    background: var(--surface); border: 1px solid var(--line); border-radius: 12px;
    padding: 1rem 1.1rem; height: 100%; transition: border-color .15s ease;
}
.card:hover { border-color: var(--blue); }
.card h4 { margin: 0 0 0.35rem; font-size: 0.92rem; color: var(--text); font-weight: 600; }
.card p { margin: 0; font-size: 0.82rem; color: var(--muted); line-height: 1.55; }

[data-testid="stChatMessage"] {
    background: var(--surface); border: 1px solid var(--line); border-radius: 12px;
    padding: 1rem 1.15rem; margin-bottom: 0.75rem;
}
[data-testid="stChatMessageAvatarAssistant"] { background: var(--blue) !important; }
[data-testid="stChatMessageAvatarUser"] { background: #0F172A !important; }
[data-testid="stExpander"] { border: 1px solid var(--line); border-radius: 12px; background: var(--surface); }
.trace-title { font-size: 0.72rem; font-weight: 600; color: var(--blue); text-transform: uppercase; letter-spacing: 0.08em; }
.trace-line { font-size: 0.82rem; color: #334155; margin: 0.15rem 0; }
.trace-line code { background: #F1F3F7; padding: 1px 7px; border-radius: 6px; }

/* ---------- Tableau de bord ---------- */
.kpi {
    background: var(--surface); border: 1px solid var(--line); border-radius: 12px;
    padding: 1rem 1.15rem; height: 100%;
}
.kpi-label { font-size: 0.72rem; font-weight: 500; color: var(--muted); letter-spacing: 0.01em; }
.kpi-value {
    font-size: 1.85rem; font-weight: 700; color: var(--text); letter-spacing: -0.035em;
    margin: 0.4rem 0 0.25rem; font-variant-numeric: tabular-nums; line-height: 1.1;
}
.kpi-sub { font-size: 0.74rem; color: #94A3B8; }

.chart-title { font-size: 0.95rem; font-weight: 600; color: var(--text); letter-spacing: -0.01em; }
.chart-sub { font-size: 0.78rem; color: var(--muted); margin-bottom: 0.5rem; }
.section-title {
    display: flex; align-items: center; gap: 0.9rem; font-size: 0.95rem; font-weight: 600;
    color: var(--text); letter-spacing: -0.01em; margin: 2rem 0 0.9rem;
}
.section-title::after { content: ""; flex: 1; height: 1px; background: var(--line); }

[data-testid="stMain"] [data-testid="stVerticalBlockBorderWrapper"],
section.main [data-testid="stVerticalBlockBorderWrapper"] {
    background: var(--surface); border-radius: 12px; border-color: var(--line);
}

/* ---------- Cartes de situation ---------- */
.ecard {
    background: var(--surface); border: 1px solid var(--line); border-radius: 12px;
    padding: 0.95rem 1.05rem; margin-bottom: 0.85rem;
}
.ecard-head { display: flex; justify-content: space-between; align-items: center; }
.ecard-rank { font-size: 0.7rem; font-weight: 600; color: #94A3B8; font-variant-numeric: tabular-nums; letter-spacing: 0.06em; }
.ecard-delta { font-size: 0.7rem; font-weight: 600; padding: 2px 8px; border-radius: 999px; }
.ecard-delta.up { color: #067647; background: #ECFDF3; }
.ecard-delta.down { color: #B42318; background: #FEF3F2; }
.ecard-name {
    font-size: 0.86rem; font-weight: 600; color: var(--text); margin: 0.55rem 0 0.15rem;
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.ecard-value { font-size: 1.45rem; font-weight: 700; color: var(--text); letter-spacing: -0.03em; font-variant-numeric: tabular-nums; }
.ecard-bar { height: 4px; background: #EEF0F4; border-radius: 999px; margin-top: 0.7rem; overflow: hidden; }
.ecard-fill { height: 100%; background: var(--blue); border-radius: 999px; }
</style>
"""


def inject() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def brand() -> None:
    st.markdown(
        '<div class="brand-row">' + logo_img(38) +
        '<div><div class="brand">AquaAgri</div>'
        '<div class="brand-sub">Maroc | Eau et agriculture</div></div></div>',
        unsafe_allow_html=True,
    )


def hero(kicker: str, title: str, subtitle: str) -> None:
    st.markdown(
        '<div class="ph">'
        f'<div class="ph-top"><span class="crumb">{kicker}</span>'
        '<span class="status">Agent connecté</span></div>'
        f'<div class="ph-title">{title}</div>'
        f'<p class="ph-sub">{subtitle}</p></div>',
        unsafe_allow_html=True,
    )