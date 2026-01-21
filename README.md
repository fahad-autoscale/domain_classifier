# Domain Classifier

A distributed web crawling and domain classification system that processes URLs from Google Sheets, crawls websites using headless Chrome, and classifies them as Dealer or Non-Dealer sites based on content analysis.

## Architecture Overview

The system consists of three main components:

1. **API Server (`api.py`)**: The crawl processor that runs on one or more servers for load balancing. It uses nodriver (Chrome automation) to fetch and analyze web pages.

2. **URL Loader (`load_urls_from_sheet_to_db.py`)**: Processes URLs from Google Sheets and loads them into a SQLite database.

3. **Main Controller (`process_urls.py`)**: Orchestrates the crawling process, distributes load across multiple API servers, and stores results in the database.

```
┌─────────────────┐
│  Google Sheets  │
└────────┬────────┘
         │
         ▼
┌─────────────────────────┐
│ load_urls_from_sheet_   │
│      to_db.py           │
└────────┬────────────────┘
         │
         ▼
┌─────────────────────────┐
│   SQLite Database       │
│   (websites table)      │
└────────┬────────────────┘
         │
         ▼
┌─────────────────────────┐
│   process_urls.py       │
│   (Main Controller)     │
└─────┬───────────────────┘
      │
      ├──────────┬──────────┐
      │          │          │
      ▼          ▼          ▼
┌─────────┐ ┌─────────┐ ┌─────────┐
│ API #1  │ │ API #2  │ │ API #3  │
│ :8000   │ │ :8000   │ │ :8000   │
└────┬────┘ └────┬────┘ └────┬────┘
     │           │           │
     └───────────┴───────────┘
                 │
                 ▼
        ┌─────────────────┐
        │  SQLite Database│
        │  (site_info)    │
        └─────────────────┘
```

## Features

- **Distributed Processing**: Load balancing across multiple API servers
- **Intelligent Classification**: Detects car dealerships based on brand mentions, listing terms, and content analysis
- **Robust Error Handling**: Handles offline sites, parked domains, CAPTCHA blocks, and other edge cases
- **Google Sheets Integration**: Easy import of URL lists from Google Sheets
- **Chrome Automation**: Uses nodriver for reliable headless browser automation
- **Proxy Support**: Built-in proxy rotation for API servers

## Prerequisites

### System Requirements

- **Python**: 3.10+ (Python 3.12 recommended)
- **Virtual Display**: Required for headless Chrome automation (Xvfb or similar)
- **Chrome/Chromium**: Installed on API server machines
- **Network**: Access to Google Sheets API and target websites

### Virtual Display Setup

For headless servers, you need to set up a virtual display before running the API:

```bash
# Install Xvfb
sudo apt-get update
sudo apt-get install -y xvfb

# Start virtual display (run before starting API)
export DISPLAY=:99
Xvfb :99 -screen 0 1024x768x24 &
```

Or use a display manager if you have a physical display available.

## Installation

### 1. Clone the Repository

```bash
git clone <repository-url>
cd domain_classifier
```

### 2. Set Up API Server

The API server requires its own virtual environment:

```bash
# Create virtual environment
python3.12 -m venv env

# Activate virtual environment
source env/bin/activate

# Install API dependencies
pip install -r requirements_api.txt
```

### 3. Set Up Main Controller

For the main controller (`process_urls.py`), create a separate virtual environment:

```bash
# Create virtual environment
python3.12 -m venv process_env

# Activate virtual environment
source process_env/bin/activate

# Install controller dependencies
pip install -r requirements_process_urls.txt
```

## Configuration

### API Server Configuration

Edit `api.py` to configure:

- **Proxies**: Update the `PROXIES` list with your proxy servers
- **Browser Arguments**: Modify `browser_args` for Chrome configuration
- **Port**: Default is 8000 (change in `start_api.sh` if needed)

### Main Controller Configuration

Edit `process_urls.py` to configure:

- **API Servers**: Update `API_SERVERS` list with your API server URLs:
  ```python
  API_SERVERS = [
      'http://165.140.238.59:8000/fetch-details',
      'http://158.120.255.223:8000/fetch-details',
      'http://158.120.255.236:8000/fetch-details',
  ]
  ```
- **Database Path**: Change `DB_PATH` if needed (default: `data.db`)
- **Thread Workers**: Adjust `max_workers` in `ThreadPoolExecutor` (default: 12)

### Google Sheets Configuration

Edit `load_urls_from_sheet_to_db.py` to configure:

