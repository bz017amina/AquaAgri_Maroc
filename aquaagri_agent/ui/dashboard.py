import html

import altair as alt
import pandas as pd
import pydeck as pdk
import streamlit as st

from ui.data import LABELS, TABLES, load_table
from ui.theme import BLUE, BLUE_LIGHT, INK, TERRA

alt.data_transformers.disable_max_rows()

AGGS = {
    "Moyenne": "mean", "Somme": "sum", "Médiane": "median",
    "Maximum": "max", "Minimum": "min",
}
TIME_UNITS = {"Jour": "yearmonthdate", "Mois": "yearmonth", "Année": "year"}
ID_TOKENS = {"id", "code", "year", "annee", "année", "lat", "lon", "latitude",
             "longitude", "month", "mois", "num", "index", "lng", "long"}
LAT_TOKENS = {"lat", "latitude"}
LON_TOKENS = {"lon", "lng", "long", "longitude"}


def _tokens(name) -> set:
    return set(str(name).lower().split("_"))


def _is_id_like(name) -> bool:
    return bool(_tokens(name) & ID_TOKENS)


def fmt(v) -> str:
    if v is None or pd.isna(v):
        return "n/a"
    a = abs(v)
    if a >= 1e9:
        return f"{v / 1e9:.2f} Md"
    if a >= 1e6:
        return f"{v / 1e6:.2f} M"
    if a >= 1e4:
        return f"{v:,.0f}".replace(",", " ")
    if a >= 100:
        return f"{v:,.1f}".replace(",", " ")
    return f"{v:.2f}"


def kpi(col, label: str, value: str, sub: str = "") -> None:
    col.markdown(
        f'<div class="kpi"><div class="kpi-label">{html.escape(label)}</div>'
        f'<div class="kpi-value">{html.escape(value)}</div>'
        f'<div class="kpi-sub">{html.escape(sub)}</div></div>',
        unsafe_allow_html=True,
    )


def panel(title: str, subtitle: str = ""):
    box = st.container(border=True)
    box.markdown(
        f'<div class="chart-title">{html.escape(title)}</div>'
        f'<div class="chart-sub">{html.escape(subtitle)}</div>',
        unsafe_allow_html=True,
    )
    return box


def style(chart):
    return (
        chart.configure_view(strokeWidth=0)
        .configure_axis(
            labelColor="#64748B", titleColor="#475569", gridColor="#EEF0F4",
            domainColor="#E2E5EA", tickColor="#E2E5EA",
            labelFont="Inter", titleFont="Inter", titleFontWeight=500,
            labelFontSize=11, titleFontSize=11,
        )
    )


def _vgradient(top: str, bottom: str):
    """Degrade vertical : `bottom` en bas, `top` en haut."""
    return alt.Gradient(
        gradient="linear",
        stops=[alt.GradientStop(color=bottom, offset=0), alt.GradientStop(color=top, offset=1)],
        x1=1, x2=1, y1=1, y2=0,
    )


# ---------------------------------------------------------------- cartes de situation
def entity_cards(df, dim, measure, agg, agg_label, topn) -> None:
    g = df.groupby(dim, dropna=True)[measure].agg(agg).dropna().sort_values(ascending=False)
    if g.empty:
        return
    n = min(topn, 8)
    top = g.head(n)
    ref = float(g.mean())
    vmax = float(g.max())

    st.markdown(
        f'<div class="section-title">Situation par {html.escape(str(dim))}</div>',
        unsafe_allow_html=True,
    )
    st.caption(
        f"{agg_label} de {measure}, {n} premières entités. "
        "L'écart est calculé par rapport à la moyenne de toutes les entités."
    )

    for start in range(0, len(top), 4):
        cols = st.columns(4)
        for col, (name, val) in zip(cols, list(top.items())[start:start + 4]):
            width = max(0.0, min(100.0, 100 * val / vmax)) if vmax > 0 else 0.0
            if ref:
                delta = (val / ref - 1) * 100
                cls = "up" if delta >= 0 else "down"
                delta_txt = f"{delta:+.0f} %"
            else:
                cls, delta_txt = "up", ""
            rank = list(g.index).index(name) + 1
            col.markdown(
                f'<div class="ecard">'
                f'<div class="ecard-head"><span class="ecard-rank">{rank:02d}</span>'
                f'<span class="ecard-delta {cls}">{html.escape(delta_txt)}</span></div>'
                f'<div class="ecard-name" title="{html.escape(str(name))}">{html.escape(str(name))}</div>'
                f'<div class="ecard-value">{html.escape(fmt(val))}</div>'
                f'<div class="ecard-bar"><div class="ecard-fill" style="width:{width:.0f}%"></div></div>'
                f'</div>',
                unsafe_allow_html=True,
            )


