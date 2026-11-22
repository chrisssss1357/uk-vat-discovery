
import csv
import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path


ATTEMPTS_PATH = Path("data/processed/brave_api_attempts.csv")

OUTPUT_PATH = Path(
    "data/processed/brave_vat_candidates.csv"
)

SUMMARY_PATH = Path(
    "data/processed/brave_vat_extraction_summary.json"
)

FIELDS = [
    "CompanyNumber",
    "CompanyName",
    "SearchQuery",
    "VATCandidate",
    "SourceURL",
    "SourceTitle",
    "EvidenceField",
    "EvidenceSnippet",
    "AttemptID",
    "ExtractionStatus",
]

# Caut numere VAT de 9 cifre, cu sau fara prefix GB.
# Permit spatii si cratime intre grupurile de cifre.
VAT_PATTERN = re.compile(
    r"(?<![A-Za-z0-9])"
    r"(?:GB[\s\-]*)?"
    r"(\d{3}[\s\-]*\d{4}[\s\-]*\d{2})"
    r"(?![A-Za-z0-9])",
    re.IGNORECASE,
)

# Caut indicii textuale despre inregistrarea TVA.
VAT_CONTEXT_PATTERN = re.compile(
    r"\b("
    r"VAT|V\.A\.T\.|"
    r"VALUE[\s\-]+ADDED[\s\-]+TAX|"
    r"VAT[\s\-]+REGISTRATION|"
    r"VAT[\s\-]+NUMBER|"
    r"VAT[\s\-]+NO"
    r")\b",
    re.IGNORECASE,
)


def read_csv(path):
    # Citesc jurnalul incercarilor Brave.
    with path.open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        return list(csv.DictReader(file))


def normalize_vat(raw_value):
    # Pastrez exclusiv cele noua cifre.
    digits = re.sub(r"\D", "", raw_value)

    if len(digits) != 9:
        return None

    return "GB" + digits


def extract_from_text(text):
    # Extrag candidatii si pastrez contextul aparitiei.
    if not isinstance(text, str) or not text:
        return []

    candidates = []

    for match in VAT_PATTERN.finditer(text):
        vat = normalize_vat(match.group(0))

        if vat is None:
            continue

        start = max(0, match.start() - 100)
        end = min(len(text), match.end() + 100)

        snippet = text[start:end].strip()

        # Accept numerele cu prefix GB sau cu context VAT.
        has_gb_prefix = bool(
            re.match(
                r"GB[\s\-]*\d",
                match.group(0),
                re.IGNORECASE,
            )
        )

        has_vat_context = bool(
            VAT_CONTEXT_PATTERN.search(snippet)
        )

        if not has_gb_prefix and not has_vat_context:
            continue

        candidates.append((vat, snippet))

    return candidates


def extract_result_fields(result):
    # Analizez campurile textuale uzuale Brave.
    fields = []

    for field in ("title", "description", "url"):
        value = result.get(field)

        if isinstance(value, str) and value:
            fields.append((field, value))

    # Brave poate furniza si continut suplimentar.
    extra_snippets = result.get("extra_snippets", [])

    if isinstance(extra_snippets, list):
        for index, value in enumerate(extra_snippets):
            if isinstance(value, str):
                fields.append(
                    (f"extra_snippets[{index}]", value)
                )

    return fields


