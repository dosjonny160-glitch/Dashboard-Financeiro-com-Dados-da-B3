# Modelo de dados Power BI

## Tabelas
- FactCotacoes: uma linha por pregão, ticker, código BDI e tipo de mercado, conforme o filtro do processo.
- DimData: calendário contínuo com ano, mês, ano-mês, trimestre e dia da semana.
- DimAtivo: dimensão derivada de ticker, empresa, ISIN, especificação e tipo de mercado, com uma linha por ticker no recorte carregado.

## Relacionamentos

| Origem | Destino | Cardinalidade | Direção |
|---|---|---|---|
| DimData[Data] | FactCotacoes[data_pregao] | 1:* | Única |
| DimAtivo[ticker] | FactCotacoes[ticker] | 1:* | Única |

Não crie relacionamento bidirecional sem justificativa. Marque DimData como tabela de datas.

## Página executiva sugerida
1. Cartões: volume financeiro nominal, número de negócios, quantidade de títulos e variação observada do período.
2. Linha: preço de último negócio por data e ticker.
3. Barras: ranking de ativos por volume financeiro nominal.
4. Matriz: ticker, empresa, último preço, variação observada, volume e negócios.
5. Segmentadores: período, ticker e empresa.

## Interpretação
O volume financeiro e as cotações refletem os valores registrados na época. A B3 informa que sua série histórica não contém ajustes por inflação ou proventos. A variação do preço do primeiro ao último pregão do recorte é descritiva e não equivale ao retorno total de um investimento.