# ---------------------------------------------------------------- carte geographique
def _coord_cols(df):
    lat = next((c for c in df.columns
                if _tokens(c) & LAT_TOKENS and pd.api.types.is_numeric_dtype(df[c])), None)
    lon = next((c for c in df.columns
                if _tokens(c) & LON_TOKENS and pd.api.types.is_numeric_dtype(df[c])), None)
    return lat, lon


def _with_coords(df):
    """Retourne (df, lat, lon, cle) ou None. Cherche dans dim_station si besoin."""
    lat, lon = _coord_cols(df)
    if lat and lon:
        key = next((c for c in df.columns if "station" in str(c).lower() and c not in (lat, lon)), None)
        return df, lat, lon, key
    try:
        dim = load_table("dim_station")
    except Exception: # noqa: BLE001
        return None
    dlat, dlon = _coord_cols(dim)
    if not (dlat and dlon):
        return None
    common = [c for c in df.columns if c in dim.columns and c not in (dlat, dlon)]
    if not common:
        return None
    key = (
        next((c for c in common if "station" in str(c).lower()), None)
        or next((c for c in common if str(c).lower().endswith(("_id", "_code"))), None)
        or common[0]
    )
    coords = dim[[key, dlat, dlon]].drop_duplicates(subset=[key])
    merged = df.merge(coords, on=key, how="inner")
    if merged.empty:
        return None
    return merged, dlat, dlon, key


def geo_map(df, measure, agg, agg_label, dim) -> None:
    geo = _with_coords(df)
    if geo is None:
        return
    gdf, lat, lon, key = geo
    label_col = dim if dim and dim in gdf.columns else key

    pts = gdf.copy()
    pts[lat] = pd.to_numeric(pts[lat], errors="coerce")
    pts[lon] = pd.to_numeric(pts[lon], errors="coerce")
    pts = pts[pts[lat].between(-90, 90) & pts[lon].between(-180, 180)]
    pts["_label"] = pts[label_col].astype(str) if label_col else "Point"
    pts = pts.dropna(subset=[lat, lon])
    if measure:
        pts = pts.dropna(subset=[measure])
    if pts.empty:
        return

    if measure:
        g = pts.groupby([lat, lon], as_index=False).agg(
            value=(measure, agg), label=("_label", "first")
        )
    else:
        g = pts.groupby([lat, lon], as_index=False).agg(label=("_label", "first"))
        g["value"] = 1.0
    g = g.rename(columns={lat: "lat", lon: "lon"})

    vmin, vmax = float(g["value"].min()), float(g["value"].max())
    if measure and vmax > vmin:
        g["radius"] = 7000 + 23000 * (g["value"] - vmin) / (vmax - vmin)
    else:
        g["radius"] = 14000
    g["value_txt"] = g["value"].map(fmt) if measure else ""

    st.markdown('<div class="section-title">Carte</div>', unsafe_allow_html=True)
    subtitle = (
        f"{agg_label} de {measure}, la taille du point suit la valeur"
        if measure else "Localisation des points"
    )
    box = panel(f"{len(g)} emplacements", subtitle)

    layer = pdk.Layer(
        "ScatterplotLayer",
        data=g,
        get_position=["lon", "lat"],
        get_radius="radius",
        get_fill_color=[42, 63, 191, 150],
        get_line_color=[255, 255, 255, 255],
        line_width_min_pixels=1.5,
        stroked=True,
        pickable=True,
    )
    view = pdk.ViewState(
        latitude=float(g["lat"].mean()), longitude=float(g["lon"].mean()), zoom=5, pitch=0
    )
    tooltip = {
        "html": "<b>{label}</b><br/>{value_txt}",
        "style": {"backgroundColor": "#0F172A", "color": "white", "fontSize": "12px"},
    }
    box.pydeck_chart(
        pdk.Deck(layers=[layer], initial_view_state=view, map_style="light", tooltip=tooltip),
        use_container_width=True,
    )


