import csv
from pathlib import Path
from urllib.error import HTTPError, URLError

from brave_search import brave_search
from brave_search_log import (
    log_brave_search,
    was_brave_search_completed,
)
from build_vat_search_queries import build_vat_search_queries
from save_discovered_urls import save_discovered_urls


def batch_discover_urls_brave(
    input_csv,
    output_csv,
    max_companies=3,
    max_new_requests=3,
    log_csv="data/processed/brave_search_log.csv",
):
    # Verific limitele de procesare
    if max_companies < 1:
        raise ValueError("max_companies trebuie sa fie pozitiv.")

    if max_new_requests < 0:
        raise ValueError("max_new_requests nu poate fi negativ.")

    # Citesc companiile din esantion
    with Path(input_csv).open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        reader = csv.DictReader(file)

        required = {"CompanyNumber", "CompanyName"}

        if not required.issubset(reader.fieldnames or []):
            raise ValueError("Lipsesc coloanele necesare din CSV.")

        companies = list(reader)

    # Selectez companiile pentru procesare
    selected_companies = companies[:max_companies]

    # Initializez contoarele
    requests_attempted = 0
    completed = 0
    skipped = 0
    failed = 0

    print(f"Companii selectate: {len(selected_companies)}")
    print(f"Limita cereri API noi: {max_new_requests}")

    # Procesez fiecare companie selectata
    for index, company in enumerate(selected_companies, start=1):
        company_number = company["CompanyNumber"].strip()
        company_name = company["CompanyName"].strip()

        # Construiesc interogarea VAT
        query = build_vat_search_queries(company_name)[0]

        # Omit interogarile deja finalizate
        if was_brave_search_completed(
            company_number, query, log_csv
        ):
            print(f"[{index}] OMIT: {company_name}")
            skipped += 1
            continue

        # Respect limita cererilor API noi
        if requests_attempted >= max_new_requests:
            print("Limita de cereri API a fost atinsa.")
            break

        print(f"[{index}] CAUT: {company_name}")

        # Contorizez tentativa inainte de apelul API
        requests_attempted += 1

        try:
            # Trimit o singura cerere catre Brave
            search_results = brave_search(query, count=5)

            # Pregatesc URL-urile descoperite
            results = []

            for item in search_results:
                results.append({
                    "CompanyNumber": company_number,
                    "CompanyName": company_name,
                    "SearchQuery": query,
                    "SourceURL": item["SourceURL"],
                })

            # Salvez URL-urile si inregistrez cautarea
            save_discovered_urls(results, output_csv)

            log_brave_search(
                company_number,
                company_name,
                query,
                len(search_results),
                log_csv,
            )

            completed += 1

        except (HTTPError, URLError, TimeoutError) as error:
            # Raportez eroarea fara sa marchez cautarea ca finalizata
            print(f"EROARE API: {type(error).__name__}")
            failed += 1

            # Oprirea previne repetarea cererilor dupa o eroare
            break

        except (OSError, ValueError, KeyError) as error:
            # Raportez erorile de procesare sau salvare
            print(f"EROARE PROCESARE: {type(error).__name__}: {error}")
            failed += 1
            break

    # Afisez rezumatul executiei
    print("\nRezumat procesare:")
    print(f"Cereri API incercate: {requests_attempted}")
    print(f"Interogari finalizate: {completed}")
    print(f"Interogari omise: {skipped}")
    print(f"Erori: {failed}")