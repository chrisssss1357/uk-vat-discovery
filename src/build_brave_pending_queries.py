import csv
from collections import Counter
from pathlib import Path


def build_brave_pending_queries(
    planned_csv,
    search_log_csv,
    output_csv,
):
    # Pregatesc fisierele utilizate
    planned_path = Path(planned_csv)
    log_path = Path(search_log_csv)
    output_path = Path(output_csv)

    # Citesc interogarile planificate
    with planned_path.open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        planned = list(csv.DictReader(file))

    # Citesc istoricul cautarilor Brave
    with log_path.open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        search_log = list(csv.DictReader(file))

    # Construiesc identificatori unici pentru interogari
    def query_key(row):
        return (
            row["CompanyNumber"].strip(),
            row["SearchQuery"].strip(),
        )

    # Verific daca exista interogari planificate duplicate
    planned_keys = [query_key(row) for row in planned]

    if len(planned_keys) != len(set(planned_keys)):
        raise ValueError(
            "Exista interogari duplicate in planul de cautare."
        )

    # Identific interogarile deja inregistrate
    logged_keys = {
        query_key(row)
        for row in search_log
    }

    # Selectez doar interogarile fara inregistrare
    pending = [
        row
        for row in planned
        if query_key(row) not in logged_keys
    ]

    # Verific daca exista inregistrari neasteptate in jurnal
    unexpected_logged = logged_keys.difference(
        set(planned_keys)
    )

    # Stabilesc coloanele raportului
    fieldnames = [
        "CompanyNumber",
        "CompanyName",
        "SearchQuery",
    ]

    # Creez directorul de iesire
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Salvez interogarile ramase
    with output_path.open(
        "w", encoding="utf-8-sig", newline=""
    ) as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()

        for row in pending:
            writer.writerow({
                field: row[field]
                for field in fieldnames
            })

    # Calculez distributia pe companii
    pending_by_company = Counter(
        row["CompanyNumber"]
        for row in pending
    )

    # Identific interogarile planificate care apar in jurnal
    completed_keys = set(planned_keys).intersection(
        logged_keys
    )

    # Afisez rezumatul
    print(f"Interogari planificate: {len(planned)}")
    print(
        "Interogari planificate inregistrate:",
        len(completed_keys),
    )
    print(f"Interogari ramase: {len(pending)}")
    print(
        "Companii cu interogari ramase:",
        len(pending_by_company),
    )
    print(
        "Interogari neasteptate in jurnal:",
        len(unexpected_logged),
    )

    # Verific reconcilierea interogarilor
    reconciliation_valid = (
        len(completed_keys) + len(pending)
        == len(planned)
    )

    print("Reconciliere corecta:", reconciliation_valid)

    # Afisez primele cinci interogari ramase
    print("\nPrimele 5 interogari ramase:")

    for row in pending[:5]:
        print(
            f"{row['CompanyNumber']} | "
            f"{row['CompanyName']} | "
            f"{row['SearchQuery']}"
        )

    print(f"\nFisier creat: {output_path}")

    return pending