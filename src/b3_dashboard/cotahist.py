from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from typing import Iterator


RECORD_LENGTH = 245
PRICE_FIELDS = {
    "preco_abertura": (57, 69, 2),
    "preco_maximo": (70, 82, 2),
    "preco_minimo": (83, 95, 2),
    "preco_medio": (96, 108, 2),
    "preco_ultimo": (109, 121, 2),
}
INTEGER_FIELDS = {
    "numero_negocios": (148, 152),
    "quantidade_titulos": (153, 170),
}
DECIMAL_FIELDS = {
    "volume_financeiro": (171, 188, 2),
}
TEXT_FIELDS = {
    "codigo_bdi": (11, 12),
    "ticker": (13, 24),
    "tipo_mercado": (25, 27),
    "empresa": (28, 39),
    "especificacao": (40, 49),
    "moeda": (53, 56),
    "fator_cotacao": (211, 217),
    "isin": (231, 242),
}


class CotahistFormatError(ValueError):
    """Raised when a COTAHIST record violates the published fixed-width layout."""


@dataclass(frozen=True)
class ArchiveSummary:
    header_count: int
    quotation_count: int
    trailer_count: int
    trailer_declared_count: int
    generation_date: str


def _slice(raw: bytes, start: int, end: int) -> str:
    return raw[start - 1 : end].decode("latin-1").strip()


def _integer(raw: bytes, start: int, end: int) -> int | None:
    value = _slice(raw, start, end)
    if not value or not value.isdigit():
        return None
    return int(value)


def _decimal(raw: bytes, start: int, end: int, scale: int) -> Decimal | None:
    value = _slice(raw, start, end)
    if not value or not value.isdigit():
        return None
    return Decimal(int(value)).scaleb(-scale)


def parse_quotation_record(raw: bytes) -> dict:
    """Parse one 245-byte record type 01 using 1-based positions from B3 layout."""
    raw = raw.rstrip(b"\r\n")
    if len(raw) != RECORD_LENGTH:
        raise CotahistFormatError(
            f"Registro com {len(raw)} bytes; esperado: {RECORD_LENGTH}."
        )
    if _slice(raw, 1, 2) != "01":
        raise CotahistFormatError("Registro não é do tipo 01 (cotação diária).")

    date_text = _slice(raw, 3, 10)
    try:
        trade_date = datetime.strptime(date_text, "%Y%m%d").date()
    except ValueError as exc:
        raise CotahistFormatError(f"Data de pregão inválida: {date_text}") from exc

    result = {
        "data_pregao": trade_date.isoformat(),
        **{key: _slice(raw, start, end) for key, (start, end) in TEXT_FIELDS.items()},
        **{
            key: _decimal(raw, start, end, scale)
            for key, (start, end, scale) in PRICE_FIELDS.items()
        },
        **{
            key: _integer(raw, start, end)
            for key, (start, end) in INTEGER_FIELDS.items()
        },
        **{
            key: _decimal(raw, start, end, scale)
            for key, (start, end, scale) in DECIMAL_FIELDS.items()
        },
    }
    result["ticker"] = result["ticker"].strip()
    result["empresa"] = result["empresa"].strip()
    result["fator_cotacao"] = _integer(raw, *TEXT_FIELDS["fator_cotacao"])
    return result


def iter_quotation_records(path: str | Path) -> Iterator[dict]:
    """Yield parsed quotation records; validate header, trailer and record count."""
    source = Path(path)
    header_count = quotation_count = trailer_count = 0
    trailer_declared_count: int | None = None
    generation_date = ""

    with source.open("rb") as handle:
        for line_number, line in enumerate(handle, start=1):
            raw = line.rstrip(b"\r\n")
            if len(raw) != RECORD_LENGTH:
                raise CotahistFormatError(
                    f"Linha {line_number}: {len(raw)} bytes; esperado {RECORD_LENGTH}."
                )
            record_type = _slice(raw, 1, 2)
            if record_type == "00":
                header_count += 1
                generation_date = _slice(raw, 24, 31)
                if header_count != 1 or quotation_count or trailer_count:
                    raise CotahistFormatError("Header fora de posição ou duplicado.")
            elif record_type == "01":
                if header_count != 1 or trailer_count:
                    raise CotahistFormatError("Registro de cotação fora da sequência.")
                quotation_count += 1
                yield parse_quotation_record(raw)
            elif record_type == "99":
                trailer_count += 1
                if trailer_count != 1 or header_count != 1:
                    raise CotahistFormatError("Trailer fora de posição ou duplicado.")
                trailer_declared_count = _integer(raw, 32, 42)
            else:
                raise CotahistFormatError(
                    f"Linha {line_number}: tipo de registro desconhecido {record_type!r}."
                )

    if header_count != 1 or trailer_count != 1 or trailer_declared_count is None:
        raise CotahistFormatError("Arquivo deve conter exatamente um header e um trailer.")
    actual_count = header_count + quotation_count + trailer_count
    if trailer_declared_count != actual_count:
        raise CotahistFormatError(
            f"Trailer declara {trailer_declared_count} registros; encontrados {actual_count}."
        )
    if quotation_count == 0:
        raise CotahistFormatError("Arquivo não contém registros de cotação.")

    # Summary is available through validate_archive; iteration remains streaming.
    return


def validate_archive(path: str | Path) -> ArchiveSummary:
    """Validate structural integrity and return counts (second pass, streaming)."""
    source = Path(path)
    header_count = quotation_count = trailer_count = 0
    declared: int | None = None
    generation_date = ""
    with source.open("rb") as handle:
        for line_number, line in enumerate(handle, start=1):
            raw = line.rstrip(b"\r\n")
            if len(raw) != RECORD_LENGTH:
                raise CotahistFormatError(
                    f"Linha {line_number}: {len(raw)} bytes; esperado {RECORD_LENGTH}."
                )
            kind = _slice(raw, 1, 2)
            if kind == "00":
                header_count += 1
                generation_date = _slice(raw, 24, 31)
                if header_count != 1 or quotation_count or trailer_count:
                    raise CotahistFormatError("Header fora de posição ou duplicado.")
            elif kind == "01":
                if header_count != 1 or trailer_count:
                    raise CotahistFormatError("Registro de cotação fora da sequência.")
                quotation_count += 1
            elif kind == "99":
                trailer_count += 1
                if trailer_count != 1 or header_count != 1:
                    raise CotahistFormatError("Trailer fora de posição ou duplicado.")
                declared = _integer(raw, 32, 42)
            else:
                raise CotahistFormatError(
                    f"Linha {line_number}: tipo de registro desconhecido {kind!r}."
                )
    actual = header_count + quotation_count + trailer_count
    if header_count != 1 or trailer_count != 1 or declared is None:
        raise CotahistFormatError("Arquivo deve conter exatamente um header e um trailer.")
    if declared != actual:
        raise CotahistFormatError(f"Trailer declara {declared}; encontrados {actual}.")
    if quotation_count == 0:
        raise CotahistFormatError("Arquivo não contém registros de cotação.")
    return ArchiveSummary(
        header_count, quotation_count, trailer_count, declared, generation_date
    )
