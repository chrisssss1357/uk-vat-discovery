import csv
import html
import json
import re
from collections import Counter
from pathlib import Path
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parent.parent

QUERIES_PATH = ROOT / "data/processed/brave_queries_v2.csv"
ATTEMPTS_PATH = ROOT / "data/processed/brave_api_attempts_v2.csv"
RESPONSE_DIR = ROOT / "data/raw/brave_responses_v2"

OUTPUT_PATH = ROOT / "data/processed/vat_candidates_v2.csv"
REPORT_PATH = ROOT / "reports/generated/vat_candidates_v2_report.json"

FIELDS = [
    "CompanyNumber",
    "CompanyName",
    "Postcode",
    "Strategy",
    "SearchQuery",
    "AttemptID",
    "VATCandidate",
    "VATRaw",
    "SourceDomain",
    "SourceURL",
    "SourceTitle",
    "SourceDescription",
    "FoundIn",
    "SourceCompanyNumber",
    "CompanyNumberMatch",
    "AssociationStatus",
]

VAT_PATTERN = re.compile(
    r"(?<![A-Za-z0-9])(?:GB[\s.\-]*)?"
    r"(\d{3}[\s.\-]*(?:\d{4}[\s.\-]*\d{2}|\d{3}[\s.\-]*\d{3}))"
    r"(?![A-Za-z0-9])",
    re.IGNORECASE,
)

LABELED_VAT_PATTERN = re.compile(
    r"\b(?:VAT(?:\s+(?:registration|reg(?:istration)?|number|no|id))?"
    r"|VATNumber)\b"
    r"[\s:#=/\-]*(?:GB[\s.\-]*)?"
    r"(\d{3}[\s.\-]*(?:\d{4}[\s.\-]*\d{2}|\d{3}[\s.\-]*\d{3}))"
    r"(?!\d)",
    re.IGNORECASE,
)

COMPANY_NUMBER_PATTERN = re.compile(
    r"\b(?:company\s+(?:registration\s+)?number|"
    r"companies\s+house\s+number|company\s+no\.?)"
    r"\s*[:#]?\s*([A-Z]{0,2}\d{6,8})\b",
    re.IGNORECASE,
)


def read_csv(path):
    with path.open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        return list(csv.DictReader(file))


def query_key(row):
    return (
        row["CompanyNumber"].strip(),
        row["SearchQuery"].strip(),
    )


def normalize_text(value):
    return html.unescape(str(value or ""))


def extract_vats(text, require_label=False):
    text = normalize_text(text)

    pattern = (
        LABELED_VAT_PATTERN
        if require_label
        else VAT_PATTERN
    )

    found = {}

    for match in pattern.finditer(text):
        digits = re.sub(r"\D", "", match.group(1))

        if len(digits) != 9:
            continue

        vat = "GB" + digits

        found[vat] = match.group(0)

    return found


def source_company_number(description):
    text = normalize_text(description)

    match = COMPANY_NUMBER_PATTERN.search(text)

    if match:
        return match.group(1).upper()

    return ""


