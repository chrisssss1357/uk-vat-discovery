import sys
import unittest
from pathlib import Path

# Adaug folderul src pentru importarea functiei
project_folder = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project_folder / "src"))

from assess_vat_ownership import assess_vat_ownership


class TestVATOwership(unittest.TestCase):

    def test_operator_vat(self):
        # Verific identificarea unui VAT al operatorului
        context = "Website operator VAT: GB496785415"

        self.assertEqual(
            assess_vat_ownership(context, "EAST CLOSE FARMS LIMITED"),
            "operator_vat",
        )

    def test_operator_priority(self):
        # Verific prioritatea indiciilor despre operator
        context = (
            "EAST CLOSE FARMS LIMITED. "
            "Website operator VAT: GB496785415"
        )

        self.assertEqual(
            assess_vat_ownership(context, "EAST CLOSE FARMS LIMITED"),
            "operator_vat",
        )

    def test_target_possible(self):
        # Verific identificarea unui posibil VAT al companiei
        context = "BEST WINDINGS LIMITED VAT: GB638026737"

        self.assertEqual(
            assess_vat_ownership(context, "BEST WINDINGS LIMITED"),
            "target_possible",
        )

    def test_unknown(self):
        # Verific un context fara indicii suficiente
        context = "VAT Number: GB638026737"

        self.assertEqual(
            assess_vat_ownership(context, "BEST WINDINGS LIMITED"),
            "unknown",
        )

    def test_case_insensitive(self):
        # Verific ignorarea diferentelor dintre litere
        context = "best windings limited vat: gb638026737"

        self.assertEqual(
            assess_vat_ownership(context, "BEST WINDINGS LIMITED"),
            "target_possible",
        )

    def test_empty_context(self):
        # Verific comportamentul pentru context gol
        self.assertEqual(
            assess_vat_ownership("", "BEST WINDINGS LIMITED"),
            "unknown",
        )


if __name__ == "__main__":
    unittest.main()