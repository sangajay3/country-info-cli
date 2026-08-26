"""
api_project.py
Fetches country data from the countries.dev API, cleans it,
and saves it as JSON or CSV.

Note: this project originally used restcountries.com, but that API
was deprecated and now requires a paid API key. countries.dev is a
free, keyless replacement with similar data.

Usage examples:
    python api_project.py --query india
    python api_project.py --query "united states" --format csv
"""

import argparse
import json
import csv
import sys
import requests


def fetch_country_data(country_name: str) -> list:
    """Call the countries.dev API and return raw JSON data."""
    url = f"https://countries.dev/name/{country_name}"

    try:
        response = requests.get(url, timeout=10)
    except requests.exceptions.ConnectionError:
        print("Error: Could not connect to the API. Check your internet connection.", file=sys.stderr)
        sys.exit(1)
    except requests.exceptions.Timeout:
        print("Error: The request timed out. Please try again.", file=sys.stderr)
        sys.exit(1)

    if response.status_code == 404:
        print(f"Error: No country found matching '{country_name}'.", file=sys.stderr)
        sys.exit(1)

    if response.status_code != 200:
        print(f"Error: API returned status code {response.status_code}", file=sys.stderr)
        sys.exit(1)

    return response.json()


def clean_country(raw: dict) -> dict:
    """Flatten and clean a single raw country record."""
    languages = raw.get("languages", [])
    currencies = raw.get("currencies", [])

    language_str = ", ".join(lang.get("name", "Unknown") for lang in languages) if languages else "N/A"

    currency_str = ", ".join(
        f"{c.get('name', 'Unknown')} ({c.get('symbol', '')})" for c in currencies
    ) if currencies else "N/A"

    return {
        "name": raw.get("name", "Unknown"),
        "capital": raw.get("capital", "N/A"),
        "region": raw.get("region", "N/A"),
        "subregion": raw.get("subregion", "N/A"),
        "population": raw.get("population", 0),
        "area_km2": raw.get("area", 0),
        "languages": language_str,
        "currencies": currency_str,
        "flag_url": raw.get("flags", {}).get("png", "N/A"),
        "borders": ", ".join(raw.get("borders", [])) or "None",
    }


def save_json(data: list, filepath: str) -> None:
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def save_csv(data: list, filepath: str) -> None:
    with open(filepath, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(data[0].keys()))
        writer.writeheader()
        writer.writerows(data)


def main():
    parser = argparse.ArgumentParser(description="Fetch and clean country data from a public API.")
    parser.add_argument("--query", "-q", required=True, help="Country name (e.g. 'india')")
    parser.add_argument("--format", "-f", choices=["json", "csv"], default="json", help="Output format")
    parser.add_argument("--output", "-o", default=None, help="Output file path")
    args = parser.parse_args()

    output_path = args.output or f"{args.query.replace(' ', '_').lower()}.{args.format}"

    print(f"Fetching data for '{args.query}'...")
    raw_data = fetch_country_data(args.query)

    valid_records = [c for c in raw_data if isinstance(c, dict)]
    if not valid_records:
        print("Error: No usable country records found in the API response.", file=sys.stderr)
        sys.exit(1)

    print(f"Found {len(valid_records)} matching countr{'y' if len(valid_records) == 1 else 'ies'}. Cleaning data...")
    clean_data = [clean_country(c) for c in valid_records]

    if args.format == "json":
        save_json(clean_data, output_path)
    else:
        save_csv(clean_data, output_path)

    print(f"Done! Saved to {output_path}")
    for country in clean_data:
        print(f"  - {country['name']} (Capital: {country['capital']}, Population: {country['population']:,})")


if __name__ == "__main__":
    main()