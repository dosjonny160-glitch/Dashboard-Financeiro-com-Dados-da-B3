let
    Fonte = Csv.Document(
        File.Contents("data/processed/dre_cia_aberta_2025.csv"),
        [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]
    ),
    Cabecalhos = Table.PromoteHeaders(Fonte, [PromoteAllScalars=true]),
    Tipos = Table.TransformColumnTypes(Cabecalhos, {
        {"ano", Int64.Type},
        {"data_referencia", type date},
        {"cd_cvm", type text},
        {"cnpj", type text},
        {"empresa", type text},
        {"codigo_conta", type text},
        {"descricao_conta", type text},
        {"valor_conta", type number},
        {"moeda", type text},
        {"escala_moeda", type text}
    }, "pt-BR")
in
    Tipos
