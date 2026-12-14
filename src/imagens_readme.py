"""Gera docs/img/banner.png (listras por estado) e docs/img/mapa_animado.gif."""
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm
from matplotlib.patches import Polygon
from PIL import Image

P = Path("data/processed")
IMG = Path("docs/img")
BG, INK, MUT = "#0d1014", "#f3efe9", "#9aa3ad"
CM = LinearSegmentedColormap.from_list("q", ["#08306b", "#2f7fd0", "#9ecae1", "#f5f1ea",
                                             "#fcae91", "#e0453a", "#7f0d0d"])
NORM = TwoSlopeNorm(0, -0.8, 0.8)
painel = pd.read_csv(P / "painel_uf_ano.csv")
tu = pd.read_csv(P / "tendencia_uf.csv").sort_values("tend_temp_decada", ascending=False)
br = pd.read_csv(P / "brasil_ano.csv")
anos = list(range(2007, 2027))


def banner():
    fig = plt.figure(figsize=(16, 6), facecolor=BG)
    ax = fig.add_axes([0.03, 0.08, 0.94, 0.6])
    m = painel.pivot(index="uf", columns="ano", values="temp_anom").reindex(tu.uf)[anos]
    ax.imshow(np.ma.masked_invalid(m.values), aspect="auto", cmap=CM, norm=NORM,
              interpolation="nearest")
    ax.set_facecolor(BG); ax.axis("off")
    ax2 = fig.add_axes([0.03, 0.7, 0.94, 0.08])
    ax2.imshow([br.set_index("ano").temp_anom.reindex(anos).values], aspect="auto",
               cmap=CM, norm=NORM); ax2.axis("off")
    fig.text(0.03, 0.88, "O Brasil está esquentando, estado por estado", color=INK,
             fontsize=30, fontweight="light", va="center")
    fig.text(0.03, 0.025, "2007", color=MUT, fontsize=12)
    fig.text(0.97, 0.025, "2026", color=MUT, fontsize=12, ha="right")
    fig.text(0.5, 0.025, "Anomalia anual de temperatura: Brasil (faixa larga) e estados, "
             "do que mais aqueceu ao que menos aqueceu · INMET", color=MUT, fontsize=12,
             ha="center")
    fig.savefig(IMG / "banner.png", dpi=110, facecolor=BG)
    plt.close(fig)


def gif():
    geo = json.loads((P / "br_uf.geojson").read_text())
    frames = []
    for ano in anos:
        fig = plt.figure(figsize=(6, 6.4), facecolor=BG)
        ax = fig.add_axes([0.02, 0.02, 0.96, 0.84]); ax.set_facecolor(BG)
        v = painel[painel.ano == ano].set_index("uf").temp_anom
        for f in geo["features"]:
            val = v.get(f["id"], np.nan)
            cor = "#262b33" if pd.isna(val) else CM(NORM(val))
            polys = f["geometry"]["coordinates"]
            if f["geometry"]["type"] == "Polygon":
                polys = [polys]
            for pol in polys:
                ax.add_patch(Polygon(pol[0], closed=True, fc=cor, ec=BG, lw=0.8))
        ax.set_xlim(-74.5, -34); ax.set_ylim(-34.5, 6); ax.set_aspect("equal"); ax.axis("off")
        fig.text(0.05, 0.93, str(ano), color=INK, fontsize=34, fontweight="light", va="center")
        fig.text(0.95, 0.93, "anomalia de temperatura\nvs. média 2008-2020", color=MUT,
                 fontsize=11, ha="right", va="center")
        fig.canvas.draw()
        frames.append(Image.fromarray(np.asarray(fig.canvas.buffer_rgba())).convert("RGB")
                      .quantize(64))
        plt.close(fig)
    frames[0].save(IMG / "mapa_animado.gif", save_all=True, append_images=frames[1:],
                   duration=[700] * (len(frames) - 1) + [2200], loop=0)


if __name__ == "__main__":
    banner()
    gif()
    print("ok")
