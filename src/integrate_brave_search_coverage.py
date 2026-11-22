import csv
from collections import Counter
from pathlib import Path


def integrate_brave_search_coverage(
    research_csv,
    coverage_csv,
    output_csv,
):
    # Pregatesc fisierele de intrare si iesire
    research_path = Path(research_csv)
    coverage_path = Path(coverage_csv)
    output_path = Path(output_csv)

    # Citesc raportul VAT pentru cele 300 de companii
    with research_path.open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        reader = csv.DictReader(file)
        research = list(reader)
        original_fields = reader.fieldnames

    # Citesc raportul de acoperire Brave
    with coverage_path.open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        coverage = list(csv.DictReader(file))

    # Verific unicitatea companiilor din ambele rapoarte
    research_numbers = [
        row["CompanyNumber"] for row in research
    ]

    coverage_numbers = [
        row["CompanyNumber"] for row in coverage
    ]

    if len(research_numbers) != len(set(research_numbers)):
        raise ValueError(
            "Raportul VAT contine companii duplicate."
        )

    if len(coverage_numbers) != len(set(coverage_numbers)):
        raise ValueError(
            "Raportul Brave contine companii duplicate."
        )

    # Verific daca rapoartele contin aceleasi companii
    if set(research_numbers) != set(coverage_numbers):
        raise ValueError(
            "Rapoartele nu contin aceleasi companii."
        )

    # Indexez acoperirea dupa identificatorul companiei
    coverage_index = {
        row["CompanyNumber"]: row
        for row in coverage
    }

    # Pregatesc raportul integrat
    results = []

    for company in research:
        company_number = company["CompanyNumber"]
        coverage_data = coverage_index[company_number]

        discovery_status = company["DiscoveryStatus"]
        coverage_status = coverage_data["CoverageStatus"]

        # Stabilesc statusul cercetarii
        if discovery_status == "ambiguous":
            research_status = "ambiguous"

        elif discovery_status == "candidate_found":
            research_status = "candidate_found"

        elif coverage_status == "not_searched":
            research_status = "not_searched"

        elif coverage_status == "partially_searched":
            research_status = "partially_searched_no_candidate"

        elif coverage_status == "completed":
            research_status = "search_completed_no_candidate"

        else:
            research_status = "research_status_unknown"

        # Pastrez datele originale
        result = company.copy()

        # Adaug informatiile despre acoperirea cautarilor
        result["PlannedQueries"] = coverage_data[
            "PlannedQueries"
        ]

        result["ExecutedPlannedQueries"] = coverage_data[
            "ExecutedPlannedQueries"
        ]

        result["MissingQueries"] = coverage_data[
            "MissingQueries"
        ]

        result["CoveragePercent"] = coverage_data[
            "CoveragePercent"
        ]

        result["CoverageStatus"] = coverage_status
        result["ResearchStatus"] = research_status

        # Corectez actiunea pentru companiile fara candidati
        if research_status == "partially_searched_no_candidate":
            result["ReviewStatus"] = "complete_remaining_searches"

        elif research_status == "search_completed_no_candidate":
            result["ReviewStatus"] = "additional_research_required"

        elif research_status == "not_searched":
            result["ReviewStatus"] = "search_required"

        results.append(result)

    # Stabilesc coloanele raportului integrat
    additional_fields = [
        "PlannedQueries",
        "ExecutedPlannedQueries",
        "MissingQueries",
        "CoveragePercent",
        "CoverageStatus",
        "ResearchStatus",
    ]

    fieldnames = original_fields + additional_fields

    # Creez directorul de iesire
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Salvez raportul integrat
    with output_path.open(
        "w", encoding="utf-8-sig", newline=""
    ) as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    # Calculez distributia statusurilor de cercetare
    status_counts = Counter(
        row["ResearchStatus"]
        for row in results
    )

    # Afisez rezultatele
    print(f"Companii integrate: {len(results)}")

    print("\nDistributia ResearchStatus:")

    for status, count in sorted(status_counts.items()):
        print(f"{status}: {count}")

    print("\nCompanii cu cautari Brave:")

    for result in results:
        if result["CoverageStatus"] != "not_searched":
            print(
                f"{result['CompanyName']} | "
                f"Discovery: {result['DiscoveryStatus']} | "
                f"Coverage: {result['CoverageStatus']} | "
                f"Research: {result['ResearchStatus']}"
            )

    print(f"\nFisier creat: {output_path}")

    return results