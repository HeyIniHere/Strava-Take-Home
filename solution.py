import argparse
import json
import math
import sys
from datetime import date, timedelta

import requests

BYTES_IN_GB = 1024 ** 3
TARGET_GB_PER_SHARD = 30
DEFAULT_INPUT_FILENAME = "indexes.json"


def get_data_from_file(filename):
    """Loads JSON index data from a local file."""
    with open(filename, "r", encoding="utf-8") as file:
        return json.load(file)


def get_data_from_server(endpoint, days, start_point):
    """Fetches per-day index stats from live API server"""
    all_rows = []

    for i in range(days):
        # Calculates the date for x days ago
        target_date = start_point - timedelta(days=i)

        
        year = target_date.year
        month = f"{target_date.month:02d}"# Use 02d to ensure consistent formatting
        day = f"{target_date.day:02d}"

        if not endpoint.startswith(('http://', 'https://')):
            base_url = f"https://{endpoint}"
        else:
            base_url = endpoint

        url = (
            f"{base_url}/_cat/indices/*{year}*{month}*{day}"
            "?v&h=index,pri.store.size,pri&format=json&bytes=b"
        )

        print(f"Fetching data for {year}-{month}-{day}...")
        try: #Utilized try-except block to handle any errors that may occur during the request
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            day_data = response.json()

            # Combine the day's list into the overall list
            all_rows.extend(day_data)
        except requests.RequestException as err:
            print(f"Error fetching data for {target_date}:{err}")
            continue

    return all_rows


def normalize_row(row):
    """
    Takes a raw dictionary from the API/File and returns a clean version
    with integers, floats, and calculated recommendations.
    """
    # Extract raw data from the parsed data
    raw_index_name = row.get("index", "unknown")
    raw_bytes = row.get("pri.store.size", "0")
    raw_shards = row.get("pri", "1")

    try:
        bytes_int = int(raw_bytes)
        shards_int = int(raw_shards)
    except ValueError:
        # If the data is "abc" instead of "123", I used 0 and 1 as defaults to avoid crashing
        bytes_int = 0
        shards_int = 1

    size_gb = bytes_int / BYTES_IN_GB

    # Ratio = GB per Shard and if this is > 30, it's an offender
    ratio = size_gb / shards_int

    # Recommendation logic: 1 shard per 30GB, rounded UP
    recommended_shards = math.ceil(size_gb / TARGET_GB_PER_SHARD)

    # Ensure at least 1 shard is always recommended because it's the physical minimum
    recommended_shards = max(1, recommended_shards)

    return {
        "name": raw_index_name,
        "size_gb": size_gb,
        "shards": shards_int,
        "ratio": ratio,
        "recommended_shards": recommended_shards
    }


def print_largest_indexes(data):
    """Print the five largest indexes by stored size."""
    print("\n--- TOP 5 Largest Indexes By Size ---")
    top_5 = sorted(data, key=lambda x: x['size_gb'], reverse=True)[:5]

    for item in top_5:
        print(f"Name: {item['name']} | Size: {item['size_gb']: .2f} GB")


def print_most_shards(data):
    """Print the five indexes with the highest shard counts."""
    print("\n--- TOP 5 INDEXES BY SHARD COUNT ---")
    top_5 = sorted(data, key=lambda x: x['shards'], reverse=True)[:5]

    for item in top_5:
        print(f"Name: {item['name']} | Shards: {item['shards']}")


def print_least_balanced(data):
    """Print indexes with the worst GB-per-shard ratio (above the 30 GB threshold)."""
    print("\n--- TOP 5 SHARD OFFENDERS (ACTION REQUIRED) ---")
    # Only capture indexes where ratio > 30
    offenders = [row for row in data if row['ratio'] > 30]
    top_5 = sorted(offenders, key=lambda x: x['ratio'], reverse=True)[:5]

    if not top_5:
        print("No offenders found! All indexes are within the 30GB per shard limit.")
        return

    for item in top_5:
        print(f"Name: {item['name']}")
        print(f"Current Ratio: {item['ratio']:.2f} GB/shard")
        rec = (
            f"Recommendation: Increase shards from {item['shards']} "
            f"to {item['recommended_shards']}"
        )
        print(rec)
        print("-" * 30)


def main():
    """Parse CLI args and print index analysis from file or remote endpoint."""
    parser = argparse.ArgumentParser(description="Process index data.")
    parser.add_argument("--input-file", type=str, default="indexes.json",
                    help="Name of the local JSON file to read in debug mode (default: indexes.json)")
    parser.add_argument("--endpoint", type=str, default="",
                        help="Logging endpoint")
    parser.add_argument("--debug", action="store_true",
                        help="Debug flag used to run locally")
    parser.add_argument("--days", type=int, default=7,
                        help="Number of days of data to parse")
    parser.add_argument("--start-date", type=str, default=None,
                        help="Start date in YYYY-MM-DD format (default: today)")
    args = parser.parse_args()

    data = None

    if args.start_date:
        # Realised that dataset did not contain indices in 2026, 
        # so I included a start date to allow for script to 
        # be run for a specific time period
        start_point = date.fromisoformat(args.start_date)
    else:
        start_point = date.today()

    if args.debug:
        try:
            data = get_data_from_file(args.input_file)
        except (OSError, json.JSONDecodeError) as err:
            sys.exit("Error reading data from file. Error: " + str(err))
    else:
        try:
            data = get_data_from_server(args.endpoint, args.days, start_point)
        except requests.RequestException as err:
            sys.exit("Error reading data from API endpoint. Error: " + str(err))

    processed_data = [normalize_row(row) for row in data]
    print_largest_indexes(processed_data)
    print_most_shards(processed_data)
    print_least_balanced(processed_data)


if __name__ == '__main__':
    main()
