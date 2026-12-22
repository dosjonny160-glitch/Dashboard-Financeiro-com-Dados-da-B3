# Dashboard Financeiro com Dados da B3

Projeto de análise de dados de mercado para transformar a série histórica oficial de cotações da B3 em uma camada analítica preparada para Power BI. O escopo inicial contempla ações no mercado à vista, com foco em evolução de preços observados, volume financeiro nominal, quantidade de títulos, número de negócios e comparação descritiva entre ativos.

> **Importante sobre a fonte:** a B3 informa que sua série histórica é disponibilizada em arquivos ZIP com registros TXT de largura fixa e leiaute próprio. A página da B3 também veda expressamente coleta automatizada. Por esse motivo, este projeto não faz scraping nem download automático: o arquivo deve ser obtido manualmente pelo usuário no portal oficial e processado localmente. Consulte os [termos e a página oficial de Cotações Históricas](https://www.b3.com.br/pt_br/market-data-e-indices/servicos-de-dados/market-data/historico/mercado-a-vista/cotacoes-historicas/).

## Objetivos analíticos

- Construir uma base diária padronizada a partir do arquivo COTAHIST.
- Comparar preços de abertura, máxima, mínima, média e último negócio.
- Analisar volume financeiro nominal, quantidade de títulos e número de negócios.
- Criar indicadores DAX para variação observada no período, participação no volume e ranking de ativos.
- Documentar as limitações da série histórica para evitar interpretação como retorno total ou recomendação de investimento.

## Fonte e metodologia

**Fonte primária:** B3 — Cotações Históricas / arquivo COTAHIST.AAAA.TXT.

A documentação da B3 descreve registros de 245 bytes, com header 00, cotações diárias 01 e trailer 99. O parser utiliza as posições fixas do leiaute oficial, valida o comprimento dos registros e confere a quantidade declarada no trailer. Consulte [o leiaute oficial em PDF](https://www.b3.com.br/data/files/C8/F3/08/B4/297BE410F816C9E492D828A8/SeriesHistoricas_Layout.pdf) e a síntese das posições em [docs/leiaute_cotahist.md](docs/leiaute_cotahist.md).

**Filtro do escopo inicial:**
- Tipo de mercado 010 — mercado à vista.
- Código BDI 02 — lote padrão.

Os demais tipos de mercado e códigos BDI são excluídos da primeira versão para não misturar instrumentos e modalidades distintas. O escopo pode ser ampliado após revisão do dicionário oficial.

### Limitações que precisam acompanhar qualquer publicação

1. A B3 informa que os valores são apresentados na moeda e na forma de cotação da época.
2. A série histórica não é ajustada por inflação nem por proventos, como dividendos, bonificações e direitos de subscrição.
3. A variação entre o primeiro e o último preço observado no recorte é uma variação nominal de preço, não retorno total do acionista.
4. O campo de volume financeiro é nominal; não agregue períodos com moedas diferentes sem conversão documentada.
5. Mudanças de ticker, ISIN, fator de cotação e eventos corporativos exigem avaliação antes de comparar séries longas.
6. O projeto não calcula recomendação de compra/venda nem prevê desempenho futuro.

## Estrutura do repositório

~~~text
.
├── data/
│   ├── raw/                  # arquivo B3 obtido manualmente; não versionado
│   └── processed/            # CSVs locais para Power BI; não versionados
├── docs/
│   └── leiaute_cotahist.md
├── powerbi/
│   ├── consultas/            # Power Query M
│   ├── medidas/              # medidas DAX
│   ├── modelo/                # modelo dimensional
│   └── tema/                  # tema visual
├── scripts/
│   └── 01_preparar_dados.py
├── src/b3_dashboard/
│   ├── cotahist.py
│   └── prepare.py
└── tests/
~~~

## Como executar

### 1. Requisitos

- Python 3.11 ou superior.
- Power BI Desktop.
- Arquivo de Cotações Históricas baixado manualmente no portal da B3.
- Espaço em disco adequado ao tamanho do arquivo anual.

### 2. Instalação

~~~bash
python -m venv .venv
~~~

Windows:

~~~powershell
.venv\Scripts\Activate.ps1
~~~

Linux/macOS:

~~~bash
source .venv/bin/activate
~~~

Instale as dependências:

~~~bash
python -m pip install -r requirements.txt
~~~

### 3. Obter e posicionar o arquivo

1. Acesse a página oficial de Cotações Históricas da B3.
2. Escolha e baixe manualmente o arquivo anual de interesse.
3. Descompacte o ZIP.
4. Copie o arquivo COTAHIST.AAAA.TXT para data/raw/.
5. Não publique o arquivo bruto no GitHub.

### 4. Preparar os dados

~~~bash
python scripts/01_preparar_dados.py --input data/raw/COTAHIST_2025.TXT --output data/processed
~~~

Ajuste o nome do arquivo para a edição que você baixou. O processo gera:

| Arquivo | Conteúdo |
|---|---|
| cotacoes_diarias.csv | Cotações diárias filtradas para mercado à vista e lote padrão |
| resumo_ativo.csv | Resumo por ativo no período processado |
| relatorio_validacao.json | Contagem de registros, filtros e observações metodológicas |

O parser lê linha a linha e valida o arquivo antes da exportação. O arquivo de origem não é alterado.

## Modelo Power BI

1. Importe cotacoes_diarias.csv usando a consulta M em powerbi/consultas/FactCotacoes.pq.
2. Crie a consulta DimData com powerbi/consultas/DimData.pq.
3. Crie a consulta DimAtivo com powerbi/consultas/DimAtivo.pq.
4. Relacione DimData[Data] com FactCotacoes[data_pregao].
5. Relacione DimAtivo[ticker] com FactCotacoes[ticker].
6. Marque DimData como tabela de datas.
7. Importe as medidas de powerbi/medidas/Medidas_DAX.dax.
8. Opcionalmente, importe powerbi/tema/tema_b3.json.

O modelo e as relações estão detalhados em [powerbi/modelo/Relacionamentos.md](powerbi/modelo/Relacionamentos.md).

## Indicadores sugeridos

- Volume financeiro nominal por ativo.
- Número de negócios por dia e por ativo.
- Quantidade de títulos negociados.
- Preço de último negócio ao longo do tempo.
- Amplitude intradiária média.
- Participação de cada ativo no volume selecionado.
- Ranking de ativos por volume financeiro.
- Variação observada do preço no período filtrado.

## Testes e qualidade

Os testes unitários usam registros sintéticos construídos de acordo com o leiaute, sem representar cotações reais. Para executar:

~~~bash
python -m pip install -r requirements-dev.txt
pytest -q
ruff check src scripts tests
~~~

O GitHub Actions executa as verificações automaticamente em push e pull request.

## Próxima etapa de publicação visual

O repositório contém parser, preparação dos dados, consultas M, medidas DAX, modelo e tema. O arquivo PBIX final deve ser montado e validado no Power BI Desktop após a importação de um arquivo oficial real. Não foi incluído um PBIX fictício ou uma captura de tela sem dados reais.

## Licença e uso

Este repositório contém código e documentação de análise. Não redistribui arquivos brutos da B3. Respeite os termos de uso da fonte original e atribua a origem dos dados em qualquer dashboard derivado.
