# Take Home Assessment

This script contained in `solution.py` identifies the following information for a given json input: Top 5 largest by indexes by size, top 5 largest indexes by shard count and top 5 "offenders" (defined as any index storing too much data for their shard count) and recommended shard count. This script implements the following:

- Local testing via JSON file or live server API access
- Includes a `--start-date` flag to analyze specific 7-day windows in the past. This also allowed me to be able to test on the indexes.json file given as no data for 2026 was present.
- Implements timeouts and error handling

## Installation

A version of Python 3.8+ and the`requests` library will need to be installed:

```bash
pip install requests
```

## Usage

### 1. Local Debug Mode (Default and Custom File Selection)

To analyze the `indexes.json` file provided with the project:

```bash
python template.py --debug
```

To specify the json file to be analyzed:

```bash
python template.py --debug --input-file "test_file_name"
```

### 2. Live API Mode

Fetch data from a live endpoint for the last 7 days:

```bash
python template.py --endpoint "live_API_server"
```

### 3. Historical Analysis

Analyze a 7-day window starting from a specific date:

```bash
python template.py --endpoint "live_API_server" --start-date "2025-04-10" --days 7
```

## Design Assumptions & Logic

- This script assumes a target of 30 GB per primary shard.
- Recommendations use the `ceiling` function, as primary shards are discrete units and cannot be fractional.
- This script always recommends at least 1 shard to account for possibly empty (0 GB) indexes and satisfy physical database constraints.
- All raw API strings are safely cast to integers with default fallbacks to prevent runtime crashes on malformed data.

