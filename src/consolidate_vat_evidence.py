import csv
from pathlib import Path


def consolidate_vat_evidence(candidates_csv, evidence_csv, output_csv):
    # Pregatesc fisierele utilizate
    candidates_path = Path(candidates_csv)
    evidence_path = Path(evidence_csv)
    output_path = Path(output_csv)

    # Citesc candidatii VAT descoperiti
    with candidates_path.open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        candidates = list(csv.DictReader(file))

    # Citesc dovezile documentate manual
    with evidence_path.open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        manual_evidence = list(csv.DictReader(file))

    # Indexez dovezile dupa companie si numarul VAT
    evidence_index = {}

    for evidence in manual_evidence:
        key = (
            evidence["CompanyNumber"],
            evidence["VATNumber"],
        )

        evidence_index[key] = evidence

    # Pregatesc raportul consolidat
    results = []

    for candidate in candidates:
        company_number = candidate["CompanyNumber"]
        vat_number = candidate["VATNumber"]

        # Caut dovezi pentru candidatul analizat
        key = (company_number, vat_number)
        evidence = evidence_index.get(key)

        # Pastrez informatiile initiale
        result = candidate.copy()

        if evidence:
            # Adaug dovezile manuale existente
            result["EvidenceStatus"] = evidence["EvidenceStatus"]
            result["OwnershipAssessment"] = evidence[
                "OwnershipAssessment"
            ]
            result["EvidenceSourceURL"] = evidence["SourceURL"]
            result["EvidenceType"] = evidence["EvidenceType"]

        else:
            # Nu atribui dovezi unui candidat fara confirmare
            result["EvidenceStatus"] = "url_only"
            result["OwnershipAssessment"] = "unconfirmed"
            result["EvidenceSourceURL"] = ""
            result["EvidenceType"] = ""

        # Pastrez statusul HMRC din raportul initial
        results.append(result)

    # Stabilesc coloanele raportului
    fieldnames = list(candidates[0].keys()) + [
        "EvidenceStatus",
        "OwnershipAssessment",
        "EvidenceSourceURL",
        "EvidenceType",
    ]

    # Creez directorul de iesire
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Salvez raportul consolidat
    with output_path.open(
        "w", encoding="utf-8-sig", newline=""
    ) as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    # Afisez rezumatul
    print(f"Candidati consolidati: {len(results)}")

    for result in results:
        print(
            f"{result['CompanyName']} | "
            f"{result['VATNumber']} | "
            f"EvidenceStatus: {result['EvidenceStatus']} | "
            f"OwnershipAssessment: {result['OwnershipAssessment']} | "
            f"HMRC: {result['VerificationStatus']}"
        )

    print(f"Fisier creat: {output_path}")

    return results