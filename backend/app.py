import logging
import sys
from functools import wraps
from flask import Flask, jsonify, request, session

from config import Config
from data_store import (
    hash_password,
    load_store,
    next_id,
    now_iso,
    save_store,
    verify_password,
)

logging.basicConfig(
    stream=sys.stdout,
    level=getattr(logging, Config.LOG_LEVEL, logging.INFO),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("lacak_fasum")

app = Flask(__name__)
app.config.from_object(Config)

VALID_STATUSES = {"Menunggu", "Diproses", "Selesai"}


@app.after_request
def add_cors_headers(response):
    origin = request.headers.get("Origin")
    if origin and ("*" in Config.CORS_ALLOWED_ORIGINS or origin in Config.CORS_ALLOWED_ORIGINS):
        response.headers["Access-Control-Allow-Origin"] = origin
        response.headers["Access-Control-Allow-Credentials"] = "true"
        response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
        response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, PATCH, DELETE, OPTIONS"
    return response


@app.before_request
def handle_preflight():
    if request.method == "OPTIONS":
        return jsonify({"status": "ok"}), 200


def sanitize_user(user: dict) -> dict:
    return {
        "id": user["id"],
        "nama": user["nama"],
        "email": user["email"],
        "role": user["role"],
        "created_at": user["created_at"],
    }


def enrich_report(report: dict, store: dict) -> dict:
    user = next((u for u in store["users"] if u["id"] == report["user_id"]), None)
    cat = next((c for c in store["categories"] if c["id"] == report["category_id"]), None)
    histories = [h for h in store["status_histories"] if h["report_id"] == report["id"]]
    return {
        **report,
        "pelapor_nama": user["nama"] if user else "Tidak diketahui",
        "kategori_nama": cat["nama"] if cat else "Umum",
        "riwayat_count": len(histories),
    }


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return jsonify({"error": "Silakan login terlebih dahulu."}), 401
        return fn(*args, **kwargs)
    return wrapper


def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return jsonify({"error": "Silakan login terlebih dahulu."}), 401
        if session.get("role") != "administrator":
            return jsonify({"error": "Akses ditolak. Khusus Administrator."}), 403
        return fn(*args, **kwargs)
    return wrapper


@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({
        "service": Config.APP_NAME,
        "environment": Config.APP_ENV,
        "status": "healthy",
        "storage": "JSON/dict (No Database)",
        "timestamp": now_iso(),
    }), 200


# ---------------- AUTH ----------------
@app.route("/api/auth/register", methods=["POST"])
def register():
    body = request.get_json(silent=True) or {}
    nama = (body.get("nama") or "").strip()
    email = (body.get("email") or "").strip().lower()
    password = body.get("password") or ""

    if not nama or not email or len(password) < 6:
        return jsonify({"error": "Nama, email, dan password minimal 6 karakter wajib diisi."}), 400

    store = load_store()
    if any(u["email"] == email for u in store["users"]):
        return jsonify({"error": "Email sudah terdaftar."}), 409

    user = {
        "id": next_id(store, "users"),
        "nama": nama,
        "email": email,
        "password_hash": hash_password(password),
        "role": "masyarakat",
        "created_at": now_iso(),
    }
    store["users"].append(user)
    save_store(store)
    return jsonify({"message": "Registrasi berhasil.", "user": sanitize_user(user)}), 201


@app.route("/api/auth/login", methods=["POST"])
def login():
    body = request.get_json(silent=True) or {}
    email = (body.get("email") or "").strip().lower()
    password = body.get("password") or ""

    store = load_store()
    user = next((u for u in store["users"] if u["email"] == email), None)
    if not user or not verify_password(password, user["password_hash"]):
        return jsonify({"error": "Email atau kata sandi salah."}), 401

    session["user_id"] = user["id"]
    session["role"] = user["role"]
    session["nama"] = user["nama"]
    return jsonify({"message": "Login berhasil.", "user": sanitize_user(user)}), 200


@app.route("/api/auth/logout", methods=["POST"])
def logout():
    session.clear()
    return jsonify({"message": "Logout berhasil."}), 200


@app.route("/api/auth/me", methods=["GET"])
@login_required
def me():
    store = load_store()
    user = next((u for u in store["users"] if u["id"] == session["user_id"]), None)
    if not user:
        session.clear()
        return jsonify({"error": "Sesi tidak valid."}), 401
    return jsonify({"user": sanitize_user(user)}), 200


# ---------------- DASHBOARD ----------------
@app.route("/api/dashboard", methods=["GET"])
@login_required
def dashboard():
    store = load_store()
    role = session.get("role")
    uid = session.get("user_id")

    reports = store["reports"] if role == "administrator" else [
        r for r in store["reports"] if r["user_id"] == uid
    ]
    summary = {
        "total": len(reports),
        "menunggu": sum(1 for r in reports if r["status"] == "Menunggu"),
        "diproses": sum(1 for r in reports if r["status"] == "Diproses"),
        "selesai": sum(1 for r in reports if r["status"] == "Selesai"),
    }
    recent = [enrich_report(r, store) for r in sorted(reports, key=lambda x: x["created_at"], reverse=True)[:5]]
    return jsonify({"summary": summary, "recent_reports": recent}), 200


# ---------------- CATEGORIES (CRUD) ----------------
@app.route("/api/categories", methods=["GET"])
def list_categories():
    store = load_store()
    return jsonify({"categories": store["categories"]}), 200


@app.route("/api/categories", methods=["POST"])
@admin_required
def create_category():
    body = request.get_json(silent=True) or {}
    nama = (body.get("nama") or "").strip()
    deskripsi = (body.get("deskripsi") or "").strip()
    if not nama:
        return jsonify({"error": "Nama kategori wajib diisi."}), 400
    store = load_store()
    cat = {"id": next_id(store, "categories"), "nama": nama, "deskripsi": deskripsi}
    store["categories"].append(cat)
    save_store(store)
    return jsonify({"message": "Kategori ditambahkan.", "category": cat}), 201


@app.route("/api/categories/<int:cat_id>", methods=["PUT"])
@admin_required
def update_category(cat_id: int):
    body = request.get_json(silent=True) or {}
    store = load_store()
    cat = next((c for c in store["categories"] if c["id"] == cat_id), None)
    if not cat:
        return jsonify({"error": "Kategori tidak ditemukan."}), 404
    if body.get("nama"):
        cat["nama"] = body["nama"].strip()
    if "deskripsi" in body:
        cat["deskripsi"] = (body["deskripsi"] or "").strip()
    save_store(store)
    return jsonify({"message": "Kategori diperbarui.", "category": cat}), 200


@app.route("/api/categories/<int:cat_id>", methods=["DELETE"])
@admin_required
def delete_category(cat_id: int):
    store = load_store()
    before = len(store["categories"])
    store["categories"] = [c for c in store["categories"] if c["id"] != cat_id]
    if len(store["categories"]) == before:
        return jsonify({"error": "Kategori tidak ditemukan."}), 404
    save_store(store)
    return jsonify({"message": "Kategori dihapus."}), 200


# ---------------- REPORTS (CRUD + Multi-Entity) ----------------
@app.route("/api/reports", methods=["GET"])
@login_required
def list_reports():
    store = load_store()
    role = session.get("role")
    uid = session.get("user_id")
    q = (request.args.get("q") or "").strip().lower()
    status_filter = (request.args.get("status") or "").strip()

    reports = store["reports"] if role == "administrator" else [
        r for r in store["reports"] if r["user_id"] == uid
    ]
    enriched = [enrich_report(r, store) for r in reports]
    if q:
        enriched = [
            r for r in enriched
            if q in r["judul"].lower() or q in r["lokasi"].lower() or q in r["kategori_nama"].lower()
        ]
    if status_filter in VALID_STATUSES:
        enriched = [r for r in enriched if r["status"] == status_filter]
    enriched.sort(key=lambda x: x["created_at"], reverse=True)
    return jsonify({"reports": enriched}), 200


@app.route("/api/reports", methods=["POST"])
@login_required
def create_report():
    body = request.get_json(silent=True) or {}
    judul = (body.get("judul") or "").strip()
    deskripsi = (body.get("deskripsi") or "").strip()
    lokasi = (body.get("lokasi") or "").strip()
    category_id = body.get("category_id")

    if not judul or not deskripsi or not lokasi or not category_id:
        return jsonify({"error": "Judul, kategori, deskripsi, dan lokasi wajib diisi."}), 400

    store = load_store()
    if not any(c["id"] == int(category_id) for c in store["categories"]):
        return jsonify({"error": "Kategori kerusakan tidak ditemukan."}), 400

    ts = now_iso()
    report = {
        "id": next_id(store, "reports"),
        "user_id": session["user_id"],
        "category_id": int(category_id),
        "judul": judul,
        "deskripsi": deskripsi,
        "lokasi": lokasi,
        "status": "Menunggu",
        "created_at": ts,
        "updated_at": ts,
    }
    store["reports"].append(report)
    store["status_histories"].append({
        "id": next_id(store, "status_histories"),
        "report_id": report["id"],
        "status": "Menunggu",
        "catatan": "Laporan dibuat oleh pengguna.",
        "changed_by": session["user_id"],
        "created_at": ts,
    })
    save_store(store)
    return jsonify({"message": "Laporan berhasil dibuat.", "report": enrich_report(report, store)}), 201


@app.route("/api/reports/<int:report_id>", methods=["GET"])
@login_required
def get_report(report_id: int):
    store = load_store()
    report = next((r for r in store["reports"] if r["id"] == report_id), None)
    if not report:
        return jsonify({"error": "Laporan tidak ditemukan."}), 404
    if session.get("role") != "administrator" and report["user_id"] != session["user_id"]:
        return jsonify({"error": "Tidak memiliki izin melihat laporan ini."}), 403
    histories = [h for h in store["status_histories"] if h["report_id"] == report_id]
    return jsonify({"report": enrich_report(report, store), "histories": histories}), 200


@app.route("/api/reports/<int:report_id>", methods=["PUT"])
@login_required
def update_report(report_id: int):
    body = request.get_json(silent=True) or {}
    store = load_store()
    report = next((r for r in store["reports"] if r["id"] == report_id), None)
    if not report:
        return jsonify({"error": "Laporan tidak ditemukan."}), 404
    if session.get("role") != "administrator":
        if report["user_id"] != session["user_id"]:
            return jsonify({"error": "Tidak memiliki izin mengubah laporan ini."}), 403
        if report["status"] != "Menunggu":
            return jsonify({"error": "Laporan yang sudah Diproses/Selesai tidak dapat diubah."}), 400

    for field in ("judul", "deskripsi", "lokasi"):
        if body.get(field):
            report[field] = body[field].strip()
    if body.get("category_id"):
        cid = int(body["category_id"])
        if not any(c["id"] == cid for c in store["categories"]):
            return jsonify({"error": "Kategori tidak valid."}), 400
        report["category_id"] = cid
    report["updated_at"] = now_iso()
    save_store(store)
    return jsonify({"message": "Laporan diperbarui.", "report": enrich_report(report, store)}), 200


@app.route("/api/reports/<int:report_id>", methods=["DELETE"])
@login_required
def delete_report(report_id: int):
    store = load_store()
    report = next((r for r in store["reports"] if r["id"] == report_id), None)
    if not report:
        return jsonify({"error": "Laporan tidak ditemukan."}), 404
    if session.get("role") != "administrator":
        if report["user_id"] != session["user_id"]:
            return jsonify({"error": "Tidak memiliki izin menghapus laporan ini."}), 403
        if report["status"] != "Menunggu":
            return jsonify({"error": "Hanya laporan berstatus Menunggu yang dapat dihapus."}), 400

    store["reports"] = [r for r in store["reports"] if r["id"] != report_id]
    store["status_histories"] = [h for h in store["status_histories"] if h["report_id"] != report_id]
    save_store(store)
    return jsonify({"message": "Laporan berhasil dihapus."}), 200


@app.route("/api/reports/<int:report_id>/status", methods=["PATCH"])
@admin_required
def update_report_status(report_id: int):
    body = request.get_json(silent=True) or {}
    new_status = (body.get("status") or "").strip()
    catatan = (body.get("catatan") or "").strip() or f"Status diubah menjadi {new_status}."
    if new_status not in VALID_STATUSES:
        return jsonify({"error": f"Status harus salah satu dari: {', '.join(VALID_STATUSES)}."}), 400

    store = load_store()
    report = next((r for r in store["reports"] if r["id"] == report_id), None)
    if not report:
        return jsonify({"error": "Laporan tidak ditemukan."}), 404

    ts = now_iso()
    report["status"] = new_status
    report["updated_at"] = ts
    history = {
        "id": next_id(store, "status_histories"),
        "report_id": report_id,
        "status": new_status,
        "catatan": catatan,
        "changed_by": session["user_id"],
        "created_at": ts,
    }
    store["status_histories"].append(history)
    save_store(store)
    return jsonify({
        "message": "Status laporan diperbarui dan dicatat di riwayat.",
        "report": enrich_report(report, store),
        "history": history,
    }), 200


# ---------------- STATUS HISTORIES (CRUD Admin & Audit Log) ----------------
@app.route("/api/reports/<int:report_id>/history", methods=["GET"])
@login_required
def list_report_history(report_id: int):
    store = load_store()
    report = next((r for r in store["reports"] if r["id"] == report_id), None)
    if not report:
        return jsonify({"error": "Laporan tidak ditemukan."}), 404
    if session.get("role") != "administrator" and report["user_id"] != session["user_id"]:
        return jsonify({"error": "Tidak memiliki izin melihat riwayat laporan ini."}), 403
    histories = [h for h in store["status_histories"] if h["report_id"] == report_id]
    return jsonify({"histories": histories}), 200


@app.route("/api/histories", methods=["GET"])
@admin_required
def list_all_histories():
    store = load_store()
    return jsonify({"histories": store["status_histories"]}), 200


@app.route("/api/histories/<int:history_id>", methods=["PUT"])
@admin_required
def update_history(history_id: int):
    body = request.get_json(silent=True) or {}
    store = load_store()
    history = next((h for h in store["status_histories"] if h["id"] == history_id), None)
    if not history:
        return jsonify({"error": "Riwayat status tidak ditemukan."}), 404
    if body.get("status"):
        if body["status"] not in VALID_STATUSES:
            return jsonify({"error": "Status tidak valid."}), 400
        history["status"] = body["status"]
    if "catatan" in body:
        history["catatan"] = (body["catatan"] or "").strip()
    store.setdefault("audit_logs", []).append({
        "action": "UPDATE_HISTORY",
        "history_id": history_id,
        "by_user_id": session["user_id"],
        "timestamp": now_iso(),
    })
    save_store(store)
    return jsonify({"message": "Riwayat status diperbarui (dicatat di log).", "history": history}), 200


@app.route("/api/histories/<int:history_id>", methods=["DELETE"])
@admin_required
def delete_history(history_id: int):
    store = load_store()
    before = len(store["status_histories"])
    store["status_histories"] = [h for h in store["status_histories"] if h["id"] != history_id]
    if len(store["status_histories"]) == before:
        return jsonify({"error": "Riwayat status tidak ditemukan."}), 404
    store.setdefault("audit_logs", []).append({
        "action": "DELETE_HISTORY",
        "history_id": history_id,
        "by_user_id": session["user_id"],
        "timestamp": now_iso(),
    })
    save_store(store)
    return jsonify({"message": "Riwayat status dihapus (dicatat di log)."}), 200


# ---------------- USERS (CRUD Admin) ----------------
@app.route("/api/users", methods=["GET"])
@admin_required
def list_users():
    store = load_store()
    return jsonify({"users": [sanitize_user(u) for u in store["users"]]}), 200


@app.route("/api/users", methods=["POST"])
@admin_required
def create_user():
    body = request.get_json(silent=True) or {}
    nama = (body.get("nama") or "").strip()
    email = (body.get("email") or "").strip().lower()
    password = body.get("password") or ""
    role = (body.get("role") or "masyarakat").strip().lower()
    if not nama or not email or len(password) < 6 or role not in {"masyarakat", "administrator"}:
        return jsonify({"error": "Nama, email, password (>=6), dan role valid wajib diisi."}), 400
    store = load_store()
    if any(u["email"] == email for u in store["users"]):
        return jsonify({"error": "Email sudah terdaftar."}), 409
    user = {
        "id": next_id(store, "users"),
        "nama": nama,
        "email": email,
        "password_hash": hash_password(password),
        "role": role,
        "created_at": now_iso(),
    }
    store["users"].append(user)
    save_store(store)
    return jsonify({"message": "Pengguna ditambahkan.", "user": sanitize_user(user)}), 201


@app.route("/api/users/<int:user_id>", methods=["PUT"])
@admin_required
def update_user(user_id: int):
    body = request.get_json(silent=True) or {}
    store = load_store()
    user = next((u for u in store["users"] if u["id"] == user_id), None)
    if not user:
        return jsonify({"error": "Pengguna tidak ditemukan."}), 404
    if body.get("nama"):
        user["nama"] = body["nama"].strip()
    if body.get("email"):
        user["email"] = body["email"].strip().lower()
    if body.get("role") in {"masyarakat", "administrator"}:
        user["role"] = body["role"]
    if body.get("password") and len(body["password"]) >= 6:
        user["password_hash"] = hash_password(body["password"])
    save_store(store)
    return jsonify({"message": "Data pengguna diperbarui.", "user": sanitize_user(user)}), 200


@app.route("/api/users/<int:user_id>", methods=["DELETE"])
@admin_required
def delete_user(user_id: int):
    if user_id == session.get("user_id"):
        return jsonify({"error": "Administrator tidak dapat menghapus akun sendiri."}), 400
    store = load_store()
    before = len(store["users"])
    store["users"] = [u for u in store["users"] if u["id"] != user_id]
    if len(store["users"]) == before:
        return jsonify({"error": "Pengguna tidak ditemukan."}), 404
    save_store(store)
    return jsonify({"message": "Pengguna dihapus."}), 200


if __name__ == "__main__":
    logger.info("Starting %s in %s mode on %s:%s", Config.APP_NAME, Config.APP_ENV, Config.HOST, Config.PORT)
    app.run(host=Config.HOST, port=Config.PORT, debug=Config.DEBUG)
