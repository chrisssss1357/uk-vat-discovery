import csv
from collections import defaultdict
from pathlib import Path


def prioritize_vat_candidates(input_csv, output_csv):
    # Pregatesc fisierele de intrare si iesire
    input_path = Path(input_csv)
    output_path = Path(output_csv)

    # Citesc candidatii VAT consolidati
    with input_path.open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        reader = csv.DictReader(file)
        candidates = list(reader)

    # Definesc prioritatile pe baza dovezilor
    priority_mapping = {
        "strong_candidate": ("high", 3),
        "target_possible": ("medium", 2),
        "unconfirmed": ("low", 1),
    }

    # Grupez candidatii dupa companie
    companies = defaultdict(list)

    for candidate in candidates:
        company_number = candidate["CompanyNumber"]
        companies[company_number].append(candidate)

    # Pregatesc raportul final
    results = []

    for company_number, company_candidates in companies.items():
        # Evaluez fiecare candidat separat
        for candidate in company_candidates:
            ownership = candidate["OwnershipAssessment"]

            priority, score = priority_mapping.get(
                ownership,
                ("low", 1),
            )

            candidate["EvidencePriority"] = priority
            candidate["_PriorityScore"] = score

        # Identific prioritatea maxima din companie
        highest_score = max(
            candidate["_PriorityScore"]
            for candidate in company_candidates
        )

        # Verific daca exista un singur candidat prioritar
        top_candidates = [
            candidate
            for candidate in company_candidates
            if candidate["_PriorityScore"] == highest_score
        ]

        unique_top_vats = {
            candidate["VATNumber"]
            for candidate in top_candidates
        }

        unique_all_vats = {
            candidate["VATNumber"]
            for candidate in company_candidates
        }

        # Diferentiez candidatul preferat de confirmarea oficiala
        if len(unique_all_vats) == 1:
            selection_status = "single_candidate"
        elif len(unique_top_vats) == 1 and highest_score > 1:
            selection_status = "preferred_candidate"
        else:
            selection_status = "unresolved"

        # Marchez candidatii care au prioritatea maxima
        for candidate in company_candidates:
            candidate["SelectionStatus"] = selection_status

            candidate["IsPreferred"] = (
                "True"
                if (
                    candidate["_PriorityScore"] == highest_score
                    and len(unique_top_vats) == 1
                )
                else "False"
            )

            # Elimin campul temporar folosit la calcul
            del candidate["_PriorityScore"]

            results.append(candidate)

    # Pregatesc coloanele raportului
    fieldnames = [
        field for field in candidates[0].keys()
        if field != "_PriorityScore"
    ] + [
        "EvidencePriority",
        "SelectionStatus",
        "IsPreferred",
    ]

    # Creez directorul de iesire
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Salvez rezultatele prioritizarii
    with output_path.open(
        "w", encoding="utf-8-sig", newline=""
    ) as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    # Afisez rezumatul
    print(f"Candidati analizati: {len(results)}")
    print(f"Companii analizate: {len(companies)}")

    for result in results:
        print(
            f"{result['CompanyName']} | "
            f"{result['VATNumber']} | "
            f"Priority: {result['EvidencePriority']} | "
            f"Selection: {result['SelectionStatus']} | "
            f"Preferred: {result['IsPreferred']}"
        )

    print(f"Fisier creat: {output_path}")

    return results