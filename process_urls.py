import sqlite3
import requests
import threading
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlparse

# These are example api.py deployments, replace with real deployments or can use localhost:8000 as well.
API_SERVERS = [
    'http://165.140.238.59:8000/fetch-details',
    'http://158.120.255.223:8000/fetch-details',
    'http://158.120.255.236:8000/fetch-details',
]

DB_PATH = 'data.db'
thread_local = threading.local()
lock = threading.Lock()
server_index = 0

def normalize_url(url):
    if not url:
        return ""
    url = url.strip()
    parsed = urlparse(url)
    if not parsed.scheme:
        url = "https://" + url
    return url

def get_db():
    if not hasattr(thread_local, 'conn'):
        thread_local.conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    return thread_local.conn

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS site_info (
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
    ''')
    conn.commit()
    conn.close()

def get_next_api_url():
    global server_index
    with lock:
        url = API_SERVERS[server_index]
        server_index = (server_index + 1) % len(API_SERVERS)
        return url

def fetch_and_store(row):
    row_id, url = row
    conn = get_db()
    cursor = conn.cursor()

    try:
        api_url = get_next_api_url()
        res = requests.post(api_url, json={"url": normalize_url(url)}, timeout=90)
        print(res.status_code)
        if res.status_code != 200:
            print(f"[⚠️] Skipping {url} — HTTP {res.status_code}")
            return

        data = res.json()
        print(data)

        # Validate essential fields
        if not data.get("url") or not data.get("finalUrl"):
            print(f"[⚠️] Skipping {url} — invalid API response")
            return

        # Store results
        cursor.execute('''
            INSERT INTO site_info (
                url, finalUrl, httpVersion, httpStatusCode,
                contentType, isUrlIndexable, pageTitle, isOffline, isOnline,
                isBlocked, getIp, message, classification
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            data.get('url'),
            data.get('finalUrl'),
            data.get('httpVersion'),
            data.get('httpStatusCode'),
            data.get('contentType'),
            data.get('isUrlIndexable'),
            data.get('pageTitle'),
            data.get('isOffline'),
            data.get('isOnline'),
            data.get('isBlocked'),
            data.get('getIp'),
            data.get('message'),
            data.get('classification')
        ))

        # Below is the code for updating the existing row in the database, when we want to rerun the process for some urls based on results of the first run.
        # cursor.execute(
        #     '''
        #     UPDATE site_info
        #     SET
        #         url             = ?,
        #         finalUrl        = ?,
        #         httpVersion     = ?,
        #         httpStatusCode  = ?,
        #         contentType     = ?,
        #         isUrlIndexable  = ?,
        #         pageTitle       = ?,
        #         isOffline       = ?,
        #         isOnline        = ?,
        #         isBlocked       = ?,
        #         getIp           = ?,
        #         message         = ?,
        #         classification  = ?,
        #         reprocessed    = 5,
        #         crawl_time      = CURRENT_TIMESTAMP
        #     WHERE id = ?
        #     ''',
        #     (
        #         data.get('url'),
        #         data.get('finalUrl'),
        #         data.get('httpVersion'),
        #         data.get('httpStatusCode'),
        #         data.get('contentType'),
        #         data.get('isUrlIndexable'),
        #         data.get('pageTitle'),
        #         data.get('isOffline'),
        #         data.get('isOnline'),
        #         data.get('isBlocked'),
        #         data.get('getIp'),
        #         data.get('message'),
        #         data.get('classification'),
        #         row_id
        #     )
        # )
        
        # Mark as processed
        # cursor.execute('UPDATE websites SET is_processed = 1 WHERE id = ?', (row_id,))
        conn.commit()

        print(f"[✅] Processed: {url}")

    except Exception as e:
        print(f"[❌] Error with {url}: {e}")
        # No update to is_processed — will be retried later

def process_sites():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # cursor.execute("SELECT id, url from site_info where classification='Offline' and message!='Parked or placeholder page detected' ")
    # cursor.execute("SELECT id, url from site_info where message='Blocked by CAPTCHA or other protection' and classification!='Dealer'")
    # cursor.execute("SELECT id, url from site_info where classification!='Dealer' and message!='Parked or placeholder page detected';")
    # cursor.execute("SELECT id, url from site_info where url='https://www.wyomingautogroup.com';")
    cursor.execute("SELECT id, url from websites;")
    rows = cursor.fetchall()
    conn.close()

    print(f"Found {len(rows)} URLs to process...")

    with ThreadPoolExecutor(max_workers=12) as executor:
        executor.map(fetch_and_store, rows)

if __name__ == '__main__':
    init_db()
    process_sites()
