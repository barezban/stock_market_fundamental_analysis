
"""Download and store the latest TSETMC all-symbol snapshot."""

from __future__ import annotations

import argparse
import sys

from config.logging_config import get_logger

from src.loaders.exceptions import LoaderError
from src.loaders.tsetmc import TsetmcLoader

logger = get_logger("tsetmc")

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Download TSETMC all-symbol data from BrsApi."
    )

    parser.add_argument(
        "--type",
        dest="symbol_type",
        default=None,
        help=(
            "Optional BrsApi type parameter. "
            "Omitted when not specified."
        ),
    )

    return parser


def main() -> int:
    args = build_parser().parse_args()

    try:
        loader = TsetmcLoader()

        result = loader.load(
            symbol_type=args.symbol_type
        )

        logger.info(
            "TSETMC snapshot downloaded successfully. "
            "Records: %s | Snapshot: %s",
            result.record_count,
            result.snapshot_path,
        )

        return 0

    except LoaderError:

        logger.exception(
            "TSETMC data ingestion failed."
        
        )
        return 1

    except Exception:

        logger.exception(
            "Unexpected error during TSETMC data ingestion."
        )
        
        return 1


if __name__ == "__main__":
    sys.exit(main())
