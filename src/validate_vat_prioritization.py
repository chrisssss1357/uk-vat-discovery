import csv
from collections import Counter, defaultdict
from pathlib import Path


def validate_vat_prioritization(input_csv, output_csv):
    # Pregatesc fisierele de intrare
    input_path = Path(input_csv)
    output_path = Path(output_csv)

    # Citesc candidatii initiali
    with input_path.open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        original = list(csv.DictReader(file))

    # Citesc candidatii prioritizati
    with output_path.open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        prioritized = list(csv.DictReader(file))

    # Definesc campurile care trebuie pastrate
    preserved_fields = [
        "CompanyNumber",
        "CompanyName",
        "VATNumber",
        "SourceURL",
        "DiscoveryMethod",
        "ChecksumResult",
        "VerificationStatus",
        "EvidenceStatus",
        "OwnershipAssessment",
        "EvidenceSourceURL",
        "EvidenceType",
    ]

    # Compar inregistrarile fara sa depind de ordinea lor
    original_records = Counter(
        tuple(row[field] for field in preserved_fields)
        for row in original
    )

    prioritized_records = Counter(
        tuple(row[field] for field in preserved_fields)
        for row in prioritized
    )

    # Verific pastrarea tuturor candidatilor
    records_preserved = original_records == prioritized_records

    # Grupez rezultatele dupa companie
    companies = defaultdict(list)

    for row in prioritized:
        companies[row["CompanyNumber"]].append(row)

    # Verific regulile de prioritizare
    priority_mapping = {
        "strong_candidate": "high",
        "target_possible": "medium",
        "unconfirmed": "low",
    }

    priority_valid = all(
        row["EvidencePriority"]
        == priority_mapping.get(row["OwnershipAssessment"], "low")
        for row in prioritized
    )

    # Verific numarul candidatilor preferati
    preferred_valid = all(
        sum(row["IsPreferred"] == "True" for row in rows) <= 1
        for rows in companies.values()
    )

    # Verific statusurile de selectie la nivel de companie
    selection_valid = True

    for rows in companies.values():
        unique_vats = {row["VATNumber"] for row in rows}
        statuses = {row["SelectionStatus"] for row in rows}

        if len(statuses) != 1:
            selection_valid = False
            continue

        status = next(iter(statuses))

        if len(unique_vats) == 1:
            if status != "single_candidate":
                selection_valid = False
        elif status not in {"preferred_candidate", "unresolved"}:
            selection_valid = False

        if status == "preferred_candidate":
            if sum(row["IsPreferred"] == "True" for row in rows) != 1:
                selection_valid = False

        if status == "unresolved":
            if any(row["IsPreferred"] == "True" for row in rows):
                selection_valid = False

    # Afisez rezultatele verificarilor
    print("Candidati initiali:", len(original))
    print("Candidati prioritizati:", len(prioritized))
    print("Companii analizate:", len(companies))
    print("Inregistrari pastrate:", records_preserved)
    print("Prioritati corecte:", priority_valid)
    print("Maximum un preferat per companie:", preferred_valid)
    print("Statusuri de selectie corecte:", selection_valid)

    # Stabilesc rezultatul final
    all_valid = all([
        records_preserved,
        priority_valid,
        preferred_valid,
        selection_valid,
    ])

    print("VALIDARE FINALA:", "PASS" if all_valid else "FAIL")

    return all_valid