
import csv
import json
from collections import Counter
from pathlib import Path

# Definesc fisierele cercetarii
pending_path = Path("data/processed/brave_pending_queries.csv")
log_path = Path("data/processed/brave_search_log.csv")
attempts_path = Path("data/processed/brave_api_attempts.csv")

def read_csv(path):
    # Citesc fisierul CSV fara a modifica datele
    with path.open("r", encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))

def key(row):
    # Identific fiecare interogare prin companie si text
    return (row["CompanyNumber"].strip(), row["SearchQuery"].strip())

# Citesc datele deja existente
pending = read_csv(pending_path)
logs = read_csv(log_path)
attempts = read_csv(attempts_path)

pending_keys = {key(row) for row in pending}
logged_keys = [key(row) for row in logs]

# Selectez evenimentele de succes pentru lotul analizat
successes = [
    row for row in attempts
    if row["Status"] == "success"
    and key(row) in pending_keys
]

# Verific fiecare raspuns JSON asociat unui succes
valid_json = 0
missing_json = 0
invalid_json = 0
result_count_mismatches = 0

for row in successes:
    path = Path(row["ResponseFile"])

    if not path.is_file():
        missing_json += 1
        continue

    try:
        with path.open("r", encoding="utf-8") as file:
            data = json.load(file)

        results = data.get("web", {}).get("results", [])

        if not isinstance(results, list):
            invalid_json += 1
            continue

        valid_json += 1

        if len(results) != int(row["ResultCount"]):
            result_count_mismatches += 1

    except (OSError, ValueError, TypeError, AttributeError):
        invalid_json += 1

# Verific acoperirea si eventualele duplicate
missing_from_log = pending_keys - set(logged_keys)
duplicate_log_keys = sum(
    count - 1
    for count in Counter(logged_keys).values()
    if count > 1
)

success_counts = Counter(key(row) for row in successes)

duplicate_successes = sum(
    count - 1
    for count in success_counts.values()
    if count > 1
)

all_valid = (
    len(pending) == 895
    and len(successes) == 895
    and valid_json == 895
    and missing_json == 0
    and invalid_json == 0
    and result_count_mismatches == 0
    and not missing_from_log
    and duplicate_log_keys == 0
    and duplicate_successes == 0
)

print("\nVERIFICARE FINALA BRAVE API")
print("Interogari planificate:", len(pending))
print("Evenimente success:", len(successes))
print("Raspunsuri JSON valide:", valid_json)
print("Raspunsuri JSON lipsa:", missing_json)
print("Raspunsuri JSON invalide:", invalid_json)
print("Diferente ResultCount:", result_count_mismatches)
print("Interogari lipsa din jurnal:", len(missing_from_log))
print("Duplicate in jurnal:", duplicate_log_keys)
print("Succese duplicate:", duplicate_successes)

print("\nVALIDARE:", "PASS" if all_valid else "FAIL")

if not all_valid:
    raise SystemExit(1)