import csv
from collections import Counter, defaultdict
from pathlib import Path


def analyze_brave_search_coverage(
    sample_csv,
    queries_csv,
    search_log_csv,
    output_csv,
):
    # Pregatesc fisierele utilizate
    sample_path = Path(sample_csv)
    queries_path = Path(queries_csv)
    log_path = Path(search_log_csv)
    output_path = Path(output_csv)

    # Citesc esantionul de companii
    with sample_path.open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        sample = list(csv.DictReader(file))

    # Citesc interogarile planificate
    with queries_path.open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        planned_queries = list(csv.DictReader(file))

    # Citesc jurnalul Brave
    with log_path.open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        search_log = list(csv.DictReader(file))

    # Grupez interogarile planificate dupa companie
    planned_by_company = defaultdict(set)

    for row in planned_queries:
        company_number = row["CompanyNumber"]
        query = row["SearchQuery"].strip()

        planned_by_company[company_number].add(query)

    # Grupez interogarile inregistrate dupa companie
    executed_by_company = defaultdict(set)

    for row in search_log:
        company_number = row["CompanyNumber"]
        query = row["SearchQuery"].strip()

        executed_by_company[company_number].add(query)

    # Pregatesc raportul de acoperire
    results = []

    for company in sample:
        company_number = company["CompanyNumber"]

        planned = planned_by_company.get(
            company_number, set()
        )

        executed = executed_by_company.get(
            company_number, set()
        )

        # Identific interogarile planificate si inregistrate
        completed = planned.intersection(executed)
        missing = planned.difference(executed)
        unexpected = executed.difference(planned)

        # Stabilesc statusul acoperirii
        if not planned:
            coverage_status = "no_planned_queries"
        elif not executed:
            coverage_status = "not_searched"
        elif not missing:
            coverage_status = "completed"
        else:
            coverage_status = "partially_searched"

        # Calculez procentul de acoperire
        coverage_percent = (
            round(len(completed) / len(planned) * 100, 2)
            if planned
            else 0.0
        )

        # Construiesc inregistrarea
        results.append({
            "CompanyNumber": company_number,
            "CompanyName": company["CompanyName"],
            "PlannedQueries": len(planned),
            "ExecutedPlannedQueries": len(completed),
            "MissingQueries": len(missing),
            "UnexpectedQueries": len(unexpected),
            "CoveragePercent": coverage_percent,
            "CoverageStatus": coverage_status,
        })

    # Stabilesc coloanele raportului
    fieldnames = [
        "CompanyNumber",
        "CompanyName",
        "PlannedQueries",
        "ExecutedPlannedQueries",
        "MissingQueries",
        "UnexpectedQueries",
        "CoveragePercent",
        "CoverageStatus",
    ]

    # Creez directorul de iesire
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Salvez raportul de acoperire
    with output_path.open(
        "w", encoding="utf-8-sig", newline=""
    ) as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    # Calculez distributia statusurilor
    status_counts = Counter(
        row["CoverageStatus"]
        for row in results
    )

    # Afisez rezumatul general
    print(f"Companii analizate: {len(results)}")
    print(
        "Interogari planificate:",
        sum(row["PlannedQueries"] for row in results)
    )
    print(
        "Interogari planificate executate:",
        sum(row["ExecutedPlannedQueries"] for row in results)
    )

    print("\nDistributia statusurilor:")

    for status, count in sorted(status_counts.items()):
        print(f"{status}: {count}")

    # Afisez companiile cu interogari inregistrate
    print("\nCompanii cu cautari inregistrate:")

    for result in results:
        if result["ExecutedPlannedQueries"] > 0:
            print(
                f"{result['CompanyName']} | "
                f"Planificate: {result['PlannedQueries']} | "
                f"Executate: {result['ExecutedPlannedQueries']} | "
                f"Acoperire: {result['CoveragePercent']}% | "
                f"Status: {result['CoverageStatus']}"
            )

    print(f"\nFisier creat: {output_path}")

    return results