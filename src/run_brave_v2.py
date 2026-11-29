
import argparse
from pathlib import Path

from execute_brave_search_batch import (
    execute_brave_search_batch,
)

ROOT = Path(__file__).resolve().parent.parent


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--live",
        action="store_true",
        help="Executa solicitarile Brave API.",
    )

    parser.add_argument(
        "--max-requests",
        type=int,
        default=1200,
    )

    args = parser.parse_args()

    if not 1 <= args.max_requests <= 1200:
        parser.error(
            "--max-requests trebuie sa fie intre 1 si 1200."
        )

    batch_csv = (
        ROOT / "data/processed/brave_queries_v2.csv"
    )

    search_log_csv = (
        ROOT / "data/processed/brave_search_log_v2.csv"
    )

    attempts_csv = (
        ROOT / "data/processed/brave_api_attempts_v2.csv"
    )

    response_directory = (
        ROOT / "data/raw/brave_responses_v2"
    )

    print("\n=== BRAVE SEARCH V2 ===")
    print(
        "Mod:",
        "LIVE" if args.live else "DRY-RUN",
    )
    print("Fisier interogari:", batch_csv)
    print("Jurnal cautari:", search_log_csv)
    print("Jurnal incercari:", attempts_csv)
    print("Director raspunsuri:", response_directory)
    print("Limita solicitari:", args.max_requests)

    execute_brave_search_batch(
        batch_csv=str(batch_csv),
        search_log_csv=str(search_log_csv),
        max_requests=args.max_requests,
        dry_run=not args.live,
        confirm_live=args.live,
        attempts_csv=str(attempts_csv),
        response_directory=str(response_directory),
    )


if __name__ == "__main__":
    main()