#!/usr/bin/env python3
"""Descobre e baixa o DFP anual pela API CKAN pública da CVM."""
from __future__ import annotations

import argparse
import hashlib
import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

import requests

API_URL = "https://dados.cvm.gov.br/api/3/action/package_show?id=cia_aberta-doc-dfp"
ALLOWED_HOST = "dados.cvm.gov.br"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for block in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def discover_resource(year: int, timeout: int = 30) -> tuple[str, dict]:
    response = requests.get(API_URL, timeout=timeout, headers={"User-Agent": "cvm-open-data-dashboard/1.0"})
    response.raise_for_status()
    payload = response.json()
    if payload.get("success") is not True:
        raise RuntimeError("A API CKAN da CVM não confirmou a consulta do conjunto DFP.")
    dataset = payload["result"]
    if dataset.get("license_id") != "odc-odbl" or dataset.get("isopen") is not True:
        raise RuntimeError(
            f"Licença inesperada no conjunto DFP: {dataset.get('license_id')!r}; "
            "esperada licença aberta ODbL."
        )
    expected = f"dfp_cia_aberta_{year}.zip"
    candidates = [
        item for item in dataset.get("resources", [])
        if Path(urlparse(item.get("url", "")).path).name.lower() == expected.lower()
    ]
    if len(candidates) != 1:
        raise RuntimeError(
            f"A API CKAN retornou {len(candidates)} recursos para {expected}; "
            "a extração não será adivinhada."
        )
    url = candidates[0]["url"]
    if urlparse(url).hostname != ALLOWED_HOST or not url.lower().endswith(".zip"):
        raise ValueError(f"URL de download fora da origem oficial permitida: {url}")
    return url, {"dataset_title": dataset.get("title"), "license_id": dataset.get("license_id"), "resource": candidates[0]}


def download(year: int, output_dir: Path, timeout: int = 180) -> dict:
    url, metadata = discover_resource(year)
    output_dir.mkdir(parents=True, exist_ok=True)
    target = output_dir / f"dfp_cia_aberta_{year}.zip"
    temporary = target.with_suffix(".zip.part")
    try:
        with requests.get(url, stream=True, timeout=(30, timeout), headers={"User-Agent": "cvm-open-data-dashboard/1.0"}) as response:
            response.raise_for_status()
            if urlparse(response.url).hostname != ALLOWED_HOST:
                raise ValueError("O redirecionamento saiu do domínio oficial da CVM.")
            count = 0
            with temporary.open("wb") as file:
                for chunk in response.iter_content(1024 * 1024):
                    if chunk:
                        file.write(chunk)
                        count += len(chunk)
        if count < 10_000:
            raise ValueError(f"Pacote CVM inesperadamente pequeno: {count} bytes.")
        with zipfile.ZipFile(temporary) as archive:
            corrupt = archive.testzip()
            if corrupt:
                raise ValueError(f"ZIP corrompido no arquivo interno {corrupt}.")
            members = [name for name in archive.namelist() if name.lower().endswith(".csv")]
            if not any("dre_con" in name.lower() for name in members):
                raise ValueError("O pacote CVM não contém DRE consolidada (DRE_con).")
        temporary.replace(target)
    except Exception:
        temporary.unlink(missing_ok=True)
        raise
    manifest = {
        "fonte": "CVM — Dados Abertos, DFP de companhias abertas",
        "api_metadata": API_URL,
        "url_download": url,
        "ano_exercicio": int(year),
        "dataset": metadata["dataset_title"],
        "licenca": "ODbL — Open Data Commons Open Database License",
        "resource_id": metadata["resource"].get("id"),
        "arquivo": target.name,
        "bytes": int(target.stat().st_size),
        "sha256": sha256(target),
        "coletado_em_utc": datetime.now(timezone.utc).isoformat(),
    }
    (output_dir / f"manifesto_cvm_{year}.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--year", type=int, default=2025, help="Exercício anual (padrão: 2025).")
    parser.add_argument("--output-dir", type=Path, default=Path("data/raw"))
    args = parser.parse_args()
    result = download(args.year, args.output_dir)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
