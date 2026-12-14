### Fontes de dados

| Tema | Fonte | Recorte usado |
|---|---|---|
| Temperatura, chuva, umidade | INMET, dados históricos anuais das estações automáticas | dados horários, 2007 a nov/2026 |
| Desmatamento Amazônia | INPE, PRODES (TerraBrasilis), taxa anual da Amazônia Legal | 2007 a 2026 |
| Desmatamento Cerrado | INPE, Nota Técnica Prodes Cerrado 2026, Tabela 3 | por estado, 2007 a 2026 |
| Queimadas | INPE, Programa Queimadas, focos por estado e mês (satélite de referência) | 2007 a nov/2026 |
| Uso e cobertura do solo | MapBiomas, Coleção 10.1, estatísticas por estado | 2007 a 2024 |

### Como o clima foi calculado

1. **Hora → dia.** Um dia só conta se tiver pelo menos 18 das 24 horas medidas. Leituras
   fisicamente impossíveis (temperatura fora de −10 a 50 °C, chuva acima de 150 mm/h) e o
   código −9999 do INMET viram dado faltante.
2. **Dia → mês.** A temperatura média do mês exige 20 dias válidos. O total de chuva do mês
   só é aceito com no máximo 3 dias faltando, porque um dia sem registro de chuva
   subestimaria o total.
3. **Anomalia por estação.** Cada estação é comparada com a sua própria média de 2008 a 2020
   para aquele mês do ano (com pelo menos 6 anos de dados). A rede do INMET cresceu de
   cerca de 260 para mais de 600 estações no período. Se a média do estado fosse calculada
   direto, a entrada de estações em lugares mais quentes ou mais frios criaria tendências
   falsas. Com anomalias, cada estação só é comparada consigo mesma.
4. **Estação → estado → Brasil.** A anomalia do estado é a média das anomalias das suas
   estações. O número do Brasil é a média simples dos estados.
5. **Tendência.** Regressão linear da anomalia anual contra o ano, com intervalo de confiança
   de 95%.

### Queimadas x chuva

Regressão do log dos focos de julho a outubro contra a anomalia de chuva e de temperatura no
mesmo período, com efeito fixo de estado (cada estado comparado com ele mesmo) e erros
agrupados por estado. 2026 fica de fora porque o ano não está completo.

### Limitações (importante ler)

- **Correlação não é causalidade.** O projeto mostra associações. O aquecimento observado
  combina mudança climática global, El Niño/La Niña (2015-16, 2023-24) e efeitos locais de
  uso do solo, e estes dados não separam essas causas.
- **Série curta.** 20 anos é pouco para clima; a tendência tem intervalo de confiança largo.
  O INMET publica dados automáticos desde 2000, mas o projeto começa em 2007.
- **Arquivos com falha.** Alguns arquivos dentro dos ZIPs de 2009, 2013 e 2025 estavam
  corrompidos e foram ignorados (cerca de 5, 78 e 71 estações). O método de anomalias reduz
  o impacto, mas esses anos têm menos estações.
- **Cobertura desigual.** Amapá e Roraima têm poucas estações com série longa e ficam fora
  das tendências por estado. A Amazônia, em geral, tem rede esparsa.
- **Ano PRODES** vai de agosto a julho, diferente do ano civil das outras bases.
- **Focos de calor** contam detecções de fogo, não área queimada.
- **MapBiomas** mede perda líquida de vegetação nativa (perda menos regeneração), enquanto o
  PRODES mede supressão bruta. Os números não são diretamente comparáveis.
