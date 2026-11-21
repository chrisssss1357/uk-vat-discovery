import csv
import io
import math
import random
import zipfile
from collections import Counter
from pathlib import Path

# Configurarea esantionului
SAMPLE_SIZE = 300
RANDOM_SEED = 10

project_folder = Path(__file__).resolve().parent.parent

zip_path = (
    project_folder
    / "data"
    / "raw"
    / "BasicCompanyDataAsOneFile-2026-11-01.zip"
)

output_path = (
    project_folder
    / "data"
    / "processed"
    / "sample_300_companies.csv"
)

# Intervalele codurilor SIC UK 2007
SIC_SECTIONS = [
    (1, 3, "A"),
    (5, 9, "B"),
    (10, 33, "C"),
    (35, 35, "D"),
    (36, 39, "E"),
    (41, 43, "F"),
    (45, 47, "G"),
    (49, 53, "H"),
    (55, 56, "I"),
    (58, 63, "J"),
    (64, 66, "K"),
    (68, 68, "L"),
    (69, 75, "M"),
    (77, 82, "N"),
    (84, 84, "O"),
    (85, 85, "P"),
    (86, 88, "Q"),
    (90, 93, "R"),
    (94, 96, "S"),
    (97, 98, "T"),
    (99, 99, "U"),
]


def get_sic_section(sic_text):
    """Identifica sectiunea economica dupa primul cod SIC."""

    sic_text = (sic_text or "").strip()

    if sic_text == "None Supplied" or not sic_text:
        return "Unknown"

    sic_code = sic_text.split(" - ")[0].strip()

    if len(sic_code) != 5 or not sic_code.isdigit():
        return "Unknown"

    division = int(sic_code[:2])

    for start, end, section in SIC_SECTIONS:
        if start <= division <= end:
            return section

    return "Unknown"


def read_companies():
    """Citeste companiile una cate una din arhiva ZIP."""

    with zipfile.ZipFile(zip_path, "r") as archive:
        csv_file = next(
            name for name in archive.namelist()
            if name.lower().endswith(".csv")
        )

        with archive.open(csv_file) as file:
            text_file = io.TextIOWrapper(
                file,
                encoding="utf-8-sig",
                errors="replace",
                newline=""
            )

            reader = csv.DictReader(text_file)
            reader.fieldnames = [
                name.strip() for name in reader.fieldnames
            ]

            for company in reader:
                status = (company.get("CompanyStatus") or "").strip()
                sic = (company.get("SICCode.SicText_1") or "").strip()

                if status != "Active":
                    continue

                if sic.startswith("99999"):
                    continue

                company["SICSection"] = get_sic_section(sic)

                yield company


# Numar companiile din fiecare categorie
section_counts = Counter()

for company in read_companies():
    section_counts[company["SICSection"]] += 1

total_eligible = sum(section_counts.values())

if total_eligible < SAMPLE_SIZE:
    raise ValueError("Nu exista suficiente companii eligibile.")

print("Total companii eligibile:", total_eligible)

# Calculez locurile proportionale
exact_allocations = {
    section: SAMPLE_SIZE * count / total_eligible
    for section, count in section_counts.items()
}

allocations = {
    section: math.floor(exact)
    for section, exact in exact_allocations.items()
}

remaining = SAMPLE_SIZE - sum(allocations.values())

# Distribui locurile ramase
sections_by_remainder = sorted(
    exact_allocations,
    key=lambda section: (
        -(exact_allocations[section] - allocations[section]),
        section
    )
)

for section in sections_by_remainder[:remaining]:
    allocations[section] += 1

print("\nDistributia esantionului:")

for section in sorted(allocations):
    print(
        section,
        "- populatie:", section_counts[section],
        "- selectate:", allocations[section]
    )

# Selectez aleatoriu in fiecare categorie
random_generator = random.Random(RANDOM_SEED)

samples = {
    section: []
    for section in allocations
}

seen = Counter()

for company in read_companies():
    section = company["SICSection"]
    seen[section] += 1

    target = allocations[section]

    if target == 0:
        continue

    selected = samples[section]

    if len(selected) < target:
        selected.append(company)
    else:
        # Selectie aleatorie fara incarcarea intregii populatii in memorie
        position = random_generator.randrange(seen[section])

        if position < target:
            selected[position] = company

# Combin rezultatele
final_sample = []

for section in sorted(samples):
    final_sample.extend(samples[section])

if len(final_sample) != SAMPLE_SIZE:
    raise ValueError("Esantionul nu contine exact 300 de companii.")

# Salvez fisierul CSV
output_path.parent.mkdir(parents=True, exist_ok=True)

columns = [
    "CompanyNumber",
    "CompanyName",
    "CompanyStatus",
    "SICCode.SicText_1",
    "SICSection",
    "IncorporationDate",
    "RegAddress.PostTown",
    "RegAddress.Country",
]

with open(output_path, "w", newline="", encoding="utf-8-sig") as file:
    writer = csv.DictWriter(
        file,
        fieldnames=columns,
        extrasaction="ignore"
    )

    writer.writeheader()
    writer.writerows(final_sample)

print("\nEsantion creat cu succes!")
print("Numar companii:", len(final_sample))
print("Fisier salvat:", output_path)