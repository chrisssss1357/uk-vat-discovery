import re


def validate_uk_vat_checksum(vat_number):
    # Elimin spatiile si cratimele din numarul primit
    normalized = re.sub(r"[\s-]", "", vat_number.upper())

    # Elimin prefixul GB, daca este prezent
    if normalized.startswith("GB"):
        normalized = normalized[2:]

    # Verific daca au ramas exact noua cifre
    if not re.fullmatch(r"\d{9}", normalized):
        return False

    # Extrag primele sapte cifre si ultimele doua cifre
    digits = [int(digit) for digit in normalized[:7]]
    check_digits = int(normalized[7:])

    # Definesc ponderile pentru calculul checksum
    weights = [8, 7, 6, 5, 4, 3, 2]

    # Calculez suma ponderata
    weighted_sum = sum(
        digit * weight
        for digit, weight in zip(digits, weights)
    )

    # Calculez valoarea de control pentru varianta obisnuita
    standard_check = (97 - weighted_sum % 97) % 97

    # Calculez valoarea de control pentru varianta alternativa
    alternative_check = (97 - (weighted_sum + 55) % 97) % 97

    # Accept candidatul daca respecta una dintre variante
    return check_digits in (standard_check, alternative_check)


if __name__ == "__main__":
    # Verific numerele VAT confirmate in pilot
    pilot_vat_numbers = [
        "GB424154087",
        "GB638026737",
        "GB638305733",
        "GB183691575",
    ]

    for vat_number in pilot_vat_numbers:
        result = validate_uk_vat_checksum(vat_number)
        print(vat_number, "-", result)