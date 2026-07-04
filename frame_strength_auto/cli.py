from __future__ import annotations

import argparse
import sys

from .fem_writer import generate_solver_deck
from .preprocess import preprocess_workbook
from .template import create_template
from .validate import ValidationError


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="frame_strength_auto", description="Frame load preprocessing toolkit")
    parser.add_argument("--config", help="Optional YAML config path.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    template_parser = subparsers.add_parser("template", help="Create standard Excel load template.")
    template_parser.add_argument("--out", required=True, help="Output .xlsx path.")

    preprocess_parser = subparsers.add_parser("preprocess", help="Validate workbook and emit intermediate CSV files.")
    preprocess_parser.add_argument("--xlsx", required=True, help="Filled load workbook path.")
    preprocess_parser.add_argument("--out", required=True, help="Output directory for CSV files.")

    generate_parser = subparsers.add_parser("generate", help="Generate OptiStruct FEM include files.")
    generate_parser.add_argument("--workdir", required=True, help="Directory containing normalized CSV and mapping CSV.")
    generate_parser.add_argument("--model", required=True, help="model.fem path, relative to workdir unless absolute.")
    generate_parser.add_argument("--out", required=True, help="Output directory for generated FEM files.")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        if args.command == "template":
            path = create_template(args.out)
            print(f"[OK] Template written: {path}")
        elif args.command == "preprocess":
            outputs = preprocess_workbook(args.xlsx, args.out, args.config)
            for name, path in outputs.items():
                print(f"[OK] {name}: {path}")
        elif args.command == "generate":
            outputs = generate_solver_deck(args.workdir, args.model, args.out, args.config)
            for name, path in outputs.items():
                print(f"[OK] {name}: {path}")
        else:
            parser.error(f"Unsupported command: {args.command}")
    except (FileNotFoundError, ValidationError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
