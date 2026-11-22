import csv
from pathlib import Path

from validation.uk_vat_checksum import validate_uk_vat_checksum


def validate_brave_vat_candidates(input_csv, output_csv):
    # Pregatesc fisierele de intrare si iesire
    input_path = Path(input_csv)
    output_path = Path(output_csv)

    # Verific existenta fisierului de intrare
    if not input_path.exists():
        raise FileNotFoundError(f"Fisierul nu exista: {input_path}")

    # Citesc candidatii VAT identificati prin Brave
    with input_path.open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        reader = csv.DictReader(file)

        # Verific existenta coloanelor necesare
        required = {
            "CompanyNumber",
            "CompanyName",
            "VATNumber",
            "SourceURL",
            "DiscoveryMethod",
            "VerificationStatus",
        }

        if not required.issubset(reader.fieldnames or []):
            raise ValueError("Lipsesc coloane necesare din CSV.")

        candidates = list(reader)

    # Pregatesc rezultatele validarii locale
    validated_candidates = []

    for candidate in candidates:
        vat_number = candidate["VATNumber"].strip().upper()

        # Verific cifra de control folosind validatorul existent
        checksum_result = validate_uk_vat_checksum(vat_number)

        # Pastrez rezultatul returnat de validator
        validated_candidate = candidate.copy()
        validated_candidate["VATNumber"] = vat_number
        validated_candidate["ChecksumResult"] = str(checksum_result)

        # Pastrez separat statusul verificarii HMRC
        validated_candidates.append(validated_candidate)

    # Stabilesc structura fisierului rezultat
    fieldnames = [
        "CompanyNumber",
        "CompanyName",
        "VATNumber",
        "SourceURL",
        "DiscoveryMethod",
        "ChecksumResult",
        "VerificationStatus",
    ]

    # Creez directorul de iesire
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Salvez rezultatele intr-un CSV separat
    with output_path.open(
        "w", encoding="utf-8-sig", newline=""
    ) as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(validated_candidates)

    # Afisez rezultatele obtinute
    print(f"Candidati analizati: {len(validated_candidates)}")

    for candidate in validated_candidates:
        print(
            f"{candidate['CompanyName']} | "
            f"{candidate['VATNumber']} | "
            f"Checksum: {candidate['ChecksumResult']} | "
            f"HMRC: {candidate['VerificationStatus']}"
        )

    print(f"Fisier creat: {output_path}")

    return validated_candidates