def main():
    # Verific existenta jurnalului.
    if not ATTEMPTS_PATH.is_file():
        raise FileNotFoundError(ATTEMPTS_PATH)

    attempts = read_csv(ATTEMPTS_PATH)

    successes = [
        row for row in attempts
        if row["Status"] == "success"
    ]

    # Elimin eventualele evenimente success duplicate.
    unique_successes = {}

    for row in successes:
        unique_successes[row["AttemptID"]] = row

    records = []
    processed_responses = 0
    total_search_results = 0
    results_with_candidates = 0

    for attempt in unique_successes.values():
        response_path = Path(attempt["ResponseFile"])

        # Nu ignor raspunsurile lipsa sau invalide.
        if not response_path.is_file():
            raise FileNotFoundError(response_path)

        with response_path.open(
            "r", encoding="utf-8"
        ) as file:
            data = json.load(file)

        web = data.get("web", {})

        if not isinstance(web, dict):
            raise ValueError(
                f"Structura web invalida: {response_path}"
            )

        results = web.get("results", [])

        if not isinstance(results, list):
            raise ValueError(
                f"Structura results invalida: {response_path}"
            )

        processed_responses += 1
        total_search_results += len(results)

        for result in results:
            if not isinstance(result, dict):
                continue

            source_url = result.get("url", "")
            source_title = result.get("title", "")

            result_has_candidate = False

            for field_name, field_text in extract_result_fields(
                result
            ):
                extracted = extract_from_text(field_text)

                for vat, snippet in extracted:
                    result_has_candidate = True

                    records.append({
                        "CompanyNumber": attempt["CompanyNumber"],
                        "CompanyName": attempt["CompanyName"],
                        "SearchQuery": attempt["SearchQuery"],
                        "VATCandidate": vat,
                        "SourceURL": source_url,
                        "SourceTitle": source_title,
                        "EvidenceField": field_name,
                        "EvidenceSnippet": snippet,
                        "AttemptID": attempt["AttemptID"],
                        "ExtractionStatus": "unverified",
                    })

            if result_has_candidate:
                results_with_candidates += 1

    # Elimin doar aparitiile identice.
    # Pastrez dovezile diferite pentru acelasi VAT.
    seen = set()
    unique_records = []

    for record in records:
        identity = (
            record["CompanyNumber"],
            record["VATCandidate"],
            record["SourceURL"],
            record["EvidenceField"],
            record["EvidenceSnippet"],
        )

        if identity in seen:
            continue

        seen.add(identity)
        unique_records.append(record)

    # Salvez rezultatele intr-un fisier CSV nou.
    OUTPUT_PATH.parent.mkdir(
        parents=True, exist_ok=True
    )

    with OUTPUT_PATH.open(
        "w", encoding="utf-8-sig", newline=""
    ) as file:
        writer = csv.DictWriter(
            file, fieldnames=FIELDS
        )
        writer.writeheader()
        writer.writerows(unique_records)

    companies_with_candidates = {
        row["CompanyNumber"]
        for row in unique_records
    }

    distinct_pairs = {
        (
            row["CompanyNumber"],
            row["VATCandidate"],
        )
        for row in unique_records
    }

    candidates_per_company = Counter(
        company_number
        for company_number, vat in distinct_pairs
    )

    summary = {
        "GeneratedAtUTC": datetime.now(
            timezone.utc
        ).isoformat(),
        "ResponsesProcessed": processed_responses,
        "SearchResultsAnalyzed": total_search_results,
        "SearchResultsWithCandidates": results_with_candidates,
        "EvidenceRecords": len(unique_records),
        "DistinctCompanyVATPairs": len(distinct_pairs),
        "CompaniesWithCandidates": len(
            companies_with_candidates
        ),
        "CompaniesWithMultipleCandidates": sum(
            count > 1
            for count in candidates_per_company.values()
        ),
        "CandidateStatus": "unverified",
    }

    with SUMMARY_PATH.open(
        "w", encoding="utf-8"
    ) as file:
        json.dump(
            summary,
            file,
            ensure_ascii=False,
            indent=2,
        )

    print("\nEXTRAGERE VAT DIN BRAVE")
    print(
        "Raspunsuri procesate:",
        processed_responses,
    )
    print(
        "Rezultate web analizate:",
        total_search_results,
    )
    print(
        "Rezultate cu candidati:",
        results_with_candidates,
    )
    print(
        "Inregistrari de dovezi:",
        len(unique_records),
    )
    print(
        "Perechi companie-VAT distincte:",
        len(distinct_pairs),
    )
    print(
        "Companii cu candidati:",
        len(companies_with_candidates),
    )
    print(
        "Companii cu mai multi candidati:",
        summary["CompaniesWithMultipleCandidates"],
    )

    print("\nFisier candidati:", OUTPUT_PATH)
    print("Fisier sumar:", SUMMARY_PATH)
    print("\nEXTRAGERE FINALIZATA")


if __name__ == "__main__":
    main()