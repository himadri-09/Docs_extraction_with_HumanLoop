from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path

from .config import load_settings
from .pipeline import run_pipeline


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="FinacPlus AI document extraction")
    parser.add_argument("input_path", type=Path, help="PDF file or directory")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("outputs/final_json"),
        help="Directory for final JSON output",
    )
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    settings = load_settings()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    logging.getLogger("docling").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("google_genai").setLevel(logging.WARNING)

    input_path: Path = args.input_path
    output_dir: Path = args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)

    pdf_paths = [input_path] if input_path.is_file() else sorted(input_path.glob("*.pdf"))
    for pdf_path in pdf_paths:
        result = run_pipeline(pdf_path, settings=settings)
        target = output_dir / f"{pdf_path.stem}.json"
        target.write_text(json.dumps(result.model_dump(mode="json"), indent=2), encoding="utf-8")
        logging.info("Final JSON: %s", target)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
