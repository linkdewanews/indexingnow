import os
import sqlite3
import requests
import xml.etree.ElementTree as ET
from flask import Flask, render_template, request, redirect, url_for
from werkzeug.utils import secure_filename
from serpapi import GoogleSearch
from google.oauth2 import service_account
from googleapiclient.discovery import build
import math

# ==============================================================================
# --- Konfigurasi & Inisialisasi Aplikasi ---
# ==============================================================================
app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'google_keys'
app.config['ALLOWED_EXTENSIONS'] = {'json'}
ITEMS_PER_PAGE = 10 # Jumlah item per halaman untuk paginasi

# --- PENTING: Masukkan API Key SerpApi Kamu di Sini ---
SERPAPI_KEY = "2f0072569123b1c1c33eede6e7bf5490eabcc5ba7184fcdcddc9a66f17b41c2a"

# ==============================================================================
# --- Fungsi Helper & Utility ---
# ==============================================================================
def allowed_file(filename):
    """Memeriksa apakah ekstensi file diizinkan."""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

def get_db_connection():
    """Membuat koneksi ke database."""
    conn = sqlite3.connect('submitter.db')
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Membuat tabel database jika belum ada."""
    conn = get_db_connection()
    conn.execute('''
        CREATE TABLE IF NOT EXISTS websites (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            host TEXT NOT NULL,
            sitemap_url TEXT NOT NULL,
            api_key TEXT NOT NULL,
            google_key_file TEXT
        );
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            website_id INTEGER,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            status TEXT NOT NULL,
            message TEXT,
            FOREIGN KEY (website_id) REFERENCES websites (id)
        );
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS submitted_urls (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            log_id INTEGER,
            url TEXT NOT NULL,
            indexing_status TEXT,
            FOREIGN KEY (log_id) REFERENCES logs (id)
        );
    ''')
    conn.commit()
    conn.close()

# ==============================================================================
# --- Fungsi Inti Submission ---
# ==============================================================================
def fetch_and_parse_sitemap(sitemap_url):
    """Mengunduh sitemap dan mengambil URL (versi kuat)."""
    try:
        response = requests.get(sitemap_url, timeout=10)
        response.raise_for_status()
        xml_content = response.content.replace(b'xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"', b'')
        root = ET.fromstring(xml_content)
        urls = [url.text for url in root.findall('.//loc')]
        if not urls:
            return [], "Gagal: Tidak ada URL ditemukan di sitemap."
        return urls, f"Berhasil menemukan {len(urls)} URL."
    except Exception as e:
        return [], f"Gagal mengambil sitemap: {e}"

def submit_to_indexnow(host, api_key, url_list):
    """Mengirim URL ke API IndexNow."""
    if not url_list: return "Gagal", "Tidak ada URL untuk dikirim."
    api_url = "https://api.indexnow.org/indexnow"
    payload = {"host": host, "key": api_key, "urlList": url_list}
    try:
        response = requests.post(api_url, json=payload, timeout=15)
        if response.status_code in [200, 202]:
            return "Sukses", "Terkirim ke IndexNow."
        else:
            return "Gagal", f"IndexNow Gagal (Status: {response.status_code})."
    except Exception as e:
        return "Gagal", f"IndexNow Error: {e}"

def submit_to_google(key_file_path, url_list):
    """Mengirim URL ke Google Indexing API."""
    if not url_list: return "Gagal", "Tidak ada URL untuk dikirim ke Google."
    try:
        creds = service_account.Credentials.from_service_account_file(key_file_path, scopes=['https://www.googleapis.com/auth/indexing'])
        service = build('indexing', 'v3', credentials=creds)
        
        for i in range(0, len(url_list), 100):
            batch = service.new_batch_http_request()
            chunk = url_list[i:i + 100]
            for url in chunk:
                body = {'url': url, 'type': 'URL_UPDATED'}
                batch.add(service.urlNotifications().publish(json=body))
            batch.execute()
        return "Sukses", "Terkirim ke Google."
    except Exception as e:
        return "Gagal", f"Google API Error: {e}"

# ==============================================================================
# --- Rute Aplikasi (Routes) ---
# ==============================================================================
@app.route('/')
def index():
    """Rute utama untuk menampilkan dashboard dengan fitur pencarian dan paginasi."""
    conn = get_db_connection()
    
    # Ambil parameter pencarian dan halaman dari URL
    search_websites = request.args.get('search_websites', '')
    search_logs = request.args.get('search_logs', '')
    page_websites = request.args.get('page_websites', 1, type=int)
    page_logs = request.args.get('page_logs', 1, type=int)

    # --- Logika untuk Daftar Website (Pencarian & Paginasi) ---
    offset_websites = (page_websites - 1) * ITEMS_PER_PAGE
    sql_websites_base = "FROM websites WHERE (name LIKE ? OR host LIKE ?)" if search_websites else "FROM websites"
    params_websites = [f'%{search_websites}%', f'%{search_websites}%'] if search_websites else []
    
    total_websites = conn.execute(f"SELECT COUNT(id) {sql_websites_base}", params_websites).fetchone()[0]
    websites = conn.execute(f"SELECT * {sql_websites_base} ORDER BY id DESC LIMIT ? OFFSET ?", (*params_websites, ITEMS_PER_PAGE, offset_websites)).fetchall()
    total_pages_websites = math.ceil(total_websites / ITEMS_PER_PAGE)

    # --- Logika untuk Riwayat (Pencarian & Paginasi) ---
    offset_logs = (page_logs - 1) * ITEMS_PER_PAGE
    sql_logs_base = "FROM logs l JOIN websites w ON l.website_id = w.id WHERE (w.name LIKE ? OR l.message LIKE ?)" if search_logs else "FROM logs l JOIN websites w ON l.website_id = w.id"
    params_logs = [f'%{search_logs}%', f'%{search_logs}%'] if search_logs else []

    total_logs = conn.execute(f"SELECT COUNT(l.id) {sql_logs_base}", params_logs).fetchone()[0]
    logs = conn.execute(f"SELECT l.id, l.timestamp, l.status, l.message, w.name {sql_logs_base} ORDER BY l.timestamp DESC LIMIT ? OFFSET ?", (*params_logs, ITEMS_PER_PAGE, offset_logs)).fetchall()
    total_pages_logs = math.ceil(total_logs / ITEMS_PER_PAGE)
    
    # --- Statistik Dashboard ---
    stats = {
        'total_websites': conn.execute('SELECT COUNT(id) FROM websites').fetchone()[0],
        'total_urls': conn.execute('SELECT COUNT(id) FROM submitted_urls').fetchone()[0],
        'last_submission': conn.execute('SELECT timestamp FROM logs ORDER BY timestamp DESC LIMIT 1').fetchone()
    }
    stats['last_submission'] = stats['last_submission'][0] if stats['last_submission'] else "Belum ada"
    
    conn.close()
    
    return render_template('index.html', 
                           websites=websites, logs=logs, stats=stats, 
                           search_terms={'websites': search_websites, 'logs': search_logs},
                           current_page_websites=page_websites, total_pages_websites=total_pages_websites,
                           current_page_logs=page_logs, total_pages_logs=total_pages_logs)

@app.route('/add', methods=['POST'])
def add_website():
    name, host, sitemap_url, api_key = request.form['name'], request.form['host'], request.form['sitemap_url'], request.form['api_key']
    google_key_filename = None
    if 'google_key_file' in request.files:
        file = request.files['google_key_file']
        if file and file.filename != '' and allowed_file(file.filename):
            google_key_filename = secure_filename(file.filename)
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], google_key_filename))
    
    conn = get_db_connection()
    conn.execute('INSERT INTO websites (name, host, sitemap_url, api_key, google_key_file) VALUES (?, ?, ?, ?, ?)',
                 (name, host, sitemap_url, api_key, google_key_filename))
    conn.commit()
    conn.close()
    return redirect(url_for('index'))

@app.route('/update/<int:site_id>', methods=['POST'])
def update_site(site_id):
    name, host, sitemap_url, api_key = request.form['name'], request.form['host'], request.form['sitemap_url'], request.form['api_key']
    google_key_filename = request.form.get('existing_key_file')

    if 'google_key_file' in request.files:
        file = request.files['google_key_file']
        if file and file.filename != '' and allowed_file(file.filename):
            google_key_filename = secure_filename(file.filename)
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], google_key_filename))
    
    conn = get_db_connection()
    conn.execute('UPDATE websites SET name = ?, host = ?, sitemap_url = ?, api_key = ?, google_key_file = ? WHERE id = ?',
                 (name, host, sitemap_url, api_key, google_key_filename, site_id))
    conn.commit()
    conn.close()
    return redirect(url_for('index'))

@app.route('/submit/<int:site_id>', methods=['POST'])
def submit_site(site_id):
    conn = get_db_connection()
    site = conn.execute('SELECT * FROM websites WHERE id = ?', (site_id,)).fetchone()
    
    urls, fetch_message = fetch_and_parse_sitemap(site['sitemap_url'])
    final_status, final_message = "Gagal", fetch_message
    
    if urls:
        ix_status, ix_message = submit_to_indexnow(site['host'], site['api_key'], urls)
        final_message = f"{fetch_message} | {ix_message}"
        final_status = ix_status

        if site['google_key_file']:
            key_path = os.path.join(app.config['UPLOAD_FOLDER'], site['google_key_file'])
            if os.path.exists(key_path):
                gg_status, gg_message = submit_to_google(key_path, urls)
                final_message += f" | {gg_message}"
                if gg_status == "Gagal": final_status = "Gagal"
            else:
                final_message += " | Gagal: File kunci Google tidak ditemukan."
                final_status = "Gagal"

    cursor = conn.cursor()
    cursor.execute('INSERT INTO logs (website_id, status, message) VALUES (?, ?, ?)', (site_id, final_status, final_message))
    log_id = cursor.lastrowid
    conn.commit()

    if final_status == "Sukses" and log_id:
        for url in urls:
            conn.execute('INSERT INTO submitted_urls (log_id, url) VALUES (?, ?)', (log_id, url))
        conn.commit()

    conn.close()
    return redirect(url_for('index'))

@app.route('/delete/<int:site_id>', methods=['POST'])
def delete_site(site_id):
    conn = get_db_connection()
    site = conn.execute('SELECT google_key_file FROM websites WHERE id = ?', (site_id,)).fetchone()
    if site and site['google_key_file']:
        try:
            os.remove(os.path.join(app.config['UPLOAD_FOLDER'], site['google_key_file']))
        except OSError:
            pass
            
    conn.execute('DELETE FROM submitted_urls WHERE log_id IN (SELECT id FROM logs WHERE website_id = ?)', (site_id,))
    conn.execute('DELETE FROM logs WHERE website_id = ?', (site_id,))
    conn.execute('DELETE FROM websites WHERE id = ?', (site_id,))
    conn.commit()
    conn.close()
    return redirect(url_for('index'))

@app.route('/edit/<int:site_id>')
def edit_site(site_id):
    conn = get_db_connection()
    site = conn.execute('SELECT * FROM websites WHERE id = ?', (site_id,)).fetchone()
    conn.close()
    return render_template('edit.html', site=site)

@app.route('/history/<int:log_id>')
def view_history(log_id):
    conn = get_db_connection()
    log = conn.execute('SELECT l.id, l.timestamp, w.name FROM logs l JOIN websites w ON l.website_id = w.id WHERE l.id = ?', (log_id,)).fetchone()
    if log is None: return redirect(url_for('index'))
    urls = conn.execute('SELECT url, indexing_status FROM submitted_urls WHERE log_id = ?', (log_id,)).fetchall()
    conn.close()
    return render_template('history.html', log=log, urls=urls)

@app.route('/check_status/<int:log_id>', methods=['POST'])
def check_status(log_id):
    conn = get_db_connection()
    urls_to_check = conn.execute('SELECT id, url FROM submitted_urls WHERE log_id = ?', (log_id,)).fetchall()
    for item in urls_to_check:
        params = {"q": f"site:{item['url']}", "api_key": SERPAPI_KEY}
        search = GoogleSearch(params)
        results = search.get_dict()
        status = "Belum Terindeks"
        if 'organic_results' in results and results.get('organic_results'):
            status = "Terindeks"
        conn.execute('UPDATE submitted_urls SET indexing_status = ? WHERE id = ?', (status, item['id']))
        conn.commit()
    conn.close()
    return redirect(url_for('view_history', log_id=log_id))

# ==============================================================================
# --- Menjalankan Aplikasi ---
# ==============================================================================
if __name__ == '__main__':
    if not os.path.exists('google_keys'):
        os.makedirs('google_keys')
    init_db()
    app.run(debug=True)