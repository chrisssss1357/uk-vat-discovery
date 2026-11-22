def build_vat_search_queries(company_name):
    # Elimin spatiile inutile din denumirea companiei
    company_name = " ".join(company_name.split())

    # Construiesc interogarile pentru identificarea VAT
    queries = [
        f'"{company_name}" "VAT"',
        f'"{company_name}" "VAT number"',
        f'"{company_name}" "VAT registration"',
    ]

    # Returnez interogarile generate
    return queries