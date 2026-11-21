import csv
from collections import Counter
from pathlib import Path

project_folder = Path(__file__).resolve().parent.parent

sample_path = (
    project_folder
    / "data"
    / "processed"
    / "sample_300_companies.csv"
)

with open(sample_path, "r", encoding="utf-8-sig", newline="") as file:
    reader = csv.DictReader(file)
    companies = list(reader)

print("Total companii:", len(companies))

# Verifica daca exista numere de inregistrare duplicate
company_numbers = [
    company["CompanyNumber"]
    for company in companies
]

duplicates = len(company_numbers) - len(set(company_numbers))
print("Numere de inregistrare duplicate:", duplicates)

# Verifica statusul companiilor
inactive = [
    company for company in companies
    if company["CompanyStatus"] != "Active"
]
print("Companii care nu sunt Active:", len(inactive))

# Verifica daca exista companii cu SIC: 99999
dormant = [
    company for company in companies
    if company["SICCode.SicText_1"].split(" - ")[0].strip() == "99999"
]
print("Companii cu SIC principal 99999:", len(dormant))

# Verifica numerele de inregistrare lipsa
missing_numbers = [
    company for company in companies
    if not company["CompanyNumber"].strip()
]
print("Numere de inregistrare lipsa:", len(missing_numbers))

# Verifica distributia pe sectiuni SIC
sections = Counter(
    company["SICSection"]
    for company in companies
)

print("\nDistributia pe sectiuni SIC:")

for section, count in sorted(sections.items()):
    print(section, ":", count)

# Verifica rezultatul final
if (
    len(companies) == 300
    and duplicates == 0
    and len(inactive) == 0
    and len(dormant) == 0
    and len(missing_numbers) == 0
):
    print("\nVALIDARE REUSITA!")
else:
    print("\nATENTIE: au fost identificate probleme!")