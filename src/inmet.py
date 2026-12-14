"""
Processa os arquivos anuais de estações automáticas do INMET
(portal.inmet.gov.br/dadoshistoricos) em séries mensais por estação.

Uso:
    python src/inmet.py --raw data/raw/inmet --out data/processed

A pasta --raw deve conter os ZIPs anuais (2007.zip, 2008.zip, ...) como
baixados do portal. Os ZIPs são lidos diretamente, sem extrair.
"""
from __future__ import annotations

import argparse
import io
import zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

# Posição das colunas no CSV (estável entre 2000 e 2026)
COLS = {0: "data", 2: "chuva", 7: "temp", 9: "tmax_h", 10: "tmin_h", 15: "umid"}
MIN_HORAS_DIA = 18      # horas válidas para aceitar um dia
MAX_DIAS_FALTANDO = 3   # dias faltantes tolerados no mês para a chuva total
MIN_DIAS_TEMP = 20      # dias válidos para aceitar a média de temperatura do mês


def _num(v: str) -> float:
    v = v.strip().replace(",", ".")
    if v.startswith("."):
        v = "0" + v
    try:
        return float(v)
    except ValueError:
        return np.nan


def _meta(lines: list[str]) -> dict:
    vals = [l.split(";")[1].strip() if ";" in l else "" for l in lines[:8]]
    return {
        "regiao": vals[0], "uf": vals[1], "estacao": vals[2], "codigo": vals[3],
        "lat": _num(vals[4]), "lon": _num(vals[5]), "alt": _num(vals[6]),
        "fundacao": vals[7].replace("/", "-"),
    }


def _ler_csv(raw: bytes) -> tuple[dict, pd.DataFrame]:
    txt = raw.decode("latin-1")
    head = txt.split("\n", 9)
    meta = _meta(head[:8])
    df = pd.read_csv(io.StringIO(txt), sep=";", skiprows=8, header=0,
                     usecols=list(COLS), dtype=str, engine="c")
    df.columns = [COLS[i] for i in sorted(COLS)]
    for c in ["chuva", "temp", "tmax_h", "tmin_h", "umid"]:
        s = df[c].str.replace(",", ".", regex=False)
        df[c] = pd.to_numeric(s, errors="coerce")
    df["data"] = pd.to_datetime(df["data"].str.replace("/", "-", regex=False),
                                errors="coerce", format="%Y-%m-%d")
    df = df.dropna(subset=["data"])
    df = df.replace(-9999, np.nan)
    # Limites físicos para remover leituras impossíveis
    for c in ["temp", "tmax_h", "tmin_h"]:
        df.loc[(df[c] < -10) | (df[c] > 50), c] = np.nan
    df.loc[(df["chuva"] < 0) | (df["chuva"] > 150), "chuva"] = np.nan
    df.loc[(df["umid"] <= 0) | (df["umid"] > 100), "umid"] = np.nan
    return meta, df


def _mensal(df: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby("data")
    d = pd.DataFrame({
        "n_temp": g["temp"].count(),
        "n_chuva": g["chuva"].count(),
        "temp": g["temp"].mean(),
        "tmax": g["tmax_h"].max(),
        "tmin": g["tmin_h"].min(),
        "chuva": g["chuva"].sum(),
        "umid": g["umid"].mean(),
    })
    ok_t = d["n_temp"] >= MIN_HORAS_DIA
    d.loc[~ok_t, ["temp", "tmax", "tmin", "umid"]] = np.nan
    d.loc[d["n_chuva"] < MIN_HORAS_DIA, "chuva"] = np.nan
    d["dia_35"] = (d["tmax"] >= 35).where(d["tmax"].notna())
    d["chuva_50"] = (d["chuva"] >= 50).where(d["chuva"].notna())

    m = d.groupby(pd.Grouper(freq="MS")).agg(
        temp=("temp", "mean"), tmax=("tmax", "mean"), tmin=("tmin", "mean"),
        umid=("umid", "mean"), chuva=("chuva", "sum"), chuva_max_dia=("chuva", "max"),
        dias_35=("dia_35", "sum"), dias_chuva_50=("chuva_50", "sum"),
        dias_temp=("temp", "count"), dias_chuva=("chuva", "count"),
    )
    dias_mes = m.index.days_in_month
    sem_t = m["dias_temp"] < MIN_DIAS_TEMP
    m.loc[sem_t, ["temp", "tmax", "tmin", "umid", "dias_35"]] = np.nan
    sem_c = m["dias_chuva"] < (dias_mes - MAX_DIAS_FALTANDO)
    m.loc[sem_c, ["chuva", "chuva_max_dia", "dias_chuva_50"]] = np.nan
    return m.reset_index().rename(columns={"data": "mes"})


def processar_zip(path: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    metas, mensais = [], []
    with zipfile.ZipFile(path) as z:
        for nome in z.namelist():
            if not nome.upper().endswith(".CSV"):
                continue
            try:
                meta, df = _ler_csv(z.read(nome))
            except Exception as e:  # arquivo corrompido ou vazio
                print(f"  aviso: {Path(path).name}/{nome}: {e}")
                continue
            if df.empty:
                continue
            m = _mensal(df)
            m.insert(0, "codigo", meta["codigo"])
            mensais.append(m)
            metas.append(meta)
    print(f"  {Path(path).name}: {len(metas)} estações")
    return pd.DataFrame(metas), pd.concat(mensais, ignore_index=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default="data/raw/inmet")
    ap.add_argument("--out", default="data/processed")
    ap.add_argument("--workers", type=int, default=2)
    a = ap.parse_args()
    zips = sorted(str(p) for p in Path(a.raw).glob("*.zip"))
    print(f"{len(zips)} arquivos anuais encontrados")
    with ProcessPoolExecutor(a.workers) as ex:
        res = list(ex.map(processar_zip, zips))
    metas = pd.concat([r[0] for r in res]).drop_duplicates("codigo", keep="last")
    mensal = pd.concat([r[1] for r in res], ignore_index=True)
    mensal = mensal.drop_duplicates(["codigo", "mes"], keep="last")
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    metas.to_csv(out / "inmet_estacoes.csv", index=False)
    mensal.to_parquet(out / "inmet_estacao_mensal.parquet", index=False)
    print(f"{len(metas)} estações, {len(mensal)} estação-meses")


if __name__ == "__main__":
    main()
