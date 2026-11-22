import csv
import json
import sys
import tempfile
from pathlib import Path


# Adaug directorul src in calea de import
sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1] / "src"),
)

from brave_response_storage import (
    append_api_attempt,
    create_attempt_id,
)

from execute_brave_search_batch import (
    save_response_atomic,
    recover_saved_responses,
    execute_brave_search_batch,
)


def read_csv(path):
    # Citesc inregistrarile dintr-un fisier CSV
    with Path(path).open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        return list(csv.DictReader(file))


def write_csv(path, fieldnames, rows):
    # Creez un fisier CSV de test
    with Path(path).open(
        "w", encoding="utf-8-sig", newline=""
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames,
        )
        writer.writeheader()
        writer.writerows(rows)


def test_interruption_recovery():
    # Folosesc exclusiv un director temporar
    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)

        batch_csv = root / "batch.csv"
        search_log_csv = root / "search_log.csv"
        attempts_csv = root / "attempts.csv"
        response_directory = root / "responses"

        # Definesc o companie fictiva
        company = {
            "CompanyNumber": "TEST001",
            "CompanyName": "TEST COMPANY LIMITED",
            "SearchQuery": '"TEST COMPANY LIMITED" "VAT"',
        }

        # Pregatesc lotul de test
        write_csv(
            batch_csv,
            [
                "CompanyNumber",
                "CompanyName",
                "SearchQuery",
            ],
            [company],
        )

        # Creez jurnalul principal fara cautari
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

        # Generez identificatorul incercarii
        attempt_id = create_attempt_id()

        # Simulez inceputul unei solicitari
        append_api_attempt(
            attempts_csv=attempts_csv,
            company_number=company["CompanyNumber"],
            company_name=company["CompanyName"],
            search_query=company["SearchQuery"],
            status="started",
            attempt_id=attempt_id,
        )

        # Construiesc un raspuns Brave fictiv
        fake_response = {
            "web": {
                "results": [
                    {
                        "title": "Rezultat fictiv",
                        "url": "https://example.com",
                    }
                ]
            }
        }

        # Salvez raspunsul ca si cum ar veni de la Brave
        response_file = save_response_atomic(
            response_data=fake_response,
            company_number=company["CompanyNumber"],
            attempt_id=attempt_id,
            response_directory=response_directory,
        )

        # Simulez intreruperea inaintea jurnalizarii
        print("INTRERUPERE SIMULATA")
        print("Raspuns JSON salvat:", Path(response_file).exists())
        print("Jurnal principal inca gol:", len(read_csv(search_log_csv)) == 0)

        # Repornesc mecanismul de recuperare
        recovered = recover_saved_responses(
            attempts_csv=str(attempts_csv),
            search_log_csv=str(search_log_csv),
            response_directory=str(response_directory),
        )

        # Citesc rezultatele recuperarii
        attempts = read_csv(attempts_csv)
        search_log = read_csv(search_log_csv)

        # Verific daca raspunsul original este intact
        with Path(response_file).open(
            "r", encoding="utf-8"
        ) as file:
            saved_response = json.load(file)

        response_valid = saved_response == fake_response

        # Verific daca recuperarea a completat jurnalul
        recovery_valid = (
            recovered == 1
            and len(search_log) == 1
            and search_log[0]["CompanyNumber"] == "TEST001"
            and search_log[0]["ResultCount"] == "1"
        )

        # Verific succesiunea evenimentelor
        statuses = [
            event["Status"]
            for event in attempts
        ]

        events_valid = (
            statuses == ["started", "success"]
            and all(
                event["AttemptID"] == attempt_id
                for event in attempts
            )
        )

        # Verific daca a doua recuperare evita duplicatele
        recovered_again = recover_saved_responses(
            attempts_csv=str(attempts_csv),
            search_log_csv=str(search_log_csv),
            response_directory=str(response_directory),
        )

        no_duplicates = (
            recovered_again == 0
            and len(read_csv(search_log_csv)) == 1
            and len(read_csv(attempts_csv)) == 2
        )

        # Verific daca executorul mai selecteaza interogarea
        selected = execute_brave_search_batch(
            batch_csv=str(batch_csv),
            search_log_csv=str(search_log_csv),
            max_requests=1,
            dry_run=True,
            attempts_csv=str(attempts_csv),
            response_directory=str(response_directory),
        )

        no_repeat = len(selected) == 0

        # Afisez rezultatele finale
        print("\nVERIFICARI FINALE")
        print("Raspuns JSON intact:", response_valid)
        print("Jurnal recuperat corect:", recovery_valid)
        print("Evenimente corelate corect:", events_valid)
        print("Fara duplicate la recuperare:", no_duplicates)
        print("Fara repetarea interogarii:", no_repeat)

        all_valid = all([
            response_valid,
            recovery_valid,
            events_valid,
            no_duplicates,
            no_repeat,
        ])

        print(
            "\nVALIDARE FINALA:",
            "PASS" if all_valid else "FAIL",
        )

        return all_valid


if __name__ == "__main__":
    if not test_interruption_recovery():
        raise SystemExit(1)