from save_discovered_urls import save_discovered_urls


def main():
    # Pregatesc cele 5 rezultate reale obtinute prin Brave
    results = [
        {
            "CompanyNumber": "02978741",
            "CompanyName": "BEST WINDINGS LIMITED",
            "SearchQuery": "BEST WINDINGS LIMITED VAT",
            "SourceURL": "http://www.vat-lookup.co.uk/verify/vat_check.php/VATNumber/GB638026737",
        },
        {
            "CompanyNumber": "02978741",
            "CompanyName": "BEST WINDINGS LIMITED",
            "SearchQuery": "BEST WINDINGS LIMITED VAT",
            "SourceURL": "https://www.onlinefilings.co.uk/company/profile/02978741-best-windings-limited/",
        },
        {
            "CompanyNumber": "02978741",
            "CompanyName": "BEST WINDINGS LIMITED",
            "SearchQuery": "BEST WINDINGS LIMITED VAT",
            "SourceURL": "https://find-and-update.company-information.service.gov.uk/company/02978741",
        },
        {
            "CompanyNumber": "02978741",
            "CompanyName": "BEST WINDINGS LIMITED",
            "SearchQuery": "BEST WINDINGS LIMITED VAT",
            "SourceURL": "https://find-and-update.company-information.service.gov.uk/company/02978741/officers",
        },
        {
            "CompanyNumber": "02978741",
            "CompanyName": "BEST WINDINGS LIMITED",
            "SearchQuery": "BEST WINDINGS LIMITED VAT",
            "SourceURL": "https://creditsafe.com/business-index/en-ie/company/preformed-windings-limited-uk18225740",
        },
    ]

    # Salvez rezultatele intr-un CSV separat
    save_discovered_urls(
        results,
        "data/processed/vat_discovered_urls_brave_test.csv",
    )


if __name__ == "__main__":
    main()