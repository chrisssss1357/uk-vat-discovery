import csv
from collections import defaultdict
from pathlib import Path


def analyze_brave_vat_ambiguity(input_csv, output_csv):
    # Pregatesc fisierele de intrare si iesire
    input_path = Path(input_csv)
    output_path = Path(output_csv)

    # Citesc candidatii VAT validati local
    with input_path.open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        reader = csv.DictReader(file)
        candidates = list(reader)

    # Grupez candidatii dupa numarul companiei
    companies = defaultdict(list)
    company_names = {}

    for candidate in candidates:
        company_number = candidate["CompanyNumber"]
        company_names[company_number] = candidate["CompanyName"]
        companies[company_number].append(candidate)

    # Pregatesc rezultatele analizei
    results = []

    for company_number, company_candidates in companies.items():
        # Identific numerele VAT distincte
        vat_numbers = sorted({
            candidate["VATNumber"]
            for candidate in company_candidates
        })

        # Stabilesc statusul descoperirii
        if len(vat_numbers) > 1:
            discovery_status = "ambiguous"
        else:
            discovery_status = "candidate_found"

        # Pastrez separat statusul verificarii HMRC
        verification_statuses = {
            candidate["VerificationStatus"]
            for candidate in company_candidates
        }

        verification_status = (
            next(iter(verification_statuses))
            if len(verification_statuses) == 1
            else "mixed"
        )

        results.append({
            "CompanyNumber": company_number,
            "CompanyName": company_names[company_number],
            "CandidateCount": len(vat_numbers),
            "VATCandidates": "; ".join(vat_numbers),
            "DiscoveryStatus": discovery_status,
            "VerificationStatus": verification_status,
        })

    # Stabilesc coloanele fisierului rezultat
    fieldnames = [
        "CompanyNumber",
        "CompanyName",
        "CandidateCount",
        "VATCandidates",
        "DiscoveryStatus",
        "VerificationStatus",
    ]

    # Creez directorul de iesire
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Salvez rezultatele analizei
    with output_path.open(
        "w", encoding="utf-8-sig", newline=""
    ) as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    # Afisez rezumatul
    print(f"Companii analizate: {len(results)}")

    for result in results:
        print(
            f"{result['CompanyName']} | "
            f"Candidati: {result['CandidateCount']} | "
            f"DiscoveryStatus: {result['DiscoveryStatus']} | "
            f"HMRC: {result['VerificationStatus']}"
        )

    print(f"Fisier creat: {output_path}")

    return results