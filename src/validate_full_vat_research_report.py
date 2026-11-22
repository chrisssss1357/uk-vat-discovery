import csv
from collections import Counter
from pathlib import Path


def read_csv(path):
    # Citesc un fisier CSV si returnez inregistrarile
    with Path(path).open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        return list(csv.DictReader(file))


def validate_full_vat_research_report(
    sample_csv,
    company_report_csv,
    search_log_csv,
    full_report_csv,
):
    # Citesc toate fisierele necesare validarii
    sample = read_csv(sample_csv)
    company_report = read_csv(company_report_csv)
    search_log = read_csv(search_log_csv)
    full_report = read_csv(full_report_csv)

    # Extrag identificatorii Companies House
    sample_numbers = [
        row["CompanyNumber"] for row in sample
    ]

    report_numbers = [
        row["CompanyNumber"] for row in full_report
    ]

    # Verific dimensiunea raportului
    count_valid = len(sample) == len(full_report)

    # Verific unicitatea identificatorilor
    sample_unique = (
        len(sample_numbers) == len(set(sample_numbers))
    )

    report_unique = (
        len(report_numbers) == len(set(report_numbers))
    )

    # Verific pastrarea companiilor din esantion
    companies_preserved = (
        Counter(sample_numbers) == Counter(report_numbers)
    )

    # Indexez datele dupa numarul companiei
    sample_index = {
        row["CompanyNumber"]: row for row in sample
    }

    vat_index = {
        row["CompanyNumber"]: row
        for row in company_report
    }

    report_index = {
        row["CompanyNumber"]: row
        for row in full_report
    }

    searched_companies = {
        row["CompanyNumber"]
        for row in search_log
    }

    # Verific datele si statusurile fiecarei companii
    identity_valid = True
    vat_valid = True
    status_valid = True
    search_flag_valid = True

    for company_number, original in sample_index.items():
        result = report_index.get(company_number)

        if result is None:
            identity_valid = False
            vat_valid = False
            status_valid = False
            search_flag_valid = False
            continue

        # Verific pastrarea datelor de identificare
        for field in [
            "CompanyName",
            "CompanyStatus",
            "SICSection",
        ]:
            if result[field] != original[field]:
                identity_valid = False

        # Verific indicatorul cautarilor Brave
        was_searched = company_number in searched_companies

        if result["SearchPerformed"] != str(was_searched):
            search_flag_valid = False

        # Recalculez statusul de descoperire
        vat_data = vat_index.get(company_number)

        if vat_data:
            candidate_count = int(vat_data["CandidateCount"])

            expected_status = (
                "ambiguous"
                if candidate_count > 1
                else "candidate_found"
            )

            # Verific pastrarea datelor VAT
            expected_fields = {
                "CandidateCount": str(candidate_count),
                "PreferredVAT": vat_data["PreferredVAT"],
                "AlternativeVATs": vat_data["AlternativeVATs"],
                "SelectionStatus": vat_data["SelectionStatus"],
                "VerificationStatuses": vat_data[
                    "VerificationStatuses"
                ],
                "ReviewStatus": vat_data["ReviewStatus"],
            }

            for field, expected in expected_fields.items():
                if result[field] != expected:
                    vat_valid = False

        else:
            expected_status = (
                "not_found"
                if was_searched
                else "not_searched"
            )

            # Verific absenta candidatilor VAT
            if (
                result["CandidateCount"] != "0"
                or result["PreferredVAT"] != ""
                or result["AlternativeVATs"] != ""
            ):
                vat_valid = False

            expected_review = (
                "additional_research_required"
                if was_searched
                else "search_required"
            )

            if result["ReviewStatus"] != expected_review:
                vat_valid = False

        if result["DiscoveryStatus"] != expected_status:
            status_valid = False

    # Verific daca raportul VAT contine companii
    # care lipsesc din esantion
    vat_companies_in_sample = (
        set(vat_index).issubset(set(sample_index))
    )

    # Calculez distributia statusurilor
    status_counts = Counter(
        row["DiscoveryStatus"]
        for row in full_report
    )

    # Afisez rezultatele
    print("Companii in esantion:", len(sample))
    print("Companii in raport:", len(full_report))
    print("Esantion fara duplicate:", sample_unique)
    print("Raport fara duplicate:", report_unique)
    print("Companii pastrate:", companies_preserved)
    print("Date identificare pastrate:", identity_valid)
    print("Date VAT pastrate:", vat_valid)
    print("Statusuri corecte:", status_valid)
    print("Indicator cautare corect:", search_flag_valid)
    print(
        "Companii VAT prezente in esantion:",
        vat_companies_in_sample,
    )

    print("\nDistributia statusurilor:")

    for status, count in sorted(status_counts.items()):
        print(f"{status}: {count}")

    # Stabilesc rezultatul final
    all_valid = all([
        count_valid,
        sample_unique,
        report_unique,
        companies_preserved,
        identity_valid,
        vat_valid,
        status_valid,
        search_flag_valid,
        vat_companies_in_sample,
    ])

    print(
        "\nVALIDARE FINALA:",
        "PASS" if all_valid else "FAIL",
    )

    return all_valid