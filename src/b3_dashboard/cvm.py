"""Transformação dos arquivos DFP abertos da CVM em uma tabela analítica de DRE."""
from __future__ import annotations

import json
import math
import re
import unicodedata
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

SOURCE_PAGE = "https://dados.cvm.gov.br/dataset/cia_aberta-doc-dfp"
LICENSE = "ODbL — Open Data Commons Open Database License"


def normalize(value: object) -> str:
    text = unicodedata.normalize("NFKD", str(value))
    text = "".join(char for char in text if not unicodedata.combining(char))
    return re.sub(r"[^A-Z0-9]", "", text.upper())


def resolve_columns(frame: pd.DataFrame) -> dict[str, str]:
    aliases = {
        "cd_cvm": ["CD_CVM"],
        "cnpj": ["CNPJ_CIA"],
        "empresa": ["DENOM_CIA"],
        "data_referencia": ["DT_REFER"],
        "ordem_exercicio": ["ORDEM_EXERC"],
        "codigo_conta": ["CD_CONTA"],
        "descricao_conta": ["DS_CONTA"],
        "valor_conta": ["VL_CONTA"],
        "moeda": ["MOEDA"],
        "escala_moeda": ["ESCALA_MOEDA"],
    }
    original = {normalize(column): str(column) for column in frame.columns}
    result: dict[str, str] = {}
    missing: list[str] = []
    for key, names in aliases.items():
        found = next((original[normalize(name)] for name in names if normalize(name) in original), None)
        if found is None:
            missing.append(key)
        else:
            result[key] = found
    if missing:
        raise ValueError(
            f"Campos DFP ausentes: {missing}. Colunas recebidas: {list(frame.columns)}"
        )
    return result


def parse_financial_value(value: object) -> float | None:
    if pd.isna(value):
        return None
    text = str(value).strip()
    if not text or text in {"-", "—", "NA", "N/A"}:
        return None
    if "," in text:
        text = text.replace(".", "").replace(",", ".")
    try:
        number = float(text)
    except ValueError:
        return None
    return number if math.isfinite(number) else None


def normalize_dre_frame(frame: pd.DataFrame, year: int, source_file: str) -> pd.DataFrame:
    """Valida e padroniza DRE consolidada, sem misturar moeda nem escala."""
    if frame.empty:
        raise ValueError("A tabela DRE consolidada da CVM está vazia.")
    columns = resolve_columns(frame)
    result = pd.DataFrame({
        "cd_cvm": frame[columns["cd_cvm"]].astype("string").str.strip(),
        "cnpj": frame[columns["cnpj"]].astype("string").str.strip(),
        "empresa": frame[columns["empresa"]].astype("string").str.strip(),
        "data_referencia": pd.to_datetime(
            frame[columns["data_referencia"]].astype("string").str.strip(),
            format="%Y-%m-%d",
            errors="coerce",
        ),
        "ordem_exercicio": frame[columns["ordem_exercicio"]].astype("string").str.strip(),
        "codigo_conta": frame[columns["codigo_conta"]].astype("string").str.strip(),
        "descricao_conta": frame[columns["descricao_conta"]].astype("string").str.strip(),
        "valor_conta": frame[columns["valor_conta"]].map(parse_financial_value),
        "moeda": frame[columns["moeda"]].astype("string").str.strip(),
        "escala_moeda": frame[columns["escala_moeda"]].astype("string").str.strip(),
    })
    date_missing = result["data_referencia"].isna()
    if date_missing.any():
        raw_dates = frame.loc[date_missing, columns["data_referencia"]].astype("string").str.strip()
        parsed_fallback = pd.to_datetime(raw_dates, errors="coerce", dayfirst=True)
        result.loc[date_missing, "data_referencia"] = parsed_fallback

    result = result.dropna(subset=["cd_cvm", "empresa", "data_referencia", "codigo_conta", "valor_conta"])
    result = result[result["data_referencia"].dt.year == int(year)].copy()
    order = result["ordem_exercicio"].map(normalize)
    exercicio_atual = order.eq("ULTIMO")
    if not exercicio_atual.any():
        raise ValueError(
            "A DRE não contém linhas marcadas como ORDEM_EXERC = 'ÚLTIMO'. "
            "A seleção do exercício atual não pode ser presumida."
        )
    result = result[exercicio_atual].copy()
    result["ano"] = result["data_referencia"].dt.year.astype("int16")
    result["fonte"] = SOURCE_PAGE
    result["licenca"] = LICENSE
    result["arquivo_origem"] = Path(source_file).name
    result = result.drop_duplicates(
        ["cd_cvm", "data_referencia", "codigo_conta", "valor_conta"], keep="last"
    )
    result = result.sort_values(["empresa", "cd_cvm", "codigo_conta"]).reset_index(drop=True)
    if result.empty:
        raise ValueError(
            f"Nenhum registro do exercício {year} restou após validação de DT_REFER/ORDEM_EXERC."
        )
    return result[[
        "ano", "data_referencia", "cd_cvm", "cnpj", "empresa", "codigo_conta",
        "descricao_conta", "valor_conta", "moeda", "escala_moeda", "fonte",
        "licenca", "arquivo_origem",
    ]]


def prepare_dre(zip_path: str | Path, output_dir: str | Path, year: int) -> dict:
    source = Path(zip_path)
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(source) as archive:
        members = [
            name for name in archive.namelist()
            if name.lower().endswith(".csv") and "dre_con" in Path(name).name.lower()
        ]
        expected_suffix = f"_{int(year)}.csv"
        members = [name for name in members if Path(name).name.lower().endswith(expected_suffix)]
        if len(members) != 1:
            raise ValueError(
                f"Esperado um CSV DRE_con para {year}; encontrados: {members}"
            )
        member = members[0]
        with archive.open(member) as csv_file:
            frame = pd.read_csv(
                csv_file, sep=";", encoding="latin-1", dtype="string",
                low_memory=False, on_bad_lines="error",
            )
    result = normalize_dre_frame(frame, year, member)
    detail_path = output / f"dre_cia_aberta_{year}.csv"
    result.to_csv(detail_path, index=False, encoding="utf-8-sig")
    companies = (
        result[["cd_cvm", "cnpj", "empresa"]]
        .drop_duplicates()
        .sort_values(["empresa", "cd_cvm"])
    )
    companies.to_csv(output / f"dim_empresa_{year}.csv", index=False, encoding="utf-8-sig")
    report = {
        "status": "validado",
        "fonte": SOURCE_PAGE,
        "licenca": LICENSE,
        "arquivo_zip": source.name,
        "arquivo_csv_origem": member,
        "exercicio": int(year),
        "linhas_dre": int(len(result)),
        "companhias": int(result["cd_cvm"].nunique()),
        "moedas": sorted(result["moeda"].dropna().unique().tolist()),
        "escalas": sorted(result["escala_moeda"].dropna().unique().tolist()),
        "contas_distintas": int(result["codigo_conta"].nunique()),
        "gerado_em_utc": datetime.now(timezone.utc).isoformat(),
        "observacao": (
            "Valores mantidos na moeda e escala reportadas pela companhia. "
            "Não se convertem moedas nem se comparam contas de grupos contábeis diferentes."
        ),
    }
    (output / f"relatorio_cvm_{year}.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return report
