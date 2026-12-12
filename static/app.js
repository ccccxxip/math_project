"use strict";

const state = { presets: {}, problem: null, solution: null, stepIdx: 0 };
const $ = (id) => document.getElementById(id);
const esc = (v) => String(v ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
const fmt = (v, d = 2) => (v === null || v === undefined || Number.isNaN(v)) ? "—" : (Math.abs(v) < 1e-9 ? "0" : Number(Number(v).toFixed(d)).toLocaleString("ru-RU"));

function showError(msg) {
  $("errorBox").textContent = msg || "";
  $("errorBox").classList.toggle("hidden", !msg);
}

async function postJson(url, payload) {
  const res = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || "Ошибка сервера");
  return data;
}

function loadProblem(prob) {
  state.problem = JSON.parse(JSON.stringify(prob));
  $("problemTitle").value = state.problem.title || "Транспортная задача";
  $("problemStatement").value = state.problem.statement || "";
  $("inputM").value = state.problem.supplies.length;
  $("inputN").value = state.problem.demands.length;
  $("inputDummyCost").value = state.problem.dummy_cost ?? 0;
  renderInputMatrix();
  updateBalanceBadge();
}

function updateBalanceBadge() {
  const p = state.problem;
  const s = p.supplies.reduce((a, b) => a + b, 0);
  const d = p.demands.reduce((a, b) => a + b, 0);
  const diff = s - d;
  const badge = $("balanceBadge");
  if (Math.abs(diff) < 1e-6) {
    badge.className = "badge badge-ok";
    badge.textContent = `Закрытая: Σp = ${fmt(s)} = Σr = ${fmt(d)}`;
  } else {
    badge.className = "badge badge-warn";
    badge.textContent = diff > 0
      ? `Открытая (избыток): +${fmt(diff)} фикт. потр.`
      : `Открытая (дефицит): +${fmt(-diff)} фикт. пост.`;
  }
}

function resizeMatrix(newM, newN) {
  const m = Math.max(1, Math.min(80, newM)), n = Math.max(1, Math.min(80, newN)), p = state.problem;
  while (p.supplies.length < m) { p.supplies.push(20); p.supplier_names.push(`Поставщик ${p.supplies.length}`); p.costs.push(Array(p.demands.length).fill(5)); }
  while (p.demands.length < n) { p.demands.push(20); p.consumer_names.push(`Потребитель ${p.demands.length}`); }
  p.supplies.length = p.supplier_names.length = p.costs.length = m;
  p.demands.length = p.consumer_names.length = n;
  p.costs.forEach((r) => { while (r.length < n) r.push(5); r.length = n; });
  $("inputM").value = m; $("inputN").value = n;
  renderInputMatrix(); updateBalanceBadge();
}

function renderInputMatrix() {
  const p = state.problem, m = p.supplies.length, n = p.demands.length;
  let html = `<table class="matrix"><thead><tr><th>Поставщик \\ Потребитель</th>`;
  for (let j = 0; j < n; j++) html += `<th><input class="name-input" data-kind="cname" data-j="${j}" value="${esc(p.consumer_names[j])}"></th>`;
  html += `<th class="sum-col">Запасы</th></tr></thead><tbody>`;
  for (let i = 0; i < m; i++) {
    html += `<tr><th class="row-head"><input class="name-input" data-kind="sname" data-i="${i}" value="${esc(p.supplier_names[i])}"></th>`;
    for (let j = 0; j < n; j++) html += `<td><input class="cell-input" data-kind="cost" data-i="${i}" data-j="${j}" value="${p.costs[i][j] === null ? "X" : p.costs[i][j]}"></td>`;
    html += `<td class="sum-col"><input class="cell-input" type="number" min="0" step="any" data-kind="supply" data-i="${i}" value="${p.supplies[i]}"></td></tr>`;
  }
  html += `<tr class="sum-row"><th>Потребности</th>`;
  for (let j = 0; j < n; j++) html += `<td><input class="cell-input" type="number" min="0" step="any" data-kind="demand" data-j="${j}" value="${p.demands[j]}"></td>`;
  $("inputMatrixWrap").innerHTML = html + `<td>—</td></tr></tbody></table>`;
}

