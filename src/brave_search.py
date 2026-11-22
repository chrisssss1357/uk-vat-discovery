import json
import os
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from dotenv import load_dotenv


def brave_search(query, count=5):
    # Incarc variabilele din fisierul .env
    project_root = Path(__file__).resolve().parent.parent
    load_dotenv(project_root / ".env")

    # Citesc cheia API fara sa o afisez
    api_key = os.getenv("BRAVE_SEARCH_API_KEY")

    if not api_key:
        raise ValueError("Cheia BRAVE_SEARCH_API_KEY lipseste.")

    # Construiesc parametrii cautarii
    parameters = urlencode({
        "q": query,
        "count": count,
    })

    # Pregatesc cererea catre Brave Search API
    url = "https://api.search.brave.com/res/v1/web/search"
    request = Request(
        f"{url}?{parameters}",
        headers={
            "Accept": "application/json",
            "X-Subscription-Token": api_key,
        },
    )

    # Trimit o singura cerere catre API
    with urlopen(request, timeout=15) as response:
        data = json.load(response)

    # Extrag URL-urile din rezultatele web
    results = []

    for item in data.get("web", {}).get("results", []):
        source_url = item.get("url")

        if source_url:
            results.append({
                "Title": item.get("title", ""),
                "SourceURL": source_url,
            })

    return results