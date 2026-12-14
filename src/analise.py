"""
Análises estatísticas do projeto. Gera data/processed/resultados.json e
tabelas auxiliares usadas pelo app e pelo notebook.

Uso:
    python src/analise.py
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

OUT = Path("data/processed")
AMZ_LEGAL = ["AC", "AM", "AP", "MA", "MT", "PA", "RO", "RR", "TO"]
ARCO = ["AC", "RO", "MT"]  # parte do "arco do desmatamento" com estações suficientes
SECA = [7, 8, 9, 10]       # meses de pico de queimadas
ANO_FIM_COMPLETO = 2025    # 2026 vai só até novembro nos arquivos


def tendencia(df: pd.DataFrame, y: str, x: str = "ano") -> dict:
    d = df.dropna(subset=[y])
    m = smf.ols(f"{y} ~ {x}", d).fit()
    lo, hi = m.conf_int().loc[x]
    return {"por_decada": m.params[x] * 10, "ic95": [lo * 10, hi * 10],
            "p": m.pvalues[x], "n": int(m.nobs)}


def main():
    p = pd.read_csv(OUT / "painel_uf_ano.csv")
    mes = pd.read_csv(OUT / "clima_uf_mes.csv")
    focos = pd.read_csv(OUT / "focos_uf_mes.csv")
    prodes = pd.read_csv(OUT / "prodes_amazonia_legal.csv")
    res: dict = {}

    # 1. Aquecimento: média dos estados por ano
    br = p.groupby("ano").agg(temp_anom=("temp_anom", "mean"),
                              tmax_anom=("tmax_anom", "mean"),
                              tmin_anom=("tmin_anom", "mean"),
                              dias_35=("dias_35", "mean"),
                              n_estacoes=("n_estacoes_temp", "sum")).reset_index()
    br.to_csv(OUT / "brasil_ano.csv", index=False)
    res["tendencia_temp_brasil"] = tendencia(br, "temp_anom")
    res["tendencia_tmax_brasil"] = tendencia(br, "tmax_anom")
    res["tendencia_dias35_brasil"] = tendencia(br, "dias_35")
    top = br.nlargest(3, "temp_anom")
    res["anos_mais_quentes"] = [[int(a), round(v, 2)] for a, v in zip(top.ano, top.temp_anom)]

    # 2. Tendência por estado
    linhas = []
    for uf, d in p.groupby("uf"):
        d = d.dropna(subset=["temp_anom"])
        if d.ano.nunique() < 12:
            continue
        t = tendencia(d, "temp_anom")
        linhas.append({"uf": uf, "tend_temp_decada": t["por_decada"],
                       "ic_lo": t["ic95"][0], "ic_hi": t["ic95"][1], "p": t["p"],
                       "anos": t["n"]})
    tuf = pd.DataFrame(linhas)
    mb = p[p.ano.isin([2007, 2024])].pivot(index="uf", columns="ano", values="pct_veg_nativa")
    tuf = tuf.merge((mb[2024] - mb[2007]).rename("var_veg_nativa_pp").reset_index(), on="uf")
    tuf = tuf.merge(p[["uf", "nome", "regiao"]].drop_duplicates(), on="uf")
    tuf.to_csv(OUT / "tendencia_uf.csv", index=False)
    res["estados_com_tendencia_positiva"] = int((tuf.tend_temp_decada > 0).sum())
    res["estados_avaliados"] = int(len(tuf))
    res["estados_tendencia_significativa"] = int((tuf.p < 0.05).sum())
    res["corr_perda_veg_vs_aquecimento"] = float(
        tuf[["var_veg_nativa_pp", "tend_temp_decada"]].corr().iloc[0, 1])
    res["aquecimento_arco"] = float(tuf[tuf.uf.isin(ARCO)].tend_temp_decada.mean())
    res["aquecimento_demais"] = float(tuf[~tuf.uf.isin(ARCO)].tend_temp_decada.mean())

    # 3. Queimadas x clima na estação seca (efeitos fixos de estado)
    c = (mes[mes.mes.isin(SECA)].groupby(["uf", "ano"])
         .agg(chuva_anom_pct=("chuva_anom_pct", "mean"), temp_anom=("temp_anom", "mean"),
              umid=("umid", "mean")).reset_index())
    f = focos[focos.mes.isin(SECA)].groupby(["uf", "ano"]).focos.sum().reset_index()
    x = c.merge(f, on=["uf", "ano"]).dropna()
    x = x[x.ano <= ANO_FIM_COMPLETO]
    x["log_focos"] = np.log1p(x.focos)
    m = smf.ols("log_focos ~ chuva_anom_pct + temp_anom + C(uf)", x).fit(
        cov_type="cluster", cov_kwds={"groups": x.uf})
    b = m.params["chuva_anom_pct"]
    res["fogo_chuva"] = {
        "coef_log_por_pp": b, "p": m.pvalues["chuva_anom_pct"],
        "efeito_seca_30pct": float(np.exp(-30 * b) - 1),
        "coef_temp": m.params["temp_anom"], "p_temp": m.pvalues["temp_anom"],
        "n": int(m.nobs),
    }
    # desvio em relação à média do estado, para o gráfico de dispersão
    x["focos_desvio_pct"] = 100 * (x.focos / x.groupby("uf").focos.transform("mean") - 1)
    x.to_csv(OUT / "fogo_seca_uf_ano.csv", index=False)

    # 4. Desmatamento (PRODES) x focos na Amazônia Legal
    fa = (focos[focos.uf.isin(AMZ_LEGAL)].groupby("ano").focos.sum()
          .rename("focos_amz_legal"))
    j = prodes.set_index("ano").join(fa, how="inner").loc[2007:ANO_FIM_COMPLETO].reset_index()
    j.to_csv(OUT / "prodes_vs_focos.csv", index=False)
    res["corr_prodes_focos_amz"] = float(j[["km2", "focos_amz_legal"]].corr().iloc[0, 1])
    res["corr_prodes_focos_amz_ate_2022"] = float(
        j[j.ano <= 2022][["km2", "focos_amz_legal"]].corr().iloc[0, 1])
    r24 = j.set_index("ano")
    res["prodes_2024_vs_2019"] = float(r24.loc[2024, "km2"] / r24.loc[2019, "km2"] - 1)
    res["focos_2024_vs_2019"] = float(
        r24.loc[2024, "focos_amz_legal"] / r24.loc[2019, "focos_amz_legal"] - 1)

    # 5. Uso do solo
    v = p[p.ano.isin([2007, 2024])].groupby("ano")[["pct_veg_nativa"]].mean()
    res["veg_nativa_media_uf"] = {int(k): float(x) for k, x in v.pct_veg_nativa.items()}
    perda = p[(p.ano >= 2008) & (p.ano <= 2024)].groupby("uf").perda_veg_nativa_km2.sum()
    res["maior_perda_veg_2008_2024"] = [[u, round(float(k))] for u, k in
                                         perda.nlargest(3).items()]

    def _conv(o):
        if isinstance(o, (np.floating, np.integer)):
            return o.item()
        raise TypeError
    (OUT / "resultados.json").write_text(json.dumps(res, indent=2, default=_conv,
                                                    ensure_ascii=False))
    print(json.dumps(res, indent=2, default=_conv, ensure_ascii=False))


if __name__ == "__main__":
    main()
