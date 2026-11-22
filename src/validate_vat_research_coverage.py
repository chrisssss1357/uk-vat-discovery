import csv
from collections import Counter
from pathlib import Path


def read_csv(file_path):
    # Citesc inregistrarile din fisierul CSV
    with Path(file_path).open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        return list(csv.DictReader(file))


def validate_vat_research_coverage(
    research_csv,
    coverage_csv,
    integrated_csv,
):
    # Citesc rapoartele utilizate la integrare
    research = read_csv(research_csv)
    coverage = read_csv(coverage_csv)
    integrated = read_csv(integrated_csv)

    # Extrag identificatorii companiilor
    research_numbers = [
        row["CompanyNumber"] for row in research
    ]

    coverage_numbers = [
        row["CompanyNumber"] for row in coverage
    ]

    integrated_numbers = [
        row["CompanyNumber"] for row in integrated
    ]

    # Verific pastrarea tuturor companiilor
    companies_preserved = (
        Counter(research_numbers)
        == Counter(integrated_numbers)
    )

    # Verific unicitatea companiilor
    unique_companies = all([
        len(research_numbers) == len(set(research_numbers)),
        len(coverage_numbers) == len(set(coverage_numbers)),
        len(integrated_numbers) == len(set(integrated_numbers)),
    ])

    # Verific daca rapoartele au aceleasi companii
    coverage_matches = (
        set(research_numbers) == set(coverage_numbers)
    )

    # Indexez rapoartele dupa companie
    research_index = {
        row["CompanyNumber"]: row
        for row in research
    }

    coverage_index = {
        row["CompanyNumber"]: row
        for row in coverage
    }

    integrated_index = {
        row["CompanyNumber"]: row
        for row in integrated
    }

    # Definesc campurile originale care trebuie pastrate
    preserved_fields = [
        "CompanyNumber",
        "CompanyName",
        "CompanyStatus",
        "SICSection",
        "SearchPerformed",
        "DiscoveryStatus",
        "CandidateCount",
        "PreferredVAT",
        "AlternativeVATs",
        "SelectionStatus",
        "VerificationStatuses",
    ]

    # Definesc campurile preluate din raportul Brave
    coverage_fields = [
        "PlannedQueries",
        "ExecutedPlannedQueries",
        "MissingQueries",
        "CoveragePercent",
        "CoverageStatus",
    ]

    # Pregatesc rezultatele verificarilor
    original_data_valid = True
    coverage_data_valid = True
    research_status_valid = True
    review_status_valid = True

    for company_number, original in research_index.items():
        result = integrated_index.get(company_number)
        coverage_data = coverage_index.get(company_number)

        if result is None or coverage_data is None:
            original_data_valid = False
            coverage_data_valid = False
            research_status_valid = False
            review_status_valid = False
            continue

        # Verific pastrarea campurilor originale
        for field in preserved_fields:
            if result[field] != original[field]:
                original_data_valid = False

        # Verific preluarea informatiilor Brave
        for field in coverage_fields:
            if result[field] != coverage_data[field]:
                coverage_data_valid = False

        # Recalculez statusul cercetarii
        discovery = original["DiscoveryStatus"]
        coverage_status = coverage_data["CoverageStatus"]

        if discovery == "ambiguous":
            expected_research = "ambiguous"

        elif discovery == "candidate_found":
            expected_research = "candidate_found"

        elif coverage_status == "not_searched":
            expected_research = "not_searched"

        elif coverage_status == "partially_searched":
            expected_research = "partially_searched_no_candidate"

        elif coverage_status == "completed":
            expected_research = "search_completed_no_candidate"

        else:
            expected_research = "research_status_unknown"

        if result["ResearchStatus"] != expected_research:
            research_status_valid = False

        # Verific actiunea recomandata
        if expected_research == "partially_searched_no_candidate":
            expected_review = "complete_remaining_searches"

        elif expected_research == "search_completed_no_candidate":
            expected_review = "additional_research_required"

        elif expected_research == "not_searched":
            expected_review = "search_required"

        else:
            expected_review = original["ReviewStatus"]

        if result["ReviewStatus"] != expected_review:
            review_status_valid = False

    # Calculez distributia statusurilor
    status_counts = Counter(
        row["ResearchStatus"]
        for row in integrated
    )

    # Afisez rezultatele verificarilor
    print("Companii initiale:", len(research))
    print("Companii integrate:", len(integrated))
    print("Companii pastrate:", companies_preserved)
    print("Companii unice:", unique_companies)
    print("Acoperire pentru aceleasi companii:", coverage_matches)
    print("Date originale pastrate:", original_data_valid)
    print("Date acoperire corecte:", coverage_data_valid)
    print("ResearchStatus corect:", research_status_valid)
    print("ReviewStatus corect:", review_status_valid)

    print("\nDistributia ResearchStatus:")

    for status, count in sorted(status_counts.items()):
        print(f"{status}: {count}")

    # Stabilesc rezultatul final
    all_valid = all([
        companies_preserved,
        unique_companies,
        coverage_matches,
        original_data_valid,
        coverage_data_valid,
        research_status_valid,
        review_status_valid,
    ])

    print(
        "\nVALIDARE FINALA:",
        "PASS" if all_valid else "FAIL",
    )

    return all_valid