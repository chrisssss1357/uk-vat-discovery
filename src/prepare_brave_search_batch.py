
import csv
from collections import Counter
from pathlib import Path


def prepare_brave_search_batch(
    pending_csv,
    output_csv,
    batch_size=5,
):
    # Pregatesc fisierele utilizate
    pending_path = Path(pending_csv)
    output_path = Path(output_csv)

    # Verific dimensiunea lotului
    if batch_size <= 0:
        raise ValueError(
            "Dimensiunea lotului trebuie sa fie pozitiva."
        )

    # Citesc interogarile care nu apar in jurnal
    with pending_path.open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        pending = list(csv.DictReader(file))

    # Verific unicitatea interogarilor
    keys = [
        (
            row["CompanyNumber"].strip(),
            row["SearchQuery"].strip(),
        )
        for row in pending
    ]

    if len(keys) != len(set(keys)):
        raise ValueError(
            "Lista interogarilor ramase contine duplicate."
        )

    # Selectez primele interogari din lista
    batch = pending[:batch_size]

    # Stabilesc coloanele raportului
    fieldnames = [
        "CompanyNumber",
        "CompanyName",
        "SearchQuery",
    ]

    # Creez directorul de iesire
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Salvez lotul selectat
    with output_path.open(
        "w", encoding="utf-8-sig", newline=""
    ) as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()

        for row in batch:
            writer.writerow({
                field: row[field]
                for field in fieldnames
            })

    # Calculez numarul companiilor distincte
    companies = Counter(
        row["CompanyNumber"]
        for row in batch
    )

    # Afisez rezumatul lotului
    print(f"Interogari disponibile: {len(pending)}")
    print(f"Dimensiune solicitata: {batch_size}")
    print(f"Interogari selectate: {len(batch)}")
    print(f"Companii distincte: {len(companies)}")

    print("\nInterogari selectate:")

    for index, row in enumerate(batch, start=1):
        print(
            f"{index}. "
            f"{row['CompanyNumber']} | "
            f"{row['CompanyName']} | "
            f"{row['SearchQuery']}"
        )

    print(f"\nFisier creat: {output_path}")

    return batch