# Leiaute COTAHIST utilizado

A leitura é baseada no documento público de leiaute de Cotações Históricas da B3, que define registros de 245 bytes e três tipos: header (00), cotação diária (01) e trailer (99).

As posições abaixo são inclusivas e numeradas a partir de 1, como no manual.

| Campo | Posição inicial | Posição final | Tratamento |
|---|---:|---:|---|
| Tipo de registro | 1 | 2 | Texto |
| Data do pregão | 3 | 10 | AAAAMMDD |
| Código BDI | 11 | 12 | Texto |
| Código de negociação | 13 | 24 | Texto |
| Tipo de mercado | 25 | 27 | Texto |
| Nome resumido da empresa | 28 | 39 | Texto |
| Especificação | 40 | 49 | Texto |
| Moeda | 53 | 56 | Texto |
| Preço de abertura | 57 | 69 | 11 inteiros + 2 decimais implícitos |
| Preço máximo | 70 | 82 | 11 inteiros + 2 decimais implícitos |
| Preço mínimo | 83 | 95 | 11 inteiros + 2 decimais implícitos |
| Preço médio | 96 | 108 | 11 inteiros + 2 decimais implícitos |
| Preço último | 109 | 121 | 11 inteiros + 2 decimais implícitos |
| Número de negócios | 148 | 152 | Inteiro |
| Quantidade total de títulos | 153 | 170 | Inteiro |
| Volume total | 171 | 188 | 16 inteiros + 2 decimais implícitos |
| Fator de cotação | 211 | 217 | Inteiro |
| ISIN/código interno | 231 | 242 | Texto |
| Total de registros no trailer | 32 | 42 | Inteiro, inclui header e trailer |

## Escopo de análise

O processo exporta somente registros com tipo de mercado 010 (mercado à vista) e código BDI 02 (lote padrão). Esse filtro reduz a mistura com outros mercados e categorias de papel. O filtro não é uma classificação completa de todas as ações negociadas e deve ser revisto se o escopo do dashboard for ampliado.

## Precisão e unidades

- Os preços são armazenados no arquivo como inteiros com duas casas decimais implícitas.
- O volume total é armazenado com duas casas decimais implícitas.
- A quantidade de títulos e o número de negócios são inteiros.
- O fator de cotação deve ser mantido como dimensão informativa. Não multiplique nem divida preços automaticamente sem considerar a convenção de cotação do instrumento.
- O campo de moeda é preservado. Não some volumes de moedas diferentes em uma única medida sem conversão metodologicamente definida.

O código valida o tamanho de cada registro, a sequência header/dados/trailer e a contagem total declarada pelo trailer. A validação é estrutural; não substitui a confirmação de que a edição e o arquivo foram obtidos corretamente no portal da B3.
