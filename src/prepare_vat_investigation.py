import csv
from pathlib import Path


def prepare_vat_investigation(input_csv, output_csv, company_number):
    # Pregatesc fisierele de intrare si iesire
    input_path = Path(input_csv)
    output_path = Path(output_csv)

    # Verific existenta fisierului sursa
    if not input_path.exists():
        raise FileNotFoundError(f"Fisierul nu exista: {input_path}")

    # Citesc dovezile VAT identificate anterior
    with input_path.open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        reader = csv.DictReader(file)

        # Verific structura datelor
        required = {
            "CompanyNumber",
            "CompanyName",
            "VATNumber",
            "SourceURLs",
            "EvidenceStatus",
            "VerificationStatus",
        }

        if not required.issubset(reader.fieldnames or []):
            raise ValueError("Lipsesc coloane necesare din CSV.")

        rows = list(reader)

    # Selectez compania investigata
    selected_rows = [
        row for row in rows
        if row["CompanyNumber"].strip() == company_number
    ]

    if not selected_rows:
        print("Nu am identificat candidati pentru aceasta companie.")
        return []

    # Pregatesc investigatiile individuale
    investigations = []

    for row in selected_rows:
        # Separ URL-urile sursa existente
        source_urls = [
            url.strip()
            for url in row["SourceURLs"].split("; ")
            if url.strip()
        ]

        for source_url in source_urls:
            investigations.append({
                "CompanyNumber": row["CompanyNumber"],
                "CompanyName": row["CompanyName"],
                "VATNumber": row["VATNumber"],
                "SourceURL": source_url,
                "EvidenceStatus": row["EvidenceStatus"],
                "VerificationStatus": row["VerificationStatus"],
                "InvestigationStatus": "pending",
                "OwnershipEvidence": "",
                "Notes": "",
            })

    # Stabilesc coloanele fisierului rezultat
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

    # Salvez lista de investigatie
    with output_path.open(
        "w", encoding="utf-8-sig", newline=""
    ) as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(investigations)

    # Afisez rezultatele
    print(f"Companie investigata: {selected_rows[0]['CompanyName']}")
    print(f"Candidati VAT: {len(selected_rows)}")
    print(f"Surse de investigat: {len(investigations)}")

    for investigation in investigations:
        print(
            f"{investigation['VATNumber']} | "
            f"{investigation['InvestigationStatus']} | "
            f"{investigation['SourceURL']}"
        )

    print(f"Fisier creat: {output_path}")

    return investigations