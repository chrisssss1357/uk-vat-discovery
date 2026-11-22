import csv
from datetime import date
from pathlib import Path


def log_vat_search(
    company_number,
    company_name,
    source_type,
    source_url,
    discovery_status,
    notes="",
    vat_candidate="",
    verification_status="not_checked",
):
    # Identific directorul principal al proiectului
    project_root = Path(__file__).resolve().parent.parent

    # Definesc fisierul in care salvez rezultatele
    log_path = project_root / "data" / "processed" / "vat_search_log.csv"

    # Definesc ordinea coloanelor din jurnal
    fieldnames = [
        "CompanyNumber",
        "CompanyName",
        "SourceType",
        "SourceURL",
        "VATCandidate",
        "DiscoveryStatus",
        "VerificationStatus",
        "HMRCRegisteredName",
        "CheckedDate",
        "Notes",
    ]

    # Verific daca fisierul exista deja si contine date
    file_has_data = log_path.exists() and log_path.stat().st_size > 0

    # Creez directorul daca acesta nu exista
    log_path.parent.mkdir(parents=True, exist_ok=True)


    # Definesc informatiile care identifica un rezultat
    result_key = (
        company_number,
        source_type,
        source_url,
        vat_candidate,
        discovery_status,
        verification_status,
        notes,
    )

    # Verific daca rezultatul exista deja in jurnal
    if file_has_data:
        with log_path.open("r", newline="", encoding="utf-8-sig") as file:
            reader = csv.DictReader(file)

            # Parcurg inregistrarile existente
            for row in reader:
                # Construiesc identificatorul rezultatului existent
                existing_key = (
                    row["CompanyNumber"],
                    row["SourceType"],
                    row["SourceURL"],
                    row["VATCandidate"],
                    row["DiscoveryStatus"],
                    row["VerificationStatus"],
                    row["Notes"],
                )

                # Evit salvarea aceluiasi rezultat
                if existing_key == result_key:
                    print("Rezultatul exista deja in jurnal. Nu adaug duplicat.")
                    return

    # Deschid fisierul pentru adaugarea unui rezultat
    with log_path.open("a", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)

        # Scriu antetul doar daca fisierul este nou sau gol
        if not file_has_data:
            writer.writeheader()

        # Salvez rezultatul cautarii
        writer.writerow(
            {
                "CompanyNumber": company_number,
                "CompanyName": company_name,
                "SourceType": source_type,
                "SourceURL": source_url,
                "VATCandidate": vat_candidate,
                "DiscoveryStatus": discovery_status,
                "VerificationStatus": verification_status,
                "HMRCRegisteredName": "",
                "CheckedDate": date.today().isoformat(),
                "Notes": notes,
            }
        )