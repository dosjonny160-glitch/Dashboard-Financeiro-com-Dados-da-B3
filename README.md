# Dashboard Financeiro de Companhias Abertas — CVM | universo de emissores da B3

Projeto de análise financeira com demonstrações contábeis padronizadas de companhias abertas. A fonte automatizada é o conjunto DFP da Comissão de Valores Mobiliários (CVM), consultado pela API pública CKAN do Portal de Dados Abertos e licenciado sob ODbL. O recorte publicado inicialmente é a Demonstração do Resultado (DRE) consolidada do exercício de 2025.

> **Precisão sobre a fonte:** este pipeline não baixa cotações de ações da B3. A página de Cotações Históricas da B3 veda coleta automatizada. A API brapi, embora ofereça cotações de teste, proíbe redistribuir os dados. Para que uma base real possa ser publicada no repositório sem contornar termos, a ingestão automatizada foi baseada na DFP aberta da CVM. O projeto analisa demonstrações financeiras de companhias abertas, várias delas emissoras listadas no mercado brasileiro; não é um dashboard de preços de mercado.

## Fonte pública e licença

- **Conjunto:** [Cias Abertas — Formulário de Demonstrações Financeiras Padronizadas (DFP)](https://dados.cvm.gov.br/dataset/cia_aberta-doc-dfp).
- **API de metadados:** `https://dados.cvm.gov.br/api/3/action/package_show?id=cia_aberta-doc-dfp`.
- **Licença informada pela API:** Open Data Commons Open Database License (ODbL).
- **Exercício inicial:** 2025, o último exercício anual completo disponível no conjunto consultado em dezembro de 2026.
- **Arquivo:** recurso `dfp_cia_aberta_2025.zip`, descoberto por metadados CKAN; o processo valida a licença e o domínio oficial antes de baixar.
- **Atualização:** os metadados do conjunto indicam revisão semanal.

## Cobertura do snapshot publicado

O relatório de qualidade gerado pelo pipeline para o exercício de 2025 registra:

| Verificação | Resultado |
|---|---:|
| Linhas da DRE consolidada | 15.557 |
| Companhias identificadas | 445 |
| Códigos de conta distintos | 202 |
| Moeda reportada | REAL |
| Escalas encontradas | MIL e UNIDADE |

Os valores permanecem na escala original informada pela companhia. A existência de duas escalas impede comparar valores absolutos sem antes padronizar a unidade; as medidas do modelo Power BI devem respeitar esse contexto. Os números acima descrevem o arquivo processado, não o universo completo de empresas listadas nem um ranking de desempenho de mercado.

## Objetivos analíticos

- Comparar as linhas da DRE consolidada entre companhias.
- Analisar receita líquida, custo, resultado bruto, resultado operacional antes do financeiro e resultado líquido.
- Calcular margens somente entre contas compatíveis da mesma companhia, período, moeda e escala.
- Preservar a procedência e o identificador CVM da companhia.

## Estrutura publicada

```text
.
├── .github/workflows/
│   ├── ci.yml
│   └── atualizar-dados-cvm.yml
├── data/
│   ├── raw/                         # ZIP original e manifesto; raw não é versionado
│   └── processed/
│       ├── dre_cia_aberta_2025.csv
│       ├── dim_empresa_2025.csv
│       └── relatorio_cvm_2025.json
├── docs/
├── powerbi/
│   ├── consultas/FactDRE.pq
│   └── medidas/Medidas_DAX.dax
├── scripts/
│   ├── 01_baixar_dfp.py
│   └── 02_preparar_dfp.py
├── src/b3_dashboard/
│   ├── cvm.py
│   └── cotahist.py                 # parser COTAHIST mantido para uso manual autorizado
└── tests/
```

## Como executar

Requisitos: Python 3.11 ou superior.

```bash
python -m pip install -r requirements.txt
python scripts/01_baixar_dfp.py --year 2025
python scripts/02_preparar_dfp.py --year 2025
```

O primeiro script consulta a API CKAN da CVM, confirma que o conjunto está aberto e sob licença ODbL, identifica o recurso anual e registra o SHA-256 do ZIP. O segundo script extrai somente a DRE consolidada do exercício e gera tabelas por companhia e conta. Os arquivos brutos ficam locais; somente a base tratada e seus manifestos são publicados.

O GitHub Actions executa a atualização da base e publica:
- `dre_cia_aberta_2025.csv`: valores contábeis por companhia, conta, moeda e escala.
- `dim_empresa_2025.csv`: dimensão de companhias por código CVM e CNPJ.
- `relatorio_cvm_2025.json`: cobertura, linhas, moedas, escalas e fonte.

## Modelo Power BI

1. Importe `data/processed/dre_cia_aberta_2025.csv` com `powerbi/consultas/FactDRE.pq`.
2. Importe `data/processed/dim_empresa_2025.csv` como dimensão de empresas.
3. Relacione a dimensão pelo código CVM.
4. Importe as medidas em `powerbi/medidas/Medidas_DAX.dax`.

## Limites de interpretação

- Valores contábeis são mantidos na moeda e escala reportadas. Não compare valores entre moedas ou escalas diferentes sem conversão e padronização.
- Reapresentações podem alterar os valores; a CVM atualiza o conjunto quando há reapresentações.
- O resultado contábil não equivale a preço de ação, retorno do investidor ou recomendação de investimento.
- Este snapshot contém uma DRE consolidada anual; não substitui análise de balanço, fluxo de caixa ou informações trimestrais.
- A cobertura efetiva depende do conjunto de empresas e formulários enviados à CVM.

## Uso do COTAHIST da B3

O parser em `src/b3_dashboard/cotahist.py` e sua preparação manual continuam disponíveis para arquivos obtidos pelo usuário diretamente nos canais da B3, conforme os termos aplicáveis. A B3 veda coleta automatizada; por isso o workflow público não baixa nem redistribui arquivos COTAHIST.

## Licença e atribuição

Os dados DFP são publicados pela CVM sob ODbL. Atribua a Comissão de Valores Mobiliários e mantenha a licença indicada no conjunto. O código deste repositório é independente dos dados oficiais.
