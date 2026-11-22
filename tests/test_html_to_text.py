import unittest

from html_to_text import html_to_text


class TestHTMLToText(unittest.TestCase):

    def test_simple_html(self):
        # Pregatesc o pagina HTML simpla
        html = (
            "<html><body>"
            "<h1>BEST WINDINGS LIMITED</h1>"
            "<p>VAT Number: GB638026737</p>"
            "</body></html>"
        )

        # Convertesc pagina HTML in text
        result = html_to_text(html)

        # Verific eliminarea etichetelor HTML
        self.assertNotIn("<h1>", result)
        self.assertNotIn("<p>", result)

        # Verific pastrarea informatiilor importante
        self.assertIn("BEST WINDINGS LIMITED", result)
        self.assertIn("VAT Number: GB638026737", result)

        # Verific separarea informatiilor pe linii
        self.assertIn(
            "BEST WINDINGS LIMITED\nVAT Number: GB638026737",
            result,
        )

    def test_ignore_script_and_style(self):
        # Pregatesc o pagina cu JavaScript si CSS
        html = (
            "<html><body>"
            "<script>var vat = 'GB496785415';</script>"
            "<style>.company { color: red; }</style>"
            "<h1>BEST WINDINGS LIMITED</h1>"
            "<p>VAT Number: GB638026737</p>"
            "</body></html>"
        )

        # Convertesc continutul HTML in text
        result = html_to_text(html)

        # Verific eliminarea continutului JavaScript
        self.assertNotIn("GB496785415", result)
        self.assertNotIn("var vat", result)

        # Verific eliminarea continutului CSS
        self.assertNotIn("color: red", result)

        # Verific pastrarea informatiilor relevante
        self.assertIn("BEST WINDINGS LIMITED", result)
        self.assertIn("GB638026737", result)

    def test_preserve_section_boundaries(self):
        # Pregatesc doua sectiuni HTML cu companii diferite
        html = (
            "<section>"
            "<h2>BEST WINDINGS LIMITED</h2>"
            "<p>VAT Number: GB638026737</p>"
            "</section>"
            "<section>"
            "<h2>GENTEEL ASSOCIATES LIMITED</h2>"
            "<p>VAT Number: GB638305733</p>"
            "</section>"
        )

        # Convertesc pagina HTML in text
        result = html_to_text(html)

        # Verific pastrarea unei linii goale intre sectiuni
        self.assertIn(
            "VAT Number: GB638026737\n\n"
            "GENTEEL ASSOCIATES LIMITED",
            result,
        )

    
    def test_nested_html_elements(self):
        # Pregatesc o pagina cu elemente HTML imbricate
        html = (
            "<section>"
            "<div>"
            "<h2>BEST WINDINGS LIMITED</h2>"
            "<p>VAT Number: <strong>GB638026737</strong></p>"
            "</div>"
            "</section>"
        )

        # Convertesc pagina HTML in text
        result = html_to_text(html)

        # Verific pastrarea denumirii companiei
        self.assertIn(
            "BEST WINDINGS LIMITED",
            result,
        )

        # Verific pastrarea etichetei si a numarului VAT
        self.assertIn(
            "VAT Number: GB638026737",
            result,
        )

        # Verific eliminarea etichetelor HTML
        self.assertNotIn("<strong>", result)
        self.assertNotIn("<div>", result)

    
    def test_inline_elements_without_spaces(self):
        # Pregatesc elemente HTML inline fara spatii explicite
        html = (
            "<p>VAT<strong>Number:</strong>"
            "<span>GB638026737</span></p>"
        )

        # Convertesc pagina HTML in text
        result = html_to_text(html)

        # Verific pastrarea separatorilor dintre fragmente
        self.assertEqual(
            result,
            "VAT Number: GB638026737",
        )

    
    def test_vat_split_across_inline_elements(self):
        # Pregatesc un numar VAT impartit intre doua elemente
        html = (
            "<p>VAT Number: "
            "<span>GB638</span>"
            "<span>026737</span>"
            "</p>"
        )

        # Convertesc continutul HTML in text
        result = html_to_text(html)

        # Verific reconstruirea numarului VAT complet
        self.assertEqual(
            result,
            "VAT Number: GB638026737",
        )


if __name__ == "__main__":
    unittest.main()