import csv
import re
from pathlib import Path
from urllib.parse import unquote, urlparse


def extract_vat_from_brave_urls(input_csv, output_csv):
    # Pregatesc fisierele de intrare si iesire
    input_path = Path(input_csv)
    output_path = Path(output_csv)

    if not input_path.exists():
        raise FileNotFoundError(f"Fisierul nu exista: {input_path}")

    # Citesc rezultatele Brave salvate anterior
    with input_path.open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        reader = csv.DictReader(file)
        rows = list(reader)

    # Pregatesc lista candidatilor VAT
    candidates = []
    seen = set()

    # Caut numere VAT britanice cu prefix GB
    vat_pattern = re.compile(r"(?<![A-Za-z0-9])GB[0-9]{9}(?![0-9])", re.IGNORECASE)

    for row in rows:
        company_number = row["CompanyNumber"]
        company_name = row["CompanyName"]
        source_url = row["SourceURL"]

        # Decodez caracterele speciale din URL
        decoded_url = unquote(source_url)

        # Extrag doar calea si parametrii URL-ului
        parsed_url = urlparse(decoded_url)
        searchable_text = parsed_url.path + "?" + parsed_url.query

        # Identific toate codurile VAT candidate
        matches = vat_pattern.findall(searchable_text)

        for match in matches:
            vat_number = match.upper()

            # Evit duplicarea aceluiasi candidat din aceeasi sursa
            key = (company_number, vat_number, source_url)

            if key in seen:
                continue

            seen.add(key)

            candidates.append({
                "CompanyNumber": company_number,
                "CompanyName": company_name,
                "VATNumber": vat_number,
                "SourceURL": source_url,
                "DiscoveryMethod": "brave_url",
                "VerificationStatus": "not_checked",
            })

    # Stabilesc coloanele CSV-ului rezultat
    fieldnames = [
        "CompanyNumber",
        "CompanyName",
        "VATNumber",
        "SourceURL",
        "DiscoveryMethod",
        "VerificationStatus",
    ]

    # Creez directorul de iesire daca este necesar
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Salvez candidatii identificati
    with output_path.open(
        "w", encoding="utf-8-sig", newline=""
    ) as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(candidates)

    # Afisez rezultatele analizei
    print(f"URL-uri analizate: {len(rows)}")
    print(f"Candidati VAT identificati: {len(candidates)}")
    print(f"Fisier creat: {output_path}")

    for candidate in candidates:
        print(
            f"{candidate['CompanyName']} | "
            f"{candidate['VATNumber']} | "
            f"{candidate['VerificationStatus']}"
        )

    return candidates