from brave_search import brave_search
from build_vat_search_queries import build_vat_search_queries
from save_discovered_urls import save_discovered_urls


def discover_urls_brave(company_number, company_name, output_csv):
    # Generez interogarile VAT pentru companie
    queries = build_vat_search_queries(company_name)

    # Selectez doar prima interogare pentru a limita costurile
    query = queries[0]

    print(f"Companie: {company_name}")
    print(f"Interogare: {query}")

    # Execut o singura cerere catre Brave Search API
    search_results = brave_search(query, count=5)

    # Pregatesc URL-urile pentru salvare
    results = []

    for item in search_results:
        results.append({
            "CompanyNumber": company_number,
            "CompanyName": company_name,
            "SearchQuery": query,
            "SourceURL": item["SourceURL"],
        })

    # Salvez URL-urile intr-un fisier CSV
    save_discovered_urls(results, output_csv)

    print(f"Rezultate Brave: {len(search_results)}")

    return results