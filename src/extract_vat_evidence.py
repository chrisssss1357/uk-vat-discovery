import re

# Definesc expresiile care marcheaza o sectiune de operator
OPERATOR_SECTION_PATTERN = re.compile(
    r"\b(?:website|site)\s+operated\s+by\b"
    r"|\b(?:website|site)\s+operator\b"
    r"|\bwebsite\s+owner\b",
    re.IGNORECASE,
)

# Identific liniile care par sa contina denumiri juridice
COMPANY_NAME_PATTERN = re.compile(
    r"^[A-Z][A-Z0-9&().,' /-]*\s+(?:LIMITED|LTD)\.?$",
    re.IGNORECASE,
)

from analyze_vat_candidates import analyze_vat_candidates
from assess_vat_ownership import assess_vat_ownership


def extract_vat_evidence(
    text,
    source_url,
    company_name="",
    context_size=100,
):
    # Extrag candidatii VAT si rezultatele checksum
    candidates = analyze_vat_candidates(text)

    # Pregatesc lista dovezilor identificate
    evidence = []

    # Analizez fiecare candidat separat
    for candidate in candidates:
        vat_number = candidate["VATCandidate"]
        digits = vat_number[2:]

        # Construiesc un tipar care permite spatii si cratime
        digit_pattern = r"[\s-]*".join(digits)

        # Accept si prefixul GB, daca apare in text
        pattern = re.compile(
            r"(?<![A-Za-z0-9])(?:GB[\s-]*)?"
            + digit_pattern
            + r"(?![A-Za-z0-9])",
            re.IGNORECASE,
        )

        # Caut toate aparitiile candidatului in text
        for match in pattern.finditer(text):
            # Stabilesc limitele fragmentului de context
            start = max(0, match.start() - context_size)
            end = min(len(text), match.end() + context_size)

            # Pastrez contextul aparitiei
            context = text[start:end].strip()

            # Identific linia in care apare numarul VAT
            line_start = text.rfind("\n", 0, match.start()) + 1
            line_end = text.find("\n", match.end())

            if line_end == -1:
                line_end = len(text)

            matched_line = text[line_start:line_end].strip()

            # Identific sectiunea delimitata de linii goale
            section_start = line_start
            section_end = line_end

            # Extind sectiunea spre inceputul textului
            while section_start > 0:
                previous_end = section_start - 1
                previous_start = text.rfind(
                    "\n", 0, previous_end
                ) + 1

                previous_line = text[
                    previous_start:previous_end
                ]

                if not previous_line.strip():
                    break

                section_start = previous_start

            # Extind sectiunea spre sfarsitul textului
            while section_end < len(text):
                next_start = section_end + 1
                next_end = text.find("\n", next_start)

                if next_end == -1:
                    next_end = len(text)

                next_line = text[next_start:next_end]

                if not next_line.strip():
                    break

                section_end = next_end

            
            # Extrag sectiunea delimitata de linii goale
            local_section = text[
                section_start:section_end
            ]

            # Identific pozitia candidatului in sectiune
            relative_position = match.start() - section_start

            # Caut inceputurile sectiunilor de operator
            operator_markers = list(
                OPERATOR_SECTION_PATTERN.finditer(local_section)
            )

            # Identific ultimul marcaj de operator anterior candidatului
            previous_operator_marker = None

            for marker in operator_markers:
                if marker.start() <= relative_position:
                    previous_operator_marker = marker.start()

            if previous_operator_marker is not None:
                # Analizez doar partea de dupa marcajul operatorului
                local_section = local_section[
                    previous_operator_marker:
                ]
            elif operator_markers:
                # Exclud informatiile despre operator aflate dupa candidat
                local_section = local_section[
                    :operator_markers[0].start()
                ]

            # Elimin spatiile suplimentare din sectiunea selectata
            local_section = local_section.strip()

            
            # Identific denumirile juridice din sectiunea locala
            company_lines = []

            for line in local_section.splitlines():
                stripped_line = line.strip()

                if COMPANY_NAME_PATTERN.fullmatch(stripped_line):
                    company_lines.append(stripped_line)

            # Identific ultima companie mentionata inaintea VAT-ului
            prefix_before_vat = text[
                section_start:match.start()
            ]

            preceding_companies = []

            for line in prefix_before_vat.splitlines():
                stripped_line = line.strip()

                if COMPANY_NAME_PATTERN.fullmatch(stripped_line):
                    preceding_companies.append(stripped_line)

            # Evaluez mai intai indiciile despre operator
            ownership_risk = assess_vat_ownership(
                local_section,
                company_name,
            )

            # Evit atribuirea unui VAT unei alte companii
            if preceding_companies:
                last_company = preceding_companies[-1]

                if last_company.upper() != company_name.upper():
                    if ownership_risk != "operator_vat":
                        ownership_risk = "unknown"

            # Pastrez dovezile si evaluarea preliminara
            evidence.append({
                "VATCandidate": vat_number,
                "SourceURL": source_url,
                "MatchedText": match.group(),
                "Context": context,
                "Classification": candidate["Classification"],
                "ChecksumValid": candidate["ChecksumValid"],
                "OwnershipRisk": ownership_risk,
            })

    # Returnez toate aparitiile identificate
    return evidence


if __name__ == "__main__":
    # Pregatesc un exemplu de pagina web
    sample_text = """
    EAST CLOSE FARMS LIMITED
    Company Number: 12784998

    Company information provided by FormationData.

    Website operator VAT: GB496785415
    """

    # Definesc sursa si compania investigata
    source_url = "https://example.com/company/east-close-farms"
    company_name = "EAST CLOSE FARMS LIMITED"

    # Extrag dovezile si evaluez riscul de atribuire
    results = extract_vat_evidence(
        sample_text,
        source_url,
        company_name=company_name,
    )

    # Afisez rezultatele
    for result in results:
        print("\nVAT Candidate:", result["VATCandidate"])
        print("Source URL:", result["SourceURL"])
        print("Matched Text:", result["MatchedText"])
        print("Context:", result["Context"])
        print("Classification:", result["Classification"])
        print("Checksum Valid:", result["ChecksumValid"])
        print("Ownership Risk:", result["OwnershipRisk"])