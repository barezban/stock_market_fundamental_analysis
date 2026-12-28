
"""Download and store the latest TSETMC all-symbol snapshot."""

from __future__ import annotations

import argparse
import sys
from typing import Any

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


def report_progress(
    event: str,
    details: dict[str, Any],
) -> None:
    """Display TSETMC ingestion progress in the terminal."""

    if event == "request_started":
        print(
            f"[TSETMC] Sending API request "
            f"(Attempt: {details['attempt']})...",
            flush=True,
        )

    elif event == "response_received":
        print(
            f"[TSETMC] HTTP response received. "
            f"Status: {details['status_code']}",
            flush=True,
        )

    elif event == "data_chunk_received":
        received_mb = (
            details["received_bytes"] / (1024 * 1024)
        )

        print(
            f"\r[TSETMC] Receiving data: "
            f"{received_mb:.2f} MB",
            end="",
            flush=True,
        )

    elif event == "json_parsed":
        print(
            f"\n[TSETMC] JSON processing completed. "
            f"Records: {details['record_count']:,} | "
            f"Received: "
            f"{details['received_bytes'] / (1024 * 1024):.2f} MB",
            flush=True,
        )

    elif event == "request_failed":
        print(
            f"\n[TSETMC] API request failed. "
            f"Error type: {details['error_type']}",
            flush=True,
        )

    elif event == "storage_started":
        print(
            f"[TSETMC] Saving snapshot "
            f"({details['record_count']:,} records)...",
            flush=True,
        )

    elif event == "storage_completed":
        print(
            "[TSETMC] Snapshot saved successfully.",
            flush=True,
        )

    elif event == "storage_failed":
        print(
            f"[TSETMC] Snapshot storage failed. "
            f"Error type: {details['error_type']}",
            flush=True,
        )

def main() -> int:
    args = build_parser().parse_args()

    print(
        "[TSETMC] Starting data ingestion...",
        flush=True,
    )

    try:
        loader = TsetmcLoader()

        result = loader.load(
            symbol_type=args.symbol_type,
            progress_callback=report_progress,
        )

        print(
            f"[TSETMC] Ingestion completed successfully. "
            f"Records: {result.record_count:,} | "
            f"Snapshot: {result.snapshot_path}",
            flush=True,
        )

        logger.info(
            "TSETMC snapshot downloaded successfully. "
            "Records: %s | Snapshot: %s",
            result.record_count,
            result.snapshot_path,
        )

        return 0

    except LoaderError as exc:

        logger.exception(
            "TSETMC data ingestion failed."
        
        )

        print(
            f"\n[TSETMC] ERROR: {type(exc).__name__}: {exc}",
            file=sys.stderr,
            flush=True,
        )
        print(
            "[TSETMC] See logs/tsetmc.log for details.",
            file=sys.stderr,
            flush=True,
        )

        return 1

    except Exception as exc:

        logger.exception(
            "Unexpected error during TSETMC data ingestion."
        )

        print(
            f"\n[TSETMC] UNEXPECTED ERROR: "
            f"{type(exc).__name__}: {exc}",
            file=sys.stderr,
            flush=True,
        )
        print(
            "[TSETMC] See logs/tsetmc.log for details.",
            file=sys.stderr,
            flush=True,
        )
        
        return 1


if __name__ == "__main__":
    sys.exit(main())
