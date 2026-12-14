"""
Gera docs/index.html (página de apresentação, pronta para o GitHub Pages)
juntando site/template.html com os dados processados.

Uso:
    python src/exportar_site.py
"""
import json
from pathlib import Path

import pandas as pd

P = Path("data/processed")


def r(x, n=2):
    return None if pd.isna(x) else round(float(x), n)


def main():
    painel = pd.read_csv(P / "painel_uf_ano.csv")
    br = pd.read_csv(P / "brasil_ano.csv")
    tu = pd.read_csv(P / "tendencia_uf.csv")
    pv = pd.read_csv(P / "prodes_vs_focos.csv")
    fogo = pd.read_csv(P / "fogo_seca_uf_ano.csv")
    res = json.loads((P / "resultados.json").read_text())
    geo = json.loads((P / "br_uf.geojson").read_text())

    uf = {}
    for u, d in painel.groupby("uf"):
        uf[u] = {
            "nome": d.nome.iloc[0],
            "ano": {int(a): [r(t), r(c, 1), r(f, 1), r(v, 1)] for a, t, c, f, v in
                    zip(d.ano, d.temp_anom, d.chuva_anom_pct, d.focos_por_mil_km2,
                        d.pct_veg_nativa)},
        }
    dados = {
        "uf": uf,
        "br": [[int(a), r(t)] for a, t in zip(br.ano, br.temp_anom)],
        "tend": [[u, n, r(t), r(p, 4), r(v, 1)] for u, n, t, p, v in
                 zip(tu.uf, tu.nome, tu.tend_temp_decada, tu.p, tu.var_veg_nativa_pp)],
        "prodes": [[int(a), int(k), int(f)] for a, k, f in
                   zip(pv.ano, pv.km2, pv.focos_amz_legal)],
        "fogo": [[u, int(a), r(c, 1), r(f, 1)] for u, a, c, f in
                 zip(fogo.uf, fogo.ano, fogo.chuva_anom_pct, fogo.focos_desvio_pct)],
        "res": res,
        "geo": geo,
    }
    tpl = Path("site/template.html").read_text()
    html = tpl.replace("/*__DADOS__*/null", json.dumps(dados, ensure_ascii=False,
                                                       separators=(",", ":")))
    Path("docs").mkdir(exist_ok=True)
    Path("docs/index.html").write_text(html)
    print(f"docs/index.html: {len(html) / 1024:.0f} KB")


if __name__ == "__main__":
    main()
