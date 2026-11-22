import re

# Definesc ordinea de prioritate a clasificarilor
PRIORITY = {
    "unlikely_vat": 1,
    "possible_vat": 2,
    "explicit_vat": 3,
}

# Caut numere cu prefix GB, inclusiv cele cu spatii sau cratime
GB_PATTERN = re.compile(
    r"(?<![A-Za-z0-9])GB[\s-]?\d{3}[\s-]?\d{3,4}[\s-]?\d{2,3}(?!\d)",
    re.IGNORECASE,
)

# Caut numere care apar dupa o eticheta VAT
VAT_LABEL_PATTERN = re.compile(
    r"\bVAT(?:\s+Registration)?(?:\s+(?:Number|No))?"
    r"\s*[:#.-]?\s*"
    r"((?:GB[\s-]?)?\d{3}[\s-]?\d{3,4}[\s-]?\d{2,3})(?!\d)",
    re.IGNORECASE,
)

# Caut orice secventa izolata de exact noua cifre
NINE_DIGITS_PATTERN = re.compile(
    r"(?<![A-Za-z0-9])\d{9}(?![A-Za-z0-9])"
)

# Identific etichete care sugereaza alte tipuri de numere
UNLIKELY_CONTEXT_PATTERN = re.compile(
    r"(?:phone|telephone|tel|mobile|"
    r"company\s+(?:number|no)|"
    r"registration\s+(?:number|no))\s*[:#.-]?\s*$",
    re.IGNORECASE,
)


def extract_vat_candidates(text):
    # Pregatesc un dictionar pentru eliminarea duplicatelor
    candidates = {}

    # Definesc o functie interna pentru salvarea candidatilor
    def add_candidate(raw_value, classification):
        # Pastrez numai cifrele
        digits = re.sub(r"\D", "", raw_value)

        # Accept doar candidatii cu exact noua cifre
        if len(digits) != 9:
            return

        vat_number = "GB" + digits

        # Pastrez clasificarea cu prioritatea cea mai mare
        previous = candidates.get(vat_number)

        if (
            previous is None
            or PRIORITY[classification] > PRIORITY[previous]
        ):
            candidates[vat_number] = classification

    # Extrag numerele care contin prefixul GB
    for match in GB_PATTERN.finditer(text):
        add_candidate(match.group(), "explicit_vat")

    # Extrag numerele precedate de o eticheta VAT
    for match in VAT_LABEL_PATTERN.finditer(text):
        add_candidate(match.group(1), "explicit_vat")

    # Extrag toate secventele izolate de noua cifre
    for match in NINE_DIGITS_PATTERN.finditer(text):
        # Analizez contextul din aceeasi linie
        line_start = text.rfind("\n", 0, match.start()) + 1
        prefix = text[line_start:match.start()][-60:]

        if UNLIKELY_CONTEXT_PATTERN.search(prefix):
            classification = "unlikely_vat"
        else:
            classification = "possible_vat"

        add_candidate(match.group(), classification)

    # Returnez rezultatele intr-o structura usor de analizat
    return [
        {
            "VATCandidate": vat_number,
            "Classification": classification,
        }
        for vat_number, classification in sorted(candidates.items())
    ]


# Rulez exemplul doar cand execut direct acest fisier
if __name__ == "__main__":
    sample_text = """
    VAT Registration Number: GB638026737
    VAT No: 638 026 737
    Reference: 987654321
    Phone: 123456789
    Company Number: 02978741
    """

    results = extract_vat_candidates(sample_text)

    print("VAT candidates found:")

    for result in results:
        print(
            result["VATCandidate"],
            "-",
            result["Classification"],
        )