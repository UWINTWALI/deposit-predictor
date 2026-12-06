// main.js: start-up. Load the data once, wire the menu, theme, settings
// controls and call-to-action buttons, then show the page from the URL.
"use strict";

(() => {
  /* ----- settings view controls ----- */
  function syncSettingsView() {
    const s = DP.settings;
    DP.$$("#set-theme button").forEach((b) => b.classList.toggle("on", b.dataset.value === s.theme));
    DP.$$("#set-density button").forEach((b) => b.classList.toggle("on", b.dataset.value === s.density));
    DP.$("#set-hints").checked = s.hints;
    DP.$("#set-decimals").checked = s.decimals;
    DP.$("#set-history").checked = s.history;
  }
  DP.hooks.settingsChanged = () => { syncSettingsView(); if (DP.score) DP.score.renderHistory(); };

  DP.$("#set-theme").addEventListener("click", (e) => {
    const b = e.target.closest("button[data-value]");
    if (b) DP.saveSettings({ theme: b.dataset.value });
  });
  DP.$("#set-density").addEventListener("click", (e) => {
    const b = e.target.closest("button[data-value]");
    if (b) DP.saveSettings({ density: b.dataset.value });
  });
  DP.$("#set-hints").addEventListener("change", (e) => DP.saveSettings({ hints: e.target.checked }));
  DP.$("#set-decimals").addEventListener("change", (e) => DP.saveSettings({ decimals: e.target.checked }));
  DP.$("#set-history").addEventListener("change", (e) => {
    if (!e.target.checked) DP.store.remove("dp-history");
    DP.saveSettings({ history: e.target.checked });
  });
  DP.$("#reset-settings").addEventListener("click", () => { DP.resetSettings(); DP.toast("Settings reset"); });

  /* ----- theme toggle in the side bar: flip between light and dark ----- */
  DP.$("#theme-toggle").addEventListener("click", () => {
    const dark = document.documentElement.dataset.resolved === "dark";
    DP.saveSettings({ theme: dark ? "light" : "dark" });
  });

  /* ----- menu and call-to-action buttons ----- */
  DP.$("#modal-close").addEventListener("click", DP.closeModal);
  DP.$("#modal-template").addEventListener("click", () => { DP.$("#template-btn").click(); DP.closeModal(); });
  DP.$("#modal").addEventListener("click", (e) => { if (e.target.id === "modal") DP.closeModal(); });
  DP.$("#menu-btn").addEventListener("click", DP.openMenu);
  DP.$("#scrim").addEventListener("click", DP.closeMenu);
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") DP.closeMenu(); });
  DP.$$('[data-action="try-example"]').forEach((b) => b.addEventListener("click", DP.score.tryExample));

  /* ----- load the data once ----- */
  async function load() {
    const status = DP.$("#status");
    try {
      const [api, model, metrics, health] = await Promise.all(
        ["/api", "/model", "/metrics", "/health"].map(DP.getJSON));
      DP.data = { api, model, metrics };
      DP.score.buildForm(api.fields);
      status.classList.toggle("ok", health.model_loaded);
      status.lastChild.textContent = health.model_loaded ? "Model ready" : "Model not loaded";
      DP.$("#side-version").textContent = `model v${model.model_version}`;
      DP.metrics.home();
    } catch (err) {
      status.lastChild.textContent = "Service unavailable";
      DP.toast("Could not reach the service. Is the server running?");
    }
  }

  DP.applySettings();
  window.addEventListener("hashchange", DP.route);
  load().then(DP.route);
})();
