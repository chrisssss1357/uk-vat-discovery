import csv
import re
from collections import Counter
from pathlib import Path

# Identific folderul principal al proiectului
project_folder = Path(__file__).resolve().parent.parent

# Stabilesc caile fisierelor de cercetare
research_path = project_folder / "data" / "processed" / "vat_research_pilot.csv"
log_path = project_folder / "data" / "processed" / "vat_search_log.csv"

# Citesc rezultatele testului-pilot
with open(research_path, "r", encoding="utf-8-sig", newline="") as file:
    research_rows = list(csv.DictReader(file))

# Citesc jurnalul surselor consultate
with open(log_path, "r", encoding="utf-8-sig", newline="") as file:
    log_rows = list(csv.DictReader(file))

# Numar companiile in functie de status
status_counts = Counter(
    row["VerificationStatus"].strip()
    for row in research_rows
)

discovery_counts = Counter(
    row["DiscoveryStatus"].strip()
    for row in research_rows
)

# Pregatesc lista problemelor identificate
issues = []

# Verific daca fiecare companie apare o singura data
company_numbers = [
    row["CompanyNumber"].strip()
    for row in research_rows
]

if len(company_numbers) != len(set(company_numbers)):
    issues.append("Exista CompanyNumber duplicate in pilot.")

# Identific toate companiile documentate in jurnal
logged_company_numbers = {
    row["CompanyNumber"].strip()
    for row in log_rows
}

# Verific daca fiecare companie din pilot apare in jurnal
for row in research_rows:
    company_number = row["CompanyNumber"].strip()
    company_name = row["CompanyName"].strip()

    if company_number not in logged_company_numbers:
        issues.append(
            f"{company_number}: lipsesc inregistrarile din jurnal pentru {company_name}"
        )

# Verific daca jurnalul contine companii care nu apartin pilotului
pilot_company_numbers = set(company_numbers)

for company_number in logged_company_numbers:
    if company_number not in pilot_company_numbers:
        issues.append(
            f"{company_number}: companie prezenta in jurnal, dar absenta din pilot"
        )

# Verific fiecare rezultat din pilot
for row in research_rows:
    company_number = row["CompanyNumber"].strip()
    company_name = row["CompanyName"].strip()
    vat_number = row["VATNumber"].strip().upper()
    source_url = row["SourceURL"].strip()
    discovery_status = row["DiscoveryStatus"].strip()
    verification_status = row["VerificationStatus"].strip()

    # Verific daca un rezultat confirmat are datele necesare
    if verification_status == "verified":
        if not re.fullmatch(r"GB[0-9]{9}", vat_number):
            issues.append(
                f"{company_number}: VAT invalid ca format pentru {company_name}"
            )

        if not source_url:
            issues.append(
                f"{company_number}: lipseste SourceURL pentru VAT verificat"
            )

        if discovery_status != "candidate_found":
            issues.append(
                f"{company_number}: verified fara candidate_found"
            )

        # Caut dovezile corespunzatoare in jurnal
        matching_logs = [
            log for log in log_rows
            if log["CompanyNumber"].strip() == company_number
            and log["VATCandidate"].strip().upper() == vat_number
            and log["VerificationStatus"].strip() == "verified"
        ]

        if not matching_logs:
            issues.append(
                f"{company_number}: lipseste dovada verified din jurnal"
            )

    # Verific daca o companie fara rezultat are VAT completat
    if discovery_status == "not_found" and vat_number:
        issues.append(
            f"{company_number}: not_found dar VATNumber este completat"
        )

    # Verific daca un rezultat nedescoperit este marcat verified
    if discovery_status == "not_found" and verification_status == "verified":
        issues.append(
            f"{company_number}: statusuri contradictorii"
        )

# Calculez rezultatele pilotului
total_companies = len(research_rows)
verified_count = status_counts["verified"]
not_found_count = discovery_counts["not_found"]

discovery_rate = (
    verified_count / total_companies * 100
    if total_companies else 0
)

# Afisez raportul
print("\nVAT PILOT ANALYSIS")
print("------------------")
print("Total companies:", total_companies)
print("Verified VAT:", verified_count)
print("Not found:", not_found_count)
print(f"Confirmed discovery rate: {discovery_rate:.2f}%")
print("Search log entries:", len(log_rows))

print("\nDATA QUALITY CHECK")
print("------------------")

if issues:
    for issue in issues:
        print("WARNING:", issue)
else:
    print("VALIDATION PASSED: No issues detected.")