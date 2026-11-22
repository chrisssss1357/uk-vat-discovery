import csv
from datetime import datetime, timezone
from pathlib import Path


def log_brave_search(company_number, company_name, query, result_count, log_csv):
    # Pregatesc structura jurnalului
    fieldnames = [
        "CompanyNumber",
        "CompanyName",
        "SearchQuery",
        "ResultCount",
        "SearchedAtUTC",
    ]

    # Pregatesc calea fisierului CSV
    log_path = Path(log_csv)
    log_path.parent.mkdir(parents=True, exist_ok=True)

    # Citesc interogarile inregistrate anterior
    existing_rows = []

    if log_path.exists():
        with log_path.open("r", encoding="utf-8-sig", newline="") as file:
            reader = csv.DictReader(file)

            if reader.fieldnames != fieldnames:
                raise ValueError("Structura jurnalului Brave nu este compatibila.")

            existing_rows = list(reader)

    # Identific interogarile deja inregistrate
    existing_keys = {
        (row["CompanyNumber"], row["SearchQuery"])
        for row in existing_rows
    }

    search_key = (company_number, query)

    # Evit inregistrarea aceleiasi interogari de doua ori
    if search_key in existing_keys:
        print("Interogarea exista deja in jurnal.")
        return False

    # Pregatesc noua inregistrare
    new_row = {
        "CompanyNumber": company_number,
        "CompanyName": company_name,
        "SearchQuery": query,
        "ResultCount": result_count,
        "SearchedAtUTC": datetime.now(timezone.utc).isoformat(),
    }

    # Adaug inregistrarea la jurnal
    existing_rows.append(new_row)

    # Salvez jurnalul actualizat
    with log_path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(existing_rows)

    print("Interogare Brave inregistrata in jurnal.")
    return True


def was_brave_search_completed(company_number, query, log_csv):
    # Verific daca jurnalul exista
    log_path = Path(log_csv)

    if not log_path.exists():
        return False

    # Caut interogarea in jurnal
    with log_path.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        for row in reader:
            if (
                row["CompanyNumber"] == company_number
                and row["SearchQuery"] == query
            ):
                return True

    return False