"""CLI entrypoint for building the Medallion SQL warehouse and exporting BI marts."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .pipeline import build_warehouse
from .plotting import render_warehouse_dashboard


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="sme-roi-warehouse",
        description="Build Medallion Bronze-Silver-Gold SQL Star Schema warehouse and BI marts",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_build = sub.add_parser("build", help="Generate messy raw CSVs, run SQL layers & tests, export BI marts & chart")
    p_build.add_argument("--db-path", type=Path, default=Path("data/sme_roi_warehouse.db"))
    p_build.add_argument("--raw-dir", type=Path, default=Path("data/raw"))
    p_build.add_argument("--output-dir", type=Path, default=Path("outputs"))
    p_build.add_argument("--chart-path", type=Path, default=Path("assets/warehouse_roi_overview.png"))

    args = parser.parse_args()
    if args.command == "build":
        bi_dir = args.output_dir / "bi_marts"
        summary = build_warehouse(
            db_path=args.db_path,
            raw_dir=args.raw_dir,
            bi_export_dir=bi_dir,
        )
        render_warehouse_dashboard(summary, output_path=args.chart_path)
        args.output_dir.mkdir(parents=True, exist_ok=True)
        (args.output_dir / "warehouse_summary.json").write_text(
            json.dumps(summary, indent=2), encoding="utf-8"
        )
        print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
