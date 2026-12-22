from pathlib import Path

import pytest

from b3_dashboard.cotahist import (
    CotahistFormatError,
    iter_quotation_records,
    parse_quotation_record,
    validate_archive,
)


def record(kind: str, fields: dict[int, str] | None = None) -> bytes:
    data = bytearray(b" " * 245)
    data[0:2] = kind.encode("ascii")
    for (start, end), value in (fields or {}).items():
        encoded = value.encode("ascii")
        assert len(encoded) == end - start + 1
        data[start - 1 : end] = encoded
    return bytes(data)


def sample_file(path: Path, declared: int = 3) -> Path:
    header = record(
        "00",
        {
            (3, 15): "COTAHIST.2025",
            (16, 23): "BOVESPA ",
            (24, 31): "20251231",
        },
    )
    quotation = record(
        "01",
        {
            (3, 10): "20250102",
            (11, 12): "02",
            (13, 24): "PETR4       ",
            (25, 27): "010",
            (28, 39): "PETROBRAS   ",
            (40, 49): "PN        ",
            (53, 56): "R$  ",
            (57, 69): "0000000035000",
            (70, 82): "0000000036000",
            (83, 95): "0000000034000",
            (96, 108): "0000000035500",
            (109, 121): "0000000035800",
            (148, 152): "00125",
            (153, 170): "000000000000012345",
            (171, 188): "000000000001234567",
            (211, 217): "0000001",
            (231, 242): "BRPETRACNPR6",
        },
    )
    trailer = record(
        "99",
        {
            (3, 15): "COTAHIST.2025",
            (16, 23): "BOVESPA ",
            (24, 31): "20251231",
            (32, 42): f"{declared:011d}",
        },
    )
    path.write_bytes(header + b"\n" + quotation + b"\n" + trailer + b"\n")
    return path


def test_parse_quotation_record_uses_implied_decimal_places():
    raw = record(
        "01",
        {
            (3, 10): "20250102",
            (11, 12): "02",
            (13, 24): "PETR4       ",
            (25, 27): "010",
            (57, 69): "0000000035000",
            (109, 121): "0000000035800",
            (148, 152): "00125",
            (153, 170): "000000000000012345",
            (171, 188): "000000000001234567",
            (211, 217): "0000001",
        },
    )
    result = parse_quotation_record(raw)
    assert result["data_pregao"] == "2025-01-02"
    assert str(result["preco_abertura"]) == "350.00"
    assert str(result["preco_ultimo"]) == "358.00"
    assert result["numero_negocios"] == 125
    assert result["quantidade_titulos"] == 12345
    assert str(result["volume_financeiro"]) == "12345.67"


def test_validate_archive_checks_header_trailer_and_count(tmp_path):
    path = sample_file(tmp_path / "cotahist.txt")
    summary = validate_archive(path)
    assert summary.quotation_count == 1
    assert summary.trailer_declared_count == 3
    assert summary.generation_date == "20251231"


def test_iteration_yields_only_quotation_records(tmp_path):
    path = sample_file(tmp_path / "cotahist.txt")
    rows = list(iter_quotation_records(path))
    assert len(rows) == 1
    assert rows[0]["ticker"] == "PETR4"
    assert rows[0]["codigo_bdi"] == "02"


def test_rejects_wrong_record_length(tmp_path):
    path = tmp_path / "bad.txt"
    path.write_bytes(b"01short\n")
    with pytest.raises(CotahistFormatError, match="bytes"):
        validate_archive(path)


def test_rejects_wrong_trailer_count(tmp_path):
    path = sample_file(tmp_path / "bad_count.txt", declared=99)
    with pytest.raises(CotahistFormatError, match="Trailer declara"):
        validate_archive(path)


def test_rejects_invalid_trade_date():
    raw = record("01", {(3, 10): "20251340"})
    with pytest.raises(CotahistFormatError, match="Data de pregão inválida"):
        parse_quotation_record(raw)