async function solveCurrent() {
  showError("");
  state.problem.title = $("problemTitle").value.trim() || "Транспортная задача";
  state.problem.statement = $("problemStatement").value.trim();
  state.problem.dummy_cost = Math.max(0, parseFloat($("inputDummyCost").value) || 0);
  try {
    const data = await postJson("/api/solve", { problem: state.problem, method: $("selectMethod").value });
    state.solution = data.solution;
    state.stepIdx = 0;
    renderResults();
  } catch (err) { showError(err.message); }
}

function renderResults() {
  const sol = state.solution;
  if (!sol) return;
  $("resultsSection").classList.remove("hidden");
  const bal = { closed: "Закрытая", excess_supply: "Открытая (избыток)", excess_demand: "Открытая (дефицит)" };
  const altTxt = sol.has_alternative ? "есть альтернативный план" : "решение единственное";

  $("answerCost").textContent = sol.feasible ? fmt(sol.optimal_cost) : "Задача неразрешима";
  $("answerMeta").textContent = `${bal[sol.system.balance_type]} • ${sol.iterations} итераций (${sol.time_ms} мс) • ${altTxt}`;
  $("statusNote").classList.toggle("hidden", sol.feasible);
  $("statusNote").textContent = sol.status;

  renderPlanMatrix($("resultMatrixWrap"), sol.plan, sol.system, sol.basis);
  const hasZeroBasis = sol.basis.some(([i, j]) => sol.plan[i][j] <= 1e-7);
  $("basisHint").textContent = hasZeroBasis ? "0* — нулевая базисная клетка (вырожденный план)." : "";

  renderRoutesList(sol);
  renderGraph(sol);
  renderStep();
  renderCompareAndAlt(sol);
}

function renderPlanMatrix(el, plan, sys, basisList) {
  const basis = new Set((basisList || []).map(([i, j]) => `${i},${j}`));
  let html = `<table class="matrix"><thead><tr><th>Поставщик \\ Потребитель</th>`;
  for (let j = 0; j < sys.n; j++) html += `<th class="${j === sys.dummy_col ? "dummy-cell" : ""}">${esc(sys.consumer_names[j])}</th>`;
  html += `<th class="sum-col">Запасы</th></tr></thead><tbody>`;
  for (let i = 0; i < sys.m; i++) {
    const rD = i === sys.dummy_row;
    html += `<tr><th class="row-head ${rD ? "dummy-cell" : ""}">${esc(sys.supplier_names[i])}</th>`;
    for (let j = 0; j < sys.n; j++) {
      const q = plan[i][j], forb = sys.forbidden[i][j], bas = basis.has(`${i},${j}`), dum = rD || j === sys.dummy_col;
      const cls = forb ? "forbidden-cell" : (dum && q > 1e-7) ? "dummy-cell" : q > 1e-7 ? "active-cell" : "";
      if (forb) {
        html += `<td class="${cls}"><span class="muted">×</span></td>`;
      } else if (q > 1e-7) {
        html += `<td class="${cls}"><span class="cell-main">${fmt(q)}</span><span class="cell-sub">× ${fmt(sys.orig_costs[i][j])}</span></td>`;
      } else {
        html += `<td><span class="muted">${bas ? "0*" : "·"}</span></td>`;
      }
    }
    html += `<td class="sum-col">${fmt(sys.supplies[i])}</td></tr>`;
  }
  html += `<tr class="sum-row"><th>Потребности</th>`;
  for (let j = 0; j < sys.n; j++) html += `<td>${fmt(sys.demands[j])}</td>`;
  el.innerHTML = html + `<td>${fmt(sys.supplies.reduce((a, b) => a + b, 0))}</td></tr></tbody></table>`;
}

function renderRoutesList(sol) {
  if (!sol.routes.length) { $("routesWrap").innerHTML = `<p class="muted">Нет допустимых перевозок.</p>`; return; }
  let html = `<table class="list-table"><thead><tr><th>Откуда</th><th>Куда</th><th>Объём</th><th>Тариф</th><th>Сумма</th></tr></thead><tbody>`;
  for (const r of sol.routes) {
    html += `<tr class="${r.is_dummy ? "dummy-cell" : ""}"><td>${esc(r.from)}</td><td>${esc(r.to)}</td><td><b>${fmt(r.qty)}</b></td><td>${fmt(r.cost)}</td><td>${fmt(r.subtotal)}</td></tr>`;
  }
  $("routesWrap").innerHTML = html + `</tbody></table>`;
}

