let
    Fonte = Csv.Document(
        File.Contents("data/processed/dim_empresa_2025.csv"),
        [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]
    ),
    Cabecalhos = Table.PromoteHeaders(Fonte, [PromoteAllScalars=true]),
    Tipos = Table.TransformColumnTypes(Cabecalhos, {
        {"cd_cvm", type text},
        {"cnpj", type text},
        {"empresa", type text}
    }, "pt-BR")
in
    Tipos
