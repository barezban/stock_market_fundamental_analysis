# scripts/download_codal.py

import argparse
import json

from src.loaders.codal.codal_loader import CodalLoader


def main():

    parser = argparse.ArgumentParser(
        description="Download Codal announcements."
    )

    parser.add_argument(
        "--symbol",
        required=True,
        help="Company symbol"
    )

    parser.add_argument(
        "--date-start",
        default=None
    )

    parser.add_argument(
        "--date-end",
        default=None
    )

    parser.add_argument(
        "--date-field",
        default="date_send",
        choices=[
            "date_send",
            "date_publish",
            "date_title"
        ]
    )

    parser.add_argument(
        "--document-types",
        nargs="+",
        default=None,
        choices=[
            "financial_statements",
            "monthly_reports",
            "agm_decisions",
            "egm_decisions"
        ]
    )

    args = parser.parse_args()

    with CodalLoader() as loader:

        results = loader.download(
            symbol=args.symbol,
            document_types=args.document_types,
            date_start=args.date_start,
            date_end=args.date_end,
            date_field=args.date_field
        )

    print("\nDownload Summary:")

    print(
        json.dumps(
            results,
            ensure_ascii=False,
            indent=4
        )
    )


if __name__ == "__main__":
    main()