function renderGraph(sol) {
  const sys = sol.system;
  if (sys.m > 12 || sys.n > 12) {
    $("graphWrap").innerHTML = `<p class="muted">Для матрицы ${sys.m}×${sys.n} граф скрыт, чтобы не перегружать экран.</p>`;
    return;
  }
  const w = 520, h = Math.max(220, Math.max(sys.m, sys.n) * 52 + 24);
  const maxQ = Math.max(1, ...sol.routes.map((r) => r.qty));
  const yAt = (k, tot) => 26 + ((k + 0.5) * (h - 44)) / tot;
  let edges = "", nodes = "";

  for (let i = 0; i < sys.m; i++) {
    for (let j = 0; j < sys.n; j++) {
      const q = sol.plan[i][j];
      if (q <= 1e-7) continue;
      const y1 = yAt(i, sys.m), y2 = yAt(j, sys.n), dum = i === sys.dummy_row || j === sys.dummy_col;
      const color = dum ? "#d97706" : "#2563eb", mx = 260 + (i - j) * 7, my = (y1 + y2) / 2;
      edges += `<line x1="145" y1="${y1}" x2="375" y2="${y2}" stroke="${color}" stroke-width="${(1.5 + (q / maxQ) * 4).toFixed(1)}" ${dum ? 'stroke-dasharray="5 4"' : ""} opacity="0.75" />`;
      edges += `<rect x="${mx - 16}" y="${my - 9}" width="32" height="17" rx="4" fill="#fff" stroke="${color}" /><text x="${mx}" y="${my + 4}" text-anchor="middle" font-size="11" font-weight="700" fill="${color}">${fmt(q, 1)}</text>`;
    }
  }
  for (let i = 0; i < sys.m; i++) {
    const y = yAt(i, sys.m), d = i === sys.dummy_row;
    nodes += `<rect x="8" y="${y - 15}" width="137" height="30" rx="7" fill="${d ? "#fffbeb" : "#eff6ff"}" stroke="${d ? "#d97706" : "#2563eb"}" /><text x="76" y="${y + 4}" text-anchor="middle" font-size="11.5" font-weight="600">${esc(sys.supplier_names[i].slice(0, 15))} (${fmt(sys.supplies[i])})</text>`;
  }
  for (let j = 0; j < sys.n; j++) {
    const y = yAt(j, sys.n), d = j === sys.dummy_col;
    nodes += `<rect x="375" y="${y - 15}" width="137" height="30" rx="7" fill="${d ? "#fffbeb" : "#ecfdf5"}" stroke="${d ? "#d97706" : "#059669"}" /><text x="443" y="${y + 4}" text-anchor="middle" font-size="11.5" font-weight="600">${esc(sys.consumer_names[j].slice(0, 15))} (${fmt(sys.demands[j])})</text>`;
  }
  $("graphWrap").innerHTML = `<svg viewBox="0 0 ${w} ${h}" width="100%">${edges}${nodes}</svg>`;
}

