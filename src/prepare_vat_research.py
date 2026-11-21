import csv
from pathlib import Path

# Stabilesc numarul de companii pentru testul-pilot
PILOT_SIZE = 10

# Identific folderul principal al proiectului
project_folder = Path(__file__).resolve().parent.parent

# Stabilesc calea catre esantionul validat
sample_path = (
    project_folder
    / "data"
    / "processed"
    / "sample_300_companies.csv"
)

# Stabilesc calea fisierului pentru cercetare
output_path = (
    project_folder
    / "data"
    / "processed"
    / "vat_research_pilot.csv"
)

# Citesc esantionul de companii
with open(sample_path, "r", encoding="utf-8-sig", newline="") as file:
    reader = csv.DictReader(file)
    companies = list(reader)

# Selectez primele 10 companii pentru testul-pilot
pilot_companies = companies[:PILOT_SIZE]

# Pregatesc lista in care salvez cercetarea
research_rows = []

for company in pilot_companies:
    research_rows.append({
        "CompanyNumber": company["CompanyNumber"],
        "CompanyName": company["CompanyName"],
        "SICSection": company["SICSection"],
        "VATNumber": "",
        "SourceURL": "",
        "DiscoveryStatus": "not_searched",
        "VerificationStatus": "not_checked",
        "Notes": ""
    })

# Definesc coloanele fisierului rezultat
columns = [
    "CompanyNumber",
    "CompanyName",
    "SICSection",
    "VATNumber",
    "SourceURL",
    "DiscoveryStatus",
    "VerificationStatus",
    "Notes"
]

# Salvez fisierul CSV pentru cercetare
with open(output_path, "w", encoding="utf-8-sig", newline="") as file:
    writer = csv.DictWriter(file, fieldnames=columns)
    writer.writeheader()
    writer.writerows(research_rows)

# Afisez companiile selectate
print("COMPANII SELECTATE PENTRU TESTUL-PILOT")
print("------------------------------------")

for company in pilot_companies:
    print(
        company["CompanyNumber"],
        "-",
        company["CompanyName"]
    )

print("\nTotal companii:", len(pilot_companies))
print("Fisier creat:", output_path)