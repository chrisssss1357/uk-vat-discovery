import sys
import unittest
from pathlib import Path

# Adaug folderul src pentru importarea componentelor
project_folder = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project_folder / "src"))

from analyze_vat_candidates import analyze_vat_candidates


class TestVATCandidateAnalysis(unittest.TestCase):

    def test_valid_candidate(self):
        # Verific un candidat VAT cu checksum corect
        results = analyze_vat_candidates("VAT: GB638026737")

        self.assertEqual(len(results), 1)
        self.assertTrue(results[0]["ChecksumValid"])

    def test_invalid_candidate(self):
        # Verific pastrarea unui candidat cu checksum invalid
        results = analyze_vat_candidates("VAT: GB638026738")

        self.assertEqual(len(results), 1)
        self.assertFalse(results[0]["ChecksumValid"])

    def test_candidate_without_context(self):
        # Verific identificarea unui numar fara eticheta VAT
        results = analyze_vat_candidates("Reference: 638026737")

        self.assertEqual(
            results[0]["Classification"],
            "possible_vat",
        )
        self.assertTrue(results[0]["ChecksumValid"])

    def test_multiple_candidates(self):
        # Verific analiza mai multor candidati
        text = "VAT: GB638026737 Phone: 123456789"
        results = analyze_vat_candidates(text)

        self.assertEqual(len(results), 2)

    def test_empty_text(self):
        # Verific rezultatul pentru un text gol
        results = analyze_vat_candidates("")

        self.assertEqual(results, [])


if __name__ == "__main__":
    unittest.main()