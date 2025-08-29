IndexMaster - SEO Indexing Dashboard 🚀
Selamat datang di IndexMaster, sebuah dashboard web self-hosted yang powerful untuk mengelola dan mempercepat proses indexing website Anda. Dibangun dengan Flask dan ditenagai oleh Tailwind CSS, tools ini memungkinkan Anda mengirimkan sitemap ke IndexNow dan Google Indexing API dengan satu klik, melacak riwayat pengiriman, dan memeriksa status indeks secara otomatis.

(Ganti gambar di atas dengan screenshot dashboard Anda)

✨ Fitur Utama
Manajemen Multi-Website: Kelola semua website Anda dari satu antarmuka yang bersih.

Submission Ganda: Kirim URL secara bersamaan ke IndexNow (untuk Bing, Yandex, dll.) dan Google Indexing API (opsional).

Cek Status Indeks Otomatis: Verifikasi apakah URL Anda sudah terindeks di Google menggunakan integrasi SerpApi.

Riwayat Pengiriman: Simpan catatan detail dari setiap upaya pengiriman, lengkap dengan pesan status dan daftar URL yang dikirim.

Operasi CRUD Lengkap: Tambah, Edit, dan Hapus website dengan mudah dari dashboard.

Pencarian & Paginasi: Cari website atau riwayat pengiriman dengan mudah. Paginasi memastikan aplikasi tetap cepat meskipun dengan data yang banyak.

UI Modern & Responsif: Tampilan yang bersih dan nyaman digunakan di berbagai perangkat, dibangun dengan Tailwind CSS.

💻 Tumpukan Teknologi
Backend: Flask (Python)

Frontend: HTML, Tailwind CSS

Database: SQLite

API Terintegrasi:

IndexNow API

Google Indexing API

SerpApi

🛠️ Panduan Instalasi & Setup
Ikuti langkah-langkah ini untuk menjalankan IndexMaster di komputer lokal Anda.

1. Prasyarat
Pastikan Anda sudah menginstal Python 3.8 atau versi yang lebih baru.

Saat menginstal Python, jangan lupa centang kotak "Add Python to PATH".

2. Kloning Repositori
git clone [https://github.com/username-anda/nama-repositori.git](https://github.com/username-anda/nama-repositori.git)
cd nama-repositori

3. Buat Lingkungan Virtual (Sangat Direkomendasikan)
Ini akan mengisolasi library proyek Anda.

# Buat environment
python -m venv venv

# Aktifkan di Windows
venv\Scripts\activate

# Aktifkan di macOS/Linux
source venv/bin/activate

4. Instal Dependensi
Buat file requirements.txt dengan isi berikut, lalu jalankan perintah instalasi.

requirements.txt

Flask
requests
google-search-results
google-api-python-client
oauth2client

Perintah Instalasi

pip install -r requirements.txt

5. Konfigurasi Kunci API
Sebelum menjalankan aplikasi, Anda perlu mendapatkan beberapa kunci API:

IndexNow: Dapatkan dari Bing Webmaster Tools. Buat kunci dan letakkan file .txt di root direktori website Anda.

Google Indexing API (Opsional):

Buat Service Account di Google Cloud Platform dan aktifkan Indexing API.

Unduh file kunci kredensial (.json).

Tambahkan email Service Account sebagai "Owner" di Google Search Console.

Letakkan file .json yang sudah diunduh ke dalam folder google_keys/.

SerpApi (Opsional):

Dapatkan API Key dari dashboard SerpApi Anda.

Buka file app.py dan masukkan kunci Anda di variabel SERPAPI_KEY.

6. Jalankan Aplikasi
Setelah semua siap, jalankan server Flask.

python app.py

Aplikasi akan berjalan dan dapat diakses di browser Anda melalui alamat http://127.0.0.1:5000.

📄 Lisensi
Proyek ini dilisensikan di bawah Lisensi MIT. Lihat file LICENSE untuk detail lebih lanjut.