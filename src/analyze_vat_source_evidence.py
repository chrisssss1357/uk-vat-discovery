import csv
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlparse


def analyze_vat_source_evidence(input_csv, output_csv):
    # Pregatesc fisierele de intrare si iesire
    input_path = Path(input_csv)
    output_path = Path(output_csv)

    # Citesc candidatii VAT si sursele asociate
    with input_path.open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        reader = csv.DictReader(file)
        candidates = list(reader)

    # Grupez sursele pentru fiecare companie si VAT
    grouped = defaultdict(list)

    for candidate in candidates:
        key = (
            candidate["CompanyNumber"],
            candidate["CompanyName"],
            candidate["VATNumber"],
        )

        grouped[key].append(candidate)

    # Pregatesc rezultatele analizei
    results = []

    for key, records in grouped.items():
        company_number, company_name, vat_number = key

        # Identific domeniile distincte
        domains = sorted({
            urlparse(record["SourceURL"]).netloc.lower()
            for record in records
        })

        # Numar sursele URL distincte
        source_urls = sorted({
            record["SourceURL"]
            for record in records
        })

        # Pastrez verificarea HMRC separata
        verification_statuses = {
            record["VerificationStatus"]
            for record in records
        }

        verification_status = (
            next(iter(verification_statuses))
            if len(verification_statuses) == 1
            else "mixed"
        )

        results.append({
            "CompanyNumber": company_number,
            "CompanyName": company_name,
            "VATNumber": vat_number,
            "SourceCount": len(source_urls),
            "DomainCount": len(domains),
            "Domains": "; ".join(domains),
            "SourceURLs": "; ".join(source_urls),
            "EvidenceStatus": "url_only",
            "VerificationStatus": verification_status,
        })

    # Stabilesc coloanele raportului
    fieldnames = [
        "CompanyNumber",
        "CompanyName",
        "VATNumber",
        "SourceCount",
        "DomainCount",
        "Domains",
        "SourceURLs",
        "EvidenceStatus",
        "VerificationStatus",
    ]

    # Creez directorul de iesire
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Salvez raportul de dovezi
    with output_path.open(
        "w", encoding="utf-8-sig", newline=""
    ) as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    # Afisez rezultatele analizei
    print(f"Candidati analizati: {len(results)}")

    for result in results:
        print(
            f"{result['CompanyName']} | "
            f"{result['VATNumber']} | "
            f"Surse: {result['SourceCount']} | "
            f"Domenii: {result['DomainCount']} | "
            f"EvidenceStatus: {result['EvidenceStatus']}"
        )

    print(f"Fisier creat: {output_path}")

    return results