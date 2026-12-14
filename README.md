![O Brasil está esquentando, estado por estado](docs/img/banner.png)

<h1 align="center">Clima no Brasil, 2007-2026</h1>

<p align="center">
  <b>Como o clima mudou em cada estado do Brasil e como isso se relaciona com queimadas e desmatamento,<br>a partir de 20 anos de dados oficiais.</b>
</p>

<p align="center">
  <a href="https://ykaro-ayres.github.io/clima-brasil/"><b>▶ Página interativa</b></a> ·
  <a href="notebooks/analise.ipynb">Notebook da análise</a> ·
  <a href="docs/metodologia.md">Metodologia</a> ·
  <a href="docs/dicionario_dados.md">Dicionário de dados</a>
</p>

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white">
  <img alt="pandas" src="https://img.shields.io/badge/pandas-150458?logo=pandas&logoColor=white">
  <img alt="statsmodels" src="https://img.shields.io/badge/statsmodels-4051B5">
  <img alt="D3.js" src="https://img.shields.io/badge/D3.js-F9A03C?logo=d3dotjs&logoColor=white">
  <img alt="Plotly" src="https://img.shields.io/badge/Plotly-3F4F75?logo=plotly&logoColor=white">
  <img alt="Streamlit" src="https://img.shields.io/badge/Streamlit-FF4B4B?logo=streamlit&logoColor=white">
  <img alt="Licença MIT" src="https://img.shields.io/badge/licen%C3%A7a-MIT-green">
</p>

---

## Sumário

