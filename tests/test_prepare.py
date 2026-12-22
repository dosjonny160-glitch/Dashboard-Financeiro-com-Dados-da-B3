from pathlib import Path

import pandas as pd

from b3_dashboard.prepare import prepare_file

from tests.test_cotahist import record


def create_source(path: Path) -> Path:
    header = record("00", {(3, 15): "COTAHIST.2025", (16, 23): "BOVESPA ", (24, 31): "20251231"})
    rows = []
    for date, close, volume in [
        ("20250102", "0000000035000", "000000000001234567"),
        ("20250103", "0000000036000", "000000000001000000"),
    ]:
        rows.append(
            record(
                "01",
                {
                    (3, 10): date,
                    (11, 12): "02",
                    (13, 24): "PETR4       ",
                    (25, 27): "010",
                    (28, 39): "PETROBRAS   ",
                    (40, 49): "PN        ",
                    (57, 69): close,
                    (109, 121): close,
                    (148, 152): "00125",
                    (153, 170): "000000000000012345",
                    (171, 188): volume,
                    (211, 217): "0000001",
                },
            )
        )
    trailer = record(
        "99",
        {
            (3, 15): "COTAHIST.2025",
            (16, 23): "BOVESPA ",
            (24, 31): "20251231",
            (32, 42): f"{len(rows) + 2:011d}",
        },
    )
    path.write_bytes(b"\n".join([header, *rows, trailer]) + b"\n")
    return path


def test_prepare_exports_detail_and_summary(tmp_path):
    source = create_source(tmp_path / "COTAHIST.2025.TXT")
    output = tmp_path / "out"
    report = prepare_file(source, output)

    detail = pd.read_csv(output / "cotacoes_diarias.csv")
    summary = pd.read_csv(output / "resumo_ativo.csv")
    assert len(detail) == 2
    assert len(summary) == 1
    assert summary.loc[0, "ticker"] == "PETR4"
    assert round(summary.loc[0, "variacao_observada_pct"], 2) == 2.86
    assert report["ativos_mercado_a_vista"] == 1
    assert (output / "relatorio_validacao.json").exists()
