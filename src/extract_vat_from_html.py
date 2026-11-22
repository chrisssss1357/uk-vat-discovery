from html_to_text import html_to_text
from extract_vat_evidence import extract_vat_evidence


def extract_vat_from_html(html, source_url, company_name=""):
    # Convertesc pagina HTML in text
    text = html_to_text(html)

    # Extrag dovezile VAT din textul obtinut
    evidence = extract_vat_evidence(
        text,
        source_url,
        company_name=company_name,
    )

    # Returnez dovezile identificate
    return evidence