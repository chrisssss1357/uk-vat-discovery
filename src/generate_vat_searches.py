import csv
from pathlib import Path
from urllib.parse import quote_plus

# Identific folderul principal al proiectului
project_folder = Path(__file__).resolve().parent.parent

# Stabilesc calea catre companiile din testul-pilot
research_path = (
    project_folder
    / "data"
    / "processed"
    / "vat_research_pilot.csv"
)

# Stabilesc calea fisierului cu interogarile generate
output_path = (
    project_folder
    / "data"
    / "processed"
    / "vat_search_queries.csv"
)

# Citesc companiile din testul-pilot
with open(research_path, "r", encoding="utf-8-sig", newline="") as file:
    reader = csv.DictReader(file)
    companies = list(reader)

# Pregatesc lista cu interogarile de cautare
search_rows = []

for company in companies:
    company_number = company["CompanyNumber"]
    company_name = company["CompanyName"]

    # Exclud companiile cu VAT deja verificat
    if company["VerificationStatus"] == "verified":
        continue

    # Construiesc trei interogari pentru fiecare companie
    queries = [
        f'"{company_name}" "VAT"',
        f'"{company_name}" "VAT registration"',
        f'"{company_number}" "VAT"'
    ]

    for query in queries:
        search_rows.append({
            "CompanyNumber": company_number,
            "CompanyName": company_name,
            "SearchQuery": query,
            "SearchURL": (
                "https://www.google.com/search?q="
                + quote_plus(query)
            )
        })

# Definesc coloanele fisierului rezultat
columns = [
    "CompanyNumber",
    "CompanyName",
    "SearchQuery",
    "SearchURL"
]

# Salvez interogarile generate
with open(output_path, "w", encoding="utf-8-sig", newline="") as file:
    writer = csv.DictWriter(file, fieldnames=columns)
    writer.writeheader()
    writer.writerows(search_rows)

print("INTEROGARI VAT GENERATE")
print("----------------------")

for row in search_rows:
    print(row["CompanyName"], "-", row["SearchQuery"])

print("\nTotal interogari:", len(search_rows))
print("Fisier creat:", output_path)