import csv
from pathlib import Path


def build_full_vat_research_report(
    sample_csv,
    company_report_csv,
    search_log_csv,
    output_csv,
):
    # Pregatesc fisierele utilizate
    sample_path = Path(sample_csv)
    report_path = Path(company_report_csv)
    log_path = Path(search_log_csv)
    output_path = Path(output_csv)

    # Citesc esantionul complet
    with sample_path.open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        sample = list(csv.DictReader(file))

    # Citesc raportul VAT la nivel de companie
    with report_path.open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        company_report = list(csv.DictReader(file))

    # Citesc istoricul cautarilor Brave
    with log_path.open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        search_log = list(csv.DictReader(file))

    # Indexez rezultatele VAT dupa numarul companiei
    vat_index = {
        row["CompanyNumber"]: row
        for row in company_report
    }

    # Identific companiile pentru care am efectuat cautari
    searched_companies = {
        row["CompanyNumber"]
        for row in search_log
    }

    # Pregatesc raportul complet
    results = []

    for company in sample:
        company_number = company["CompanyNumber"]
        vat_data = vat_index.get(company_number)

        # Verific daca firma a fost cercetata
        was_searched = company_number in searched_companies

        if vat_data:
            # Pastrez candidatii VAT identificati
            candidate_count = int(vat_data["CandidateCount"])

            discovery_status = (
                "ambiguous"
                if candidate_count > 1
                else "candidate_found"
            )

            preferred_vat = vat_data["PreferredVAT"]
            alternative_vats = vat_data["AlternativeVATs"]
            selection_status = vat_data["SelectionStatus"]
            review_status = vat_data["ReviewStatus"]
            verification_statuses = vat_data["VerificationStatuses"]

        else:
            # Diferentiez lipsa rezultatelor de lipsa cercetarii
            discovery_status = (
                "not_found"
                if was_searched
                else "not_searched"
            )

            candidate_count = 0
            preferred_vat = ""
            alternative_vats = ""
            selection_status = ""
            review_status = (
                "additional_research_required"
                if was_searched
                else "search_required"
            )
            verification_statuses = "not_checked"

        # Construiesc inregistrarea finala
        results.append({
            "CompanyNumber": company_number,
            "CompanyName": company["CompanyName"],
            "CompanyStatus": company["CompanyStatus"],
            "SICSection": company["SICSection"],
            "SearchPerformed": str(was_searched),
            "DiscoveryStatus": discovery_status,
            "CandidateCount": candidate_count,
            "PreferredVAT": preferred_vat,
            "AlternativeVATs": alternative_vats,
            "SelectionStatus": selection_status,
            "VerificationStatuses": verification_statuses,
            "ReviewStatus": review_status,
        })

    # Stabilesc coloanele raportului
    fieldnames = [
        "CompanyNumber",
        "CompanyName",
        "CompanyStatus",
        "SICSection",
        "SearchPerformed",
        "DiscoveryStatus",
        "CandidateCount",
        "PreferredVAT",
        "AlternativeVATs",
        "SelectionStatus",
        "VerificationStatuses",
        "ReviewStatus",
    ]

    # Creez directorul de iesire
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Salvez raportul complet
    with output_path.open(
        "w", encoding="utf-8-sig", newline=""
    ) as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    # Calculez distributia statusurilor
    status_counts = {}

    for result in results:
        status = result["DiscoveryStatus"]
        status_counts[status] = status_counts.get(status, 0) + 1

    # Afisez rezumatul
    print(f"Companii in esantion: {len(sample)}")
    print(f"Companii in raport: {len(results)}")
    print(f"Companii cu cautari Brave: {len(searched_companies)}")

    for status, count in sorted(status_counts.items()):
        print(f"{status}: {count}")

    print(f"Fisier creat: {output_path}")

    return results