import sys
import unittest
from pathlib import Path

# Adaug folderul src in calea de import
project_folder = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project_folder / "src"))

from validation.uk_vat_checksum import validate_uk_vat_checksum


class TestUKVATChecksum(unittest.TestCase):

    def test_standard_vat(self):
        # Verific un numar care respecta formula obisnuita
        self.assertTrue(
            validate_uk_vat_checksum("GB638026737")
        )

    def test_alternative_vat(self):
        # Verific un numar care respecta formula alternativa
        self.assertTrue(
            validate_uk_vat_checksum("GB183691575")
        )

    def test_all_verified_pilot_numbers(self):
        # Verific cele patru numere confirmate in pilot
        numbers = [
            "GB424154087",
            "GB638026737",
            "GB638305733",
            "GB183691575",
        ]

        for number in numbers:
            with self.subTest(number=number):
                self.assertTrue(
                    validate_uk_vat_checksum(number)
                )

    def test_without_gb_prefix(self):
        # Verific un numar fara prefixul GB
        self.assertTrue(
            validate_uk_vat_checksum("638026737")
        )

    def test_with_spaces(self):
        # Verific normalizarea spatiilor
        self.assertTrue(
            validate_uk_vat_checksum("GB 638 026 737")
        )

    def test_with_hyphens(self):
        # Verific normalizarea cratimelor
        self.assertTrue(
            validate_uk_vat_checksum("GB638-026-737")
        )

    def test_incorrect_check_digits(self):
        # Verific respingerea unor cifre de control gresite
        self.assertFalse(
            validate_uk_vat_checksum("GB638026738")
        )

    def test_too_few_digits(self):
        # Verific respingerea unui numar prea scurt
        self.assertFalse(
            validate_uk_vat_checksum("GB12345678")
        )

    def test_too_many_digits(self):
        # Verific respingerea unui numar prea lung
        self.assertFalse(
            validate_uk_vat_checksum("GB1234567890")
        )

    def test_letters_inside_number(self):
        # Verific respingerea literelor in partea numerica
        self.assertFalse(
            validate_uk_vat_checksum("GB63802A737")
        )

    def test_empty_input(self):
        # Verific comportamentul pentru un sir gol
        self.assertFalse(
            validate_uk_vat_checksum("")
        )


if __name__ == "__main__":
    unittest.main()