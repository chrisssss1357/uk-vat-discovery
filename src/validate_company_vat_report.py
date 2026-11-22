import csv
from collections import Counter, defaultdict
from pathlib import Path


def validate_company_vat_report(candidates_csv, report_csv):
    # Pregatesc fisierele de intrare
    candidates_path = Path(candidates_csv)
    report_path = Path(report_csv)

    # Citesc candidatii VAT prioritizati
    with candidates_path.open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        candidates = list(csv.DictReader(file))

    # Citesc raportul la nivel de companie
    with report_path.open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        report = list(csv.DictReader(file))

    # Grupez candidatii dupa numarul companiei
    companies = defaultdict(list)

    for candidate in candidates:
        companies[candidate["CompanyNumber"]].append(candidate)

    # Verific unicitatea companiilor din raport
    report_numbers = [
        row["CompanyNumber"]
        for row in report
    ]

    unique_companies = (
        len(report_numbers) == len(set(report_numbers))
    )

    # Verific daca raportul contine exact companiile analizate
    companies_preserved = (
        set(report_numbers) == set(companies.keys())
    )

    # Verific numarul total de candidati
    candidate_count_valid = (
        sum(int(row["CandidateCount"]) for row in report)
        == sum(
            len({candidate["VATNumber"] for candidate in rows})
            for rows in companies.values()
        )
    )

    # Pregatesc verificarile individuale
    preferred_valid = True
    alternatives_valid = True
    review_status_valid = True
    selection_valid = True
    verification_valid = True

    for row in report:
        company_number = row["CompanyNumber"]
        company_candidates = companies.get(company_number, [])

        if not company_candidates:
            preferred_valid = False
            alternatives_valid = False
            review_status_valid = False
            selection_valid = False
            verification_valid = False
            continue

        # Identific numerele VAT distincte
        vat_numbers = {
            candidate["VATNumber"]
            for candidate in company_candidates
        }

        # Identific numerele marcate ca preferate
        preferred_vats = {
            candidate["VATNumber"]
            for candidate in company_candidates
            if candidate["IsPreferred"] == "True"
        }

        expected_preferred = (
            next(iter(preferred_vats))
            if len(preferred_vats) == 1
            else ""
        )

        if row["PreferredVAT"] != expected_preferred:
            preferred_valid = False

        # Verific pastrarea tuturor alternativelor
        expected_alternatives = (
            vat_numbers - {expected_preferred}
        )

        actual_alternatives = {
            vat.strip()
            for vat in row["AlternativeVATs"].split(";")
            if vat.strip()
        }

        if actual_alternatives != expected_alternatives:
            alternatives_valid = False

        # Verific statusul selectiei
        expected_selections = {
            candidate["SelectionStatus"]
            for candidate in company_candidates
        }

        if (
            len(expected_selections) != 1
            or row["SelectionStatus"] not in expected_selections
        ):
            selection_valid = False

        # Verific statusurile HMRC
        expected_verifications = {
            candidate["VerificationStatus"]
            for candidate in company_candidates
        }

        actual_verifications = {
            status.strip()
            for status in row["VerificationStatuses"].split(";")
            if status.strip()
        }

        if actual_verifications != expected_verifications:
            verification_valid = False

        # Verific regulile pentru investigarea suplimentara
        preferred_rows = [
            candidate
            for candidate in company_candidates
            if candidate["VATNumber"] == expected_preferred
        ]

        ownership = (
            preferred_rows[0]["OwnershipAssessment"]
            if preferred_rows
            else "unconfirmed"
        )

        if not expected_preferred:
            expected_review = "selection_required"
        elif ownership != "strong_candidate":
            expected_review = "ownership_evidence_required"
        elif len(vat_numbers) > 1:
            expected_review = "alternative_review_required"
        else:
            expected_review = "verification_required"

        if row["ReviewStatus"] != expected_review:
            review_status_valid = False

    # Afisez rezultatele verificarilor
    print("Candidati initiali:", len(candidates))
    print("Companii in raport:", len(report))
    print("Companii unice:", unique_companies)
    print("Companii pastrate:", companies_preserved)
    print("Numar candidati corect:", candidate_count_valid)
    print("VAT preferat corect:", preferred_valid)
    print("Alternative pastrate:", alternatives_valid)
    print("Status selectie corect:", selection_valid)
    print("Statusuri HMRC pastrate:", verification_valid)
    print("ReviewStatus corect:", review_status_valid)

    # Stabilesc rezultatul final
    all_valid = all([
        unique_companies,
        companies_preserved,
        candidate_count_valid,
        preferred_valid,
        alternatives_valid,
        selection_valid,
        verification_valid,
        review_status_valid,
    ])

    print("VALIDARE FINALA:", "PASS" if all_valid else "FAIL")

    return all_valid