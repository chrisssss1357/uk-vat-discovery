import csv
from datetime import datetime, timezone
from pathlib import Path


def record_manual_vat_evidence(output_csv):
    # Pregatesc fisierul de iesire
    output_path = Path(output_csv)

    # Inregistrez dovada identificata manual
    evidence = {
        "CompanyNumber": "01856573",
        "CompanyName": "MASTERS PHARMACEUTICALS LIMITED",
        "VATNumber": "GB424154087",
        "SourceURL": (
            "https://companycheck.co.uk/company/"
            "01856573/MASTERS-PHARMACEUTICALS-LIMITED"
        ),
        "EvidenceType": "manual_browser_review",
        "EvidenceStatus": "company_vat_explicit_match",
        "OwnershipAssessment": "strong_candidate",
        "VerificationStatus": "not_checked",
        "ReviewedAtUTC": datetime.now(timezone.utc).isoformat(),
        "Notes": (
            "Company Check displays VAT GB424154087 "
            "alongside company name and Companies House "
            "number 01856573. Alternative GB812897112 "
            "was not found on the reviewed page. "
            "HMRC verification not performed in this step."
        ),
    }

    # Stabilesc coloanele raportului
    fieldnames = list(evidence.keys())

    # Creez directorul de iesire
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Salvez dovada intr-un fisier CSV
    with output_path.open(
        "w", encoding="utf-8-sig", newline=""
    ) as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerow(evidence)

    # Afisez rezumatul
    print("Companie:", evidence["CompanyName"])
    print("VAT candidat:", evidence["VATNumber"])
    print("EvidenceStatus:", evidence["EvidenceStatus"])
    print("OwnershipAssessment:", evidence["OwnershipAssessment"])
    print("HMRC:", evidence["VerificationStatus"])
    print("Fisier creat:", output_path)

    return evidence