from __future__ import annotations

import argparse
import json
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

import pandas as pd

from b3_dashboard.cotahist import iter_quotation_records, validate_archive


def prepare_file(input_file: str | Path, output_dir: str | Path) -> dict:
    source = Path(input_file)
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)

    summary = validate_archive(source)
    detail_path = output / "cotacoes_diarias.csv"
    summary_path = output / "resumo_ativo.csv"
    if detail_path.exists():
        detail_path.unlink()

    grouped: dict[tuple[str, str], dict] = defaultdict(
        lambda: {
            "empresa": "",
            "primeira_data": "",
            "ultima_data": "",
            "primeiro_fechamento": None,
            "ultimo_fechamento": None,
            "volume_financeiro_total": Decimal("0"),
            "negocios_total": 0,
            "pregoes_com_cotacao": 0,
            "quantidade_titulos_total": 0,
        }
    )
    detail_rows: list[dict] = []
    chunk_size = 50_000

    def flush() -> None:
        if not detail_rows:
            return
        frame = pd.DataFrame(detail_rows)
        frame.to_csv(
            detail_path,
            mode="a",
            index=False,
            header=not detail_path.exists(),
            encoding="utf-8-sig",
            decimal=".",
        )
        detail_rows.clear()

    for row in iter_quotation_records(source):
        # O dashboard inicial considera somente mercado à vista (010).
        # A seleção é explícita para não misturar opções, termo e outros mercados.
        if row["tipo_mercado"] != "010" or row["codigo_bdi"] != "02":
            continue
        key = (row["ticker"], row["tipo_mercado"])
        agg = grouped[key]
        agg["empresa"] = row["empresa"]
        date = row["data_pregao"]
        if not agg["primeira_data"] or date < agg["primeira_data"]:
            agg["primeira_data"] = date
            agg["primeiro_fechamento"] = row["preco_ultimo"]
        if not agg["ultima_data"] or date > agg["ultima_data"]:
            agg["ultima_data"] = date
            agg["ultimo_fechamento"] = row["preco_ultimo"]
        agg["volume_financeiro_total"] += row["volume_financeiro"] or Decimal("0")
        agg["negocios_total"] += row["numero_negocios"] or 0
        agg["pregoes_com_cotacao"] += 1
        agg["quantidade_titulos_total"] += row["quantidade_titulos"] or 0
        detail_rows.append(row)
        if len(detail_rows) >= chunk_size:
            flush()
    flush()
    if not grouped:
        raise ValueError(
            "Nenhum registro passou pelos filtros de mercado 010 e BDI 02. "
            "Confira a edição do arquivo e o escopo definido para o dashboard."
        )

    summary_rows = []
    for (ticker, market), agg in sorted(grouped.items()):
        first = agg["primeiro_fechamento"]
        last = agg["ultimo_fechamento"]
        variation = None
        if first is not None and last is not None and first != 0:
            variation = (last / first - Decimal("1")) * Decimal("100")
        summary_rows.append(
            {
                "ticker": ticker,
                "tipo_mercado": market,
                "empresa": agg["empresa"],
                "primeira_data": agg["primeira_data"],
                "ultima_data": agg["ultima_data"],
                "fechamento_primeiro_pregao": first,
                "fechamento_ultimo_pregao": last,
                "variacao_observada_pct": variation,
                "volume_financeiro_total": agg["volume_financeiro_total"],
                "negocios_total": agg["negocios_total"],
                "pregoes_com_cotacao": agg["pregoes_com_cotacao"],
                "quantidade_titulos_total": agg["quantidade_titulos_total"],
            }
        )
    pd.DataFrame(summary_rows).to_csv(
        summary_path, index=False, encoding="utf-8-sig", decimal="."
    )

    report = {
        "arquivo_origem": source.name,
        "registros_cotacao_no_arquivo": summary.quotation_count,
        "registros_mercado_a_vista_exportados": int(sum(x["pregoes_com_cotacao"] for x in summary_rows)),
        "ativos_mercado_a_vista": len(summary_rows),
        "data_geracao_header": summary.generation_date,
        "criterios_filtro": {"tipo_mercado": "010", "codigo_bdi": "02"},
        "observacao": (
            "Cotações nominais sem ajuste por proventos, eventos corporativos ou inflação. "
            "A variação observada entre primeiro e último fechamento não é retorno total."
        ),
    }
    (output / "relatorio_validacao.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Prepara o COTAHIST para Power BI.")
    parser.add_argument("--input", required=True, help="Caminho do COTAHIST.AAAA.TXT")
    parser.add_argument("--output", default="data/processed", help="Pasta de saída")
    args = parser.parse_args()
    report = prepare_file(args.input, args.output)
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
