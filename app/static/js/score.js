// score.js: the "Score a client" view: build the form from /api, send
// POST /predict, show the result ring, errors and recent estimates.
"use strict";

(() => {
  const MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"];
  const NUMBERS = ["age", "balance", "day", "campaign", "previous", "pdays"];
  const RADIOS = ["default", "housing", "loan"];
  const SELECTS = ["job", "marital", "education", "contact", "month", "poutcome"];
  const RING = 326.73;               // circumference of the gauge circle (r = 52)
  const HISTORY_KEY = "dp-history";

  const form = DP.$("#client-form");
  const never = DP.$("#never");
  let neverCode = -1;
  let lastResult = null;

  DP.score = {};

  DP.score.buildForm = (fields) => {
    for (const [name, spec] of Object.entries(fields)) {
      if (RADIOS.includes(name)) {
        DP.$(`.choice[data-name="${name}"]`).innerHTML = spec.levels.map((lv, i) =>
          `<label><input type="radio" name="${name}" value="${lv}"${i === 0 ? " checked" : ""}>` +
          `<span>${DP.pretty(lv)}</span></label>`).join("");
      } else if (spec.levels) {
        const levels = name === "month" ? MONTHS.filter((m) => spec.levels.includes(m)) : spec.levels;
        form.elements[name].innerHTML = '<option value="" selected disabled>Choose…</option>' +
          levels.map((lv) => `<option value="${lv}">${DP.pretty(lv)}</option>`).join("");
      } else {
        const input = form.elements[name];
        input.min = name === "pdays" ? 1 : spec.min;
        input.max = spec.max;
        if (name === "pdays") neverCode = spec.never;
      }
    }
  };

  function applyNever() {
    // a client never contacted before has no earlier contacts and no last result
    const off = never.checked;
    ["pdays", "previous", "poutcome"].forEach((n) => (form.elements[n].disabled = off));
    if (off) {
      form.elements.pdays.value = "";
      form.elements.previous.value = 0;
      form.elements.poutcome.value = "unknown";
    }
  }

  function readForm() {
    const data = {};
    for (const name of [...SELECTS, ...RADIOS]) data[name] = form.elements[name].value;
    for (const name of NUMBERS) {
      const raw = form.elements[name].value.trim();
      data[name] = raw === "" ? null : Number(raw);
    }
    if (never.checked) data.pdays = neverCode;
    return data;
  }

  DP.score.fill = (client) => {
    form.reset();
    for (const [name, value] of Object.entries(client)) {
      if (RADIOS.includes(name)) form.querySelector(`input[name="${name}"][value="${value}"]`).checked = true;
      else form.elements[name].value = value;
    }
    never.checked = client.pdays === neverCode;
    applyNever();
    if (!never.checked) form.elements.pdays.value = client.pdays;
    clearErrors();
  };

  function clearErrors() {
    DP.$$(".error", form).forEach((el) => (el.textContent = ""));
    DP.$$("[aria-invalid]", form).forEach((el) => el.removeAttribute("aria-invalid"));
    DP.$("#form-error").hidden = true;
  }

  function sentence(error) {
    if (error === "Input should be a valid integer") return "Enter a whole number.";
    if (/^Input should be '/.test(error)) return "Choose an option.";
    const text = error.replace(/^Input should be /, "Must be ");
    return text.charAt(0).toUpperCase() + text.slice(1) + (text.endsWith(".") ? "" : ".");
  }

  function showErrors(detail) {
    const general = [];
    for (const { field, error } of detail) {
      const slot = DP.$(`.error[data-for="${field}"]`, form);
      if (!slot) { general.push(sentence(error)); continue; }
      slot.textContent = sentence(error);
      const input = form.elements[field];
      if (input && input.setAttribute) input.setAttribute("aria-invalid", "true");
    }
    const box = DP.$("#form-error");
    box.textContent = general.length ? general.join(" ") : "Check the highlighted fields";
    box.hidden = false;
    const first = DP.$(".error:not(:empty)", form);
    (first || box).scrollIntoView({ block: "center", behavior: "smooth" });
  }

  function showResult(r, client) {
    lastResult = { ...r, client };
    DP.$("#result-empty").hidden = true;
    const box = DP.$("#result");
    box.hidden = false;
    box.style.animation = "none"; void box.offsetWidth; box.style.animation = "";
    DP.$("#pct").textContent = DP.pct(r.probability);
    DP.$("#gauge-fill").style.strokeDashoffset = String(RING * (1 - r.probability));
    // threshold mark: rotate the small line around the centre of the ring
    DP.$("#gauge-mark").setAttribute("transform", `rotate(${r.threshold * 360} 60 60)`);
    const chip = DP.$("#decision");
    const call = r.decision === "call";
    chip.textContent = call ? "Call this client" : "Not now";
    chip.classList.toggle("call", call);
    const [low, high] = r.risk_band.split("-");
    DP.$("#band").textContent = `Clients scored ${DP.pct(+low, true)} to ${DP.pct(+high, true)} ` +
      `subscribed about ${Math.round(r.band_subscription_rate * 100)}% of the time`;
    DP.$("#threshold-note").textContent = `The mark shows the ${DP.pct(r.threshold, true)} calling threshold`;
    if (window.innerWidth < 1024) DP.$("#result-card").scrollIntoView({ behavior: "smooth" });
    addHistory(client, r);
  }

  /* ----- recent estimates (this browser only, if enabled in Settings) ----- */
  function addHistory(client, r) {
    if (!DP.settings.history) return;
    const same = (h) => JSON.stringify(h.client) === JSON.stringify(client);
    const items = DP.store.get(HISTORY_KEY, []).filter((h) => !same(h));   // no duplicates
    items.unshift({ client, probability: r.probability, decision: r.decision, at: Date.now() });
    DP.store.set(HISTORY_KEY, items.slice(0, 5));
    renderHistory();
  }

  function renderHistory() {
    const items = DP.settings.history ? DP.store.get(HISTORY_KEY, []) : [];
    DP.$("#history-card").hidden = items.length === 0;
    DP.$("#history-list").innerHTML = items.map((h, i) =>
      `<li><button type="button" data-i="${i}"><span>${h.client.age} y, ${DP.escape(DP.pretty(h.client.job))}, ` +
      `${DP.escape(DP.pretty(h.client.month))}</span><strong>${DP.pct(h.probability)}</strong></button></li>`).join("");
  }
  DP.score.renderHistory = renderHistory;

  DP.$("#history-list").addEventListener("click", (event) => {
    const button = event.target.closest("button[data-i]");
    if (!button) return;
    const item = DP.store.get(HISTORY_KEY, [])[+button.dataset.i];
    if (item) { DP.score.fill(item.client); submit(); }
  });
  DP.$("#clear-history").addEventListener("click", () => {
    DP.store.remove(HISTORY_KEY);
    renderHistory();
  });

  /* ----- submit ----- */
  async function submit() {
    clearErrors();
    const button = DP.$("#estimate-btn");
    button.disabled = true;
    const client = readForm();
    try {
      const { ok, status, data } = await DP.postJSON("/predict", client);
      if (ok) showResult(data, client);
      else if (status === 422) showErrors(data.detail);
      else showErrors([{ field: "server", error: "Something went wrong, please try again" }]);
    } catch (err) {
      showErrors([{ field: "network", error: "The service could not be reached" }]);
    } finally {
      button.disabled = false;
    }
  }
  DP.score.submit = submit;

  DP.score.tryExample = () => {
    DP.go("score");
    const examples = (DP.data.api && DP.data.api.examples) || [];
    if (examples.length) { DP.score.fill(examples[examples.length - 1]); submit(); }
  };

  form.addEventListener("submit", (event) => { event.preventDefault(); submit(); });
  form.addEventListener("reset", () => setTimeout(() => {
    never.checked = false; applyNever(); clearErrors();
  }));
  never.addEventListener("change", applyNever);
  DP.$('[data-action="fill-example"]').addEventListener("click", () => {
    const examples = DP.data.api.examples;
    DP.score.fill(examples[examples.length - 1]);
  });
  DP.$("#another-btn").addEventListener("click", () => {
    form.reset();
    DP.$("#result").hidden = true;
    DP.$("#result-empty").hidden = false;
    form.elements.age.focus();
  });
  DP.$("#copy-btn").addEventListener("click", async () => {
    if (!lastResult) return;
    try {
      await navigator.clipboard.writeText(JSON.stringify(lastResult, null, 2));
      DP.toast("Result copied");
    } catch (e) { DP.toast("Copy is not available here"); }
  });

  DP.hooks.score = renderHistory;
})();