function renderStep() {
  const sol = state.solution, steps = sol.steps || [], wrap = $("stepMatrixWrap");
  if (!steps.length) {
    $("stepCounter").textContent = "Сводка";
    $("stepDesc").textContent = `Для матрицы ${sol.system.m}×${sol.system.n} пошаговая таблица скрыта (${sol.iterations} ит.).`;
    wrap.innerHTML = "";
    return;
  }
  state.stepIdx = Math.max(0, Math.min(steps.length - 1, state.stepIdx));
  const s = steps[state.stepIdx], sys = sol.system;
  $("stepCounter").textContent = `Шаг ${state.stepIdx + 1} из ${steps.length}`;
  $("stepDesc").textContent = `${s.title} — ${s.description} (Z=${fmt(s.cost)})`;
  $("btnPrevStep").disabled = state.stepIdx === 0;
  $("btnNextStep").disabled = state.stepIdx === steps.length - 1;

  const basis = new Set(s.basis.map(([i, j]) => `${i},${j}`));
  const signMap = new Map((s.cycle || []).map(([r, c], idx) => [`${r},${c}`, idx % 2 === 0 ? "+" : "−"]));
  let html = `<table class="matrix" id="stepTable"><thead><tr><th>uᵢ \\ vⱼ</th>`;
  for (let j = 0; j < sys.n; j++) html += `<th>${esc(sys.consumer_names[j])}</th>`;
  html += `<th class="pot-cell">uᵢ</th></tr></thead><tbody>`;

  for (let i = 0; i < sys.m; i++) {
    html += `<tr><th class="row-head">${esc(sys.supplier_names[i])}</th>`;
    for (let j = 0; j < sys.n; j++) {
      const key = `${i},${j}`, bas = basis.has(key), forb = sys.forbidden[i][j], sign = signMap.get(key);
      const cls = (forb ? "forbidden-cell" : s.plan[i][j] > 1e-7 ? "active-cell" : "")
        + (s.entering && s.entering[0] === i && s.entering[1] === j ? " entering-cell" : "");
      const body = bas
        ? `<span class="cell-main">${fmt(s.plan[i][j])}</span><span class="cell-sub">C=${forb ? "M" : fmt(sys.orig_costs[i][j])}</span>`
        : forb ? `<span class="muted">×</span>`
        : `<span class="${s.deltas[i][j] > 1e-7 ? "delta-pos" : "delta-ok"}">Δ=${fmt(s.deltas[i][j])}</span><span class="cell-sub">C=${fmt(sys.orig_costs[i][j])}</span>`;
      const badge = sign ? `<span class="sign-badge ${sign === "+" ? "sign-plus" : "sign-minus"}">${sign}</span>` : "";
      html += `<td class="${cls}" data-rc="${key}">${badge}${body}</td>`;
    }
    html += `<td class="pot-cell">u${i + 1}=${fmt(s.u[i])}</td></tr>`;
  }
  html += `<tr><th class="pot-cell">vⱼ</th>`;
  for (let j = 0; j < sys.n; j++) html += `<td class="pot-cell">v${j + 1}=${fmt(s.v[j])}</td>`;
  wrap.innerHTML = html + `<td class="pot-cell">—</td></tr></tbody></table>`;

  if (s.cycle && s.cycle.length >= 4) {
    const tbl = wrap.querySelector("#stepTable"), wr = wrap.getBoundingClientRect();
    const pts = s.cycle.map(([r, c]) => {
      const tr = tbl.querySelector(`td[data-rc="${r},${c}"]`).getBoundingClientRect();
      return [tr.left - wr.left + wrap.scrollLeft + tr.width / 2, tr.top - wr.top + wrap.scrollTop + tr.height / 2];
    });
    pts.push(pts[0]);
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("class", "cycle-svg");
    svg.setAttribute("width", tbl.offsetWidth); svg.setAttribute("height", tbl.offsetHeight);
    svg.innerHTML = `<polyline points="${pts.map((p) => p.join(",")).join(" ")}" fill="none" stroke="#d97706" stroke-width="2.5" stroke-dasharray="6 4" />`
      + pts.slice(0, -1).map(([x, y]) => `<circle cx="${x}" cy="${y}" r="4" fill="#d97706" />`).join("");
    wrap.appendChild(svg);
  }
}

function renderCompareAndAlt(sol) {
  let html = `<table class="list-table"><thead><tr><th>Метод начального плана</th><th>Стартовая стоимость</th><th>Итераций</th><th>Итог</th><th>Время</th></tr></thead><tbody>`;
  for (const r of sol.comparison) {
    html += `<tr><td><b>${esc(r.label)}</b></td><td>${fmt(r.initial_cost)}</td><td>${r.iterations}</td><td><b>${fmt(r.optimal_cost)}</b></td><td>${r.time_ms} мс</td></tr>`;
  }
  $("compareWrap").innerHTML = html + `</tbody></table>`;
  $("altMessage").textContent = sol.alternative_message;
  if (sol.has_alternative && sol.alternative) renderPlanMatrix($("altMatrixWrap"), sol.alternative.plan, sol.system, null);
  else $("altMatrixWrap").innerHTML = "";
}