# ---------------------------------------------------------------- page
def render() -> None:
    bar = st.container(border=True)
    c1, c2, c3 = bar.columns([2, 2, 1.2])
    table = c1.selectbox("Table", TABLES, format_func=lambda t: LABELS[t])
    try:
        with st.spinner("Chargement depuis BigQuery"):
            df = load_table(table)
    except Exception as exc: # noqa: BLE001
        st.error(f"Impossible de charger {table} : {exc}")
        return
    if df.empty:
        st.info("Cette table ne contient aucune ligne.")
        return

    num = df.select_dtypes("number").columns.tolist()
    dates = df.select_dtypes(include=["datetime", "datetimetz"]).columns.tolist()
    cats = [c for c in df.columns if c not in num + dates and 1 < df[c].nunique() <= 500]
    measures = [c for c in num if not _is_id_like(c)]

    if not measures:
        st.info("Aucune mesure numérique dans cette table.")
        geo_map(df, None, None, None, cats[0] if cats else None)
        st.dataframe(df, use_container_width=True, hide_index=True)
        return

    measure = c2.selectbox("Mesure", measures)
    agg_label = c3.selectbox("Agrégation", list(AGGS))
    agg = AGGS[agg_label]

    d1, d2, d3, d4 = bar.columns([2, 1.3, 1.2, 1.2])
    dim = d1.selectbox("Dimension", cats) if cats else None
    unit_label = d2.selectbox("Granularité", list(TIME_UNITS), index=1) if dates else None
    topn = d3.slider("Top N", 3, 20, 10)
    bins = d4.slider("Classes", 5, 60, 25)

    with bar.expander("Filtre"):
        fcol = st.selectbox("Filtrer sur la colonne", ["Aucun"] + cats)
        if fcol != "Aucun":
            values = sorted(df[fcol].dropna().astype(str).unique())
            chosen = st.multiselect("Valeurs", values, default=values)
            df = df[df[fcol].astype(str).isin(chosen)]
    if df.empty:
        st.warning("Le filtre ne retourne aucune ligne.")
        return

    s = df[measure].dropna()
    if s.empty:
        st.warning(f"La colonne {measure} ne contient que des valeurs manquantes.")
        return

    # ---------- Indicateurs ----------
    st.write("")
    k = st.columns(5)
    period = (
        f"{df[dates[0]].min():%d/%m/%Y} au {df[dates[0]].max():%d/%m/%Y}"
        if dates else f"{len(df.columns)} colonnes"
    )
    kpi(k[0], "Enregistrements", f"{len(df):,}".replace(",", " "), period)
    kpi(k[1], f"{agg_label} : {measure}", fmt(s.agg(agg)), f"min {fmt(s.min())} | max {fmt(s.max())}")
    kpi(k[2], f"Médiane : {measure}", fmt(s.median()), f"écart-type {fmt(s.std())}")
    nulls = int(df[measure].isna().sum())
    kpi(k[3], "Valeurs manquantes", f"{100 * nulls / len(df):.1f} %", f"{nulls} sur {len(df)}")
    if dim:
        kpi(k[4], f"{dim} distincts", str(df[dim].nunique()), "valeurs uniques")
    else:
        kpi(k[4], "Mesures numériques", str(len(measures)), "colonnes analysables")

    # ---------- Cartes de situation ----------
    if dim:
        entity_cards(df, dim, measure, agg, agg_label, topn)

    # ---------- Carte geographique ----------
    geo_map(df, measure, agg, agg_label, dim)

    # ---------- Distribution et tendance ----------
    st.markdown('<div class="section-title">Distribution et tendance</div>', unsafe_allow_html=True)
    a1, a2 = st.columns(2)

    with a1:
        box = panel(f"Distribution de {measure}", "Histogramme, la ligne pointillée marque la moyenne")
        bin_ = alt.Bin(maxbins=bins)
        hist = (
            alt.Chart(df)
            .mark_bar(color=BLUE, cornerRadiusTopLeft=2, cornerRadiusTopRight=2)
            .encode(
                x=alt.X(measure, type="quantitative", bin=bin_, title=measure),
                y=alt.Y("count()", title="Fréquence"),
                tooltip=[alt.Tooltip(measure, type="quantitative", bin=bin_, title=measure),
                         alt.Tooltip("count()", title="Fréquence")],
            )
        )
        mean_rule = (
            alt.Chart(pd.DataFrame({"m": [float(s.mean())]}))
            .mark_rule(color=TERRA, strokeDash=[5, 4], strokeWidth=1.8)
            .encode(x=alt.X("m:Q"))
        )
        box.altair_chart(style((hist + mean_rule).properties(height=300)), use_container_width=True)

    with a2:
        if dates:
            unit = TIME_UNITS[unit_label]
            box = panel(f"Évolution de {measure}", f"{agg_label} par {unit_label.lower()}")
            ts = alt.Chart(df).encode(
                x=alt.X(dates[0], type="temporal", timeUnit=unit, title=None),
                y=alt.Y(measure, type="quantitative", aggregate=agg, title=f"{agg_label} : {measure}"),
                tooltip=[alt.Tooltip(dates[0], type="temporal", timeUnit=unit, title="Période"),
                         alt.Tooltip(measure, type="quantitative", aggregate=agg, title=agg_label)],
            )
            area = ts.mark_area(color=_vgradient("rgba(42,63,191,0.22)", "rgba(42,63,191,0.0)"))
            line = ts.mark_line(
                color=BLUE, strokeWidth=2.2,
                point=alt.OverlayMarkDef(filled=True, fill="white", stroke=BLUE, strokeWidth=1.6, size=36),
            )
            box.altair_chart(style((area + line).properties(height=300)), use_container_width=True)
        elif len(measures) >= 2:
            other = measures[1] if measures[0] == measure else measures[0]
            box = panel(f"{measure} selon {other}", "Chaque point est une ligne de la table")
            sc = (
                alt.Chart(df)
                .mark_circle(color=BLUE, opacity=0.55, size=60)
                .encode(
                    x=alt.X(other, type="quantitative"),
                    y=alt.Y(measure, type="quantitative"),
                    tooltip=[alt.Tooltip(other, type="quantitative"),
                             alt.Tooltip(measure, type="quantitative")],
                )
                .properties(height=300)
            )
            box.altair_chart(style(sc), use_container_width=True)
        else:
            panel("Tendance", "Pas de colonne date dans cette table")

    # ---------- Classement ----------
    if dim:
        st.markdown('<div class="section-title">Classement</div>', unsafe_allow_html=True)
        box = panel(f"Top {topn} par {dim}", f"{agg_label} de {measure}")
        g = (
            df.groupby(dim, dropna=True)[measure].agg(agg)
            .sort_values(ascending=False).head(topn).reset_index()
        )
        g["rang"] = range(1, len(g) + 1)
        base = alt.Chart(g).encode(
            y=alt.Y(dim, type="nominal", sort="-x", title=None),
            x=alt.X(measure, type="quantitative", title=f"{agg_label} : {measure}"),
        )
        bars = base.mark_bar(cornerRadiusTopRight=3, cornerRadiusBottomRight=3).encode(
            color=alt.condition("datum.rang == 1", alt.value(BLUE), alt.value(BLUE_LIGHT)),
            tooltip=[alt.Tooltip(dim, type="nominal"),
                     alt.Tooltip(measure, type="quantitative", format=",.2f")],
        )
        labels = base.mark_text(align="left", dx=5, color=INK, fontSize=11, fontWeight=600).encode(
            text=alt.Text(measure, type="quantitative", format=",.1f")
        )
        box.altair_chart(
            style((bars + labels).properties(height=max(220, 28 * len(g) + 40))),
            use_container_width=True,
        )

    # ---------- Donnees ----------
    st.markdown('<div class="section-title">Données</div>', unsafe_allow_html=True)
    with st.expander("Afficher les données brutes"):
        st.dataframe(df, use_container_width=True, hide_index=True, height=320)
    st.download_button(
        "Télécharger en CSV",
        df.to_csv(index=False).encode("utf-8"),
        file_name=f"{table}.csv",
        mime="text/csv",
    )
    st.caption("Source : BigQuery, dataset aquaagri_marts. Les 5 000 premières lignes de chaque table sont chargées.")