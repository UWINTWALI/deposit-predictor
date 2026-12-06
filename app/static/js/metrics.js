// metrics.js: the "Model metrics" view and the numbers on the Home page.
// Every value comes from GET /model (metadata) and GET /metrics (evaluation report).
"use strict";

(() => {
  const f3 = (x) => Number(x).toFixed(3);
  const int = (x) => Number(x).toLocaleString("en-US");
  let rendered = false;

  function kpis(model, report) {
    const t = model.test_metrics;
    const items = [
      ["PR-AUC", f3(t.pr_auc), `random calling ${f3(report.base_rate)}`, true],
      ["Recall", f3(t.recall), "share of subscribers found"],
      ["Precision", f3(t.precision), "share of calls that succeed"],
      ["F1 score", f3(t.f1), "balance of the two"],
      ["ROC-AUC", f3(t.roc_auc), "random 0.500"],
      ["Accuracy", f3(t.accuracy), "misleading for rare outcomes"],
    ];
    DP.$("#kpis").innerHTML = items.map(([name, value, hint, main]) =>
      `<div class="kpi${main ? " main" : ""}"><span>${name}</span><strong>${value}</strong><span>${hint}</span></div>`).join("");
  }

  function modelBars(report) {
    const max = 0.5;
    DP.$("#model-bars").innerHTML = report.cv_models.map((m) => {
      const name = m.model.replace(" (tuned)", "").replace(" (reference)", "").replace("Ensemble: ", "Ensemble ").replace(/'/g, "");
      const left = ((m.pr_auc - m.pr_auc_sd) / max) * 100;
      const width = ((2 * m.pr_auc_sd) / max) * 100;
      return `<div class="bar-row${m.selected ? " sel" : ""}"><span>${DP.escape(name)}${m.selected ? " ✓" : ""}</span>
        <span class="bar-track"><span class="bar-val" style="width:${(m.pr_auc / max) * 100}%"></span>
        <span class="bar-sd" style="left:${left}%;width:${width}%"></span></span><span>${f3(m.pr_auc)}</span></div>`;
    }).join("");
  }

  function threshold(report, key) {
    const t = report.thresholds[key];
    const cm = t.confusion_matrix;
    DP.$$("#thr-toggle button").forEach((b) => b.setAttribute("aria-selected", String(b.dataset.thr === key)));
    DP.$("#thr-text").textContent = key === "chosen"
      ? `Threshold ${f3(t.threshold)} was set on training data to find at least 60% of subscribers. ` +
        `It calls ${DP.pct(t.flagged, true)} of clients and finds ${int(cm.tp)} of ${int(cm.tp + cm.fn)} subscribers.`
      : `The default 0.5 calls only ${DP.pct(t.flagged, true)} of clients and finds ` +
        `${int(cm.tp)} of ${int(cm.tp + cm.fn)} subscribers, missing three in four.`;
    DP.$("#cm").innerHTML = `
      <span></span><span class="h">Not called</span><span class="h">Called</span>
      <span class="h">Did not subscribe</span><div class="c ok"><strong>${int(cm.tn)}</strong>correct</div><div class="c"><strong>${int(cm.fp)}</strong>wasted calls</div>
      <span class="h">Subscribed</span><div class="c"><strong>${int(cm.fn)}</strong>missed</div><div class="c ok"><strong>${int(cm.tp)}</strong>found</div>`;
    DP.$("#thr-kpis").innerHTML = [["Recall", t.recall], ["Precision", t.precision], ["F1", t.f1], ["Accuracy", t.accuracy]]
      .map(([n, v]) => `<div><strong>${f3(v)}</strong><span>${n}</span></div>`).join("");
  }

  function gain(report) {
    DP.$("#gain").innerHTML = report.gain.map((g) => `
      <div class="gain-col" title="Calling the top ${g.top_share}% reaches ${DP.pct(g.reach, true)} of subscribers">
        <span class="num">${Math.round(g.reach * 100)}%</span>
        <div class="v" style="height:${g.reach * 150}px"></div>
        <div class="r" style="bottom:${(g.top_share / 100) * 150}px"></div>
        <span class="lbl">top ${g.top_share}%</span></div>`).join("");
  }

  function tables(report) {
    DP.$("#bands tbody").innerHTML = report.score_bands.map((b) => {
      const [lo, hi] = b.band.split("-");
      return `<tr><td>${DP.pct(+lo, true)} – ${DP.pct(+hi, true)}</td><td>${int(b.clients)}</td><td>${DP.pct(b.subscribed, true)}</td></tr>`;
    }).join("");
    DP.$("#time tbody").innerHTML = report.time_blocks.map((t) =>
      `<tr><td>${t.block}${t.block === 1 ? " · 2008" : t.block === 5 ? " · 2010" : ""}</td><td>${int(t.clients)}</td>` +
      `<td>${DP.pct(t.rate, true)}</td><td>${f3(t.roc_auc)}</td><td>${f3(t.pr_auc)}</td></tr>`).join("");
  }

  function details(model, report) {
    const p = model.best_params;
    const rows = [
      ["Model", model.model_name],
      ["Version", `${model.model_version} · trained ${model.trained_on}`],
      ["Settings", `learning rate ${p.learning_rate} · up to ${p.max_iter} trees · ${p.max_leaf_nodes} leaves`],
      ["Calling threshold", f3(model.threshold)],
      ["CV PR-AUC", f3(model.cv_pr_auc)],
      ["Training rows", int(report.n_train)],
      ["Test rows", `${int(report.n_test)} with ${int(report.n_test_positive)} subscribers`],
      ["Inputs", `${model.features.length} facts known before the call`],
      ["scikit-learn", model.sklearn_version],
    ];
    DP.$("#model-details").innerHTML = rows.map(([k, v]) => `<dt>${k}</dt><dd>${DP.escape(v)}</dd>`).join("");
  }

  DP.metrics = {
    render() {
      const { model, metrics: report } = DP.data;
      if (rendered || !model || !report) return;
      kpis(model, report);
      modelBars(report);
      threshold(report, "chosen");
      gain(report);
      tables(report);
      details(model, report);
      rendered = true;
    },
    home() {
      const { model, metrics: report } = DP.data;
      if (!model || !report) return;
      const top20 = report.gain.find((g) => g.top_share === 20);
      DP.$('[data-stat="reach20"]').textContent = `${Math.round(top20.reach * 100)}%`;
      DP.$('[data-stat="recall"]').textContent = `${Math.round(model.test_metrics.recall * 100)}%`;
      DP.$('[data-stat="lift"]').textContent = `${(model.test_metrics.pr_auc / report.base_rate).toFixed(1)}×`;
      DP.$('[data-stat="base"]').textContent = `1 in ${Math.round(1 / report.base_rate)}`;
    },
  };

  DP.$("#thr-toggle").addEventListener("click", (e) => {
    const button = e.target.closest("button[data-thr]");
    if (button && DP.data.metrics) threshold(DP.data.metrics, button.dataset.thr);
  });
  DP.hooks.metrics = () => DP.metrics.render();
})();
