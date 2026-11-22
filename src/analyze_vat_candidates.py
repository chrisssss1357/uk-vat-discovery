from extract_vat_candidates import extract_vat_candidates
from validation.uk_vat_checksum import validate_uk_vat_checksum


def analyze_vat_candidates(text):
    # Extrag toti candidatii VAT din text
    candidates = extract_vat_candidates(text)

    # Pregatesc lista rezultatelor analizate
    analyzed_candidates = []

    # Verific matematic fiecare candidat identificat
    for candidate in candidates:
        vat_number = candidate["VATCandidate"]

        checksum_valid = validate_uk_vat_checksum(vat_number)

        # Pastrez rezultatul extragerii si al verificarii
        analyzed_candidates.append({
            "VATCandidate": vat_number,
            "Classification": candidate["Classification"],
            "ChecksumValid": checksum_valid,
        })

    # Returnez toate rezultatele, inclusiv cele invalide
    return analyzed_candidates


if __name__ == "__main__":
    # Pregatesc un text care contine mai multe tipuri de numere
    sample_text = """
    Company: Example Manufacturing Ltd
    VAT Registration Number: GB638026737
    VAT No: 183691575
    Reference: 987654321
    Phone: 123456789
    Invalid VAT: GB638026738
    """

    # Analizez candidatii din textul de test
    results = analyze_vat_candidates(sample_text)

    # Afisez rezultatele analizei
    print("VAT CANDIDATE ANALYSIS")
    print("----------------------")

    for result in results:
        print(
            result["VATCandidate"],
            "| Classification:",
            result["Classification"],
            "| Checksum:",
            result["ChecksumValid"],
        )