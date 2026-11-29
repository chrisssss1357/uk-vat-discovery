import csv
import json
import os
import time
import tempfile
import urllib.error
import urllib.parse
import urllib.request
import msvcrt

from dotenv import load_dotenv
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from brave_response_storage import (
    append_api_attempt,
    create_attempt_id,
)

# Configuratia executorului
ENDPOINT = "https://api.search.brave.com/res/v1/web/search"
REQUEST_DELAY_SECONDS = 1.2

LOG_FIELDS = [
    "CompanyNumber",
    "CompanyName",
    "SearchQuery",
    "ResultCount",
    "SearchedAtUTC",
]


def utc_now():
    # Generez data si ora curenta in UTC
    return datetime.now(timezone.utc).isoformat()


def read_csv(path):
    # Citesc un fisier CSV existent
    with Path(path).open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        return list(csv.DictReader(file))

def query_key(row):
    # Identific unic o interogare pentru o companie
    return (
        row["CompanyNumber"].strip(),
        row["SearchQuery"].strip(),
    )

@contextmanager
def execution_lock(lock_path):
    # Impiedic executarea simultana a doua procese
    path = Path(lock_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("a+b") as file:
        file.seek(0, os.SEEK_END)

        if file.tell() == 0:
            file.write(b"0")
            file.flush()

        file.seek(0)

        try:
            msvcrt.locking(file.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            raise RuntimeError(
                "Un alt executor Brave este deja activ."
            )

        try:
            yield
        finally:
            file.seek(0)
            msvcrt.locking(file.fileno(), msvcrt.LK_UNLCK, 1)


def save_response_atomic(
    response_data,
    company_number,
    attempt_id,
    response_directory,
):
    # Salvez raspunsul intr-un fisier identificabil
    directory = Path(response_directory)
    directory.mkdir(parents=True, exist_ok=True)

    destination = directory / (
        f"{company_number}_{attempt_id}.json"
    )

    temporary_path = None

    try:
        # Scriu intai intr-un fisier temporar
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

        # Public raspunsul complet
        os.replace(temporary_path, destination)

    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)

    return str(destination)


def append_search_log(log_path, row, result_count):
    # Inregistrez o cautare finalizata
    path = Path(log_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    existing = read_csv(path) if path.exists() else []

    # Nu adaug aceeasi interogare de doua ori
    if query_key(row) in {
        query_key(item) for item in existing
    }:
        return False

    record = {
        "CompanyNumber": row["CompanyNumber"],
        "CompanyName": row["CompanyName"],
        "SearchQuery": row["SearchQuery"],
        "ResultCount": result_count,
        "SearchedAtUTC": utc_now(),
    }

    write_header = (
        not path.exists() or path.stat().st_size == 0
    )

    with path.open(
        "a",
        encoding="utf-8-sig" if write_header else "utf-8",
        newline="",
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=LOG_FIELDS,
        )

        if write_header:
            writer.writeheader()

        writer.writerow(record)
        file.flush()
        os.fsync(file.fileno())

    return True


def recover_saved_responses(
    attempts_csv,
    search_log_csv,
    response_directory,
):
    # Recuperez raspunsurile salvate inaintea intreruperii
    path = Path(attempts_csv)

    if not path.exists():
        return 0

    events = read_csv(path)
    groups = {}

    for event in events:
        groups.setdefault(event["AttemptID"], []).append(event)

    recovered = 0

    for attempt_id, history in groups.items():
        first = history[0]

        row = {
            "CompanyNumber": first["CompanyNumber"],
            "CompanyName": first["CompanyName"],
            "SearchQuery": first["SearchQuery"],
        }

        # Caut raspunsul folosind identificatorul incercarii
        response_file = Path(response_directory) / (
            f"{row['CompanyNumber']}_{attempt_id}.json"
        )

        if not response_file.exists():
            continue

        # Verific daca fisierul JSON este valid
        with response_file.open(
            "r", encoding="utf-8"
        ) as file:
            response_data = json.load(file)

        results = response_data.get("web", {}).get(
            "results", []
        )

        if not isinstance(results, list):
            raise ValueError(
                f"Raspuns invalid: {response_file}"
            )

        statuses = {
            event["Status"] for event in history
        }

        # Completez evenimentul success daca lipseste
        if "success" not in statuses:
            append_api_attempt(
                attempts_csv=attempts_csv,
                company_number=row["CompanyNumber"],
                company_name=row["CompanyName"],
                search_query=row["SearchQuery"],
                status="success",
                http_status=200,
                result_count=len(results),
                response_file=str(response_file),
                attempt_id=attempt_id,
            )

        # Completez jurnalul principal daca lipseste
        if append_search_log(
            search_log_csv,
            row,
            len(results),
        ):
            recovered += 1

    return recovered


def execute_brave_search_batch(
    batch_csv,
    search_log_csv,
    max_requests=1200,
    dry_run=True,
    confirm_live=False,
    attempts_csv="data/processed/brave_api_attempts_v2.csv",
    response_directory="data/raw/brave_responses_v2",
):
    # Verific limita solicitata
    if max_requests <= 0:
        raise ValueError(
            "max_requests trebuie sa fie pozitiv."
        )

    batch = read_csv(batch_csv)

    # Evit duplicatele din fisierul de intrare
    batch_keys = [query_key(row) for row in batch]

    if len(batch_keys) != len(set(batch_keys)):
        raise ValueError(
            "Fisierul de intrare contine interogari duplicate."
        )

    # In modul LIVE cer confirmare si cheia API
    if not dry_run:
        if not confirm_live:
            raise RuntimeError(
                "Executia LIVE necesita confirm_live=True."
            )

        project_root = Path(__file__).resolve().parent.parent
        load_dotenv(project_root / ".env")

        api_key = os.environ.get("BRAVE_SEARCH_API_KEY")

        if not api_key:
            raise RuntimeError(
                "Variabila BRAVE_SEARCH_API_KEY lipseste."
            )
    else:
        api_key = None

    lock_path = "data/processed/brave_executor.lock"

    with execution_lock(lock_path):
        # In LIVE recuperez intai raspunsurile deja salvate
        if not dry_run:
            recovered = recover_saved_responses(
                attempts_csv,
                search_log_csv,
                response_directory,
            )
            print("Raspunsuri recuperate:", recovered)

        search_log = read_csv(search_log_csv)

        attempts = (
            read_csv(attempts_csv)
            if Path(attempts_csv).exists()
            else []
        )

        logged_keys = {
            query_key(row) for row in search_log
        }

        # Blochez toate interogarile cu incercari anterioare
        attempted_keys = {
            query_key(row) for row in attempts
        }

        eligible = [
            row for row in batch
            if query_key(row) not in logged_keys
            and query_key(row) not in attempted_keys
        ]

        selected = eligible[:max_requests]

        print(
            "Mod executie:",
            "DRY-RUN" if dry_run else "LIVE",
        )
        print("Interogari in lot:", len(batch))
        print("Interogari eligibile:", len(eligible))
        print("Limita maxima API:", max_requests)
        print("Interogari selectate:", len(selected))

        if dry_run:
            print("\nDRY-RUN finalizat.")
            print("Apeluri API efectuate: 0")
            return selected

        completed = 0
        requests_started = 0

        # Execut interogarile una cate una
        for row in selected:
            attempt_id = create_attempt_id()

            company_number = row["CompanyNumber"]
            company_name = row["CompanyName"]
            search_query = row["SearchQuery"]

            # Inregistrez intentia inainte de apelul HTTP
            append_api_attempt(
                attempts_csv=attempts_csv,
                company_number=company_number,
                company_name=company_name,
                search_query=search_query,
                status="started",
                attempt_id=attempt_id,
            )

            parameters = urllib.parse.urlencode({
                "q": search_query,
                "count": 5,
                "country": "GB",
                "search_lang": "en",
            })

            request = urllib.request.Request(
                f"{ENDPOINT}?{parameters}",
                headers={
                    "Accept": "application/json",
                    "X-Subscription-Token": api_key,
                },
                method="GET",
            )

            requests_started += 1

            try:
                # Trimit solicitarea catre Brave
                with urllib.request.urlopen(
                    request,
                    timeout=30,
                ) as response:
                    http_status = response.status
                    response_data = json.load(response)

                # Verific structura raspunsului
                web_data = response_data.get("web", {})
                results = web_data.get("results", [])

                if not isinstance(results, list):
                    raise ValueError(
                        "Campul web.results nu este o lista."
                    )

                # Salvez JSON inaintea jurnalizarii succesului
                response_file = save_response_atomic(
                    response_data,
                    company_number,
                    attempt_id,
                    response_directory,
                )

                # Inregistrez finalizarea solicitarii
                append_api_attempt(
                    attempts_csv=attempts_csv,
                    company_number=company_number,
                    company_name=company_name,
                    search_query=search_query,
                    status="success",
                    http_status=http_status,
                    result_count=len(results),
                    response_file=response_file,
                    attempt_id=attempt_id,
                )

                # Actualizez jurnalul principal
                append_search_log(
                    search_log_csv,
                    row,
                    len(results),
                )

                completed += 1

                print(
                    f"[{completed}/{len(selected)}] "
                    f"SUCCESS | {company_number} | "
                    f"Rezultate: {len(results)}",
                    flush=True,
                )

            except urllib.error.HTTPError as error:
                # Nu repet automat o solicitare esuata
                append_api_attempt(
                    attempts_csv=attempts_csv,
                    company_number=company_number,
                    company_name=company_name,
                    search_query=search_query,
                    status="http_error",
                    http_status=error.code,
                    error_message=str(error),
                    attempt_id=attempt_id,
                )

                print(
                    f"HTTP ERROR {error.code}: "
                    f"{company_number}",
                    flush=True,
                )
                break

            except Exception as error:
                # Pastrez incercarea pentru verificare manuala
                try:
                    append_api_attempt(
                        attempts_csv=attempts_csv,
                        company_number=company_number,
                        company_name=company_name,
                        search_query=search_query,
                        status="unexpected_error",
                        error_message=str(error),
                        attempt_id=attempt_id,
                    )
                except Exception as journal_error:
                    print(
                        "Eroare suplimentara la jurnalizare:",
                        journal_error,
                        flush=True,
                    )

                print(
                    f"EXECUTIE OPRITA | {company_number} | "
                    f"{error}",
                    flush=True,
                )
                break

            # Respect un interval intre solicitari
            if completed < len(selected):
                time.sleep(REQUEST_DELAY_SECONDS)

        print("\nREZUMAT EXECUTIE")
        print("Solicitari incepute:", requests_started)
        print("Raspunsuri procesate:", completed)
        print(
            "Interogari nefinalizate din lot:",
            len(selected) - completed,
        )

        return selected