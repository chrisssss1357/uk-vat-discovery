import csv
from pathlib import Path

# Identific folderul principal al proiectului
project_folder = Path(__file__).resolve().parent.parent

# Stabilesc calea fisierului de cercetare
research_path = (
    project_folder
    / "data"
    / "processed"
    / "vat_research_pilot.csv"
)

# Stabilesc calea jurnalului de cautare
log_path = (
    project_folder
    / "data"
    / "processed"
    / "vat_search_log.csv"
)

# Definesc structura jurnalului
columns = [
    "CompanyNumber",
    "CompanyName",
    "SourceType",
    "SourceURL",
    "VATCandidate",
    "DiscoveryStatus",
    "VerificationStatus",
    "HMRCRegisteredName",
    "CheckedDate",
    "Notes"
]

# Verific daca jurnalul exista deja
if log_path.exists():
    print("Jurnalul exista deja. Nu il suprascriu.")
    raise SystemExit(0)

# Citesc datele cercetarii initiale
with open(research_path, "r", encoding="utf-8-sig", newline="") as file:
    reader = csv.DictReader(file)
    companies = list(reader)

# Pregatesc rezultatele confirmate manual
verified_results = {
    "01856573": {
        "VATCandidate": "GB424154087",
        "HMRCRegisteredName": "MASTERS PHARMACEUTICALS LIMITED",
        "CheckedDate": "2026-11-20"
    },
    "03171834": {
        "VATCandidate": "GB638305733",
        "HMRCRegisteredName": "GENTEEL ASSOCIATES LTD",
        "CheckedDate": "2026-11-20"
    },
    "02978741": {
        "VATCandidate": "GB638026737",
        "HMRCRegisteredName": "BEST WINDINGS LIMITED",
        "CheckedDate": "2026-11-20"
    }
}

# Pregatesc randurile jurnalului
log_rows = []

for company in companies:
    company_number = company["CompanyNumber"]

    if company_number not in verified_results:
        continue

    result = verified_results[company_number]

    log_rows.append({
        "CompanyNumber": company_number,
        "CompanyName": company["CompanyName"],
        "SourceType": "company_directory",
        "SourceURL": company.get("SourceURL", ""),
        "VATCandidate": result["VATCandidate"],
        "DiscoveryStatus": "candidate_found",
        "VerificationStatus": "verified",
        "HMRCRegisteredName": result["HMRCRegisteredName"],
        "CheckedDate": result["CheckedDate"],
        "Notes": (
            "HMRC result provided manually; "
            "source URL and address evidence require review"
        )
    })

# Salvez jurnalul initial
with open(log_path, "w", encoding="utf-8-sig", newline="") as file:
    writer = csv.DictWriter(file, fieldnames=columns)
    writer.writeheader()
    writer.writerows(log_rows)

print("Jurnal creat:", log_path)
print("Rezultate introduse:", len(log_rows))