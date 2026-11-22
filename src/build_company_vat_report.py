import csv
from collections import defaultdict
from pathlib import Path


def build_company_vat_report(input_csv, output_csv):
    # Pregatesc fisierele de intrare si iesire
    input_path = Path(input_csv)
    output_path = Path(output_csv)

    # Citesc candidatii VAT prioritizati
    with input_path.open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        reader = csv.DictReader(file)
        candidates = list(reader)

    # Grupez candidatii dupa numarul companiei
    companies = defaultdict(list)

    for candidate in candidates:
        companies[candidate["CompanyNumber"]].append(candidate)

    # Pregatesc raportul la nivel de companie
    results = []

    for company_number, company_candidates in companies.items():
        # Identific numerele VAT distincte
        vat_numbers = sorted({
            candidate["VATNumber"]
            for candidate in company_candidates
        })

        # Identific numerele VAT marcate ca preferate
        preferred_vats = {
            candidate["VATNumber"]
            for candidate in company_candidates
            if candidate["IsPreferred"] == "True"
        }

        preferred_vat = (
            next(iter(preferred_vats))
            if len(preferred_vats) == 1
            else ""
        )

        # Identific numerele alternative
        alternative_vats = [
            vat for vat in vat_numbers
            if vat != preferred_vat
        ]

        # Identific statusul de selectie
        selection_statuses = {
            candidate["SelectionStatus"]
            for candidate in company_candidates
        }

        selection_status = (
            next(iter(selection_statuses))
            if len(selection_statuses) == 1
            else "inconsistent"
        )

        # Identific dovezile candidatului preferat
        preferred_rows = [
            candidate
            for candidate in company_candidates
            if candidate["VATNumber"] == preferred_vat
        ]

        preferred_ownership = (
            preferred_rows[0]["OwnershipAssessment"]
            if preferred_rows
            else "unconfirmed"
        )

        preferred_evidence = (
            preferred_rows[0]["EvidenceStatus"]
            if preferred_rows
            else ""
        )

        # Pastrez toate statusurile HMRC distincte
        verification_statuses = sorted({
            candidate["VerificationStatus"]
            for candidate in company_candidates
        })

        # Stabilesc daca este necesara investigarea
        if not preferred_vat:
            review_status = "selection_required"
        elif preferred_ownership != "strong_candidate":
            review_status = "ownership_evidence_required"
        elif len(vat_numbers) > 1:
            review_status = "alternative_review_required"
        else:
            review_status = "verification_required"

        # Construiesc rezultatul companiei
        results.append({
            "CompanyNumber": company_number,
            "CompanyName": company_candidates[0]["CompanyName"],
            "CandidateCount": len(vat_numbers),
            "PreferredVAT": preferred_vat,
            "AlternativeVATs": "; ".join(alternative_vats),
            "SelectionStatus": selection_status,
            "PreferredOwnershipAssessment": preferred_ownership,
            "PreferredEvidenceStatus": preferred_evidence,
            "VerificationStatuses": "; ".join(
                verification_statuses
            ),
            "ReviewStatus": review_status,
        })

    # Stabilesc coloanele raportului
    fieldnames = [
        "CompanyNumber",
        "CompanyName",
        "CandidateCount",
        "PreferredVAT",
        "AlternativeVATs",
        "SelectionStatus",
        "PreferredOwnershipAssessment",
        "PreferredEvidenceStatus",
        "VerificationStatuses",
        "ReviewStatus",
    ]

    # Creez directorul de iesire
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Salvez raportul la nivel de companie
    with output_path.open(
        "w", encoding="utf-8-sig", newline=""
    ) as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    # Afisez rezultatele
    print(f"Companii analizate: {len(results)}")

    for result in results:
        print(
            f"{result['CompanyName']} | "
            f"VAT preferat: {result['PreferredVAT']} | "
            f"Alternative: {result['AlternativeVATs'] or 'niciuna'} | "
            f"ReviewStatus: {result['ReviewStatus']}"
        )

    print(f"Fisier creat: {output_path}")

    return results