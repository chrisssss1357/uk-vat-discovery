import sys
import unittest
from pathlib import Path

# Adaug folderul src pentru a putea importa extractorul
project_folder = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project_folder / "src"))

from extract_vat_candidates import extract_vat_candidates


class TestVATExtractor(unittest.TestCase):

    def test_vat_with_gb_prefix(self):
        # Verific identificarea unui VAT cu prefix GB
        text = "VAT Number: GB638026737"
        result = extract_vat_candidates(text)

        self.assertEqual(
            result,
            [{
                "VATCandidate": "GB638026737",
                "Classification": "explicit_vat",
            }],
        )

    def test_vat_without_gb_prefix(self):
        # Verific identificarea unui VAT fara prefix GB
        text = "VAT No: 638026737"
        result = extract_vat_candidates(text)

        self.assertEqual(
            result[0]["Classification"],
            "explicit_vat",
        )

    def test_vat_with_spaces(self):
        # Verific normalizarea unui VAT cu spatii
        text = "VAT: 638 026 737"
        result = extract_vat_candidates(text)

        self.assertEqual(
            result[0]["VATCandidate"],
            "GB638026737",
        )

    def test_vat_with_hyphens(self):
        # Verific normalizarea unui VAT cu cratime
        text = "GB638-0267-37"
        result = extract_vat_candidates(text)

        self.assertEqual(
            result[0]["VATCandidate"],
            "GB638026737",
        )

    def test_nine_digits_without_context(self):
        # Verific pastrarea unei secvente fara context
        text = "Reference: 987654321"
        result = extract_vat_candidates(text)

        self.assertEqual(
            result[0]["Classification"],
            "possible_vat",
        )

    def test_phone_number(self):
        # Verific clasificarea unui posibil telefon
        text = "Phone: 123456789"
        result = extract_vat_candidates(text)

        self.assertEqual(
            result[0]["Classification"],
            "unlikely_vat",
        )

    def test_company_number(self):
        # Verific evitarea numerelor de companie cu opt cifre
        text = "Company Number: 02978741"
        result = extract_vat_candidates(text)

        self.assertEqual(result, [])

    def test_ten_digit_number(self):
        # Verific respingerea unei secvente de zece cifre
        text = "Reference: 1234567890"
        result = extract_vat_candidates(text)

        self.assertEqual(result, [])

    def test_duplicate_vat(self):
        # Verific eliminarea numerelor VAT duplicate
        text = "GB638026737 and VAT No: 638026737"
        result = extract_vat_candidates(text)

        self.assertEqual(len(result), 1)

    def test_multiple_candidates(self):
        # Verific extragerea mai multor candidati
        text = "VAT: 638026737. Reference: 987654321"
        result = extract_vat_candidates(text)

        self.assertEqual(len(result), 2)

    def test_empty_text(self):
        # Verific comportamentul pentru un text gol
        result = extract_vat_candidates("")

        self.assertEqual(result, [])


if __name__ == "__main__":
    unittest.main()