def main():
    if OUTPUT_PATH.exists() or REPORT_PATH.exists():
        raise FileExistsError(
            "Exista deja rezultate V2. "
            "Nu le suprascriu automat."
        )

    queries = read_csv(QUERIES_PATH)
    attempts = read_csv(ATTEMPTS_PATH)

    query_lookup = {
        query_key(row): row
        for row in queries
    }

    successful = [
        row for row in attempts
        if row["Status"] == "success"
    ]

    output = []
    seen = {}
    counters = Counter()
    missing = []

    for attempt in successful:
        key = query_key(attempt)

        if key not in query_lookup:
            missing.append({
                "AttemptID": attempt["AttemptID"],
                "Reason": "query_not_found",
            })
            continue

        query = query_lookup[key]

        attempt_id = attempt["AttemptID"]
        company_number = attempt["CompanyNumber"]

        response_path = RESPONSE_DIR / (
            f"{company_number}_{attempt_id}.json"
        )

        if not response_path.exists():
            missing.append({
                "AttemptID": attempt_id,
                "Reason": "response_not_found",
            })
            continue

        with response_path.open(
            "r", encoding="utf-8"
        ) as file:
            data = json.load(file)

        results = data.get("web", {}).get(
            "results", []
        )

        if not isinstance(results, list):
            raise ValueError(
                f"web.results invalid: {response_path}"
            )

        counters["responses_processed"] += 1
        counters["web_results"] += len(results)

        for result in results:
            title = normalize_text(
                result.get("title", "")
            )

            description = normalize_text(
                result.get("description", "")
            )

            url = normalize_text(
                result.get("url", "")
            )

            domain = (
                urlparse(url).hostname or ""
            ).lower()

            sources = {
                "title": extract_vats(title),
                "description": extract_vats(
                    description
                ),
                "url": extract_vats(
                    unquote(url),
                    require_label=True,
                ),
            }

            snippets = result.get("extra_snippets", [])
            if not isinstance(snippets, list):
                raise ValueError("extra_snippets invalid")
            for index, snippet in enumerate(snippets):
                if not isinstance(snippet, str):
                    raise ValueError("extra_snippet invalid")
                sources[f"extra_snippets[{index}]"] = extract_vats(snippet)

            vat_evidence = {}

            for field, candidates in sources.items():
                for vat, raw in candidates.items():
                    item = vat_evidence.setdefault(
                        vat,
                        {"fields": [], "raw": raw},
                    )

                    item["fields"].append(field)

            # Asociez numarul doar cu un VAT unic din acelasi camp.
            texts = {"title": title, "description": description,
                     "url": unquote(url)}
            texts.update({f"extra_snippets[{i}]": normalize_text(t)
                          for i, t in enumerate(snippets)})
            all_numbers = {m.group(1).upper() for t in texts.values()
                           for m in COMPANY_NUMBER_PATTERN.finditer(t)}
            for vat, evidence in vat_evidence.items():
                dedupe_key = (attempt_id, url, vat)
                local_numbers = {m.group(1).upper()
                                 for field in evidence["fields"]
                                 if len(sources[field]) == 1
                                 for m in COMPANY_NUMBER_PATTERN.finditer(texts[field])}
                page_company_number = (next(iter(local_numbers))
                                       if len(local_numbers) == 1 and local_numbers == all_numbers
                                       else "")
                number_match = ("match" if page_company_number == company_number
                                else "mismatch" if page_company_number else "unknown")

                if number_match == "mismatch":
                    association = "identity_mismatch_candidate"
                elif number_match == "match":
                    association = "company_number_match"
                else:
                    association = "requires_review"

                row = {
                    "CompanyNumber": company_number,
                    "CompanyName": query["CompanyName"],
                    "Postcode": query.get("Postcode", ""),
                    "Strategy": query["Strategy"],
                    "SearchQuery": attempt["SearchQuery"],
                    "AttemptID": attempt_id,
                    "VATCandidate": vat,
                    "VATRaw": evidence["raw"],
                    "SourceDomain": domain,
                    "SourceURL": url,
                    "SourceTitle": title,
                    "SourceDescription": description + "\n" + "\n".join(
                        f"extra_snippets[{i}]: {snippets[i]}"
                        for i in range(len(snippets))
                        if f"extra_snippets[{i}]" in evidence["fields"]
                    ) if any(f.startswith("extra_snippets[") for f in evidence["fields"]) else description,
                    "FoundIn": "|".join(
                        evidence["fields"]
                    ),
                    "SourceCompanyNumber": page_company_number,
                    "CompanyNumberMatch": number_match,
                    "AssociationStatus": association,
                }
                # Pastrez dovezile repetate fara sa confirm identitati contradictorii.
                if dedupe_key in seen:
                    old = seen[dedupe_key]
                    for field in ("SourceTitle", "SourceDescription", "VATRaw"):
                        if row[field] and row[field] != old[field]:
                            old[field] += "\n" + row[field]
                    old["FoundIn"] = "|".join(dict.fromkeys(
                        (old["FoundIn"] + "|" + row["FoundIn"]).split("|")))
                    if old["SourceCompanyNumber"] != row["SourceCompanyNumber"]:
                        old.update(SourceCompanyNumber="", CompanyNumberMatch="unknown",
                                   AssociationStatus="requires_review")
                else:
                    seen[dedupe_key] = row
                    output.append(row)

    counters["candidates_extracted"] = len(output)
    for row in output:
        counters[f'association_{row["AssociationStatus"]}'] += 1

    report = {
        "successful_attempts": len(successful),
        "responses_processed": counters[
            "responses_processed"
        ],
        "web_results": counters["web_results"],
        "candidate_evidence_rows": len(output),
        "unique_company_vat_pairs": len({
            (
                row["CompanyNumber"],
                row["VATCandidate"],
            )
            for row in output
        }),
        "companies_with_candidates": len({
            row["CompanyNumber"]
            for row in output
        }),
        "association_statuses": {
            key.removeprefix("association_"): value
            for key, value in counters.items()
            if key.startswith("association_")
        },
        "missing_responses_or_queries": missing,
        "api_requests": 0,
    }

    print(
        "\n=== RAPORT EXTRAGERE VAT V2 ==="
    )

    print(
        json.dumps(
            report,
            indent=2,
            ensure_ascii=False,
        )
    )

    if missing:
        raise RuntimeError(
            "Exista raspunsuri sau interogari lipsa. "
            "Nu salvez rezultate partiale."
        )

    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    # Creez directorul destinat rapoartelor generate.
    REPORT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with OUTPUT_PATH.open(
        "x", encoding="utf-8-sig", newline=""
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=FIELDS,
        )
        writer.writeheader()
        writer.writerows(output)

    with REPORT_PATH.open(
        "x", encoding="utf-8"
    ) as file:
        json.dump(
            report,
            file,
            indent=2,
            ensure_ascii=False,
        )

    print("\nFisiere generate:")
    print(OUTPUT_PATH)
    print(REPORT_PATH)
    print("Apeluri API efectuate: 0")


if __name__ == "__main__":
    main()