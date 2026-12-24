/**
 * Konfigurasi Runtime Front-end Lacak Fasum (Twelve-Factor App: Factor III - Config).
 * Berkas ini dapat di-generate otomatis dari `.env` melalui `npm run build:config`
 * (scripts/generate-config.js) sesuai environment target (development / staging / production).
 */
(function initLacakFasumConfig(globalScope) {
  const isLocalHost = ["localhost", "127.0.0.1", ""].includes(globalScope.location.hostname);

  const defaultConfig = {
    APP_NAME: "Lacak Fasum",
    APP_ENV: isLocalHost ? "development" : "production",
    API_BASE_URL: isLocalHost ? "http://localhost:5000/api" : "",
    ENABLE_DEMO_FALLBACK: true,
  };

  globalScope.LACAK_FASUM_CONFIG = Object.freeze({
    ...defaultConfig,
    ...(globalScope.__LACAK_FASUM_ENV__ || {}),
  });
})(window);
