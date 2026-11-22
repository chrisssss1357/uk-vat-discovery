
import csv
import sys
import tempfile
from pathlib import Path


# Adaug directorul src in calea de import
sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1] / "src"),
)

from execute_brave_search_batch import (
    execute_brave_search_batch,
)

from brave_response_storage import (
    append_api_attempt,
)


def write_csv(file_path, fieldnames, rows):
    # Creez un fisier CSV pentru testare
    with Path(file_path).open(
        "w", encoding="utf-8-sig", newline=""
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames,
        )

        writer.writeheader()
        writer.writerows(rows)


def test_brave_attempt_blocking():
    # Creez un director temporar pentru test
    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)

        batch_csv = root / "batch.csv"
        search_log_csv = root / "search_log.csv"
        attempts_csv = root / "attempts.csv"

        # Definesc cinci interogari fictive de test
        batch = [
            {
                "CompanyNumber": "TEST001",
                "CompanyName": "COMPANY A",
                "SearchQuery": "query_1",
            },
            {
                "CompanyNumber": "TEST001",
                "CompanyName": "COMPANY A",
                "SearchQuery": "query_2",
            },
            {
                "CompanyNumber": "TEST002",
                "CompanyName": "COMPANY B",
                "SearchQuery": "query_3",
            },
            {
                "CompanyNumber": "TEST002",
                "CompanyName": "COMPANY B",
                "SearchQuery": "query_4",
            },
            {
                "CompanyNumber": "TEST003",
                "CompanyName": "COMPANY C",
                "SearchQuery": "query_5",
            },
        ]

        # Salvez lotul fictiv
        write_csv(
            batch_csv,
            [
                "CompanyNumber",
                "CompanyName",
                "SearchQuery",
            ],
            batch,
        )

        # Creez un jurnal de cautari fara inregistrari
        write_csv(
            search_log_csv,
            [
                "CompanyNumber",
                "CompanyName",
                "SearchQuery",
                "ResultCount",
                "SearchedAtUTC",
            ],
            [],
        )

        # Simulez o incercare inceputa
        append_api_attempt(
            attempts_csv=attempts_csv,
            company_number="TEST001",
            company_name="COMPANY A",
            search_query="query_1",
            status="started",
        )

        # Simulez o incercare finalizata cu succes
        append_api_attempt(
            attempts_csv=attempts_csv,
            company_number="TEST001",
            company_name="COMPANY A",
            search_query="query_2",
            status="success",
            http_status=200,
            result_count=3,
        )

        # Simulez o eroare HTTP
        append_api_attempt(
            attempts_csv=attempts_csv,
            company_number="TEST002",
            company_name="COMPANY B",
            search_query="query_3",
            status="http_error",
            http_status=429,
        )

        # Retin continutul jurnalelor inainte de test
        attempts_before = attempts_csv.read_bytes()
        search_log_before = search_log_csv.read_bytes()

        # Execut doar simularea
        selected = execute_brave_search_batch(
            batch_csv=str(batch_csv),
            search_log_csv=str(search_log_csv),
            max_requests=5,
            dry_run=True,
            attempts_csv=str(attempts_csv),
            response_directory=str(root / "responses"),
        )

        # Extrag interogarile selectate
        selected_queries = [
            row["SearchQuery"]
            for row in selected
        ]

        # Verific daca au ramas doar doua interogari
        expected_queries = [
            "query_4",
            "query_5",
        ]

        selection_valid = (
            selected_queries == expected_queries
        )

        # Verific daca jurnalele au ramas nemodificate
        attempts_unchanged = (
            attempts_csv.read_bytes() == attempts_before
        )

        search_log_unchanged = (
            search_log_csv.read_bytes() == search_log_before
        )

        # Verific daca nu au fost create raspunsuri JSON
        no_responses_created = not (
            root / "responses"
        ).exists()

        # Afisez rezultatele
        print("\nVerificari:")
        print(
            "Interogari eligibile corecte:",
            selection_valid,
        )
        print(
            "Jurnal incercari nemodificat:",
            attempts_unchanged,
        )
        print(
            "Jurnal cautari nemodificat:",
            search_log_unchanged,
        )
        print(
            "Fara raspunsuri JSON create:",
            no_responses_created,
        )

        all_valid = all([
            selection_valid,
            attempts_unchanged,
            search_log_unchanged,
            no_responses_created,
        ])

        print(
            "\nVALIDARE FINALA:",
            "PASS" if all_valid else "FAIL",
        )

        return all_valid


if __name__ == "__main__":
    if not test_brave_attempt_blocking():
        raise SystemExit(1)