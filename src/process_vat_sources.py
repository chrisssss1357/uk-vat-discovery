import csv
import socket
from pathlib import Path
from extract_vat_from_html import extract_vat_from_html
from log_vat_search import log_vat_search
from urllib.parse import urlsplit
from fetch_webpage import fetch_webpage
from urllib.error import HTTPError, URLError


def load_vat_sources(csv_path):
    # Definesc lista in care pastrez sursele
    sources = []

    # Deschid fisierul CSV cu sursele de analizat
    with Path(csv_path).open("r", newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)

        # Verific daca exista toate coloanele necesare
        required_columns = {
            "CompanyNumber",
            "CompanyName",
            "SourceType",
            "SourceURL",
        }

        if not required_columns.issubset(reader.fieldnames or []):
            raise ValueError("Fisierul CSV nu contine coloanele necesare.")

        # Parcurg fiecare sursa din fisier
        for row in reader:
            # Ignor randurile fara URL sau nume de companie
            if not row["SourceURL"].strip() or not row["CompanyName"].strip():
                continue

            # Pastrez informatiile necesare analizei
            sources.append(
                {
                    "CompanyNumber": row["CompanyNumber"].strip(),
                    "CompanyName": row["CompanyName"].strip(),
                    "SourceType": row["SourceType"].strip(),
                    "SourceURL": row["SourceURL"].strip(),
                }
            )
    return sources


def process_vat_sources(csv_path):
    # Incarc lista companiilor si a surselor
    sources = load_vat_sources(csv_path)

    # Identific directorul principal al proiectului
    project_root = Path(__file__).resolve().parent.parent

    # Parcurg fiecare companie din lista
    for source in sources:
        # Extrag informatiile companiei
        company_number = source["CompanyNumber"]
        company_name = source["CompanyName"]
        source_type = source["SourceType"]
        source_url = source["SourceURL"]

        # Afisez compania pe care o analizez
        print(f"\nProcessing: {company_name}")

        
        # Verific daca sursa este o pagina web publica
        is_web_url = urlsplit(source_url).scheme.lower() in ("http", "https")

        # Pregatesc adresa folosita pentru dovezile VAT
        if is_web_url:
            evidence_url = source_url
        else:
            # Identific fisierul HTML local
            html_path = project_root / source_url
            evidence_url = html_path.resolve().as_uri()

        # Incerc sa obtin continutul HTML
        try:
            if is_web_url:
                # Descarc pagina web folosind modulul existent
                html = fetch_webpage(source_url)
            else:
                # Citesc fisierul HTML demonstrativ
                html = html_path.read_text(encoding="utf-8")

        
        except HTTPError as error:
            # Identific eroarea returnata de serverul web
            print(f"HTTP Error {error.code}: {source_url}")

            # Diferentiez accesul blocat de alte erori HTTP
            if error.code == 403:
                discovery_status = "access_blocked"
            else:
                discovery_status = "http_error"

            # Salvez eroarea in jurnalul de cercetare
            log_vat_search(
                company_number=company_number,
                company_name=company_name,
                source_type=source_type,
                source_url=evidence_url,
                discovery_status=discovery_status,
                vat_candidate="",
                verification_status="not_checked",
                notes=f"HTTP {error.code}; pagina nu a fost analizata",
            )

            # Continui cu urmatoarea companie
            continue


        except (URLError, TimeoutError, socket.timeout) as error:
            # Identific eroarea de conexiune
            print(f"Eroare de conexiune: {source_url}")
            print(f"Detalii: {error}")

            # Salvez eroarea in jurnal
            log_vat_search(
                company_number=company_number,
                company_name=company_name,
                source_type=source_type,
                source_url=evidence_url,
                discovery_status="connection_error",
                vat_candidate="",
                verification_status="not_checked",
                notes=f"Eroare de conexiune: {error}",
            )

            # Continui cu urmatoarea companie
            continue


        except ValueError as error:
            # Identific sursele web respinse la validare
            if not is_web_url:
                raise

            # Afisez motivul respingerii sursei
            print(f"Sursa web respinsa: {source_url}")
            print(f"Detalii: {error}")

            # Salvez rezultatul validarii in jurnal
            log_vat_search(
                company_number=company_number,
                company_name=company_name,
                source_type=source_type,
                source_url=evidence_url,
                discovery_status="source_rejected",
                vat_candidate="",
                verification_status="not_checked",
                notes=f"Sursa web respinsa: {error}",
            )

            # Continui cu urmatoarea companie
            continue

        except FileNotFoundError:
            # Afisez eroarea pentru fisierul lipsa
            print(f"Fisier HTML inexistent: {source_url}")

            # Inregistrez eroarea in jurnal
            log_vat_search(
                company_number=company_number,
                company_name=company_name,
                source_type=source_type,
                source_url=evidence_url,
                discovery_status="source_error",
                vat_candidate="",
                verification_status="not_checked",
                notes="DEMO ONLY; fisier HTML inexistent",
            )

            # Continui procesarea urmatoarei companii
            continue

        # Extrag candidatii VAT din pagina HTML
        evidence = extract_vat_from_html(
            html,
            evidence_url,
            company_name=company_name,
        )

        # Afisez numarul candidatilor identificati
        print(f"VAT candidates found: {len(evidence)}")


        # Verific daca pagina nu contine candidati VAT
        if not evidence:
            # Afisez rezultatul cautarii
            print("Nu am identificat niciun candidat VAT.")

            # Salvez rezultatul negativ in jurnal
            log_vat_search(
                company_number=company_number,
                company_name=company_name,
                source_type=source_type,
                source_url=evidence_url,
                discovery_status="not_found",
                vat_candidate="",
                verification_status="not_checked",
                notes="DEMO ONLY; pagina analizata fara candidati VAT",
            )

            # Continui cu urmatoarea companie
            continue

        # Parcurg candidatii identificati
        for item in evidence:
            # Afisez informatiile candidatului
            print(f"VAT: {item['VATCandidate']}")
            print(f"Checksum valid: {item['ChecksumValid']}")
            print(f"Ownership risk: {item['OwnershipRisk']}")

            # Salvez candidatul in jurnal
            log_vat_search(
                company_number=company_number,
                company_name=company_name,
                source_type=source_type,
                source_url=evidence_url,
                discovery_status="candidate_found",
                vat_candidate=item["VATCandidate"],
                verification_status="not_checked",
                notes=(
                    "DEMO ONLY; "
                    f"Classification: {item['Classification']}; "
                    f"Checksum valid: {item['ChecksumValid']}; "
                    f"Ownership risk: {item['OwnershipRisk']}"
                ),
            )

    # Returnez lista surselor pregatite
    return sources