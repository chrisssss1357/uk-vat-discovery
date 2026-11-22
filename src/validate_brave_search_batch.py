
import csv
from pathlib import Path


def read_csv(file_path):
    # Citesc inregistrarile din fisierul CSV
    with Path(file_path).open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        return list(csv.DictReader(file))


def validate_brave_search_batch(
    pending_csv,
    search_log_csv,
    batch_csv,
    expected_size=5,
):
    # Citesc fisierele necesare validarii
    pending = read_csv(pending_csv)
    search_log = read_csv(search_log_csv)
    batch = read_csv(batch_csv)

    # Verific dimensiunea solicitata
    if expected_size <= 0:
        raise ValueError(
            "Dimensiunea asteptata trebuie sa fie pozitiva."
        )

    # Construiesc identificatori unici pentru interogari
    def query_key(row):
        return (
            row["CompanyNumber"].strip(),
            row["SearchQuery"].strip(),
        )

    # Extrag identificatorii interogarilor
    pending_keys = [query_key(row) for row in pending]
    logged_keys = {query_key(row) for row in search_log}
    batch_keys = [query_key(row) for row in batch]

    # Verific numarul interogarilor selectate
    expected_count = min(expected_size, len(pending))

    size_valid = len(batch) == expected_count

    # Verific unicitatea interogarilor
    unique_valid = len(batch_keys) == len(set(batch_keys))

    # Verific daca toate interogarile provin din lista ramasa
    pending_set = set(pending_keys)

    membership_valid = all(
        key in pending_set
        for key in batch_keys
    )

    # Verific absenta interogarilor deja inregistrate
    no_logged_overlap = set(batch_keys).isdisjoint(
        logged_keys
    )

    # Verific ordinea de selectie
    order_valid = (
        batch_keys == pending_keys[:expected_count]
    )

    # Indexez numele companiilor din lista ramasa
    company_names = {}

    for row in pending:
        company_number = row["CompanyNumber"]
        company_name = row["CompanyName"]

        if company_number in company_names:
            if company_names[company_number] != company_name:
                raise ValueError(
                    "Denumiri diferite pentru aceeasi companie."
                )

        company_names[company_number] = company_name

    # Verific identitatea companiilor din lot
    identity_valid = all(
        company_names.get(row["CompanyNumber"])
        == row["CompanyName"]
        for row in batch
    )

    # Afisez rezultatele verificarilor
    print("Interogari disponibile:", len(pending))
    print("Dimensiune asteptata:", expected_size)
    print("Interogari in lot:", len(batch))

    print("\nVerificari:")
    print("Dimensiune corecta:", size_valid)
    print("Lot fara duplicate:", unique_valid)
    print("Interogari incluse in lista ramasa:", membership_valid)
    print("Fara suprapuneri cu jurnalul:", no_logged_overlap)
    print("Ordine selectie corecta:", order_valid)
    print("Identitate companii corecta:", identity_valid)

    # Stabilesc rezultatul final
    all_valid = all([
        size_valid,
        unique_valid,
        membership_valid,
        no_logged_overlap,
        order_valid,
        identity_valid,
    ])

    print(
        "\nVALIDARE FINALA:",
        "PASS" if all_valid else "FAIL",
    )

    return all_valid