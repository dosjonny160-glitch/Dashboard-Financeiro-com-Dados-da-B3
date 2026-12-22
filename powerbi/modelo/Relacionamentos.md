# Modelo dimensional — DFP/CVM

## Tabelas

- FactDRE: uma linha por companhia, exercício, conta contábil e versão consolidada selecionada.
- DimEmpresa: uma linha por código CVM, com CNPJ e denominação da companhia.
- DimData: pode ser criada no Power BI a partir de FactDRE[data_referencia] caso sejam adicionados outros exercícios.

## Relacionamentos

- DimEmpresa[cd_cvm] (1) → FactDRE[cd_cvm] (*), direção única.
- DimData[Data] (1) → FactDRE[data_referencia] (*), caso a dimensão calendário seja criada.

## Cuidados

- Manter a moeda e a escala como filtros/atributos; não somar valores de moedas ou escalas diferentes.
- A medida de cada subtotal DRE deve filtrar o código de conta exato (por exemplo, 3.01, 3.03, 3.11) para evitar somar linhas-pai e linhas-filhas.
- O dataset DFP é contábil. Não representa cotação de ações, volume de negociação ou retorno ao acionista.
