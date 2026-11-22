import csv
from collections import Counter
from pathlib import Path


def read_csv(file_path):
    # Citesc inregistrarile din fisierul CSV
    with Path(file_path).open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        return list(csv.DictReader(file))


def validate_brave_pending_queries(
    planned_csv,
    search_log_csv,
    pending_csv,
):
    # Citesc fisierele necesare validarii
    planned = read_csv(planned_csv)
    search_log = read_csv(search_log_csv)
    pending = read_csv(pending_csv)

    # Construiesc identificatori pentru interogari
    def query_key(row):
        return (
            row["CompanyNumber"].strip(),
            row["SearchQuery"].strip(),
        )

    # Extrag interogarile din fiecare fisier
    planned_keys = [query_key(row) for row in planned]
    logged_keys = [query_key(row) for row in search_log]
    pending_keys = [query_key(row) for row in pending]

    # Verific unicitatea interogarilor planificate
    planned_unique = (
        len(planned_keys) == len(set(planned_keys))
    )

    # Verific unicitatea interogarilor ramase
    pending_unique = (
        len(pending_keys) == len(set(pending_keys))
    )

    # Construiesc multimile de interogari
    planned_set = set(planned_keys)
    logged_set = set(logged_keys)
    pending_set = set(pending_keys)

    # Calculez interogarile care ar trebui sa ramana
    expected_pending = planned_set.difference(logged_set)

    # Verific daca lista ramasa este completa si exacta
    pending_exact = pending_set == expected_pending

    # Verific daca interogarile ramase sunt in plan
    pending_in_plan = pending_set.issubset(planned_set)

    # Verific daca exista suprapuneri cu jurnalul
    no_logged_overlap = pending_set.isdisjoint(logged_set)

    # Verific daca jurnalul contine interogari neasteptate
    logged_in_plan = logged_set.issubset(planned_set)

    # Indexez numele companiilor din plan
    company_names = {}

    for row in planned:
        company_number = row["CompanyNumber"]
        company_name = row["CompanyName"]

        if company_number in company_names:
            if company_names[company_number] != company_name:
                raise ValueError(
                    "Denumiri diferite pentru aceeasi companie."
                )

        company_names[company_number] = company_name

    # Verific asocierea interogarilor cu companiile
    company_identity_valid = all(
        company_names.get(row["CompanyNumber"])
        == row["CompanyName"]
        for row in pending
    )

    # Verific reconcilierea numerica
    reconciliation_valid = (
        len(expected_pending) + len(planned_set & logged_set)
        == len(planned_set)
    )

    # Calculez companiile cu interogari ramase
    pending_company_count = len({
        row["CompanyNumber"]
        for row in pending
    })

    # Afisez rezultatele
    print("Interogari planificate:", len(planned))
    print("Interogari in jurnal:", len(search_log))
    print("Interogari ramase:", len(pending))
    print(
        "Companii cu interogari ramase:",
        pending_company_count,
    )

    print("\nVerificari:")
    print("Plan fara duplicate:", planned_unique)
    print("Lista ramasa fara duplicate:", pending_unique)
    print("Lista ramasa exacta:", pending_exact)
    print("Interogari ramase incluse in plan:", pending_in_plan)
    print("Fara suprapuneri cu jurnalul:", no_logged_overlap)
    print("Interogari din jurnal incluse in plan:", logged_in_plan)
    print("Identitate companii corecta:", company_identity_valid)
    print("Reconciliere corecta:", reconciliation_valid)

    # Stabilesc rezultatul final
    all_valid = all([
        planned_unique,
        pending_unique,
        pending_exact,
        pending_in_plan,
        no_logged_overlap,
        logged_in_plan,
        company_identity_valid,
        reconciliation_valid,
    ])

    print(
        "\nVALIDARE FINALA:",
        "PASS" if all_valid else "FAIL",
    )

    return all_valid