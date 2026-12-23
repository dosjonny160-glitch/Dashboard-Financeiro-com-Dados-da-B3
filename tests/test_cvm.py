import pandas as pd
import pytest

from b3_dashboard.cvm import normalize_dre_frame, parse_financial_value, resolve_columns


def sample_frame():
    return pd.DataFrame({
        "CD_CVM": ["9512", "9512", "9512"],
        "CNPJ_CIA": ["00.000.000/0001-91"] * 3,
        "DENOM_CIA": ["Companhia Exemplo S.A."] * 3,
        "DT_REFER": ["2025-12-31"] * 3,
        "ORDEM_EXERC": ["ÚLTIMO", "ÚLTIMO", "PENÚLTIMO"],
        "CD_CONTA": ["3.01", "3.11", "3.01"],
        "DS_CONTA": ["Receita", "Resultado líquido", "Receita"],
        "VL_CONTA": ["1.234,50", "200,00", "900,00"],
        "MOEDA": ["REAL"] * 3,
        "ESCALA_MOEDA": ["MIL"] * 3,
    })


def test_parse_financial_value_handles_brazilian_decimal():
    assert parse_financial_value("1.234,50") == 1234.5
    assert parse_financial_value("-") is None


def test_parse_financial_value_rejects_non_finite_values():
    assert parse_financial_value("NaN") is None
    assert parse_financial_value("Infinity") is None
    assert parse_financial_value("-Infinity") is None


def test_normalize_dre_filters_reference_year_and_latest_exercise():
    result = normalize_dre_frame(sample_frame(), 2025, "dre_con.csv")
    assert len(result) == 2
    assert set(result["codigo_conta"]) == {"3.01", "3.11"}
    assert result.loc[result["codigo_conta"] == "3.01", "valor_conta"].iloc[0] == 1234.5


def test_resolve_columns_fails_when_required_fields_are_missing():
    with pytest.raises(ValueError, match="Campos DFP ausentes"):
        resolve_columns(pd.DataFrame({"CD_CVM": [1]}))


def test_normalize_dre_rejects_dataset_without_current_exercise_rows():
    frame = sample_frame()
    frame["ORDEM_EXERC"] = "PENÚLTIMO"
    with pytest.raises(ValueError, match="não contém linhas marcadas"):
        normalize_dre_frame(frame, 2025, "dre_con.csv")
