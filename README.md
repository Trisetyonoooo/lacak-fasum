# Lacak Fasum — Aplikasi Web Pelaporan Kerusakan Fasilitas Umum

**Mata Kuliah:** CAK3EAB3 Komputasi Awan dan Terdistribusi  
**Kelompok:** Rahul (Kelas IF-12-05 — Universitas Telkom Purwokerto)  
**Anggota:**
- Tri Setyono Martyantoro (103112400279)
- Rifa Cahya Ariby (103112400268)
- Shafa Farel Azka (103112400259)
- Muhammad Haidar Amanullah (103112400262)

## Arsitektur Komunikasi HTTP
- **Front-end (`frontend/`):** Static Web (HTML5, CSS3, Vanilla JavaScript) yang berkomunikasi ke Back-end melalui protokol **HTTP** (`fetch()` API dengan `credentials: 'include'`), di-deploy pada PaaS Vercel (`https://lacak-fasum-frontend.vercel.app/`).
- **Back-end (`backend/`):** Flask REST API (Python) dengan autentikasi **Flask Session** (signed cookie), password hashing (PBKDF2-HMAC-SHA256), dan persistensi data menggunakan **JSON/dict** (`backend/data/store.json`, tanpa database sesuai ketentuan Tugas 9).
- **Script Linux IaaS (`scripts/lacak_fasum_monitor.sh`):** Script Bash untuk pemantauan sumber daya EC2 Linux dan status HTTP layanan Lacak Fasum.

## Penerapan Twelve-Factor App Methodologies (Tugas 13 — SaaS)
1. **Factor I — Codebase:**
   - Satu repositori Git tunggal (`https://github.com/Trisetyonoooo/lacak-fasum`) melacak seluruh kode sumber (`backend/` dan `frontend/`) untuk seluruh target deployment (`development`, `staging`, `production`).
   - Berkas sensitif (`.env`), dependensi lokal (`.venv/`, `node_modules/`), dan data runtime (`backend/data/store.json`) dikecualikan melalui `.gitignore`.
2. **Factor II — Dependencies:**
   - **Back-end (Python):** Seluruh dependensi dideklarasikan secara eksplisit dan terversi pada `backend/requirements.txt` (`Flask==3.1.0`, `python-dotenv==1.0.1`, `gunicorn==23.0.0`) dan diisolasi menggunakan Python Virtual Environment (`venv`).
   - **Front-end (JavaScript):** Seluruh dependensi dan skrip build/dev dideklarasikan secara eksplisit pada `frontend/package.json` (`dotenv`, `serve`).
3. **Factor III — Config (Development Configuration):**
   - **Back-end:** Seluruh konfigurasi (`APP_ENV`, `FLASK_DEBUG`, `HOST`, `PORT`, `LACAK_FASUM_SECRET_KEY`, `CORS_ALLOWED_ORIGINS`, `DATA_FILE_PATH`, `SESSION_COOKIE_SECURE`, `LOG_LEVEL`) dibaca dari environment variables melalui modul `backend/config.py` (dengan template `backend/.env.example`).
   - **Front-end:** Konfigurasi runtime (`LACAK_FASUM_APP_NAME`, `LACAK_FASUM_ENV`, `LACAK_FASUM_API_BASE_URL`, `LACAK_FASUM_ENABLE_DEMO_FALLBACK`) dipisahkan dari kode logika melalui `frontend/.env.example`, generator `frontend/scripts/generate-config.js`, dan `frontend/js/config.js` yang dibaca oleh `frontend/js/api.js`.

## Cara Menjalankan di Lingkungan Development

### 1. Back-end (Python Flask + Virtual Environment)
```bash
cd backend
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python app.py
```

### 2. Front-end (Node.js / Static Server)
```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```