- **Sheet ID**: Update `sheet_id` with your Google Sheet ID
- **Tab ID**: Update `gid` with the sheet tab ID (0 = first sheet)
- **Column Name**: Ensure the column name matches (default: `dealer_url`)

## Usage

### 1. Load URLs from Google Sheets

```bash
# Activate the appropriate environment
source process_env/bin/activate

# Run the URL loader
python load_urls_from_sheet_to_db.py
```

This will:
- Fetch URLs from the specified Google Sheet
- Parse comma-separated URLs in the `dealer_url` column
- Insert unique URLs into the `websites` table in `hermes_data.db`

### 2. Start API Server(s)

On each API server machine:

```bash
# Set up virtual display (if headless)
export DISPLAY=:99
Xvfb :99 -screen 0 1024x768x24 &

# Navigate to API directory
cd /home/domain_classifier

# Start the API server
./start_api.sh
```

The API will:
- Start on `0.0.0.0:8000` (accessible from network)
- Log to `/var/log/dyna-api/app.log`
- Store PID in `/var/run/dyna-api.pid`

**Note**: Ensure the virtual environment is created and dependencies are installed before running `start_api.sh`.

### 3. Stop API Server

```bash
./stop_api.sh
```

### 4. Clean Up Chrome Processes

If Chrome processes become orphaned and consume too much RAM:

```bash
./chrome_cleanup.sh
```

This script:
- Removes nodriver temporary directories (`/tmp/uc_*`)
- Frees page cache
- Kills any orphaned Chrome processes

### 5. Process URLs

Run the main controller to process all URLs:

```bash
# Activate the controller environment
source process_env/bin/activate

# Run the processor
python process_urls.py
```

The controller will:
- Read URLs from the `websites` table
- Distribute requests across configured API servers (round-robin)
- Store results in the `site_info` table
- Handle errors gracefully and continue processing

## Database Schema

### `websites` Table

Stores URLs to be processed:

```sql
CREATE TABLE websites (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    url TEXT UNIQUE,
    is_processed BOOLEAN DEFAULT 0
);
```

### `site_info` Table

Stores crawl results:

```sql
CREATE TABLE site_info (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    url TEXT,
    finalUrl TEXT,
    httpVersion TEXT,
    httpStatusCode INTEGER,
    contentType TEXT,
    isUrlIndexable BOOLEAN,
    pageTitle TEXT,
    isOffline BOOLEAN,
    isOnline BOOLEAN,
    isBlocked BOOLEAN,
    getIp TEXT,
    message TEXT,
    classification TEXT,
    crawl_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

## Classification Logic

The system classifies websites as:

- **Dealer**: Contains car brand mentions AND listing terms, without negative keywords
- **Non-Dealer**: Default classification for sites that don't meet dealer criteria
- **Offline**: Detected as parked, placeholder, or unreachable

### Detection Features

- **Parked Domains**: Detects common parking page indicators
- **Offline Sites**: Identifies DNS errors, 404s, and unreachable sites
- **CAPTCHA Blocks**: Detects DataDome and other protection mechanisms
- **Car Brands**: Recognizes 50+ car brands across multiple languages
- **Listing Terms**: Identifies dealer-specific terminology in multiple languages

## API Endpoint

### POST `/fetch-details`

Fetches and analyzes a website.

**Request:**
```json
{
  "url": "https://example.com"
}
```

**Response:**
```json
{
  "url": "https://example.com",
  "finalUrl": "https://example.com/final",
  "httpVersion": "",
  "httpStatusCode": null,
  "contentType": "",
  "isUrlIndexable": null,
  "pageTitle": "Example Site",
  "isOffline": false,
  "isOnline": true,
  "isBlocked": false,
  "getIp": "192.0.2.1",
  "message": "OK",
  "classification": "Dealer"
}
```

## Troubleshooting

### API Server Issues

- **Chrome not starting**: Ensure virtual display is set up and Chrome is installed
- **High memory usage**: Run `chrome_cleanup.sh` periodically
- **Connection errors**: Check proxy configuration and network connectivity

### Processing Issues

- **Database locked**: Ensure only one instance of `process_urls.py` is running
- **API timeouts**: Increase timeout in `process_urls.py` or reduce `max_workers`
- **Missing results**: Check API server logs at `/var/log/dyna-api/app.log`

## Scripts Reference

- **`start_api.sh`**: Starts the API server as a background process
- **`stop_api.sh`**: Stops the API server using the PID file
- **`chrome_cleanup.sh`**: Cleans up Chrome processes and temporary files

## License

[Specify your license here]

## Contributing

[Add contribution guidelines if applicable]

