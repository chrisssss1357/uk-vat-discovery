from fetch_webpage import fetch_webpage
from extract_vat_from_html import extract_vat_from_html


def discover_vat_from_url(company_name, source_url):
    # Descarc continutul HTML al paginii
    html = fetch_webpage(source_url)

    # Extrag dovezile VAT pentru compania analizata
    evidence = extract_vat_from_html(
        html,
        source_url,
        company_name=company_name,
    )

    # Returnez candidatii VAT si dovezile identificate
    return evidence