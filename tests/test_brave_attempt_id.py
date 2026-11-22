
import csv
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


def test_brave_attempt_id():
    # Creez un director temporar pentru testare
    with tempfile.TemporaryDirectory() as temporary:
        attempts_csv = Path(temporary) / "attempts.csv"

        # Generez un identificator pentru solicitare
        attempt_id = create_attempt_id()

        # Inregistrez inceputul solicitarii
        started = append_api_attempt(
            attempts_csv=attempts_csv,
            company_number="TEST001",
            company_name="TEST COMPANY LIMITED",
            search_query="test_query",
            status="started",
            attempt_id=attempt_id,
        )

        # Simulez finalizarea aceleiasi solicitari
        success = append_api_attempt(
            attempts_csv=attempts_csv,
            company_number="TEST001",
            company_name="TEST COMPANY LIMITED",
            search_query="test_query",
            status="success",
            http_status=200,
            result_count=3,
            response_file="test_response.json",
            attempt_id=attempt_id,
        )

        # Citesc jurnalul generat
        with attempts_csv.open(
            "r", encoding="utf-8-sig", newline=""
        ) as file:
            events = list(csv.DictReader(file))

        # Verific numarul evenimentelor
        event_count_valid = len(events) == 2

        # Verific asocierea evenimentelor
        same_attempt_id = (
            started["AttemptID"] == success["AttemptID"]
            == attempt_id
            and all(
                event["AttemptID"] == attempt_id
                for event in events
            )
        )

        # Verific succesiunea starilor
        status_sequence_valid = (
            [event["Status"] for event in events]
            == ["started", "success"]
        )

        # Verific informatiile despre raspuns
        response_metadata_valid = (
            events[1]["HTTPStatus"] == "200"
            and events[1]["ResultCount"] == "3"
            and events[1]["ResponseFile"]
            == "test_response.json"
        )

        # Verific identificatorul generat
        identifier_valid = (
            len(attempt_id) == 32
            and all(
                character in "0123456789abcdef"
                for character in attempt_id
            )
        )

        # Afisez rezultatele verificarilor
        print("Numar evenimente corect:", event_count_valid)
        print("AttemptID identic:", same_attempt_id)
        print("Succesiune statusuri corecta:", status_sequence_valid)
        print("Metadate raspuns corecte:", response_metadata_valid)
        print("Identificator valid:", identifier_valid)

        all_valid = all([
            event_count_valid,
            same_attempt_id,
            status_sequence_valid,
            response_metadata_valid,
            identifier_valid,
        ])

        print(
            "\nVALIDARE FINALA:",
            "PASS" if all_valid else "FAIL",
        )

        return all_valid


if __name__ == "__main__":
    if not test_brave_attempt_id():
        raise SystemExit(1)