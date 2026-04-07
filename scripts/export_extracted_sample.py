"""Export extracted document content as JSON for audit review."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from backend.ingestion.pdf_loader import MultiStrategyDocumentExtractor, write_extracted_content_sample


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Extract a source document with the production grounding pipeline and write the result as JSON.",
    )
    parser.add_argument("--input", required=True, help="Path to the source document to extract.")
    parser.add_argument("--output", required=True, help="Path to the destination JSON file.")
    return parser


def main() -> int:
    args = _build_parser().parse_args()
    source_path = Path(args.input).expanduser().resolve()
    if not source_path.exists():
        raise SystemExit(f"Input document does not exist: {source_path}")

    destination_path = Path(args.output).expanduser().resolve()
    write_extracted_content_sample(
        extractor=MultiStrategyDocumentExtractor(),
        source_path=source_path,
        destination_path=destination_path,
    )
    print(f"Wrote extracted sample to {destination_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
