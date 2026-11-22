import unittest

from extract_vat_from_html import extract_vat_from_html


class TestExtractVATFromHTML(unittest.TestCase):

    def test_extract_vat_from_simple_html(self):
        # Pregatesc o pagina HTML cu o companie si un VAT
        html = (
            "<html><body>"
            "<section>"
            "<h2>BEST WINDINGS LIMITED</h2>"
            "<p>VAT Number: <strong>GB638026737</strong></p>"
            "</section>"
            "</body></html>"
        )

        # Extrag dovezile VAT direct din HTML
        results = extract_vat_from_html(
            html,
            "https://example.com/company",
            company_name="BEST WINDINGS LIMITED",
        )

        # Verific identificarea unui singur numar VAT
        self.assertEqual(len(results), 1)

        # Verific numarul VAT identificat
        self.assertEqual(
            results[0]["VATCandidate"],
            "GB638026737",
        )

        # Verific pastrarea sursei
        self.assertEqual(
            results[0]["SourceURL"],
            "https://example.com/company",
        )

        # Verific validitatea checksum-ului
        self.assertTrue(results[0]["ChecksumValid"])

        # Verific asocierea preliminara cu firma investigata
        self.assertEqual(
            results[0]["OwnershipRisk"],
            "target_possible",
        )

    
    def test_multiple_companies_in_html(self):
        # Pregatesc o pagina HTML cu doua companii
        html = (
            "<html><body>"
            "<section>"
            "<h2>BEST WINDINGS LIMITED</h2>"
            "<p>VAT Number: GB638026737</p>"
            "</section>"
            "<section>"
            "<h2>GENTEEL ASSOCIATES LIMITED</h2>"
            "<p>VAT Number: GB638305733</p>"
            "</section>"
            "</body></html>"
        )

        # Extrag dovezile pentru compania investigata
        results = extract_vat_from_html(
            html,
            "https://example.com/companies",
            company_name="BEST WINDINGS LIMITED",
        )

        # Verific identificarea ambelor numere VAT
        self.assertEqual(len(results), 2)

        # Organizez rezultatele dupa numarul VAT
        results_by_vat = {
            item["VATCandidate"]: item
            for item in results
        }

        # Verific asocierea preliminara cu firma investigata
        self.assertEqual(
            results_by_vat["GB638026737"]["OwnershipRisk"],
            "target_possible",
        )

        # Verific evitarea atribuirii automate a VAT-ului altei firme
        self.assertEqual(
            results_by_vat["GB638305733"]["OwnershipRisk"],
            "unknown",
        )

    
    def test_website_operator_vat_in_footer(self):
        # Pregatesc o pagina cu VAT-ul operatorului website-ului
        html = (
            "<html><body>"
            "<main>"
            "<h1>EAST CLOSE FARMS LIMITED</h1>"
            "<p>Company information</p>"
            "</main>"
            "<footer>"
            "<p>Website operated by FORMATIONDATA SYSTEMS LTD</p>"
            "<p>VAT Number: GB496785415</p>"
            "</footer>"
            "</body></html>"
        )

        # Extrag dovezile pentru compania investigata
        results = extract_vat_from_html(
            html,
            "https://example.com/company",
            company_name="EAST CLOSE FARMS LIMITED",
        )

        # Verific identificarea numarului VAT
        self.assertEqual(len(results), 1)

        # Verific numarul VAT identificat
        self.assertEqual(
            results[0]["VATCandidate"],
            "GB496785415",
        )

        # Verific identificarea riscului de atribuire gresita
        self.assertEqual(
            results[0]["OwnershipRisk"],
            "operator_vat",
        )

    
    def test_target_and_operator_vat_in_html(self):
        # Pregatesc pagina cu VAT-ul firmei si al operatorului
        html = (
            "<html><body>"
            "<main>"
            "<h1>BEST WINDINGS LIMITED</h1>"
            "<p>VAT Number: GB638026737</p>"
            "</main>"
            "<footer>"
            "<p>Website operated by FORMATIONDATA SYSTEMS LTD</p>"
            "<p>VAT Number: GB496785415</p>"
            "</footer>"
            "</body></html>"
        )

        # Extrag dovezile VAT pentru compania investigata
        results = extract_vat_from_html(
            html,
            "https://example.com/company",
            company_name="BEST WINDINGS LIMITED",
        )

        # Verific identificarea ambelor numere VAT
        self.assertEqual(len(results), 2)

        # Organizez rezultatele dupa numarul VAT
        results_by_vat = {
            item["VATCandidate"]: item
            for item in results
        }

        # Verific asocierea preliminara cu firma investigata
        self.assertEqual(
            results_by_vat["GB638026737"]["OwnershipRisk"],
            "target_possible",
        )

        # Verific identificarea VAT-ului operatorului
        self.assertEqual(
            results_by_vat["GB496785415"]["OwnershipRisk"],
            "operator_vat",
        )

    
    def test_html_without_vat(self):
        # Pregatesc o pagina HTML fara numar VAT
        html = (
            "<html><body>"
            "<main>"
            "<h1>BEST WINDINGS LIMITED</h1>"
            "<p>Company information</p>"
            "<p>Registered in England and Wales</p>"
            "</main>"
            "</body></html>"
        )

        # Caut dovezi VAT in pagina HTML
        results = extract_vat_from_html(
            html,
            "https://example.com/company",
            company_name="BEST WINDINGS LIMITED",
        )

        # Verific absenta candidatilor VAT
        self.assertEqual(results, [])


if __name__ == "__main__":
    unittest.main()