import csv
from pathlib import Path
from urllib.error import HTTPError, URLError

from fetch_webpage import fetch_webpage
from html_to_text import html_to_text
from extract_vat_evidence import extract_vat_evidence


def investigate_vat_pages(input_csv, output_csv):
    # Pregatesc fisierele de intrare si iesire
    input_path = Path(input_csv)
    output_path = Path(output_csv)

    # Verific existenta fisierului de intrare
    if not input_path.exists():
        raise FileNotFoundError(f"Fisierul nu exista: {input_path}")

    # Citesc lista surselor de investigat
    with input_path.open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        reader = csv.DictReader(file)
        investigations = list(reader)

    # Pregatesc rezultatele investigatiei
    results = []

    for investigation in investigations:
        company_name = investigation["CompanyName"]
        vat_number = investigation["VATNumber"]
        source_url = investigation["SourceURL"]

        print(f"\nCompanie: {company_name}")
        print(f"VAT investigat: {vat_number}")
        print(f"Sursa: {source_url}")

        result = investigation.copy()

        try:
            # Descarc pagina folosind modulul existent
            html = fetch_webpage(source_url)

            # Transform continutul HTML in text
            text = html_to_text(html)

            # Extrag dovezile VAT din continut
            evidence = extract_vat_evidence(
                text,
                source_url,
                company_name,
            )

            # Selectez doar dovezile candidatului investigat
            matching_evidence = [
                item for item in evidence
                if item["VATCandidate"] == vat_number
            ]

            if matching_evidence:
                # Pastrez dovezile gasite in pagina
                result["InvestigationStatus"] = "evidence_found"
                result["EvidenceStatus"] = "page_content"
                result["OwnershipEvidence"] = " | ".join(
                    item["OwnershipRisk"]
                    for item in matching_evidence
                )
                result["Notes"] = "VAT identified in page content"

                print("VAT identificat in continutul paginii.")
                print(f"Aparitii: {len(matching_evidence)}")

                for item in matching_evidence:
                    print(f"OwnershipRisk: {item['OwnershipRisk']}")
                    print(f"Context: {item['Context']}")

            else:
                # Marchez lipsa candidatului din continutul analizat
                result["InvestigationStatus"] = "no_evidence"
                result["Notes"] = "VAT not identified in page content"

                print("VAT-ul investigat nu apare in continut.")

        except (HTTPError, URLError, TimeoutError, OSError, ValueError) as error:
            # Pastrez erorile fara sa inventez dovezi
            result["InvestigationStatus"] = "fetch_error"
            result["Notes"] = f"{type(error).__name__}: {error}"

            print(f"Eroare: {type(error).__name__}: {error}")

        # Pastrez rezultatul investigatiei
        results.append(result)

    # Stabilesc coloanele raportului
    fieldnames = [
        "CompanyNumber",
        "CompanyName",
        "VATNumber",
        "SourceURL",
        "EvidenceStatus",
        "VerificationStatus",
        "InvestigationStatus",
        "OwnershipEvidence",
        "Notes",
    ]

    # Creez directorul de iesire
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Salvez rezultatele investigatiei
    with output_path.open(
        "w", encoding="utf-8-sig", newline=""
    ) as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    print(f"\nSurse investigate: {len(results)}")
    print(f"Fisier creat: {output_path}")

    return results