"""
Clima no Brasil, 2007-2026: temperatura, chuva, queimadas e desmatamento por estado.

Rodar:  streamlit run app/app.py
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

DADOS = Path(__file__).resolve().parent.parent / "data" / "processed"

# ------------------------------------------------------------------ paleta
AZUL, LARANJA, VERDE_AGUA = "#257de0", "#f47230", "#00b894"
TEXTO, TEXTO_2, GRADE, EIXO = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
DIVERGENTE = [[0, "#0e3d7e"], [0.25, "#519ced"], [0.5, "#efefef"],
              [0.75, "#f08a8a"], [1, "#b02a2b"]]
SEQ_FOGO = [[0, "#fdeee5"], [0.35, "#f9b48f"], [0.7, "#f47230"], [1, "#9c3c0c"]]
SEQ_VERDE = [[0, "#eef7ee"], [0.5, "#5fbf6c"], [1, "#00611a"]]

st.set_page_config(page_title="Clima no Brasil 2007-2026", page_icon="🌡️", layout="wide")


@st.cache_data
def carregar():
    d = {n: pd.read_csv(DADOS / f"{n}.csv") for n in [
        "painel_uf_ano", "brasil_ano", "tendencia_uf", "fogo_seca_uf_ano",
        "prodes_vs_focos", "clima_uf_mes", "focos_uf_mes", "prodes_cerrado_uf_ano",
        "estacoes_tendencia", "mapbiomas_uf_ano"]}
    geo = json.loads((DADOS / "br_uf.geojson").read_text())
    res = json.loads((DADOS / "resultados.json").read_text())
    return d, geo, res


D, GEO, RES = carregar()
P = D["painel_uf_ano"]
NOMES = P.drop_duplicates("uf").set_index("uf")["nome"].to_dict()


def layout(fig: go.Figure, altura: int = 380, **kw) -> go.Figure:
    fig.update_layout(
        height=altura, margin=dict(l=8, r=8, t=36, b=8),
        paper_bgcolor="white", plot_bgcolor="white",
        font=dict(family="Inter, system-ui, sans-serif", color=TEXTO, size=13),
        hoverlabel=dict(bgcolor="white", font_color=TEXTO, bordercolor=EIXO),
        legend=dict(orientation="h", y=1.08, x=0, font_color=TEXTO_2), **kw)
    fig.update_xaxes(showgrid=False, linecolor=EIXO, tickfont_color=TEXTO_2,
                     title_font_color=TEXTO_2)
    fig.update_yaxes(gridcolor=GRADE, zeroline=True, zerolinecolor=EIXO,
                     tickfont_color=TEXTO_2, title_font_color=TEXTO_2)
    return fig


def fmt(x: float, casas: int = 1, sinal: bool = False) -> str:
    s = f"{x:+.{casas}f}" if sinal else f"{x:.{casas}f}"
    return s.replace(".", ",")


# ------------------------------------------------------------------ cabeçalho
st.title("Clima no Brasil, 2007 a 2026")
st.caption("Temperatura e chuva (INMET), queimadas e desmatamento (INPE), uso do solo "
           "(MapBiomas). Recorte por estado. Projeto de análise de dados.")

t = RES["tendencia_temp_brasil"]
fc = RES["fogo_chuva"]
k1, k2, k3, k4 = st.columns(4)
k1.metric("Aquecimento médio", f"{fmt(t['por_decada'], 2, True)} °C/década",
          help=f"Tendência linear da anomalia média dos estados, 2007-2026. "
               f"IC 95%: {fmt(t['ic95'][0], 2)} a {fmt(t['ic95'][1], 2)} °C.")
k1.caption(f"IC 95%: {fmt(t['ic95'][0], 2)} a {fmt(t['ic95'][1], 2)} °C/década")
k2.metric("Ano mais quente da série", f"{RES['anos_mais_quentes'][0][0]}")
k2.caption(f"{fmt(RES['anos_mais_quentes'][0][1], 2, True)} °C acima da média 2008-2020")
k3.metric("Estados com tendência de alta", f"{RES['estados_com_tendencia_positiva']} de "
          f"{RES['estados_avaliados']}")
k3.caption(f"{RES['estados_tendencia_significativa']} com significância estatística "
           f"(p < 0,05)")
k4.metric("Estação seca 30% mais seca", f"+{fmt(100 * fc['efeito_seca_30pct'], 0)}% de focos")
k4.caption("efeito estimado no mesmo estado, jul-out")

abas = st.tabs(["Mapa", "Temperatura", "Fogo, chuva e desmatamento", "Uso do solo",
                "Metodologia"])

# ================================================================== MAPA
METRICAS = {
    "Anomalia de temperatura (°C)": ("temp_anom", DIVERGENTE, True, "°C"),
    "Anomalia de chuva (%)": ("chuva_anom_pct", DIVERGENTE[::-1], True, "%"),
    "Dias com máxima ≥ 35 °C (média das estações)": ("dias_35", SEQ_FOGO, False, "dias"),
    "Focos de calor por mil km²": ("focos_por_mil_km2", SEQ_FOGO, False, "focos/mil km²"),
    "Perda de vegetação nativa (km²)": ("perda_veg_nativa_km2", SEQ_FOGO, False, "km²"),
    "Vegetação nativa (% da área)": ("pct_veg_nativa", SEQ_VERDE, False, "%"),
    "Tendência de temperatura (°C/década)": ("tend_temp_decada", SEQ_FOGO, False, "°C/déc."),
}
with abas[0]:
    c1, c2 = st.columns([2, 1])
    nome_m = c1.selectbox("Indicador", list(METRICAS), index=0)
    col, escala, diverge, unid = METRICAS[nome_m]
    eh_tend = col == "tend_temp_decada"
    anos_ok = sorted(P.dropna(subset=[col]).ano.unique()) if not eh_tend else [2026]
    ano = c2.select_slider("Ano", options=anos_ok, value=2024 if 2024 in anos_ok else anos_ok[-1],
                           disabled=eh_tend)

    if eh_tend:
        dm = D["tendencia_uf"][["uf", "tend_temp_decada", "p", "anos"]].copy()
        dm["nome"] = dm.uf.map(NOMES)
    else:
        dm = P[P.ano == ano][["uf", "nome", col]].dropna()
    vals = dm[col]
    rng = dict(zmid=0, zmin=-vals.abs().max(), zmax=vals.abs().max()) if diverge else \
        dict(zmin=0 if col != "pct_veg_nativa" else None, zmax=vals.quantile(0.97))

    fig = go.Figure(go.Choroplethmap(
        geojson=GEO, locations=dm.uf, z=vals, featureidkey="id", colorscale=escala,
        marker_line_color="white", marker_line_width=1.2, **rng,
        customdata=dm[["nome"]], colorbar=dict(title=unid, thickness=12, len=0.7),
        hovertemplate="<b>%{customdata[0]}</b><br>" + nome_m + ": %{z:.2f}<extra></extra>"))
    if eh_tend and st.checkbox("Mostrar estações do INMET", value=True):
        e = D["estacoes_tendencia"].dropna(subset=["tend_temp_decada"])
        e = e[e.anos >= 12]
        fig.add_trace(go.Scattermap(
            lon=e.lon, lat=e.lat, mode="markers",
            marker=dict(size=9, color=e.tend_temp_decada, colorscale=DIVERGENTE, cmid=0,
                        cmin=-1, cmax=1),
            customdata=e[["estacao", "uf", "tend_temp_decada", "anos"]],
            hovertemplate="<b>%{customdata[0]} (%{customdata[1]})</b><br>"
                          "%{customdata[2]:+.2f} °C/década em %{customdata[3]} anos"
                          "<extra></extra>", showlegend=False))
    # estilo "white-bg": mapa sem camada de ruas, não depende de servidor de mapas
    fig.update_layout(map=dict(style="white-bg", center=dict(lat=-15.5, lon=-53), zoom=2.75),
                      height=560, margin=dict(l=0, r=0, t=0, b=0), paper_bgcolor="white",
                      hoverlabel=dict(bgcolor="white", font_color=TEXTO))
    m1, m2 = st.columns([3, 1])
    m1.plotly_chart(fig, use_container_width=True)
    with m2:
        st.markdown(f"**Maiores valores{'' if eh_tend else f' em {ano}'}**")
        r = dm.sort_values(col, ascending=False).head(8)[["nome", col]]
        r.columns = ["Estado", unid]
        st.dataframe(r.round(2), hide_index=True, use_container_width=True)
        if col == "temp_anom":
            st.caption("Anomalia = diferença em relação à média de 2008-2020 da própria "
                       "estação, depois média das estações do estado.")
        if col.startswith("chuva"):
            st.caption("Só entram estações com os 12 meses medidos; por isso 2026 "
                       "(até novembro) não aparece.")
        if ano == 2026 and col in ("focos_por_mil_km2", "dias_35"):
            st.caption("2026 contém dados só até novembro.")

# ================================================================== TEMPERATURA
with abas[1]:
    b = D["brasil_ano"]
    st.subheader("O Brasil esquentou cerca de 0,3 °C por década desde 2007")
    st.caption("Anomalia anual de temperatura média, média dos estados (°C). Barras "
               "acima de zero indicam anos mais quentes que 2008-2020; a linha pontilhada "
               "é a tendência linear. 2026 vai até novembro.")
    cores = [LARANJA if v >= 0 else AZUL for v in b.temp_anom]
    fig = go.Figure(go.Bar(x=b.ano, y=b.temp_anom, marker_color=cores,
                           marker_cornerradius=4, name="Anomalia",
                           customdata=b.n_estacoes,
                           hovertemplate="<b>%{x}</b><br>%{y:+.2f} °C"
                                         "<br>%{customdata:.0f} estações<extra></extra>"))
    ab = pd.Series(range(2007, 2027))

    coef = np.polyfit(b.ano, b.temp_anom, 1)
    fig.add_trace(go.Scatter(x=ab, y=np.polyval(coef, ab), mode="lines",
                             line=dict(color=TEXTO_2, width=2, dash="dot"),
                             name="Tendência linear", hoverinfo="skip"))
    st.plotly_chart(layout(fig, 380, showlegend=False, yaxis_title="°C",
                           bargap=0.15), use_container_width=True)

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Tendência por estado (°C/década)**")
        tu = D["tendencia_uf"].sort_values("tend_temp_decada")
        sig = tu.p < 0.05
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=tu.tend_temp_decada, y=tu.nome, mode="markers",
            marker=dict(size=9, color=[LARANJA if s else "white" for s in sig],
                        line=dict(color=LARANJA, width=2)),
            error_x=dict(type="data", symmetric=False, array=tu.ic_hi - tu.tend_temp_decada,
                         arrayminus=tu.tend_temp_decada - tu.ic_lo, color=EIXO, width=0),
            customdata=tu[["ic_lo", "ic_hi", "p"]],
            hovertemplate="<b>%{y}</b><br>%{x:+.2f} °C/década<br>IC 95%: %{customdata[0]:.2f}"
                          " a %{customdata[1]:.2f}<br>p = %{customdata[2]:.3f}<extra></extra>"))
        fig.add_vline(x=0, line_color=EIXO)
        st.plotly_chart(layout(fig, 640, showlegend=False, xaxis_title="°C por década",
                               yaxis=dict(gridcolor="white")), use_container_width=True)
        st.caption("Ponto cheio: tendência estatisticamente significativa (p < 0,05). "
                   "Linha: intervalo de confiança de 95%. Amapá e Roraima ficaram de fora "
                   "por falta de estações com série longa.")
    with c2:
        st.markdown("**Compare um estado com a média do país**")
        uf = st.selectbox("Estado", sorted(NOMES), index=sorted(NOMES).index("MT"),
                          format_func=lambda u: NOMES[u], key="uf_temp")
        du = P[P.uf == uf]
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=b.ano, y=b.temp_anom, name="Brasil",
                                 line=dict(color=AZUL, width=2), mode="lines+markers",
                                 marker_size=8,
                                 hovertemplate="Brasil %{x}: %{y:+.2f} °C<extra></extra>"))
        fig.add_trace(go.Scatter(x=du.ano, y=du.temp_anom, name=NOMES[uf],
                                 line=dict(color=LARANJA, width=2), mode="lines+markers",
                                 marker_size=8,
                                 hovertemplate=NOMES[uf] + " %{x}: %{y:+.2f} °C<extra></extra>"))
        st.plotly_chart(layout(fig, 300, yaxis_title="Anomalia (°C)"),
                        use_container_width=True)
        st.markdown("**Dias por ano com máxima ≥ 35 °C (média por estação)**")
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=b.ano, y=b.dias_35, name="Brasil",
                                 line=dict(color=AZUL, width=2), mode="lines+markers",
                                 marker_size=8))
        fig.add_trace(go.Scatter(x=du.ano, y=du.dias_35, name=NOMES[uf],
                                 line=dict(color=LARANJA, width=2), mode="lines+markers",
                                 marker_size=8))
        st.plotly_chart(layout(fig, 280, yaxis_title="dias"), use_container_width=True)
        td = RES["tendencia_dias35_brasil"]
        st.caption(f"Na média do país, foram {fmt(td['por_decada'], 1, True)} dias de calor "
                   f"extremo por década (p = {fmt(td['p'], 3)}). 2026 vai até novembro.")

# ================================================================== FOGO
with abas[2]:
    st.subheader("O fogo responde à seca, não só ao desmatamento")
    c1, c2 = st.columns([3, 2])
    with c1:
        st.markdown("**Chuva na estação seca x focos de calor, por estado e ano (jul-out)**")
        x = D["fogo_seca_uf_ano"].copy()
        uf_dest = st.selectbox("Destacar estado", ["Nenhum"] + sorted(NOMES),
                               format_func=lambda u: NOMES.get(u, u), key="uf_fogo")
        base = x[x.uf != uf_dest]
        fig = go.Figure(go.Scatter(
            x=base.chuva_anom_pct, y=base.focos_desvio_pct, mode="markers",
            marker=dict(size=8, color=AZUL, opacity=0.45, line=dict(color="white", width=1)),
            customdata=base[["uf", "ano", "focos"]], name="Estados",
            hovertemplate="<b>%{customdata[0]} %{customdata[1]}</b><br>Chuva: %{x:+.0f}%"
                          "<br>Focos: %{y:+.0f}% vs. média do estado"
                          "<br>%{customdata[2]:,.0f} focos<extra></extra>"))
        if uf_dest != "Nenhum":
            h = x[x.uf == uf_dest]
            fig.add_trace(go.Scatter(
                x=h.chuva_anom_pct, y=h.focos_desvio_pct, mode="markers+text",
                text=h.ano, textposition="top center", textfont=dict(color=TEXTO_2, size=11),
                marker=dict(size=11, color=LARANJA, line=dict(color="white", width=2)),
                name=NOMES[uf_dest], customdata=h[["uf", "ano", "focos"]],
                hovertemplate="<b>%{customdata[0]} %{customdata[1]}</b><br>Chuva: %{x:+.0f}%"
                              "<br>Focos: %{y:+.0f}%<extra></extra>"))
        fig.add_vline(x=0, line_color=EIXO)
        st.plotly_chart(layout(fig, 460, xaxis_title="Anomalia de chuva jul-out (%)",
                               yaxis_title="Focos vs. média do estado (%)",
                               showlegend=uf_dest != "Nenhum"), use_container_width=True)
        st.caption(
            f"Regressão com efeito fixo de estado (n = {fc['n']}): cada ponto percentual a "
            f"menos de chuva na estação seca está associado a "
            f"{fmt(-100 * fc['coef_log_por_pp'], 2)}% a mais de focos (p = {fmt(fc['p'], 4)}). "
            f"Depois de controlar pela chuva, a temperatura não teve efeito significativo "
            f"(p = {fmt(fc['p_temp'], 2)}).")
    with c2:
        j = D["prodes_vs_focos"]
        st.markdown("**Amazônia Legal: desmatamento (PRODES, km²)**")
        fig = go.Figure(go.Bar(x=j.ano, y=j.km2, marker_color=VERDE_AGUA,
                               marker_cornerradius=4,
                               hovertemplate="%{x}: %{y:,.0f} km²<extra></extra>"))
        st.plotly_chart(layout(fig, 210, showlegend=False, bargap=0.2),
                        use_container_width=True)
        st.markdown("**Amazônia Legal: focos de calor**")
        fig = go.Figure(go.Bar(x=j.ano, y=j.focos_amz_legal, marker_color=LARANJA,
                               marker_cornerradius=4,
                               hovertemplate="%{x}: %{y:,.0f} focos<extra></extra>"))
        st.plotly_chart(layout(fig, 210, showlegend=False, bargap=0.2),
                        use_container_width=True)
        st.caption(
            f"A correlação entre as duas séries é fraca (r = "
            f"{fmt(RES['corr_prodes_focos_amz'], 2)}). Em 2024 o desmatamento estava "
            f"{fmt(-100 * RES['prodes_2024_vs_2019'], 0)}% abaixo de 2019, mas os focos "
            f"estavam {fmt(100 * RES['focos_2024_vs_2019'], 0)}% acima, num ano de seca "
            f"extrema. Ano PRODES: agosto a julho.")

    st.markdown("**Sazonalidade: chuva e focos mês a mês**")
    cc1, cc2 = st.columns([1, 3])
    uf_s = cc1.selectbox("Estado", sorted(NOMES), index=sorted(NOMES).index("PA"),
                         format_func=lambda u: NOMES[u], key="uf_saz")
    ano_s = cc1.selectbox("Ano", list(range(2026, 2006, -1)), index=2, key="ano_saz")
    cm = D["clima_uf_mes"]
    fm = D["focos_uf_mes"]
    cm_n = cm[(cm.uf == uf_s) & (cm.ano.between(2008, 2020))].groupby("mes").chuva_mm.mean()
    cm_a = cm[(cm.uf == uf_s) & (cm.ano == ano_s)].set_index("mes").chuva_mm
    fm_n = fm[(fm.uf == uf_s) & (fm.ano.between(2008, 2020))].groupby("mes").focos.mean()
    fm_a = fm[(fm.uf == uf_s) & (fm.ano == ano_s)].set_index("mes").focos
    meses = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
    with cc2:
        s1, s2 = st.columns(2)
        for alvo, normal, atual, titulo, unid_s in [
                (s1, cm_n, cm_a, "Chuva (mm)", "mm"), (s2, fm_n, fm_a, "Focos de calor", "focos")]:
            fig = go.Figure()
            fig.add_trace(go.Bar(x=[meses[i - 1] for i in normal.index], y=normal,
                                 name="Média 2008-2020", marker_color="#cce3fd",
                                 marker_cornerradius=4))
            fig.add_trace(go.Bar(x=[meses[i - 1] for i in atual.index], y=atual,
                                 name=str(ano_s), marker_color=AZUL if unid_s == "mm"
                                 else LARANJA, marker_cornerradius=4))
            fig.update_traces(hovertemplate="%{x}: %{y:,.0f} " + unid_s)
            alvo.markdown(f"**{titulo}**")
            alvo.plotly_chart(layout(fig, 280, barmode="group", bargap=0.2,
                                     bargroupgap=0.08), use_container_width=True)

# ================================================================== USO DO SOLO
with abas[3]:
    st.subheader("Para onde foi a vegetação nativa")
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Vegetação nativa (% da área do estado), MapBiomas**")
        sel = st.multiselect("Estados (até 3)", sorted(NOMES), default=["PA", "MT", "MA"],
                             max_selections=3, format_func=lambda u: NOMES[u])
        mb = D["mapbiomas_uf_ano"]
        mb = mb[mb.ano >= 2007]
        fig = go.Figure()
        for uf_, cor in zip(sel, [AZUL, LARANJA, VERDE_AGUA]):
            d_ = mb[mb.uf == uf_]
            fig.add_trace(go.Scatter(x=d_.ano, y=d_.pct_veg_nativa, name=NOMES[uf_],
                                     line=dict(color=cor, width=2), mode="lines",
                                     hovertemplate=NOMES[uf_] + " %{x}: %{y:.1f}%"
                                                                "<extra></extra>"))
        st.plotly_chart(layout(fig, 360, yaxis_title="%"), use_container_width=True)
        top = RES["maior_perda_veg_2008_2024"]
        st.caption("Maior perda líquida de vegetação nativa entre 2008 e 2024: " +
                   ", ".join(f"{NOMES[u]} ({k:,.0f} km²)".replace(",", ".")
                             for u, k in top) + ".")
    with c2:
        st.markdown("**Cerrado: supressão de vegetação nativa por ano (PRODES, km²)**")
        cer = D["prodes_cerrado_uf_ano"]
        cer = cer[cer.ano >= 2007].groupby(["ano", "estimado_bienal"]).km2.sum().reset_index()
        fig = go.Figure(go.Bar(
            x=cer.ano, y=cer.km2, marker_cornerradius=4,
            marker_color=["#b6efe2" if b_ else VERDE_AGUA for b_ in cer.estimado_bienal],
            hovertemplate="%{x}: %{y:,.0f} km²<extra></extra>"))
        st.plotly_chart(layout(fig, 360, showlegend=False, bargap=0.2),
                        use_container_width=True)
        st.caption("Até 2012 o INPE publica o Cerrado a cada dois anos; as barras claras "
                   "dividem o biênio igualmente entre os dois anos. 2026 é o menor valor "
                   "da série.")
    st.markdown("**Mudança no uso do solo, 2007 a 2024 (pontos percentuais da área)**")
    a07 = D["mapbiomas_uf_ano"].query("ano == 2007").set_index("uf")
    a24 = D["mapbiomas_uf_ano"].query("ano == 2024").set_index("uf")
    dif = pd.DataFrame({c_: a24[f"pct_{c_}"] - a07[f"pct_{c_}"]
                        for c_ in ["veg_nativa", "pastagem", "agricultura"]})
    dif.index = dif.index.map(NOMES)
    dif.columns = ["Vegetação nativa", "Pastagem", "Agricultura"]
    st.dataframe(dif.sort_values("Vegetação nativa").round(1)
                 .style.background_gradient(cmap="RdBu", vmin=-12, vmax=12, axis=None),
                 use_container_width=True, height=420)

# ================================================================== METODOLOGIA
with abas[4]:
    st.markdown((Path(__file__).resolve().parent.parent / "docs" / "metodologia.md")
                .read_text())
