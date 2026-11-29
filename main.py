from src.audit_csv_consistency import main as run_audit


def main():
    # Execut auditul global al rezultatelor proiectului VAT.
    return run_audit()


if __name__ == "__main__":
    raise SystemExit(main())