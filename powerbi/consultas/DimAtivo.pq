let
    Fonte = FactCotacoes,
    Colunas = Table.SelectColumns(Fonte, {"ticker", "empresa", "isin", "especificacao", "tipo_mercado"}),
    Distintos = Table.Distinct(Colunas, {"ticker"}),
    Ordenado = Table.Sort(Distintos, {{"ticker", Order.Ascending}})
in
    Ordenado
