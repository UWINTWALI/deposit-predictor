// batch.js: the "Batch call list" view: read a CSV in the browser, send
// POST /predict_batch, show the clients ranked by chance, download the list.
"use strict";

(() => {
  const MAX_ROWS = 1000;
  const NUMBERS = new Set(["age", "balance", "day", "campaign", "previous", "pdays"]);
  let ranked = [];                       // [{client, result}] sorted by probability

  const fields = () => Object.keys(DP.data.api.fields);   // the 15 inputs, model order

  function showError(message) {
    const box = DP.$("#batch-error");
    box.textContent = message;
    box.hidden = !message;
  }

  function showNote(message) {
    const box = DP.$("#batch-note");
    box.textContent = message;
    box.hidden = !message;
  }

  /** Simple CSV reader: comma or semicolon, optional quotes, no line breaks inside cells. */
  function parseCSV(text) {
    const lines = text.replace(/^﻿/, "").split(/\r?\n/).filter((l) => l.trim() !== "");
    if (lines.length < 2) throw new Error("The file needs a header row and at least one client.");
    const sep = (lines[0].match(/;/g) || []).length > (lines[0].match(/,/g) || []).length ? ";" : ",";
    const clean = (cell) => cell.trim().replace(/^"(.*)"$/, "$1").trim();
    const header = lines[0].split(sep).map(clean);
    const missing = fields().filter((f) => !header.includes(f));
    if (missing.length) throw new Error(`Missing columns ${missing.join(", ")}. Compare your header with the example table.`);
    const ignored = header.filter((h) => h && !fields().includes(h));
    const rows = lines.slice(1).map((line, i) => {
      const cells = line.split(sep).map(clean);
      if (cells.length !== header.length) throw new Error(`Row ${i + 2} has ${cells.length} values but the header has ${header.length}`);
      const client = {};
      for (const f of fields()) {
        const value = cells[header.indexOf(f)];
        client[f] = NUMBERS.has(f) ? (value === "" || isNaN(Number(value)) ? value : Number(value)) : value;
      }
      return client;
    });
    if (rows.length > MAX_ROWS) throw new Error(`The file has ${rows.length} clients and the limit is 1,000`);
    return { rows, ignored };
  }

  async function score(clients, sourceLabel, ignored = []) {
    showError("");
    const notes = [`${clients.length} ${clients.length === 1 ? "client" : "clients"} loaded from ${sourceLabel}`];
    if (ignored.length) notes.push(`Ignored columns ${ignored.join(", ")}`);
    showNote(notes.join(" · "));
    const { ok, status, data } = await DP.postJSON("/predict_batch", { clients });
    if (!ok) {
      if (status === 422) {
        const items = data.detail.slice(0, 8).map((d) =>
          `${d.field.replace(/^clients\[(\d+)\]\.(.*)$/, (_, i, f) => `Row ${+i + 2} · ${f}`)} ${d.error.replace(/^Input should be /, "must be ").replace(/'/g, "")}`);
        if (data.detail.length > 8) items.push(`and ${data.detail.length - 8} more`);
        fail("Some values are not valid", "Fix these rows and upload the file again.", items);
      } else {
        fail("Something went wrong", "The file could not be scored. Please try again.");
      }
      return;
    }
    ranked = clients.map((client, i) => ({ client, result: data.results[i] }))
      .sort((a, b) => b.result.probability - a.result.probability);
    render(data);
  }

  function render(data) {
    DP.$("#batch-results").hidden = false;
    DP.$("#batch-summary").innerHTML = [
      `${data.n} scored`,
      `${data.n_call} to call`,
      `Threshold ${DP.pct(ranked[0].result.threshold, true)}`,
    ].map((t) => `<span class="chip">${t}</span>`).join("");
    DP.$("#batch-table tbody").innerHTML = ranked.map(({ client: c, result: r }, i) => `
      <tr><td>${i + 1}</td>
        <td><span class="pbar"><i><b style="width:${(r.probability * 100).toFixed(1)}%"></b></i>${DP.pct(r.probability)}</span></td>
        <td>${r.decision === "call" ? '<span class="chip call">Call</span>' : '<span class="chip">Not now</span>'}</td>
        <td>${DP.escape(c.age)}</td><td>${DP.escape(DP.pretty(c.job))}</td>
        <td>${DP.escape(DP.pretty(c.poutcome))}</td><td>${DP.escape(DP.pretty(c.month))}</td></tr>`).join("");
    DP.$("#batch-results").scrollIntoView({ behavior: "smooth", block: "start" });
  }

  function toCSV() {
    const head = ["rank", "probability", "decision", ...fields()];
    const lines = ranked.map(({ client, result }, i) =>
      [i + 1, result.probability, result.decision, ...fields().map((f) => client[f])].join(","));
    return [head.join(","), ...lines].join("\n");
  }

  function fail(title, text, items = []) {
    DP.$("#batch-results").hidden = true;
    showNote("");
    showError("");
    DP.modal({ title, text, items, template: true });
  }

  async function readFile(file) {
    if (!file) return;
    DP.$("#file-name").textContent = file.name;
    DP.$("#csv-input").value = "";                      // allow choosing the same file again
    if (!/\.csv$/i.test(file.name)) {
      return fail("This is not a CSV file", `${file.name} cannot be read. Save your sheet as CSV and upload it again.`);
    }
    if (file.size === 0) return fail("The file is empty", "Add a header row and at least one client.");
    if (file.size > 2 * 1024 * 1024) return fail("The file is too large", "Upload at most 1,000 clients per file.");
    try {
      const { rows, ignored } = parseCSV(await file.text());
      await score(rows, file.name, ignored);
    } catch (err) {
      fail("We could not read this file", err.message);
    }
  }

  function renderGuide() {
    const api = DP.data.api;
    if (!api || DP.$("#guide-table thead").children.length) return;
    const example = api.examples[api.examples.length - 1];
    DP.$("#guide-table thead").innerHTML = `<tr>${fields().map((f) => `<th>${f}</th>`).join("")}</tr>`;
    DP.$("#guide-table tbody").innerHTML = `<tr>${fields().map((f) => `<td>${DP.escape(example[f])}</td>`).join("")}</tr>`;
  }
  DP.hooks.batch = renderGuide;

  DP.$("#csv-input").addEventListener("change", (e) => readFile(e.target.files[0]));
  const zone = DP.$("#dropzone");
  zone.addEventListener("dragover", (e) => { e.preventDefault(); zone.classList.add("over"); });
  zone.addEventListener("dragleave", () => zone.classList.remove("over"));
  zone.addEventListener("drop", (e) => {
    e.preventDefault();
    zone.classList.remove("over");
    readFile(e.dataTransfer.files[0]);
  });
  DP.$("#load-samples").addEventListener("click", () => {
    DP.$("#file-name").textContent = "No file chosen";
    score(DP.data.api.examples, "samples");
  });
  DP.$("#template-btn").addEventListener("click", () => {
    const rows = DP.data.api.examples.map((c) => fields().map((f) => c[f]).join(","));
    DP.download("clients_template.csv", [fields().join(","), ...rows].join("\n"));
  });
  DP.$("#download-list").addEventListener("click", () => {
    DP.download("call_list.csv", toCSV());
    DP.toast("Call list downloaded");
  });
})();
