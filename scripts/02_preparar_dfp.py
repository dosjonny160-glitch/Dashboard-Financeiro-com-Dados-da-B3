#!/usr/bin/env python3
"""Prepara DRE consolidada de companhias abertas para Power BI."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from b3_dashboard.cvm import prepare_dre


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--year", type=int, default=2025)
    parser.add_argument("--input", type=Path, default=None)
    parser.add_argument("--output-dir", type=Path, default=Path("data/processed"))
    args = parser.parse_args()
    source = args.input or Path("data/raw") / f"dfp_cia_aberta_{args.year}.zip"
    result = prepare_dre(source, args.output_dir, args.year)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