async function init() {
  const data = await (await fetch("/api/presets")).json();
  state.presets = data.presets;
  const sel = $("presetSelect");
  sel.innerHTML = Object.values(state.presets).map((p) => `<option value="${esc(p.id)}">${esc(p.problem.title)}</option>`).join("");
  sel.value = "case1_forest";
  loadProblem(state.presets.case1_forest.problem);
  await solveCurrent();

  // Автоматическая загрузка при выборе пресета
  sel.onchange = async () => { const p = state.presets[sel.value]; if (p) { loadProblem(p.problem); await solveCurrent(); } };
  $("inputM").onchange = () => resizeMatrix(parseInt($("inputM").value, 10) || 1, state.problem.demands.length);
  $("inputN").onchange = () => resizeMatrix(state.problem.supplies.length, parseInt($("inputN").value, 10) || 1);

  $("inputMatrixWrap").oninput = (e) => {
    const t = e.target, k = t.dataset.kind, i = +t.dataset.i, j = +t.dataset.j;
    if (k === "sname") state.problem.supplier_names[i] = t.value;
    else if (k === "cname") state.problem.consumer_names[j] = t.value;
    else if (k === "supply") { state.problem.supplies[i] = Math.max(0, parseFloat(t.value) || 0); updateBalanceBadge(); }
    else if (k === "demand") { state.problem.demands[j] = Math.max(0, parseFloat(t.value) || 0); updateBalanceBadge(); }
    else if (k === "cost") {
      const raw = t.value.trim().toLowerCase();
      state.problem.costs[i][j] = ["x", "х", "inf", "∞", "-", "—"].includes(raw) ? null : (parseFloat(raw.replace(",", ".")) || 0);
    }
  };

  $("btnToggleInput").onclick = () => {
    const hidden = $("inputBody").classList.toggle("hidden");
    $("btnToggleInput").textContent = hidden ? "Показать таблицу" : "Свернуть таблицу";
  };
  $("btnSolve").onclick = solveCurrent;

  document.querySelectorAll(".tab").forEach((btn) => btn.onclick = () => {
    document.querySelectorAll(".tab, .tab-pane").forEach((el) => el.classList.remove("active"));
    btn.classList.add("active"); $(`tab-${btn.dataset.tab}`).classList.add("active");
    if (btn.dataset.tab === "steps") renderStep();
  });
  $("btnPrevStep").onclick = () => { state.stepIdx--; renderStep(); };
  $("btnNextStep").onclick = () => { state.stepIdx++; renderStep(); };
  window.onresize = () => { if ($("tab-steps").classList.contains("active")) renderStep(); };

  document.querySelectorAll(".close-modal").forEach((b) => b.onclick = () => $(b.dataset.close).classList.add("hidden"));
  $("btnRandomModal").onclick = () => $("modalRandom").classList.remove("hidden");
  $("btnGenRandom").onclick = async () => {
    try {
      const d = await postJson("/api/random", {
        m: +$("rndM").value || 4, n: +$("rndN").value || 5, mode: $("rndMode").value,
        cost_min: +$("rndMin").value || 1, cost_max: +$("rndMax").value || 40, forbidden_prob: (+$("rndForbidden").value || 0) / 100,
      });
      $("modalRandom").classList.add("hidden");
      loadProblem(d.problem); await solveCurrent();
    } catch (err) { showError(err.message); }
  };

  $("btnImportModal").onclick = () => $("modalImport").classList.remove("hidden");
  $("csvFileInput").onchange = (e) => {
    const f = e.target.files?.[0];
    if (!f) return;
    const r = new FileReader(); r.onload = () => { $("csvTextarea").value = String(r.result || ""); }; r.readAsText(f, "utf-8");
  };
  $("btnSampleCsv").onclick = () => {
    $("csvTextarea").value = "Поставщик \\ Потребитель;Магазин 1;Магазин 2;Магазин 3;Магазин 4;Запасы\nСклад А;2;3;5;1;30\nСклад Б;7;3;4;6;40\nСклад В;4;1;X;2;30\nПотребности;20;35;25;20;";
  };
  $("btnConfirmImport").onclick = async () => {
    try {
      const d = await postJson("/api/import_csv", { content: $("csvTextarea").value });
      $("modalImport").classList.add("hidden");
      loadProblem(d.problem); await solveCurrent();
    } catch (err) { showError("Ошибка импорта: " + err.message); }
  };

  $("btnExportCsv").onclick = async () => {
    try {
      const res = await postJson("/api/export_csv", { problem: state.problem, method: $("selectMethod").value });
      const a = document.createElement("a");
      a.href = URL.createObjectURL(new Blob([res.content], { type: "text/csv;charset=utf-8" }));
      a.download = res.filename; a.click(); URL.revokeObjectURL(a.href);
    } catch (err) { showError(err.message); }
  };
}

document.addEventListener("DOMContentLoaded", init);
