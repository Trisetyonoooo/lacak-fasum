const APP_CONFIG = window.LACAK_FASUM_CONFIG || {
  APP_NAME: "Lacak Fasum",
  APP_ENV: "development",
  API_BASE_URL: "http://localhost:5000/api",
  ENABLE_DEMO_FALLBACK: true,
};
const API_BASE = window.LACAK_FASUM_API || APP_CONFIG.API_BASE_URL || "http://localhost:5000/api";
const DEMO_KEY = "lacak_fasum_demo_store_v1";
const DEMO_USER_KEY = "lacak_fasum_demo_user_v1";

function getDemoStore() {
  const raw = localStorage.getItem(DEMO_KEY);
  if (raw) return JSON.parse(raw);
  const seed = {
    nextId: 10,
    users: [
      { id: 1, nama: "Budi Santoso", email: "budi@lacakfasum.id", role: "masyarakat" },
      { id: 2, nama: "Admin Lacak Fasum", email: "admin@lacakfasum.id", role: "administrator" },
    ],
    categories: [
      { id: 1, nama: "Jalan Rusak", deskripsi: "Jalan berlubang, retak, atau amblas" },
      { id: 2, nama: "Lampu Penerangan", deskripsi: "Lampu PJU mati, redup, atau tiang miring" },
      { id: 3, nama: "Drainase", deskripsi: "Saluran air tersumbat, meluap, atau rusak" },
      { id: 4, nama: "Taman & Fasilitas Publik", deskripsi: "Bangku taman, halte, atau rambu rusak" },
    ],
    reports: [
      {
        id: 1, user_id: 1, category_id: 1, judul: "Jalan berlubang di Jalan Merdeka",
        deskripsi: "Terdapat lubang cukup besar di tengah jalan yang membahayakan pengendara.",
        lokasi: "Jalan Merdeka No. 14, Purwokerto", status: "Menunggu", created_at: "2026-11-16 10:20:00",
      },
      {
        id: 2, user_id: 1, category_id: 2, judul: "Lampu jalan tidak menyala",
        deskripsi: "Tiga titik lampu penerangan jalan di sekitar simpang Sudirman padam.",
        lokasi: "Jl. Jenderal Sudirman KM 2", status: "Diproses", created_at: "2026-11-15 19:10:00",
      },
      {
        id: 3, user_id: 1, category_id: 3, judul: "Drainase tersumbat di RT 01",
        deskripsi: "Saluran air dipenuhi endapan sedimen sehingga meluap saat hujan.",
        lokasi: "Jl. Melati RT 01 / RW 03", status: "Selesai", created_at: "2026-11-10 07:45:00",
      },
    ],
    histories: [
      { id: 1, report_id: 1, status: "Menunggu", catatan: "Laporan dibuat oleh warga.", created_at: "2026-11-16 10:20:00" },
      { id: 2, report_id: 2, status: "Diproses", catatan: "Tim teknis PJU dijadwalkan mengecek lokasi.", created_at: "2026-11-16 09:05:00" },
      { id: 3, report_id: 3, status: "Selesai", catatan: "Saluran drainase sudah dibersihkan.", created_at: "2026-11-14 15:30:00" },
    ],
  };
  localStorage.setItem(DEMO_KEY, JSON.stringify(seed));
  return seed;
}

function saveDemoStore(store) {
  localStorage.setItem(DEMO_KEY, JSON.stringify(store));
}

