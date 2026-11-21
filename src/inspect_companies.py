import csv
import io
import zipfile
from pathlib import Path

# Folderul principal al proiectului
project_folder = Path(__file__).resolve().parent.parent

# Calea catre arhiva completa Companies House
zip_path = project_folder / "data" / "raw" / "BasicCompanyDataAsOneFile-2026-11-01.zip"

# Verific daca arhiva exista
if not zip_path.exists():
    print("Eroare: arhiva nu a fost gasita.")
    print("Calea cautata:", zip_path)
    raise SystemExit(1)

# Deschid arhiva ZIP
with zipfile.ZipFile(zip_path, "r") as archive:

    # Caut fisierul CSV din interior
    files = archive.namelist()
    print("Fisiere din arhiva:", files)

    csv_files = [name for name in files if name.lower().endswith(".csv")]

    if not csv_files:
        print("Eroare: nu exista niciun fisier CSV in arhiva.")
        raise SystemExit(1)

    csv_file = csv_files[0]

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

        print("\nPrimele 5 companii din arhiva completa:")

        for index, company in enumerate(reader):
            if index >= 5:
                break

            print("--------------------")
            print("Nume:", company.get("CompanyName"))
            print("Numar:", company.get("CompanyNumber"))
            print("Status:", company.get("CompanyStatus"))
            print("SIC:", company.get("SICCode.SicText_1"))