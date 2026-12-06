// core.js: shared helpers, settings (theme, density...), the page router and
// the data loaded once from the API. Everything lives on one object: window.DP.
"use strict";

const DP = (window.DP = {
  data: { api: null, model: null, metrics: null },
  hooks: {},           // view name -> function called when that view opens
});

/* ---------------- small helpers ---------------- */
DP.$ = (sel, root = document) => root.querySelector(sel);
DP.$$ = (sel, root = document) => [...root.querySelectorAll(sel)];

DP.pretty = (level) => {
  if (level === "unknown") return "Not known";
  const text = String(level).replace(/\.$/, "").replace(/-/g, " ");
  return text.charAt(0).toUpperCase() + text.slice(1);
};

DP.pct = (x, forceDecimal) => {
  const decimals = forceDecimal || DP.settings.decimals || x < 0.1 ? 1 : 0;
  return `${(x * 100).toFixed(decimals)}%`;
};

DP.escape = (s) => String(s).replace(/[&<>"']/g, (c) =>
  ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

DP.toast = (message) => {
  const box = DP.$("#toast");
  box.textContent = message;
  box.hidden = false;
  clearTimeout(DP._toastTimer);
  DP._toastTimer = setTimeout(() => (box.hidden = true), 2200);
};

DP.download = (filename, text, type = "text/csv") => {
  const url = URL.createObjectURL(new Blob([text], { type }));
  const link = Object.assign(document.createElement("a"), { href: url, download: filename });
  document.body.appendChild(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
};

DP.getJSON = async (url) => {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`${url}: ${response.status}`);
  return response.json();
};

DP.postJSON = async (url, body) => {
  const response = await fetch(url, {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
  });
  let data = null;
  try { data = await response.json(); } catch (e) { /* empty body */ }
  return { ok: response.ok, status: response.status, data };
};

/** Warning pop-up: DP.modal({ title, text, items: [...], template: true }) */
DP.modal = ({ title, text = "", items = [], template = false }) => {
  const box = DP.$("#modal");
  DP.$("#modal-title").textContent = title;
  DP.$("#modal-text").textContent = text;
  DP.$("#modal-list").innerHTML = items.map((i) => `<li>${DP.escape(i)}</li>`).join("");
  DP.$("#modal-list").hidden = items.length === 0;
  DP.$("#modal-template").hidden = !template;
  if (typeof box.showModal === "function") { if (!box.open) box.showModal(); } else box.setAttribute("open", "");
  DP.$("#modal-close").focus();
};
DP.closeModal = () => { const box = DP.$("#modal"); if (box.open) box.close(); };

/* ---------------- settings (saved in this browser only) ---------------- */
const SETTINGS_KEY = "dp-settings";
const DEFAULTS = { theme: "system", density: "comfortable", hints: true, decimals: false, history: true };

DP.store = {
  get(key, fallback) {
    try { const v = localStorage.getItem(key); return v === null ? fallback : JSON.parse(v); }
    catch (e) { return fallback; }
  },
  set(key, value) {
    try { localStorage.setItem(key, JSON.stringify(value)); } catch (e) { /* private mode */ }
  },
  remove(key) { try { localStorage.removeItem(key); } catch (e) { /* ignore */ } },
};

DP.settings = { ...DEFAULTS, ...DP.store.get(SETTINGS_KEY, {}) };

DP.saveSettings = (changes) => {
  Object.assign(DP.settings, changes);
  DP.store.set(SETTINGS_KEY, DP.settings);
  DP.applySettings();
};

DP.resetSettings = () => {
  DP.settings = { ...DEFAULTS };
  DP.store.remove(SETTINGS_KEY);
  DP.store.remove("dp-history");
  DP.applySettings();
};

const darkQuery = window.matchMedia("(prefers-color-scheme: dark)");

DP.applySettings = () => {
  const root = document.documentElement;
  const s = DP.settings;
  if (s.theme === "system") delete root.dataset.theme; else root.dataset.theme = s.theme;
  const dark = s.theme === "dark" || (s.theme === "system" && darkQuery.matches);
  root.dataset.resolved = dark ? "dark" : "light";
  if (s.density === "compact") root.dataset.density = "compact"; else delete root.dataset.density;
  root.dataset.hints = s.hints ? "on" : "off";
  if (DP.hooks.settingsChanged) DP.hooks.settingsChanged();
};
darkQuery.addEventListener("change", () => DP.applySettings());

/* ---------------- router: #/home, #/score, ... ---------------- */
DP.route = () => {
  const name = (location.hash.replace(/^#\/?/, "") || "home").split("?")[0];
  const view = DP.$(`.view[data-view="${name}"]`) || DP.$('.view[data-view="home"]');
  const current = view.dataset.view;
  DP.$$(".view").forEach((v) => v.classList.toggle("active", v === view));
  DP.$$(".nav a[data-route]").forEach((a) =>
    a.dataset.route === current ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current"));
  DP.$("#page-title").textContent = view.dataset.title;
  DP.$("#page-sub").textContent = view.dataset.sub || "";
  document.title = current === "home" ? "Deposit Predictor" : `${view.dataset.title} · Deposit Predictor`;
  DP.$(".top-cta").hidden = current === "score";
  DP.closeMenu();
  window.scrollTo(0, 0);
  if (DP.hooks[current]) DP.hooks[current]();
};

DP.go = (name) => {
  if (location.hash === `#/${name}`) DP.route(); else location.hash = `#/${name}`;
};

/* ---------------- mobile side menu ---------------- */
DP.openMenu = () => {
  DP.$("#sidebar").classList.add("open");
  DP.$("#scrim").hidden = false;
  DP.$("#menu-btn").setAttribute("aria-expanded", "true");
};
DP.closeMenu = () => {
  DP.$("#sidebar").classList.remove("open");
  DP.$("#scrim").hidden = true;
  DP.$("#menu-btn").setAttribute("aria-expanded", "false");
};