function demoFallback(path, options = {}) {
  const method = (options.method || "GET").toUpperCase();
  const body = options.body ? JSON.parse(options.body) : {};
  const store = getDemoStore();
  const curUser = JSON.parse(localStorage.getItem(DEMO_USER_KEY) || "null");
  const enrich = (r) => ({
    ...r,
    kategori_nama: (store.categories.find((c) => c.id === r.category_id) || {}).nama || "Umum",
    pelapor_nama: (store.users.find((u) => u.id === r.user_id) || {}).nama || "Warga",
  });

  if (path === "/auth/login" && method === "POST") {
    const u = store.users.find((x) => x.email === (body.email || "").toLowerCase()) || store.users[0];
    localStorage.setItem(DEMO_USER_KEY, JSON.stringify(u));
    return { message: "Login berhasil (Mode PaaS Demo).", user: u };
  }
  if (path === "/auth/register" && method === "POST") {
    const u = { id: ++store.nextId, nama: body.nama, email: body.email.toLowerCase(), role: "masyarakat" };
    store.users.push(u);
    saveDemoStore(store);
    return { message: "Registrasi berhasil.", user: u };
  }
  if (path === "/auth/logout" && method === "POST") {
    localStorage.removeItem(DEMO_USER_KEY);
    return { message: "Logout berhasil." };
  }
  if (path === "/auth/me") {
    if (!curUser) throw new Error("Silakan login terlebih dahulu.");
    return { user: curUser };
  }
  if (path === "/dashboard") {
    const reps = curUser && curUser.role === "administrator" ? store.reports : store.reports.filter((r) => r.user_id === (curUser ? curUser.id : 1));
    return {
      summary: {
        total: reps.length,
        menunggu: reps.filter((r) => r.status === "Menunggu").length,
        diproses: reps.filter((r) => r.status === "Diproses").length,
        selesai: reps.filter((r) => r.status === "Selesai").length,
      },
      recent_reports: reps.map(enrich),
    };
  }
  if (path === "/categories" && method === "GET") return { categories: store.categories };
  if (path === "/categories" && method === "POST") {
    const c = { id: ++store.nextId, nama: body.nama, deskripsi: body.deskripsi || "" };
    store.categories.push(c);
    saveDemoStore(store);
    return { category: c };
  }
  if (path.startsWith("/categories/") && method === "DELETE") {
    const id = Number(path.split("/")[2]);
    store.categories = store.categories.filter((c) => c.id !== id);
    saveDemoStore(store);
    return { message: "Kategori dihapus." };
  }
  if (path === "/users" && method === "GET") return { users: store.users };
  if (path === "/users" && method === "POST") {
    const u = { id: ++store.nextId, nama: body.nama, email: body.email, role: body.role || "masyarakat" };
    store.users.push(u);
    saveDemoStore(store);
    return { user: u };
  }
  if (path.startsWith("/users/") && method === "DELETE") {
    const id = Number(path.split("/")[2]);
    store.users = store.users.filter((u) => u.id !== id);
    saveDemoStore(store);
    return { message: "Pengguna dihapus." };
  }
  if (path.startsWith("/reports") && method === "GET") {
    const parts = path.split("?")[0].split("/");
    if (parts.length === 3 && parts[2]) {
      const id = Number(parts[2]);
      const r = store.reports.find((x) => x.id === id);
      return { report: enrich(r), histories: store.histories.filter((h) => h.report_id === id) };
    }
    return { reports: store.reports.map(enrich) };
  }
  if (path === "/reports" && method === "POST") {
    const r = {
      id: ++store.nextId, user_id: curUser ? curUser.id : 1, category_id: Number(body.category_id),
      judul: body.judul, deskripsi: body.deskripsi, lokasi: body.lokasi, status: "Menunggu",
      created_at: new Date().toISOString().slice(0, 19).replace("T", " "),
    };
    store.reports.unshift(r);
    store.histories.push({ id: ++store.nextId, report_id: r.id, status: "Menunggu", catatan: "Laporan dibuat.", created_at: r.created_at });
    saveDemoStore(store);
    return { report: enrich(r) };
  }
  if (path.startsWith("/reports/") && path.endsWith("/status") && method === "PATCH") {
    const id = Number(path.split("/")[2]);
    const r = store.reports.find((x) => x.id === id);
    if (r) {
      r.status = body.status;
      store.histories.push({ id: ++store.nextId, report_id: id, status: body.status, catatan: `Status diubah menjadi ${body.status}.`, created_at: new Date().toISOString().slice(0, 19).replace("T", " ") });
      saveDemoStore(store);
    }
    return { report: enrich(r) };
  }
  if (path.startsWith("/reports/") && method === "DELETE") {
    const id = Number(path.split("/")[2]);
    store.reports = store.reports.filter((x) => x.id !== id);
    saveDemoStore(store);
    return { message: "Laporan dihapus." };
  }
  return {};
}

async function apiRequest(path, options = {}) {
  const isPublicHost = !["localhost", "127.0.0.1", ""].includes(window.location.hostname);
  const configuredRemoteApi = Boolean(window.LACAK_FASUM_API || (APP_CONFIG.API_BASE_URL && !APP_CONFIG.API_BASE_URL.includes("localhost")));
  if (isPublicHost && !configuredRemoteApi && APP_CONFIG.ENABLE_DEMO_FALLBACK) {
    return demoFallback(path, options);
  }
  try {
    const response = await fetch(`${API_BASE}${path}`, {
      credentials: "include",
      headers: {
        "Content-Type": "application/json",
        ...(options.headers || {}),
      },
      ...options,
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
      throw new Error(data.error || `HTTP ${response.status}`);
    }
    return data;
  } catch (err) {
    if (err instanceof TypeError && APP_CONFIG.ENABLE_DEMO_FALLBACK) {
      return demoFallback(path, options);
    }
    throw err;
  }
}
