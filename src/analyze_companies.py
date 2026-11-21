import csv
import io
import zipfile
from pathlib import Path
from collections import Counter

# Folderul principal al proiectului
project_folder = Path(__file__).resolve().parent.parent

# Calea catre arhiva completa
zip_path = project_folder / "data" / "raw" / "BasicCompanyDataAsOneFile-2026-11-01.zip"

total_companies = 0
active_companies = 0
dormant_companies = 0

# Counter numara de cate ori apare fiecare cod SIC
sic_counts = Counter()

# Deschid arhiva ZIP
with zipfile.ZipFile(zip_path, "r") as archive:

    # Identific fisierul CSV
    csv_file = next(
        name for name in archive.namelist()
        if name.lower().endswith(".csv")
    )

    # Citesc CSV-ul direct din arhiva
    with archive.open(csv_file) as file:
        text_file = io.TextIOWrapper(
            file,
            encoding="utf-8-sig",
            errors="replace",
            newline=""
        )

        reader = csv.DictReader(text_file)

        # Elimin spatiile din numele coloanelor
        reader.fieldnames = [name.strip() for name in reader.fieldnames]

        # Parcurg toate companiile, rand cu rand
        for company in reader:
            total_companies += 1

            status = (company.get("CompanyStatus") or "").strip()
            sic = (company.get("SICCode.SicText_1") or "").strip()

            if status == "Active":
                active_companies += 1

                if sic.startswith("99999"):
                    dormant_companies += 1

                if sic:
                    sic_counts[sic] += 1

print("\nREZULTATE ANALIZA COMPANIES HOUSE")
print("--------------------------------")

print("Total companii:", total_companies)
print("Companii active:", active_companies)
print("Companii active cu SIC 99999:", dormant_companies)

print("\nTop 10 coduri SIC pentru companiile active:")

for sic, count in sic_counts.most_common(10):
    print(sic, ":", count)