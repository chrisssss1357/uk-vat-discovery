import sys
import unittest
from pathlib import Path

# Adaug folderul src pentru a importa functia
project_folder = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project_folder / "src"))

from extract_vat_evidence import extract_vat_evidence


class TestVATevidence(unittest.TestCase):

    def test_multiple_companies_reverse_target(self):
        # Pregatesc o pagina cu doua companii
        text = (
            "BEST WINDINGS LIMITED\n"
            "VAT Number: GB638026737\n"
            "GENTEEL ASSOCIATES LIMITED\n"
            "VAT Number: GB638305733"
        )

        # Investighez a doua companie din pagina
        results = extract_vat_evidence(
            text,
            "https://example.com/directory",
            company_name="GENTEEL ASSOCIATES LIMITED",
        )

        # Organizez rezultatele dupa numarul VAT
        by_vat = {
            result["VATCandidate"]: result
            for result in results
        }

        # Verific identificarea ambelor numere
        self.assertEqual(len(by_vat), 2)

        # Nu atribui primei companii VAT-ul firmei investigate
        self.assertEqual(
            by_vat["GB638026737"]["OwnershipRisk"],
            "unknown",
        )

        # Verific asocierea preliminara cu a doua companie
        self.assertEqual(
            by_vat["GB638305733"]["OwnershipRisk"],
            "target_possible",
        )

    def test_multiple_companies_on_same_page(self):
        # Pregatesc o pagina care contine doua companii
        text = (
            "BEST WINDINGS LIMITED\n"
            "VAT Number: GB638026737\n"
            "GENTEEL ASSOCIATES LIMITED\n"
            "VAT Number: GB638305733"
        )

        # Analizez pagina pentru compania investigata
        results = extract_vat_evidence(
            text,
            "https://example.com/directory",
            company_name="BEST WINDINGS LIMITED",
        )

        # Organizez dovezile dupa numarul VAT
        by_vat = {
            result["VATCandidate"]: result
            for result in results
        }

        # Verific identificarea ambelor numere
        self.assertEqual(len(by_vat), 2)

        # Verific asocierea preliminara cu firma investigata
        self.assertEqual(
            by_vat["GB638026737"]["OwnershipRisk"],
            "target_possible",
        )

        # Verific evitarea atribuirii VAT-ului altei companii
        self.assertEqual(
            by_vat["GB638305733"]["OwnershipRisk"],
            "unknown",
        )
        
    def test_target_and_operator_without_blank_lines(self):
        # Pregatesc o pagina fara linii goale intre sectiuni
        text = (
            "BEST WINDINGS LIMITED\n"
            "VAT Number: GB638026737\n"
            "Website operated by Example Directory Ltd.\n"
            "VAT Number: GB496785415"
        )

        # Extrag dovezile pentru compania investigata
        results = extract_vat_evidence(
            text,
            "https://example.com/company",
            company_name="BEST WINDINGS LIMITED",
        )

        # Organizez rezultatele dupa numarul VAT
        by_vat = {
            result["VATCandidate"]: result
            for result in results
        }

        # Verific identificarea ambelor numere
        self.assertEqual(len(by_vat), 2)

        # Verific clasificarea VAT-ului companiei
        self.assertEqual(
            by_vat["GB638026737"]["OwnershipRisk"],
            "target_possible",
        )

        # Verific clasificarea VAT-ului operatorului
        self.assertEqual(
            by_vat["GB496785415"]["OwnershipRisk"],
            "operator_vat",
        )
        
    def test_target_and_operator_on_same_page(self):
        # Pregatesc o pagina cu doua numere VAT diferite
        text = (
            "BEST WINDINGS LIMITED\n"
            "VAT Number: GB638026737\n"
            "\n"
            "Website operated by Example Directory Ltd.\n"
            "VAT Number: GB496785415"
        )

        # Extrag dovezile pentru compania investigata
        results = extract_vat_evidence(
            text,
            "https://example.com/company",
            company_name="BEST WINDINGS LIMITED",
        )

        # Organizez rezultatele dupa numarul VAT
        by_vat = {
            result["VATCandidate"]: result
            for result in results
        }

        # Verific daca am identificat ambele numere
        self.assertEqual(len(by_vat), 2)

        # Verific asocierea preliminara cu firma cautata
        self.assertEqual(
            by_vat["GB638026737"]["OwnershipRisk"],
            "target_possible",
        )

        # Verific identificarea VAT-ului operatorului
        self.assertEqual(
            by_vat["GB496785415"]["OwnershipRisk"],
            "operator_vat",
        )

    def test_ownership_operator(self):
        # Verific identificarea VAT-ului operatorului
        text = (
            "EAST CLOSE FARMS LIMITED. "
            "Website operator VAT: GB496785415"
        )

        results = extract_vat_evidence(
            text,
            "https://example.com",
            company_name="EAST CLOSE FARMS LIMITED",
        )

        self.assertEqual(
            results[0]["OwnershipRisk"],
            "operator_vat",
        )

    def test_ownership_target_possible(self):
        # Verific identificarea unui posibil VAT al companiei
        text = "BEST WINDINGS LIMITED VAT: GB638026737"

        results = extract_vat_evidence(
            text,
            "https://example.com",
            company_name="BEST WINDINGS LIMITED",
        )

        self.assertEqual(
            results[0]["OwnershipRisk"],
            "target_possible",
        )

    def test_ownership_unknown(self):
        # Verific un context fara dovezi despre proprietar
        text = "VAT Number: GB638026737"

        results = extract_vat_evidence(
            text,
            "https://example.com",
            company_name="BEST WINDINGS LIMITED",
        )

        self.assertEqual(
            results[0]["OwnershipRisk"],
            "unknown",
        )

    def test_source_url(self):
        # Verific pastrarea URL-ului sursei
        url = "https://example.com/company"
        results = extract_vat_evidence("VAT: GB638026737", url)

        self.assertEqual(results[0]["SourceURL"], url)

    def test_matched_text(self):
        # Verific pastrarea textului original
        results = extract_vat_evidence(
            "VAT No: GB638026737",
            "https://example.com",
        )

        self.assertEqual(
            results[0]["MatchedText"],
            "GB638026737",
        )

    def test_context(self):
        # Verific pastrarea contextului
        text = "Website operator VAT: GB496785415"
        results = extract_vat_evidence(text, "https://example.com")

        self.assertIn(
            "Website operator VAT",
            results[0]["Context"],
        )

    def test_multiple_occurrences(self):
        # Verific pastrarea aparitiilor multiple
        text = "VAT: GB638026737. Another VAT: 638026737"
        results = extract_vat_evidence(text, "https://example.com")

        self.assertEqual(len(results), 2)

    def test_spaces(self):
        # Verific numerele scrise cu spatii
        text = "VAT: 638 026 737"
        results = extract_vat_evidence(text, "https://example.com")

        self.assertEqual(
            results[0]["VATCandidate"],
            "GB638026737",
        )

    def test_hyphens(self):
        # Verific numerele scrise cu cratime
        text = "VAT: GB638-0267-37"
        results = extract_vat_evidence(text, "https://example.com")

        self.assertEqual(
            results[0]["VATCandidate"],
            "GB638026737",
        )

    def test_multiple_vat_numbers(self):
        # Verific extragerea mai multor numere diferite
        text = "VAT: GB638026737. VAT: GB183691575"
        results = extract_vat_evidence(text, "https://example.com")

        self.assertEqual(len(results), 2)

    def test_no_vat(self):
        # Verific rezultatul cand nu exista candidati
        results = extract_vat_evidence(
            "Company Number: 02978741",
            "https://example.com",
        )

        self.assertEqual(results, [])


if __name__ == "__main__":
    unittest.main()