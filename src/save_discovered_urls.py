import csv
from pathlib import Path


def save_discovered_urls(results, output_csv):
    # Stabilesc coloanele fisierului CSV
    fieldnames = [
        "CompanyNumber",
        "CompanyName",
        "SearchQuery",
        "SourceURL",
    ]

    # Pregatesc fisierul de iesire
    output_path = Path(output_csv)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Incarc rezultatele salvate anterior
    existing_results = []

    if output_path.exists():
        with output_path.open("r", encoding="utf-8-sig", newline="") as file:
            reader = csv.DictReader(file)

            # Verific structura fisierului existent
            if reader.fieldnames != fieldnames:
                raise ValueError("Structura CSV existenta nu este compatibila.")

            existing_results = list(reader)

    # Combin rezultatele existente cu cele noi
    all_results = existing_results + results

    # Elimin URL-urile duplicate pentru aceeasi companie
    unique_results = []
    seen = set()

    for result in all_results:
        key = (
            result["CompanyNumber"].strip(),
            result["SourceURL"].strip(),
        )

        if key in seen:
            continue

        seen.add(key)
        unique_results.append({
            field: result[field] for field in fieldnames
        })

    # Salvez lista completa fara duplicate
    with output_path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(unique_results)

    # Afisez rezultatele procesarii
    new_urls = len(unique_results) - len(existing_results)

    print(f"URL-uri existente: {len(existing_results)}")
    print(f"URL-uri noi adaugate: {new_urls}")
    print(f"Total URL-uri unice: {len(unique_results)}")
    print(f"Fisier actualizat: {output_path}")