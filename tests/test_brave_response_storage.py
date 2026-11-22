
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
    save_brave_response,
    append_api_attempt,
)


def test_brave_response_storage():
    # Creez un director temporar pentru testare
    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)

        response_directory = root / "responses"
        attempts_csv = root / "attempts.csv"

        # Construiesc un raspuns Brave fictiv
        fake_response = {
            "web": {
                "results": [
                    {
                        "title": "Exemplu fictiv",
                        "url": "https://example.com",
                    }
                ]
            }
        }

        # Salvez raspunsul JSON de test
        response_file = save_brave_response(
            fake_response,
            "TEST0001",
            response_directory,
        )

        # Inregistrez incercarea de test
        append_api_attempt(
            attempts_csv=attempts_csv,
            company_number="TEST0001",
            company_name="TEST COMPANY LIMITED",
            search_query='"TEST COMPANY LIMITED" "VAT"',
            status="success",
            http_status=200,
            result_count=1,
            response_file=response_file,
        )

        # Verific daca raspunsul a fost salvat corect
        with Path(response_file).open(
            "r", encoding="utf-8"
        ) as file:
            saved_response = json.load(file)

        response_valid = saved_response == fake_response

        # Verific daca jurnalul contine incercarea
        with attempts_csv.open(
            "r", encoding="utf-8-sig", newline=""
        ) as file:
            attempts = list(csv.DictReader(file))

        journal_valid = (
            len(attempts) == 1
            and attempts[0]["CompanyNumber"] == "TEST0001"
            and attempts[0]["Status"] == "success"
            and attempts[0]["HTTPStatus"] == "200"
            and attempts[0]["ResultCount"] == "1"
        )

        # Verific daca identificatorul este prezent
        attempt_id_valid = (
            len(attempts[0]["AttemptID"]) == 32
        )

        # Afisez rezultatele
        print("Raspuns JSON salvat corect:", response_valid)
        print("Jurnal CSV salvat corect:", journal_valid)
        print("Identificator incercare valid:", attempt_id_valid)

        all_valid = all([
            response_valid,
            journal_valid,
            attempt_id_valid,
        ])

        print(
            "\nVALIDARE FINALA:",
            "PASS" if all_valid else "FAIL",
        )

        return all_valid


if __name__ == "__main__":
    if not test_brave_response_storage():
        raise SystemExit(1)