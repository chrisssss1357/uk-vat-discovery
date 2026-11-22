
import csv
import json
import os
import tempfile

from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4


ATTEMPT_FIELDS = [
    "AttemptID",
    "CompanyNumber",
    "CompanyName",
    "SearchQuery",
    "AttemptedAtUTC",
    "Status",
    "HTTPStatus",
    "ResultCount",
    "ResponseFile",
    "ErrorMessage",
]


def utc_now():
    # Generez momentul curent in format UTC
    return datetime.now(timezone.utc).isoformat()


def create_attempt_id():
    # Generez un identificator unic pentru o solicitare
    return uuid4().hex


def save_brave_response(
    response_data,
    company_number,
    response_directory,
):
    # Pregatesc directorul pentru raspunsurile JSON
    directory = Path(response_directory)
    directory.mkdir(parents=True, exist_ok=True)

    # Generez un nume unic pentru raspuns
    filename = f"{company_number}_{uuid4().hex}.json"

    destination = directory / filename
    temporary_path = None

    try:
        # Scriu raspunsul intr-un fisier temporar
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            suffix=".tmp",
            dir=directory,
            delete=False,
        ) as file:
            json.dump(
                response_data,
                file,
                ensure_ascii=False,
                indent=2,
            )

            file.flush()
            os.fsync(file.fileno())
            temporary_path = Path(file.name)

        # Mut fisierul la destinatia finala
        os.replace(temporary_path, destination)

    finally:
        # Elimin eventualul fisier temporar ramas
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)

    return str(destination)


def append_api_attempt(
    attempts_csv,
    company_number,
    company_name,
    search_query,
    status,
    http_status="",
    result_count="",
    response_file="",
    error_message="",
    attempt_id=None,
):
    # Pregatesc jurnalul incercarilor
    path = Path(attempts_csv)
    path.parent.mkdir(parents=True, exist_ok=True)

    # Reutilizez identificatorul primit sau generez unul
    if attempt_id is None:
        attempt_id = create_attempt_id()

    # Construiesc evenimentul
    record = {
        "AttemptID": attempt_id,
        "CompanyNumber": company_number,
        "CompanyName": company_name,
        "SearchQuery": search_query,
        "AttemptedAtUTC": utc_now(),
        "Status": status,
        "HTTPStatus": http_status,
        "ResultCount": result_count,
        "ResponseFile": response_file,
        "ErrorMessage": error_message,
    }

    # Verific daca jurnalul necesita antet
    write_header = (
        not path.exists()
        or path.stat().st_size == 0
    )

    # Adaug evenimentul in jurnal
    with path.open(
        "a",
        encoding="utf-8-sig" if write_header else "utf-8",
        newline="",
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=ATTEMPT_FIELDS,
        )

        if write_header:
            writer.writeheader()

        writer.writerow(record)
        file.flush()
        os.fsync(file.fileno())

    return record