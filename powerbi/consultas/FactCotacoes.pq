let
    CaminhoArquivo = "data/processed/cotacoes_diarias.csv",
    Fonte = Csv.Document(File.Contents(CaminhoArquivo), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Cabecalhos = Table.PromoteHeaders(Fonte, [PromoteAllScalars = true]),
    Tipos = Table.TransformColumnTypes(Cabecalhos, {
        {"data_pregao", type date}, {"codigo_bdi", type text}, {"ticker", type text},
        {"tipo_mercado", type text}, {"empresa", type text}, {"especificacao", type text},
        {"moeda", type text}, {"preco_abertura", type number}, {"preco_maximo", type number},
        {"preco_minimo", type number}, {"preco_medio", type number}, {"preco_ultimo", type number},
        {"numero_negocios", Int64.Type}, {"quantidade_titulos", Int64.Type},
        {"volume_financeiro", type number}, {"fator_cotacao", Int64.Type}, {"isin", type text}
    }, "en-US"),
    LinhasValidas = Table.SelectRows(Tipos, each [ticker] <> null and [ticker] <> "" and [data_pregao] <> null),
    AdicionaAno = Table.AddColumn(LinhasValidas, "ano", each Date.Year([data_pregao]), Int64.Type),
    AdicionaMes = Table.AddColumn(AdicionaAno, "mes", each Date.Month([data_pregao]), Int64.Type)
in
    AdicionaMes
