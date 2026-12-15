
"""Download and store the latest TSETMC all-symbol snapshot."""

from __future__ import annotations

import argparse
import logging
import sys

from src.loaders.exceptions import LoaderError
from src.loaders.tsetmc import TsetmcLoader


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

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    logger = logging.getLogger("TSETMC")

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
        logger.exception("TSETMC data ingestion failed.")
        return 1

    except Exception:
        logger.exception(
            "Unexpected error during TSETMC data ingestion."
        )
        return 1


if __name__ == "__main__":
    sys.exit(main())