- [Contexto e perguntas](#contexto-e-perguntas)
- [Principais resultados](#principais-resultados)
- [Dados](#dados)
- [Pipeline e metodologia](#pipeline-e-metodologia)
- [Entregáveis](#entregáveis)
- [Como reproduzir](#como-reproduzir)
- [Estrutura do repositório](#estrutura-do-repositório)
- [Limitações](#limitações)
- [English summary](#english-summary)
- [Autor](#autor)

## Contexto e perguntas

O debate sobre clima no Brasil costuma misturar aquecimento global, desmatamento e queimadas.
Este projeto testa, com dados oficiais e por estado, três perguntas:

1. **A temperatura subiu desde 2007? Em quais estados mais?**
2. **As queimadas acompanham a seca, o desmatamento ou os dois?**
3. **Os estados que perderam mais vegetação nativa aqueceram mais?**

<p align="center"><img src="docs/img/mapa_animado.gif" width="440" alt="Mapa animado da anomalia de temperatura por estado, 2007 a 2026"></p>

## Principais resultados

| | Resultado | Evidência |
|---|---|---|
| 🌡️ | **O Brasil aqueceu cerca de 0,30 °C por década** na média dos estados | IC 95%: 0,10 a 0,51 °C; p = 0,005 |
| 📈 | As **máximas subiram mais rápido**: +0,43 °C por década | p = 0,002 |
| ☀️ | **+9 dias por década** com máxima acima de 35 °C | p = 0,01 |
| 🗺️ | **25 de 25 estados** avaliados têm tendência de alta, 14 com significância estatística | regressão por estado |
| 🌳 | **Mato Grosso, Acre e Rondônia**, no arco do desmatamento, lideram, com ~0,47 °C/década contra ~0,30 nos demais | regressão por estado |
| 🔥 | Uma estação seca (jul-out) **30% mais seca** vem com **+8% de focos de calor** no mesmo estado | efeito fixo de estado, n = 492, p < 0,001 |
| 🔀 | Em 2024, o **desmatamento** na Amazônia Legal estava **36% abaixo** de 2019, mas os **focos** estavam **44% acima** | PRODES × INPE Queimadas |
| ⚖️ | **Resultado negativo:** na escala estadual, perder mais vegetação nativa não se associa a aquecer mais | r ≈ −0,1 |

<p align="center">
  <img src="docs/img/tendencia_estados.png" width="48%" alt="Tendência de temperatura por estado com intervalo de confiança">
  <img src="docs/img/prodes_focos.png" width="48%" alt="Desmatamento e focos de calor na Amazônia Legal">
</p>

**Leitura:** o aquecimento é amplo e atinge todo o país, com picos nos anos de El Niño (2015, 2023 e 2024). As queimadas respondem à seca do ano. O desmatamento recente explica pouco da variação anual do fogo. A ligação entre perda de vegetação e aquecimento local não aparece na escala de estado, o que pede análise em escala mais fina.

## Dados

Todas as fontes são públicas e oficiais.

| Tema | Fonte | Granularidade | Período |
|---|---|---|---|
| Temperatura, chuva, umidade | [INMET](https://portal.inmet.gov.br/dadoshistoricos), estações automáticas | horária, ~9 mil arquivos, 704 estações | 2007 a nov/2026 |
| Desmatamento Amazônia | [INPE PRODES (TerraBrasilis)](https://terrabrasilis.dpi.inpe.br) | anual, Amazônia Legal | 2007-2026 |
| Desmatamento Cerrado | INPE, Nota Técnica Prodes Cerrado 2026 | anual, por estado | 2007-2026 |
| Focos de calor | [INPE Programa Queimadas](https://queimadas.dgi.inpe.br/queimadas/portal/estatistica_estados) | mensal, por estado | 2007 a nov/2026 |
| Uso e cobertura do solo | [MapBiomas Coleção 10.1](https://brasil.mapbiomas.org/estatisticas) | anual, por município | 2007-2024 |

Descrição de cada coluna em [`docs/dicionario_dados.md`](docs/dicionario_dados.md).

## Pipeline e metodologia

```mermaid
flowchart LR
    A[INMET<br>ZIPs horários] -->|src/inmet.py| B[Séries mensais<br>por estação]
    B -->|src/limpeza.py| C[Anomalias por estação<br>→ estado → Brasil]
    D[INPE<br>PRODES e Queimadas] -->|src/limpeza.py| E[Painel<br>estado × ano]
    F[MapBiomas<br>cobertura do solo] -->|src/limpeza.py| E
    C --> E
    E -->|src/analise.py| G[Tendências e<br>regressões]
    G --> H[Notebook]
    G --> I[Página D3<br>GitHub Pages]
    G --> J[App Streamlit]
```

**Principais decisões técnicas:**

- **Controle de qualidade:** códigos de erro e leituras fisicamente impossíveis são removidos. Um dia exige 18 horas válidas; um mês exige 20 dias para temperatura e no máximo 3 dias faltando para chuva.
- **Anomalia por estação:** a rede do INMET passou de ~260 para ~630 estações no período. Comparar médias brutas criaria tendências falsas pela entrada de estações novas, então cada estação é comparada com a própria média de 2008-2020.
- **Inferência:** a tendência linear vem com intervalo de confiança de 95%. A relação fogo × chuva usa regressão log-linear com **efeito fixo de estado** e erros agrupados por estado, de modo que cada estado é comparado com ele mesmo.
- **Compatibilização de fontes:** os biênios do PRODES Cerrado (até 2012) são distribuídos entre os anos. A diferença entre o ano PRODES (agosto a julho) e o ano civil está documentada.

Detalhes em [`docs/metodologia.md`](docs/metodologia.md).

## Entregáveis

| | Descrição |
|---|---|
| **[Página interativa](https://ykaro-ayres.github.io/clima-brasil/)** | Data story em D3.js com listras de aquecimento por estado, mapa animado ano a ano (temperatura, chuva, fogo, vegetação) e gráficos explicativos. Estática, hospedada no GitHub Pages. |
| **[Notebook](notebooks/analise.ipynb)** | Análise passo a passo, com gráficos, estatísticas e conclusões. |
| **[App Streamlit](app/app.py)** | Painel exploratório com filtros por indicador, ano e estado, mapa de estações e sazonalidade mensal. |
| **[Tabelas tratadas](data/processed/)** | Painel estado × ano pronto para reuso em outras análises ou no Power BI. |

## Como reproduzir

```bash
git clone https://github.com/Ykaro-Ayres/clima-brasil.git
cd clima-brasil
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

streamlit run app/app.py         # o app usa os dados já processados
```

Para refazer tudo a partir dos dados brutos:

1. Baixe os ZIPs anuais do INMET (2007 a 2026) para `data/raw/inmet/`.
2. Baixe a planilha de estatísticas de cobertura do MapBiomas (Coleção 10.1) e salve como `data/raw/mapbiomas/mapbiomas_col10_1.xlsx`.
3. Rode o pipeline:

```bash
python src/inmet.py             # ~10 min: lê ~9 mil arquivos horários
python src/limpeza.py           # padroniza e cruza as bases
python src/analise.py           # estatísticas -> data/processed/resultados.json
python src/exportar_site.py     # atualiza a página docs/index.html
python src/imagens_readme.py    # atualiza o banner e o GIF
```

## Estrutura do repositório

```
clima-brasil/
├── app/app.py                  # app Streamlit
├── data/
│   ├── raw/                    # dados brutos (INMET e MapBiomas não versionados por tamanho)
│   └── processed/              # tabelas tratadas + resultados.json
├── docs/
│   ├── index.html              # página interativa (GitHub Pages)
│   ├── metodologia.md
│   ├── dicionario_dados.md
│   └── img/                    # figuras do README
├── notebooks/analise.ipynb     # análise completa
├── site/template.html          # modelo da página interativa
├── src/
│   ├── inmet.py                # ZIPs do INMET -> séries mensais por estação
│   ├── limpeza.py              # padronização e painel estado × ano
│   ├── analise.py              # tendências e regressões
│   ├── exportar_site.py        # gera docs/index.html
│   └── imagens_readme.py       # banner e GIF
└── requirements.txt
```

## Limitações

- **Associação não é causalidade.** O aquecimento observado combina mudança climática global, El Niño/La Niña e efeitos locais de uso do solo, e estes dados não separam essas causas.
- **Série curta para clima:** são 20 anos, e por isso os intervalos de confiança são largos.
- **Cobertura desigual:** a rede de estações é esparsa na Amazônia. Amapá e Roraima ficaram fora das tendências estaduais.
- **Arquivos corrompidos:** alguns arquivos nos ZIPs do INMET de 2009, 2013 e 2025 foram descartados. O método de anomalias reduz o impacto.
- **2026 parcial:** os dados vão até novembro.
- **Medidas diferentes:** focos de calor contam detecções de fogo, não área queimada. O MapBiomas mede perda líquida e o PRODES mede supressão bruta.

## English summary

An end-to-end data analysis of **20 years of official climate data for Brazil (2007-2026)** at the state level. Hourly records from 700+ INMET weather stations (~9k files) are processed into station-level anomalies, so that network growth does not create spurious trends. The anomalies are then aggregated by state and combined with INPE deforestation (PRODES) and fire data and with MapBiomas land cover.

**Key findings:** Brazil warmed about **+0.30 °C per decade** (95% CI 0.10-0.51). All 25 states with long records show warming, led by the deforestation arc (Mato Grosso, Acre, Rondônia, ~0.47 °C/decade). Dry-season drought is a significant driver of fire activity (a 30% drier July-October season comes with about +8% fire detections, state fixed effects, p < 0.001). In 2024, fires in the Legal Amazon rose 44% vs. 2019 while deforestation was 36% lower. At the state scale, native vegetation loss is not associated with faster warming.

**Stack:** Python (pandas, NumPy, statsmodels), D3.js (interactive data story on GitHub Pages), Plotly and Streamlit (exploratory app), Jupyter.

## Autor

**Ykaro Souza**, analista de dados
[Portfólio](https://ykaro-ayres.github.io/Portifolio/) · [GitHub](https://github.com/Ykaro-Ayres)

Se este projeto foi útil, deixe uma ⭐ no repositório.
