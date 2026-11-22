import re


def assess_vat_ownership(context, company_name):
    # Normalizez textul pentru comparatii
    normalized_context = " ".join(context.upper().split())
    normalized_company = " ".join(company_name.upper().split())

    # Identific expresiile care indica operatorul website-ului
    operator_patterns = [
        r"\bWEBSITE OPERATOR VAT\b",
        r"\bSITE OPERATOR VAT\b",
        r"\bVAT OF THE WEBSITE OPERATOR\b",
        r"\bWEBSITE OWNER VAT\b",
        r"\bWEBSITE OPERATED BY\b",
        r"\bSITE OPERATED BY\b",
    ]

    # Verific indiciile despre operator
    for pattern in operator_patterns:
        if re.search(pattern, normalized_context):
            return "operator_vat"

    # Verific daca apare denumirea companiei investigate
    if normalized_company and normalized_company in normalized_context:
        return "target_possible"

    # Pastrez clasificarea necunoscuta
    return "unknown"