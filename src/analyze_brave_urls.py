import csv
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlparse


def analyze_brave_urls(input_csv):
    # Verific existenta fisierului CSV
    input_path = Path(input_csv)

    if not input_path.exists():
        raise FileNotFoundError(f"Fisierul nu exista: {input_path}")

    # Citesc URL-urile descoperite
    with input_path.open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        reader = csv.DictReader(file)
        results = list(reader)

    # Grupez URL-urile dupa companie
    companies = defaultdict(list)

    for result in results:
        company_number = result["CompanyNumber"]
        company_name = result["CompanyName"]
        source_url = result["SourceURL"]

        # Extrag domeniul din URL
        domain = urlparse(source_url).netloc.lower()

        companies[(company_number, company_name)].append({
            "Domain": domain,
            "SourceURL": source_url,
        })

    # Afisez rezultatele pentru fiecare companie
    print(f"Total URL-uri analizate: {len(results)}")
    print(f"Companii cu URL-uri: {len(companies)}")

    for (company_number, company_name), urls in companies.items():
        print(f"\nCompanie: {company_name}")
        print(f"CompanyNumber: {company_number}")
        print(f"URL-uri: {len(urls)}")

        for index, item in enumerate(urls, start=1):
            print(f"  {index}. Domeniu: {item['Domain']}")
            print(f"     URL: {item['SourceURL']}")