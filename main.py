import sys
from pathlib import Path
from urllib.error import HTTPError

# Adaug directorul src pentru a putea importa modulele proiectului
sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

# Import modulele proiectului dupa configurarea caii
from process_vat_sources import process_vat_sources


def main():
    # Identific directorul principal al proiectului
    project_root = Path(__file__).resolve().parent

    # Definesc fisierul CSV cu sursele de analizat
    csv_path = project_root / "data" / "processed" / "vat_sources_input.csv"

    # Procesez automat toate companiile din fisier
    process_vat_sources(csv_path)


if __name__ == "__main__":
    main()