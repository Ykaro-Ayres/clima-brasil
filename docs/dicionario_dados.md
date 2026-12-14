# Dicionário de dados

Todas as tabelas ficam em `data/processed/`. Elas são geradas pelos scripts em `src/` a partir dos dados brutos oficiais.
UF = sigla do estado. Anomalia = diferença em relação à média 2008-2020 da própria estação do INMET.

## `painel_uf_ano.csv`: tabela principal (estado × ano, 2007-2026)

| Coluna | Descrição | Unidade | Fonte |
|---|---|---|---|
| `uf`, `nome`, `regiao` | Estado e região | — | IBGE |
| `ano` | Ano civil | — | — |
| `temp_anom` | Anomalia da temperatura média anual | °C | INMET |
| `tmax_anom`, `tmin_anom` | Anomalia das máximas e mínimas diárias | °C | INMET |
| `chuva_anom_pct` | Anomalia da chuva anual (só estações com os 12 meses) | % | INMET |
| `chuva_mm` | Chuva anual, média das estações | mm | INMET |
| `dias_35` | Dias com máxima ≥ 35 °C, média das estações | dias | INMET |
| `dias_chuva_50` | Dias com chuva ≥ 50 mm, média das estações | dias | INMET |
| `chuva_max_dia` | Maior chuva diária registrada no estado | mm | INMET |
| `n_estacoes_temp`, `n_estacoes_chuva` | Estações que entraram no cálculo | estações | INMET |
| `focos` | Focos de calor no ano (satélite de referência) | focos | INPE Queimadas |
| `focos_por_mil_km2` | Focos por mil km² de área do estado | focos/mil km² | INPE + MapBiomas |
| `prodes_cerrado_km2` | Supressão de vegetação nativa no Cerrado (2007-2012: biênio dividido por 2) | km² | INPE PRODES Cerrado |
| `pct_veg_nativa` | Vegetação nativa (florestas e formações naturais) | % da área | MapBiomas 10.1 |
| `pct_floresta`, `pct_pastagem`, `pct_agricultura` | Cobertura por classe | % da área | MapBiomas 10.1 |
| `perda_veg_nativa_km2` | Perda líquida anual de vegetação nativa (positivo = perda) | km² | MapBiomas 10.1 |
| `area_total` | Área do estado | km² | MapBiomas 10.1 |

## Outras tabelas

| Arquivo | Granularidade | Conteúdo |
|---|---|---|
| `inmet_estacao_mensal.parquet` | estação × mês | Temperatura média, máx., mín., umidade, chuva total, maior chuva diária, dias ≥ 35 °C, dias ≥ 50 mm e dias válidos |
| `inmet_estacoes.csv` | estação | Código, nome, UF, latitude, longitude e altitude |
| `estacoes_tendencia.csv` | estação | Metadados + tendência de temperatura (°C/década) e anos de série |
| `clima_uf_mes.csv` | estado × mês | Temperatura, anomalia, máxima, chuva, anomalia de chuva, umidade e nº de estações |
| `clima_uf_ano.csv` | estado × ano | Indicadores climáticos anuais (subconjunto do painel) |
| `focos_uf_mes.csv` | estado × mês | Focos de calor, 1998-nov/2026 |
| `mapbiomas_uf_ano.csv` | estado × ano | Área (km²) e % de vegetação nativa, floresta, pastagem, agricultura, silvicultura e área urbana, 1985-2024 |
| `prodes_amazonia_legal.csv` | ano | Taxa anual PRODES da Amazônia Legal (km²), 1988-2026 |
| `prodes_cerrado_uf_ano.csv` | estado × ano | Supressão no Cerrado (km²); `estimado_bienal` marca 2001-2012 |
| `brasil_ano.csv` | ano | Média nacional das anomalias e nº de estações |
| `tendencia_uf.csv` | estado | Tendência °C/década, IC 95%, p-valor e variação da vegetação nativa 2007-2024 |
| `fogo_seca_uf_ano.csv` | estado × ano | Base da regressão fogo × chuva (julho a outubro) |
| `prodes_vs_focos.csv` | ano | PRODES Amazônia × focos na Amazônia Legal |
| `resultados.json` | — | Todos os números citados no README, no app e na página |
| `br_uf.geojson` | estado | Limites estaduais simplificados (id = UF) |

## Regras de qualidade aplicadas aos dados do INMET

| Etapa | Regra |
|---|---|
| Leitura | Código −9999 vira dado faltante; temperatura fora de −10 a 50 °C, chuva acima de 150 mm/h e umidade fora de 1 a 100% são descartadas |
| Dia | Válido com ≥ 18 horas medidas |
| Mês | Temperatura com ≥ 20 dias válidos; chuva com no máximo 3 dias faltando |
| Climatologia | Média 2008-2020 por estação e mês, exigindo ≥ 6 anos |
| Ano | Temperatura com ≥ 10 meses válidos; chuva com os 12 meses |
