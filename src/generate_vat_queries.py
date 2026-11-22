import csv
from pathlib import Path
from build_vat_search_queries import build_vat_search_queries


def generate_vat_queries(input_csv, output_csv):
    # Deschid fisierul cu companiile
    with Path(input_csv).open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        # Verific existenta coloanelor necesare
        required = {"CompanyNumber", "CompanyName"}
        if not required.issubset(reader.fieldnames or []):
            raise ValueError("Lipsesc coloanele CompanyNumber sau CompanyName.")

        companies = list(reader)

    # Pregatesc interogarile pentru fiecare companie
    results = []

    for company in companies:
        company_number = company["CompanyNumber"].strip()
        company_name = company["CompanyName"].strip()

        if not company_name:
            continue

        queries = build_vat_search_queries(company_name)

        for query in queries:
            results.append({
                "CompanyNumber": company_number,
                "CompanyName": company_name,
                "SearchQuery": query,
            })

    # Creez directorul de iesire daca nu exista
    output_path = Path(output_csv)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Salvez interogarile intr-un fisier CSV
    with output_path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=["CompanyNumber", "CompanyName", "SearchQuery"]
        )
        writer.writeheader()
        writer.writerows(results)

    print(f"Companii procesate: {len(companies)}")
    print(f"Interogari generate: {len(results)}")
    print(f"Fisier creat: {output_path}")