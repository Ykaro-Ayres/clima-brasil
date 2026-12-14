"""
Padroniza as bases de desmatamento, queimadas e uso do solo em tabelas
por estado (UF) e ano, e agrega o clima do INMET por estado.

Uso:
    python src/limpeza.py

Entradas (data/raw):
    inpe/focos_estado_historico.csv     INPE Programa Queimadas, focos por UF/mês
    inpe/prodes_amazonia_legal.csv      INPE TerraBrasilis, taxa PRODES Amazônia Legal
    inpe/prodes_cerrado_uf.csv          INPE Nota Técnica Prodes Cerrado 2026, Tabela 3
    mapbiomas/mapbiomas_col10_1.xlsx    MapBiomas Coleção 10.1, cobertura por município
    ../processed/inmet_*                saída de src/inmet.py
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

RAW = Path("data/raw")
OUT = Path("data/processed")

UFS = {
    "AC": ("Acre", "Norte"), "AL": ("Alagoas", "Nordeste"), "AP": ("Amapá", "Norte"),
    "AM": ("Amazonas", "Norte"), "BA": ("Bahia", "Nordeste"), "CE": ("Ceará", "Nordeste"),
    "DF": ("Distrito Federal", "Centro-Oeste"), "ES": ("Espírito Santo", "Sudeste"),
    "GO": ("Goiás", "Centro-Oeste"), "MA": ("Maranhão", "Nordeste"),
    "MT": ("Mato Grosso", "Centro-Oeste"), "MS": ("Mato Grosso do Sul", "Centro-Oeste"),
    "MG": ("Minas Gerais", "Sudeste"), "PA": ("Pará", "Norte"), "PB": ("Paraíba", "Nordeste"),
    "PR": ("Paraná", "Sul"), "PE": ("Pernambuco", "Nordeste"), "PI": ("Piauí", "Nordeste"),
    "RJ": ("Rio de Janeiro", "Sudeste"), "RN": ("Rio Grande do Norte", "Nordeste"),
    "RS": ("Rio Grande do Sul", "Sul"), "RO": ("Rondônia", "Norte"), "RR": ("Roraima", "Norte"),
    "SC": ("Santa Catarina", "Sul"), "SP": ("São Paulo", "Sudeste"), "SE": ("Sergipe", "Nordeste"),
    "TO": ("Tocantins", "Norte"),
}

# Período de referência para as anomalias climáticas
ANO_INI = 2007         # primeiro ano com dados do INMET disponíveis no projeto
REF_INI, REF_FIM = 2008, 2020
MIN_ANOS_REF = 6        # anos com dado no mês para a estação ter climatologia
MIN_MESES_ANO = 10      # meses válidos para fechar a média anual da estação


def ufs() -> pd.DataFrame:
    return pd.DataFrame(
        [(k, v[0], v[1]) for k, v in UFS.items()], columns=["uf", "nome", "regiao"]
    )


# ---------------------------------------------------------------- queimadas
def focos() -> pd.DataFrame:
    d = pd.read_csv(RAW / "inpe/focos_estado_historico.csv")
    d = d.rename(columns={"total_focos": "focos", "estado": "uf"})
    d = d[["uf", "ano", "mes", "focos"]].sort_values(["uf", "ano", "mes"])
    d.to_csv(OUT / "focos_uf_mes.csv", index=False)
    return d


# ---------------------------------------------------------------- PRODES
def prodes() -> tuple[pd.DataFrame, pd.DataFrame]:
    a = pd.read_csv(RAW / "inpe/prodes_amazonia_legal.csv", sep=";", decimal=",",
                    thousands=".")
    a.columns = ["ano", "km2"]
    a.to_csv(OUT / "prodes_amazonia_legal.csv", index=False)

    c = pd.read_csv(RAW / "inpe/prodes_cerrado_uf.csv", comment="#")
    c = c.melt("ano", var_name="uf", value_name="km2")
    # 2000 é o acumulado histórico; 2002-2012 são bienais. Para séries anuais,
    # os bienais são divididos por 2 e atribuídos aos dois anos do biênio.
    c = c[c.ano > 2000]
    bienal = c[c.ano <= 2012].copy()
    bienal["km2"] = bienal["km2"] / 2
    bienal_ant = bienal.copy()
    bienal_ant["ano"] -= 1
    c = pd.concat([bienal_ant, bienal, c[c.ano > 2012]]).sort_values(["uf", "ano"])
    c["estimado_bienal"] = c["ano"] <= 2012
    c.to_csv(OUT / "prodes_cerrado_uf_ano.csv", index=False)
    return a, c


# ---------------------------------------------------------------- MapBiomas
def mapbiomas() -> pd.DataFrame:
    df = pd.read_excel(RAW / "mapbiomas/mapbiomas_col10_1.xlsx",
                       sheet_name="COVERAGE_10.1", engine="calamine")
    anos = [c for c in df.columns if isinstance(c, (int, np.integer))]
    nat = (df.class_level_0 == "Natural") & df.class_level_1.str.match(r"^[12]\.")
    l2 = df.class_level_2.fillna("")
    grupos = {
        "veg_nativa": nat,
        "floresta": (df.class_level_0 == "Natural") & df.class_level_1.str.startswith("1."),
        "pastagem": l2.str.contains("Pasture"),
        "agricultura": l2.str.contains("Agriculture"),
        "silvicultura": l2.str.contains("Forest Plantation"),
        "urbano": l2.str.contains("Urban"),
    }
    partes = []
    for nome, mask in grupos.items():
        s = df[mask].groupby("state_acronym")[anos].sum()
        partes.append(s.stack().rename(nome))
    total = df.groupby("state_acronym")[anos].sum().stack().rename("area_total")
    m = pd.concat(partes + [total], axis=1).fillna(0).reset_index()
    m.columns = ["uf", "ano"] + list(m.columns[2:])
    m["ano"] = m["ano"].astype(int)
    ha_cols = list(grupos) + ["area_total"]
    m[ha_cols] = m[ha_cols] / 100  # hectares -> km²
    for c in grupos:
        m[f"pct_{c}"] = 100 * m[c] / m["area_total"]
    m = m.sort_values(["uf", "ano"])
    # Perda líquida anual de vegetação nativa (km²), positiva = perda
    m["perda_veg_nativa_km2"] = -m.groupby("uf")["veg_nativa"].diff()
    m.to_csv(OUT / "mapbiomas_uf_ano.csv", index=False)
    return m


# ---------------------------------------------------------------- clima INMET
def clima() -> tuple[pd.DataFrame, pd.DataFrame]:
    est = pd.read_csv(OUT / "inmet_estacoes.csv")
    m = pd.read_parquet(OUT / "inmet_estacao_mensal.parquet")
    m = m.merge(est[["codigo", "uf"]], on="codigo")
    m["ano"] = m["mes"].dt.year
    m["m"] = m["mes"].dt.month

    # Anomalia de cada estação em relação à própria climatologia mensal.
    # Isso evita que a entrada de estações novas (mais quentes ou mais frias)
    # crie tendências falsas na média do estado.
    ref = m[(m.ano >= REF_INI) & (m.ano <= REF_FIM)]
    vars_ = ["temp", "tmax", "tmin", "chuva"]
    clim = ref.groupby(["codigo", "m"])[vars_].agg(["mean", "count"])
    for v in vars_:
        ok = clim[(v, "count")] >= MIN_ANOS_REF
        clim.loc[~ok, (v, "mean")] = np.nan
    clim = clim.xs("mean", axis=1, level=1).add_suffix("_clim").reset_index()
    m = m.merge(clim, on=["codigo", "m"], how="left")
    for v in ["temp", "tmax", "tmin"]:
        m[f"{v}_anom"] = m[v] - m[f"{v}_clim"]
    m["chuva_anom_pct"] = 100 * (m["chuva"] / m["chuva_clim"] - 1)
    m.loc[m["chuva_clim"] < 10, "chuva_anom_pct"] = np.nan  # meses secos distorcem %

    # Ano por estação: exige meses suficientes
    g = m.groupby(["codigo", "uf", "ano"])
    a = g.agg(
        temp_anom=("temp_anom", "mean"), tmax_anom=("tmax_anom", "mean"),
        tmin_anom=("tmin_anom", "mean"), n_temp=("temp_anom", "count"),
        chuva=("chuva", "sum"), chuva_clim=("chuva_clim", "sum"), n_chuva=("chuva", "count"),
        n_chuva_clim=("chuva_clim", "count"),
        dias_35=("dias_35", "sum"), chuva_max_dia=("chuva_max_dia", "max"),
        dias_chuva_50=("dias_chuva_50", "sum"),
    ).reset_index()
    sem_t = a.n_temp < MIN_MESES_ANO
    a.loc[sem_t, ["temp_anom", "tmax_anom", "tmin_anom", "dias_35"]] = np.nan
    # chuva anual só com os 12 meses medidos e com climatologia nos 12 meses
    sem_c = (a.n_chuva < 12) | (a.n_chuva_clim < 12)
    a.loc[sem_c, ["chuva", "chuva_clim", "chuva_max_dia", "dias_chuva_50"]] = np.nan
    a["chuva_anom_pct"] = 100 * (a["chuva"] / a["chuva_clim"] - 1)
    a.loc[a["chuva_clim"] <= 0, "chuva_anom_pct"] = np.nan

    # Estado: média das estações
    uf_ano = a.groupby(["uf", "ano"]).agg(
        temp_anom=("temp_anom", "mean"), tmax_anom=("tmax_anom", "mean"),
        tmin_anom=("tmin_anom", "mean"), chuva_anom_pct=("chuva_anom_pct", "mean"),
        chuva_mm=("chuva", "mean"), dias_35=("dias_35", "mean"),
        dias_chuva_50=("dias_chuva_50", "mean"), chuva_max_dia=("chuva_max_dia", "max"),
        n_estacoes_temp=("temp_anom", "count"), n_estacoes_chuva=("chuva", "count"),
    ).reset_index()
    uf_ano.to_csv(OUT / "clima_uf_ano.csv", index=False)

    # Mensal por estado (para sazonalidade e cruzamento com queimadas)
    uf_mes = m.groupby(["uf", "ano", "m"]).agg(
        temp=("temp", "mean"), temp_anom=("temp_anom", "mean"),
        tmax=("tmax", "mean"), chuva_mm=("chuva", "mean"),
        chuva_anom_pct=("chuva_anom_pct", "mean"), umid=("umid", "mean"),
        n_estacoes=("temp", "count"),
    ).reset_index().rename(columns={"m": "mes"})
    uf_mes.to_csv(OUT / "clima_uf_mes.csv", index=False)

    # Estações com tendência (para o mapa de pontos)
    a_ok = a.dropna(subset=["temp_anom"])
    def _tend(x):
        if x.ano.nunique() < 10:
            return pd.Series({"tend_temp_decada": np.nan, "anos": x.ano.nunique()})
        b = np.polyfit(x.ano, x.temp_anom, 1)[0]
        return pd.Series({"tend_temp_decada": b * 10, "anos": x.ano.nunique()})
    tend = a_ok.groupby("codigo")[["ano", "temp_anom"]].apply(_tend).reset_index()
    est.merge(tend, on="codigo", how="left").to_csv(OUT / "estacoes_tendencia.csv",
                                                    index=False)
    return uf_ano, uf_mes


# ---------------------------------------------------------------- painel
def painel(uf_ano, focos_m, cerrado, mb) -> pd.DataFrame:
    f = focos_m.groupby(["uf", "ano"])["focos"].sum().reset_index()
    c = cerrado.groupby(["uf", "ano"])["km2"].sum().rename("prodes_cerrado_km2").reset_index()
    p = (uf_ano.merge(f, on=["uf", "ano"], how="outer")
               .merge(c, on=["uf", "ano"], how="left")
               .merge(mb[["uf", "ano", "pct_veg_nativa", "pct_floresta", "pct_pastagem",
                          "pct_agricultura", "perda_veg_nativa_km2", "area_total"]],
                      on=["uf", "ano"], how="left")
               .merge(ufs(), on="uf"))
    p = p[(p.ano >= ANO_INI) & (p.ano <= 2026)].sort_values(["uf", "ano"])
    p["focos_por_mil_km2"] = 1000 * p["focos"] / p.groupby("uf")["area_total"].transform("max")
    p.to_csv(OUT / "painel_uf_ano.csv", index=False)
    return p


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    fm = focos()
    _, cer = prodes()
    mb = mapbiomas()
    uf_ano, _ = clima()
    p = painel(uf_ano, fm, cer, mb)
    print(f"painel: {p.shape}, anos {p.ano.min()}-{p.ano.max()}")


if __name__ == "__main__":
    main()
