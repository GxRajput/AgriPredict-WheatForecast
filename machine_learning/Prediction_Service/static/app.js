/* AgriPredict Wheat Forecast ML - web GUI logic.
 * Plain JavaScript. Reads only from the same-origin API (/api/v1/...).
 * No external libraries and no CDN requests. */
(function () {
  "use strict";

  const API = "/api/v1";
  const NS = "http://www.w3.org/2000/svg";
  const state = {
    latest: null,
    history: [],
    f7: null,
    f30: null,
    modelInfo: null,
    quality: null,
    status: null,
    chartRange: "90",
    chartHorizon: 7,
    forecastHorizon: 7,
    historyRange: "90",
    historyHorizon: 7,
    errors: [],
  };

  /* ---------- small helpers ---------- */
  const $ = (id) => document.getElementById(id);

  function esc(v) {
    return String(v == null ? "" : v)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
  }

  function num(v, digits) {
    if (v === null || v === undefined || Number.isNaN(Number(v))) return "—";
    return Number(v).toLocaleString("en-PK", { minimumFractionDigits: digits, maximumFractionDigits: digits });
  }

  function pkr(v, digits) {
    if (v === null || v === undefined || Number.isNaN(Number(v))) return "—";
    return "PKR " + num(v, digits === undefined ? 0 : digits);
  }

  function signedPct(v) {
    if (v === null || v === undefined || Number.isNaN(Number(v))) return "—";
    const n = Number(v);
    return (n > 0 ? "+" : "") + n.toFixed(2) + "%";
  }

  function signedPkr(v) {
    if (v === null || v === undefined || Number.isNaN(Number(v))) return "—";
    const n = Number(v);
    return (n > 0 ? "+" : "") + num(n, 0) + " PKR";
  }

  function trendClass(v) {
    if (v === null || v === undefined) return "flat";
    return Number(v) > 0 ? "up" : Number(v) < 0 ? "down" : "flat";
  }

  function trendArrow(trend) {
    if (trend === "increasing") return "▲ increasing";
    if (trend === "decreasing") return "▼ decreasing";
    return "■ stable";
  }

  function shortDate(iso) {
    if (!iso) return "—";
    const d = new Date(iso + "T00:00:00");
    if (Number.isNaN(d.getTime())) return iso;
    return d.toLocaleDateString("en-GB", { day: "2-digit", month: "short", year: "numeric" });
  }

  async function getJSON(path) {
    const res = await fetch(path, { headers: { Accept: "application/json" } });
    const body = await res.json().catch(() => null);
    if (!res.ok) {
      const msg = (body && (body.message || (body.detail && body.detail.message) || body.detail || body.status)) || ("HTTP " + res.status);
      const err = new Error(typeof msg === "string" ? msg : JSON.stringify(msg));
      err.status = res.status;
      throw err;
    }
    return body;
  }

  function svgEl(name, attrs, text) {
    const el = document.createElementNS(NS, name);
    if (attrs) Object.keys(attrs).forEach((k) => el.setAttribute(k, attrs[k]));
    if (text !== undefined) el.textContent = text;
    return el;
  }

  function statHTML(label, value, note) {
    return '<div class="stat"><div class="stat-label">' + esc(label) + '</div><div class="stat-value">' + value +
      '</div>' + (note ? '<div class="stat-note">' + note + '</div>' : "") + "</div>";
  }

  /* ---------- chart ---------- */
  function niceTicks(min, max, count) {
    if (min === max) { min -= 1; max += 1; }
    const span = max - min;
    const step0 = span / (count - 1);
    const mag = Math.pow(10, Math.floor(Math.log10(step0)));
    const norm = step0 / mag;
    const step = (norm >= 7.5 ? 10 : norm >= 3.5 ? 5 : norm >= 1.5 ? 2 : 1) * mag;
    const start = Math.floor(min / step) * step;
    const ticks = [];
    for (let v = start; v <= max + step * 0.001; v += step) ticks.push(v);
    return ticks;
  }

  function drawChart(svgId, options) {
    const svg = $(svgId);
    if (!svg) return;
    svg.innerHTML = "";
    const actual = options.actual || [];
    const forecast = options.forecast || [];
    const W = 920, H = 350;
    const m = { l: 66, r: 20, t: 18, b: 40 };
    const iw = W - m.l - m.r, ih = H - m.t - m.b;

    if (actual.length === 0 && forecast.length === 0) {
      svg.appendChild(svgEl("text", { x: W / 2, y: H / 2, "text-anchor": "middle", fill: "#5b6658", "font-size": 15 }, "No data available"));
      return;
    }

    const tActual = actual.map((p) => ({ t: new Date(p.date + "T00:00:00").getTime(), price: p.price, date: p.date, label: p.label || "Actual" }));
    const anchor = tActual.length ? tActual[tActual.length - 1] : null;
    const tForecast = forecast.map((p) => ({
      t: new Date(p.forecast_date + "T00:00:00").getTime(),
      price: p.predicted_price, low: p.lower_interval, high: p.upper_interval,
      date: p.forecast_date, label: "Forecast",
    }));

    const xs = tActual.map((p) => p.t).concat(tForecast.map((p) => p.t));
    if (anchor && tForecast.length) xs.push(anchor.t);
    const xMin = Math.min.apply(null, xs), xMax = Math.max.apply(null, xs);
    const ys = tActual.map((p) => p.price).concat(tForecast.map((p) => p.price));
    tForecast.forEach((p) => { if (p.low != null) ys.push(p.low); if (p.high != null) ys.push(p.high); });
    let yMin = Math.min.apply(null, ys), yMax = Math.max.apply(null, ys);
    const pad = Math.max((yMax - yMin) * 0.08, 20);
    yMin -= pad; yMax += pad;

    const X = (t) => m.l + ((t - xMin) / Math.max(1, xMax - xMin)) * iw;
    const Y = (v) => m.t + (1 - (v - yMin) / Math.max(1, yMax - yMin)) * ih;

    const yTicks = niceTicks(yMin, yMax, 5);
    yTicks.forEach((v) => {
      if (v < yMin - 0.001 || v > yMax + 0.001) return;
      const y = Y(v);
      svg.appendChild(svgEl("line", { x1: m.l, x2: W - m.r, y1: y, y2: y, stroke: "#e6ecdf", "stroke-width": 1 }));
      svg.appendChild(svgEl("text", { x: m.l - 9, y: y + 4, "text-anchor": "end", fill: "#5b6658", "font-size": 11.5 }, Math.round(v).toLocaleString("en-PK")));
    });

    const spanDays = (xMax - xMin) / 86400000;
    const nX = 5;
    for (let i = 0; i < nX; i++) {
      const t = xMin + ((xMax - xMin) * i) / (nX - 1);
      const d = new Date(t);
      const label = spanDays > 900
        ? String(d.getFullYear())
        : d.toLocaleDateString("en-GB", { day: "2-digit", month: "short", year: spanDays > 400 ? "2-digit" : undefined });
      const x = X(t);
      svg.appendChild(svgEl("line", { x1: x, x2: x, y1: m.t, y2: H - m.b, stroke: "#f0f4ec", "stroke-width": 1 }));
      svg.appendChild(svgEl("text", { x: x, y: H - m.b + 18, "text-anchor": "middle", fill: "#5b6658", "font-size": 11.5 }, label));
    }

    svg.appendChild(svgEl("text", { x: 12, y: m.t + ih / 2, fill: "#5b6658", "font-size": 11.5,
      transform: "rotate(-90 12 " + (m.t + ih / 2) + ")", "text-anchor": "middle" }, "PKR per 40 kg"));

    if (tForecast.length && anchor) {
      const lowPts = [{ x: X(anchor.t), y: Y(anchor.price) }].concat(tForecast.map((p) => ({ x: X(p.t), y: Y(p.low != null ? p.low : p.price) })));
      const highPts = [{ x: X(anchor.t), y: Y(anchor.price) }].concat(tForecast.map((p) => ({ x: X(p.t), y: Y(p.high != null ? p.high : p.price) })));
      let d = "";
      lowPts.forEach((p, i) => { d += (i === 0 ? "M" : "L") + p.x.toFixed(1) + " " + p.y.toFixed(1); });
      highPts.slice().reverse().forEach((p) => { d += "L" + p.x.toFixed(1) + " " + p.y.toFixed(1); });
      d += "Z";
      svg.appendChild(svgEl("path", { d: d, fill: "rgba(217,119,6,0.16)", stroke: "none" }));
    }

    if (tActual.length > 1) {
      let d = "";
      tActual.forEach((p, i) => { d += (i === 0 ? "M" : "L") + X(p.t).toFixed(1) + " " + Y(p.price).toFixed(1); });
      svg.appendChild(svgEl("path", { d: d, fill: "none", stroke: "#15803d", "stroke-width": 2.2, "stroke-linejoin": "round", "stroke-linecap": "round" }));
    }
    tActual.forEach((p) => {
      const c = svgEl("circle", { cx: X(p.t).toFixed(1), cy: Y(p.price).toFixed(1), r: tActual.length > 60 ? 1.8 : tActual.length > 25 ? 2.6 : 3.6, fill: "#15803d", stroke: "#fff", "stroke-width": 1 });
      c.appendChild(svgEl("title", null, p.date + ": PKR " + Math.round(p.price).toLocaleString("en-PK") + " per 40 kg"));
      svg.appendChild(c);
    });

    if (tForecast.length) {
      let d = "";
      if (anchor) d += "M" + X(anchor.t).toFixed(1) + " " + Y(anchor.price).toFixed(1);
      tForecast.forEach((p, i) => { d += (d ? "L" : "M") + X(p.t).toFixed(1) + " " + Y(p.price).toFixed(1); });
      svg.appendChild(svgEl("path", { d: d, fill: "none", stroke: "#d97706", "stroke-width": 2.2, "stroke-dasharray": "6 4", "stroke-linejoin": "round" }));
      tForecast.forEach((p) => {
        const c = svgEl("circle", { cx: X(p.t).toFixed(1), cy: Y(p.price).toFixed(1), r: tForecast.length > 14 ? 2.2 : 3.4, fill: "#d97706", stroke: "#fff", "stroke-width": 1 });
        c.appendChild(svgEl("title", null, p.date + ": forecast PKR " + Math.round(p.price).toLocaleString("en-PK") +
          (p.low != null ? " (95% range " + Math.round(p.low).toLocaleString("en-PK") + " – " + Math.round(p.high).toLocaleString("en-PK") + ")" : "")));
        svg.appendChild(c);
      });
    }

    if (anchor) {
      const x = X(anchor.t), y = Y(anchor.price);
      svg.appendChild(svgEl("circle", { cx: x.toFixed(1), cy: y.toFixed(1), r: 5, fill: "#14532d", stroke: "#fff", "stroke-width": 2 }));
      const label = "Latest " + pkr(anchor.price, 0);
      const tx = Math.min(Math.max(x, m.l + 56), W - m.r - 62);
      svg.appendChild(svgEl("text", { x: tx.toFixed(1), y: Math.max(m.t + 12, y - 12).toFixed(1), "text-anchor": "middle", fill: "#14532d", "font-size": 11.5, "font-weight": 700 }, label));
    }
  }

  function selectRange(selector, value) {
    document.querySelectorAll(selector + " button").forEach((b) => {
      b.classList.toggle("active", b.dataset.range === value);
    });
  }

  function historySlice(range) {
    const rows = state.history.filter((r) => r.price_40kg != null);
    if (range === "all") return rows;
    const n = parseInt(range, 10) || 90;
    return rows.slice(-n);
  }

  function renderCharts() {
    const actualMain = historySlice(state.chartRange).map((r) => ({ date: r.date, price: r.price_40kg, label: "Actual" }));
    const fcMain = state.chartHorizon === 7
      ? ((state.f7 && state.f7.forecast) || [])
      : ((state.f30 && state.f30.forecast) || []);
    drawChart("chart", { actual: actualMain, forecast: fcMain });
    const note = $("chart-note");
    if (note) {
      const rangeLabel = state.chartRange === "all" ? "all verified quotes since 2007" : ("last " + state.chartRange + " verified quotes");
      note.textContent = "Chart shows " + rangeLabel + " (each point = one market quote). Dashed line = forecast for the next " + state.chartHorizon + " days.";
    }

    const actualHist = historySlice(state.historyRange).map((r) => ({ date: r.date, price: r.price_40kg }));
    const fcHist = state.historyHorizon === 7
      ? ((state.f7 && state.f7.forecast) || [])
      : ((state.f30 && state.f30.forecast) || []);
    drawChart("history-chart", { actual: actualHist, forecast: fcHist });
    const hNote = $("history-chart-note");
    if (hNote) {
      hNote.textContent = actualHist.length + " verified quotes plotted. Gaps are real: prices are reported on market days only. Dashed line = forecast for the next " + state.historyHorizon + " days.";
    }
  }

  /* ---------- dashboard ---------- */
  function renderFactors(f) {
    const box = $("dash-factors");
    const items = (f && f.key_factors) || [];
    if (!items.length) {
      box.innerHTML = '<li class="muted">No single factor stands out for this forecast.</li>';
      return;
    }
    box.innerHTML = items.map((k) => {
      const v = Number(k.effect_pkr) || 0;
      return "<li><span>" + esc(k.factor) + '</span><span class="' + (v >= 0 ? "pk-up" : "pk-down") + '">' +
        (v > 0 ? "+" : "") + num(v, 0) + " PKR</span></li>";
    }).join("");
  }

  function renderDashboard() {
    const latest = state.latest;
    if (latest) {
      $("kpi-latest").textContent = pkr(latest.price_40kg, 0);
      const age = Number(latest.days_since_latest);
      const badge = age === 0 ? '<span class="badge">today</span>'
        : age === 1 ? '<span class="badge">1 day old</span>'
        : age <= 7 ? '<span class="badge">' + age + ' days old</span>'
        : '<span class="badge warn">' + age + ' days old</span>';
      $("kpi-latest-sub").innerHTML = "on " + esc(shortDate(latest.date)) + " · " + esc(latest.source || "market source") + " " + badge;
    }

    const f7 = state.f7, f30 = state.f30;
    if (f7 && f7.summary) {
      $("kpi-f7").textContent = pkr(f7.summary.average_predicted_price, 0);
      $("kpi-f7-sub").innerHTML = 'avg · <span class="' + trendClass(f7.summary.expected_change_pct) + '">' + signedPct(f7.summary.expected_change_pct) +
        " (" + signedPkr(f7.summary.expected_change_pkr) + ")</span> by " + esc(shortDate(f7.forecast[f7.forecast.length - 1].forecast_date));
      $("mini7-note").textContent = "From " + pkr(f7.latest_actual_price, 0) + " on " + shortDate(f7.latest_actual_price_date) + " · " + f7.model_used_label;
    }
    if (f30 && f30.summary) {
      $("kpi-f30").textContent = pkr(f30.summary.average_predicted_price, 0);
      $("kpi-f30-sub").innerHTML = 'avg · <span class="' + trendClass(f30.summary.expected_change_pct) + '">' + signedPct(f30.summary.expected_change_pct) +
        " (" + signedPkr(f30.summary.expected_change_pkr) + ")</span> by " + esc(shortDate(f30.forecast[f30.forecast.length - 1].forecast_date));
    }

    const modelLabel7 = f7 && f7.model_used_label ? f7.model_used_label : null;
    const modelLabel30 = f30 && f30.model_used_label ? f30.model_used_label : null;
    if (modelLabel7 || modelLabel30) {
      $("kpi-model").textContent = modelLabel7 || "—";
      $("kpi-model-sub").textContent = "7-day model · 30-day: " + (modelLabel30 || "—");
    }

    const miniBody = $("mini7-body");
    if (f7 && f7.forecast && f7.forecast.length) {
      miniBody.innerHTML = f7.forecast.map((d) =>
        "<tr><td>" + d.lead_day + "</td><td>" + esc(shortDate(d.forecast_date)) + "</td>" +
        '<td class="num">' + pkr(d.predicted_price, 0) + "</td>" +
        '<td class="num ' + trendClass(d.expected_change) + '">' + signedPkr(d.expected_change) + " (" + signedPct(d.expected_change_pct) + ")</td></tr>"
      ).join("");
    } else {
      miniBody.innerHTML = '<tr><td colspan="4" class="muted">Forecast not available.</td></tr>';
    }

    renderFactors(f7);

    const o30 = $("outlook30-stats");
    if (f30 && f30.summary && f30.forecast.length) {
      o30.innerHTML =
        statHTML("Lowest forecast", pkr(f30.summary.min_predicted_price, 0), "on " + esc(shortDate(f30.summary.lowest_forecast_date))) +
        statHTML("Highest forecast", pkr(f30.summary.max_predicted_price, 0), "on " + esc(shortDate(f30.summary.highest_forecast_date))) +
        statHTML("Expected change (30 days)", '<span class="' + trendClass(f30.summary.expected_change_pct) + '">' + signedPkr(f30.summary.expected_change_pkr) + "</span>", signedPct(f30.summary.expected_change_pct) + " · trend: " + esc(trendArrow(f30.trend))) +
        statHTML("95% range at day 30", pkr(f30.forecast[f30.forecast.length - 1].lower_interval, 0) + " – " + pkr(f30.forecast[f30.forecast.length - 1].upper_interval, 0), "till " + esc(shortDate(f30.forecast[f30.forecast.length - 1].forecast_date)));
      $("outlook30-note").textContent = "Model: " + f30.model_used_label + " · starts from " + pkr(f30.latest_actual_price, 0) + " on " + shortDate(f30.latest_actual_price_date);
    } else {
      o30.innerHTML = '<p class="muted">30-day forecast is not available.</p>';
    }

    const health = $("health-stats");
    const q = state.quality;
    const st = state.status;
    if (st && st.engine) {
      let html = "";
      if (latest) {
        const age = Number(latest.days_since_latest);
        html += statHTML("Current price", pkr(latest.price_40kg, 0), esc(shortDate(latest.date)) + " · " +
          (age === 0 ? "today's latest" : age + (age === 1 ? " day ago" : " days ago")));
      }
      html += statHTML("Service", "Online", "Uptime " + Math.round(st.uptime_sec || 0) + " s") +
        statHTML("Database", esc(st.engine.database || "unknown"), esc((st.engine.observations || 0) + " verified quotes"));
      if (q) {
        html += statHTML("Coverage", esc(q.first_valid_observation || "—") + " → " + esc(q.latest_valid_observation || "—"),
          q.coverage_summary ? num(q.coverage_summary.coverage_pct_since_first_obs, 1) + "% of calendar days" : "") +
          statHTML("Flagged outliers", esc(q.flagged_outliers) + " of " + esc(q.observations_total), "Left out of training and forecasts");
      }
      health.innerHTML = html;
    } else {
      health.innerHTML = '<p class="muted">Status is not available.</p>';
    }

    if (f7 && f7.warnings && f7.warnings.length) {
      showWarningBanner(f7.warnings);
    }
  }

  function showWarningBanner(warnings) {
    const banner = $("banner");
    banner.classList.remove("hidden", "error");
    banner.innerHTML = "<strong>⚠ Data notice</strong><ul>" +
      warnings.map((w) => "<li>" + esc(w.message || w.code) + "</li>").join("") + "</ul>";
  }

  /* ---------- forecasts tab ---------- */
  function renderForecastTab() {
    const h = state.forecastHorizon;
    const f = h === 7 ? state.f7 : state.f30;
    const warnBox = $("forecast-warnings");
    const title = $("forecast-table-title");
    const sub = $("forecast-table-sub");
    const stats = $("forecast-stats");
    const body = $("forecast-body");
    const unc = $("uncertainty-box");

    if (!f) {
      warnBox.classList.add("hidden");
      stats.innerHTML = "";
      body.innerHTML = '<tr><td colspan="7" class="muted">Forecast is not available.</td></tr>';
      title.textContent = h + "-day forecast";
      sub.textContent = "";
      unc.innerHTML = '<p class="muted">Uncertainty is not available.</p>';
      return;
    }

    if (f.warnings && f.warnings.length) {
      warnBox.classList.remove("hidden");
      warnBox.innerHTML = f.warnings.map((w) => esc(w.message || w.code)).join(" ");
    } else {
      warnBox.classList.add("hidden");
    }

    title.textContent = "Next " + h + " days";
    sub.textContent = "Model: " + f.model_used_label + " · starts from " + pkr(f.latest_actual_price, 0) + " on " +
      shortDate(f.latest_actual_price_date) + " (" + f.latest_actual_source + ") · dates: " +
      shortDate(f.forecast[0].forecast_date) + " → " + shortDate(f.forecast[f.forecast.length - 1].forecast_date);

    stats.innerHTML =
      statHTML("Average predicted price", pkr(f.summary.average_predicted_price, 0), h + " days") +
      statHTML("Expected change", '<span class="' + trendClass(f.summary.expected_change_pct) + '">' + signedPkr(f.summary.expected_change_pkr) + "</span>", signedPct(f.summary.expected_change_pct) + " vs latest price") +
      statHTML("Range", pkr(f.summary.min_predicted_price, 0) + " – " + pkr(f.summary.max_predicted_price, 0), "low " + shortDate(f.summary.lowest_forecast_date) + " · high " + shortDate(f.summary.highest_forecast_date)) +
      statHTML("Trend", esc(trendArrow(f.trend)), "last quote: " + shortDate(f.latest_actual_price_date));

    body.innerHTML = f.forecast.map((d) =>
      "<tr><td>" + d.lead_day + "</td><td>" + esc(shortDate(d.forecast_date)) + "</td>" +
      '<td class="num"><strong>' + pkr(d.predicted_price, 0) + "</strong></td>" +
      '<td class="num ' + trendClass(d.expected_change) + '">' + signedPkr(d.expected_change) + "</td>" +
      '<td class="num ' + trendClass(d.expected_change_pct) + '">' + signedPct(d.expected_change_pct) + "</td>" +
      '<td class="num">' + pkr(d.lower_interval, 0) + "</td>" +
      '<td class="num">' + pkr(d.upper_interval, 0) + "</td></tr>"
    ).join("");

    unc.innerHTML =
      '<p class="muted">' + esc(f.uncertainty.note) + "</p>" +
      '<div class="stat-grid" style="margin-top:.5rem">' +
      statHTML("Typical error (7-day)", pkr(f.uncertainty.sigma_7day_pkr, 0), "From past validation errors") +
      statHTML("Typical error (30-day)", pkr(f.uncertainty.sigma_30day_pkr, 0), "Range widens with lead time") +
      "</div>";
  }

  /* ---------- history tab ---------- */
  function renderHistoryTab() {
    const rows = state.history.slice();
    const valid = rows.filter((r) => r.price_40kg != null);
    const stats = $("history-stats");
    if (valid.length) {
      const first = valid[0], last = valid[valid.length - 1];
      const prices = valid.map((r) => r.price_40kg);
      const min = Math.min.apply(null, prices), max = Math.max.apply(null, prices);
      const mean = prices.reduce((a, b) => a + b, 0) / prices.length;
      stats.innerHTML =
        statHTML("Verified quotes", esc(valid.length), "First: " + esc(shortDate(first.date))) +
        statHTML("Current price", pkr(last.price_40kg, 0), "on " + esc(shortDate(last.date)) + " · " + esc(last.source || "")) +
        statHTML("Range since 2007", pkr(min, 0) + " – " + pkr(max, 0), "Mean " + pkr(mean, 0)) +
        statHTML("Flagged outliers excluded", state.quality ? esc(state.quality.flagged_outliers) : "—", "Suspect entries kept out");
    } else {
      stats.innerHTML = '<p class="muted">No history is available.</p>';
    }

    const newest = rows.slice().reverse().slice(0, 100);
    $("history-body").innerHTML = newest.map((r) =>
      "<tr><td>" + esc(r.date) + '</td><td class="num">' + num(r.price_40kg, 0) + '</td><td class="num">' + num(r.min_40kg, 0) +
      '</td><td class="num">' + num(r.max_40kg, 0) + "</td><td>" + esc(r.source || r.source_key || "—") + "</td></tr>"
    ).join("") || '<tr><td colspan="5" class="muted">No history is available.</td></tr>';
  }

  /* ---------- model & data tab ---------- */
  function renderModelTab() {
    const info = state.modelInfo;
    const summary = $("model-summary");
    const card = info && info.model_card;
    if (info && info.active_model) {
      const a = info.active_model;
      summary.innerHTML =
        statHTML("7-day model", esc(a.model_7 ? (a.model_7.label || a.model_7.model) : "—"),
          a.model_7 ? "Time-check error " + pkr(a.model_7.cv_MAE != null ? a.model_7.cv_MAE : a.model_7.validation_MAE, 0) : "") +
        statHTML("30-day model", esc(a.model_30 ? (a.model_30.label || a.model_30.model) : "—"),
          a.model_30 ? "Time-check error " + pkr(a.model_30.cv_MAE != null ? a.model_30.cv_MAE : a.model_30.validation_MAE, 0) : "") +
        statHTML("Data used through", esc(shortDate(a.trained_through || (card && card.data_through))), a.trained_through ? "Newest price in training" : "") +
        statHTML("Last trained", card && card.trained_at ? esc(String(card.trained_at).slice(0, 16).replace("T", " ")) : "—", "Retrains when a new price arrives");
    } else {
      summary.innerHTML = '<p class="muted">Model info is not available.</p>';
    }

    const rows = [
      ["Observations (n)", "n", 0], ["MAE (PKR/40kg)", "MAE", 0], ["RMSE (PKR/40kg)", "RMSE", 0],
      ["Error % (MAPE)", "MAPE_pct", 2], ["Bias (PKR)", "Mean_Forecast_Bias", 0],
      ["R2 score", "R2", 2], ["Directional accuracy (%)", "Directional_Accuracy_pct", 1],
    ];
    const body = $("metrics-body");
    if (card && card.test_metrics) {
      body.innerHTML = rows.map(([label, key, digits]) => {
        const h7 = card.test_metrics.h7 || {}, h30 = card.test_metrics.h30 || {};
        return "<tr><td>" + esc(label) + '</td><td class="num">' + num(h7[key], digits) + '</td><td class="num">' + num(h30[key], digits) + "</td></tr>";
      }).join("");
    } else {
      body.innerHTML = '<tr><td colspan="3" class="muted">Model card is not available.</td></tr>';
    }

    // Accuracy and training data summary (dashboard card)
    const acc = $("accuracy-stats");
    if (acc) {
      if (card && card.test_metrics) {
        const t7 = card.test_metrics.h7 || {}, t30 = card.test_metrics.h30 || {};
        const tp = card.training_period || {}, te = card.test_period || {};
        acc.innerHTML =
          statHTML("7-day accuracy", "MAPE " + num(t7.MAPE_pct, 2) + "%", "MAE " + pkr(t7.MAE, 0) + " per 40 kg") +
          statHTML("30-day accuracy", "MAPE " + num(t30.MAPE_pct, 2) + "%", "MAE " + pkr(t30.MAE, 0) + " per 40 kg") +
          statHTML("Training data", esc((tp.start || "—") + " → " + (tp.end || "—")), "Layyah Mandi wheat only · PKR per 40 kg · " + (card.features ? card.features.length : 0) + " input features") +
          statHTML("Test data (unseen)", esc((te.start || "—") + " → " + (te.end || "—")), (te.observed || 0) + " quotes kept out of training");
      } else {
        acc.innerHTML = '<p class="muted">Model card is not available.</p>';
      }
    }

    const rankNote = $("rank-note");
    if (rankNote && card && card.top_models) {
      const t7 = (card.top_models.h7 || [])[0], t30 = (card.top_models.h30 || [])[0];
      if (t7 && t30) {
        rankNote.textContent = card.n_models_tested + " models were trained on the same data and scored with the same time check. " +
          (t7.label || t7.model) + " had the lowest error for the 7-day horizon (PKR " + num(t7.cv_MAE, 1) + ") and for the 30-day horizon (PKR " + num(t30.cv_MAE, 1) + "). " +
          "Lower error is better, so this model is used for both forecasts.";
      }
    }

    const limits = $("model-limits");
    limits.innerHTML = (card && card.known_limitations && card.known_limitations.length)
      ? card.known_limitations.slice(0, 3).map((l) => "<li>" + esc(l) + "</li>").join("")
      : '<li class="muted">No notes listed.</li>';

    // Top 3 tables
    const topModels = (card && card.top_models) || {};
    const medal = ["🥇", "🥈", "🥉"];
    [["h7", "top7-body"], ["h30", "top30-body"]].forEach(([key, elId]) => {
      const items = topModels[key] || [];
      $(elId).innerHTML = items.length ? items.map((m, i) =>
        "<tr><td>" + (medal[i] || (i + 1)) + "</td><td>" + esc(m.label || m.model) +
        '</td><td class="num"><strong>' + num(m.cv_MAE != null ? m.cv_MAE : m.validation_MAE, 1) + "</strong></td></tr>"
      ).join("") : '<tr><td colspan="3" class="muted">Comparison is not available.</td></tr>';
    });

    // All models compared
    const allBody = $("all-models-body");
    const vc = (card && card.validation_comparison) || {};
    const families = {};
    ["h7", "h30"].forEach((h) => {
      Object.keys(vc[h] || {}).forEach((k) => { families[k] = (vc[h][k] && vc[h][k].label) || k; });
    });
    const selected = (card && card.selected_models) || {};
    const baselines = new Set(["naive_last_price", "median_ratio"]);
    const keys = Object.keys(families).sort((a, b) => {
      const best = (k) => Math.min(
        vc.h7 && vc.h7[k] && vc.h7[k].cv_MAE != null ? vc.h7[k].cv_MAE : 9e9,
        vc.h30 && vc.h30[k] && vc.h30[k].cv_MAE != null ? vc.h30[k].cv_MAE : 9e9);
      return (baselines.has(a) ? 1e6 : 0) + best(a) - ((baselines.has(b) ? 1e6 : 0) + best(b));
    });
    allBody.innerHTML = keys.length ? keys.map((k) => {
      const a = (vc.h7 || {})[k] || {}, b = (vc.h30 || {})[k] || {};
      const used7 = selected.h7 === k, used30 = selected.h30 === k;
      const used = used7 && used30 ? "used for 7d + 30d" : used7 ? "used for 7d" : used30 ? "used for 30d" : "";
      const badge = used ? ' <span class="badge">' + used + "</span>" : (baselines.has(k) ? ' <span class="badge warn">benchmark</span>' : "");
      return "<tr><td>" + esc(families[k]) + badge + "</td>" +
        '<td class="num">' + num(a.cv_MAE, 1) + '</td><td class="num">' + num(a.test_MAE, 1) + "</td>" +
        '<td class="num">' + num(b.cv_MAE, 1) + '</td><td class="num">' + num(b.test_MAE, 1) + "</td></tr>";
    }).join("") : '<tr><td colspan="5" class="muted">Comparison is not available.</td></tr>';
    if (card && card.n_models_tested) {
      $("all-models-note").textContent = card.n_models_tested + " models trained and compared · time check = rolling error (4 folds) · test = unseen Sep 2026 quotes · PKR per 40 kg, lower is better";
    }

    const q = state.quality;
    const qs = $("quality-stats");
    if (q) {
      const cov = q.coverage_summary || {};
      qs.innerHTML =
        statHTML("Quotes (total)", esc(q.observations_total), "Verified: " + (Number(q.observations_total) - Number(q.flagged_outliers))) +
        statHTML("Flagged outliers", esc(q.flagged_outliers), "Suspect entries left out") +
        statHTML("Coverage since first quote", cov.coverage_pct_since_first_obs != null ? num(cov.coverage_pct_since_first_obs, 1) + "%" : "—", "Market days only") +
        statHTML("Verified period", esc(q.first_valid_observation) + " → " + esc(q.latest_valid_observation), esc(q.data_quality_problems) + " quality notes logged");
    } else {
      qs.innerHTML = '<p class="muted">Data quality information is not available.</p>';
    }

    const problems = (q && q.recent_problems) || [];
    $("problems-body").innerHTML = problems.slice(0, 10).map((p) =>
      "<tr><td>" + esc(p.obs_date) + "</td><td>" + esc(p.problem_type) + "</td><td>" + esc(p.description) +
      '</td><td><span class="badge ' + (p.severity === "high" ? "bad" : "warn") + '">' + esc(p.severity) + "</span></td></tr>"
    ).join("") || '<tr><td colspan="4" class="muted">No recent problems.</td></tr>';

    const st = state.status;
    const sys = $("system-box");
    if (st) {
      const e = st.engine || {};
      sys.innerHTML =
        statHTML("Service", "Online", "Time (PKT): " + esc(String(st.time_pkt || "").slice(0, 19).replace("T", " "))) +
        statHTML("Current price saved", e.latest_actual ? pkr(e.latest_actual.price_40kg, 0) + " · " + esc(shortDate(e.latest_actual.date)) : "—",
          e.latest_actual ? esc(e.latest_actual.source || "") : "") +
        statHTML("Training data through", e.model && e.model.trained_through ? esc(shortDate(e.model.trained_through)) : "—",
          e.model && e.model.trained_at ? "trained " + esc(String(e.model.trained_at).slice(0, 16).replace("T", " ")) : "") +
        statHTML("Auto daily update", "Fetches new prices + retrains", "Runs when the app is open (RUN_GUI.bat)");
    } else {
      sys.innerHTML = '<p class="muted">Status is not available.</p>';
    }
  }

  /* ---------- loading ---------- */
  async function loadAll() {
    const jobs = [
      ["latest", API + "/market/latest"],
      ["history", API + "/market/history?limit=5000"],
      ["f7", API + "/forecast/7"],
      ["f30", API + "/forecast/30"],
      ["modelInfo", API + "/model/info"],
      ["quality", API + "/data/quality"],
      ["status", API + "/system/status"],
    ];
    state.errors = [];
    const results = await Promise.allSettled(jobs.map(([, url]) => getJSON(url)));
    results.forEach((r, i) => {
      const key = jobs[i][0];
      if (r.status === "fulfilled") {
        if (key === "history") state.history = (r.value && r.value.history) || [];
        else state[key] = r.value;
      } else {
        state.errors.push(key);
        console.warn("Failed to load " + key + ":", r.reason && r.reason.message);
      }
    });

    const banner = $("banner");
    if (state.errors.length) {
      banner.classList.remove("hidden");
      banner.classList.add("error");
      banner.innerHTML = "<strong>Some data could not be loaded:</strong> " + esc(state.errors.join(", ")) + ". Check that the API is running.";
    } else if (!(state.f7 && state.f7.warnings && state.f7.warnings.length)) {
      banner.classList.add("hidden");
    }

    const dot = $("live-dot");
    const asOf = $("as-of");
    if (state.errors.length === jobs.length) {
      dot.classList.add("bad");
      asOf.textContent = "API offline";
    } else {
      dot.classList.remove("bad");
      asOf.textContent = "Live · " + (state.status && state.status.time_pkt ? String(state.status.time_pkt).slice(11, 16) + " PKT" : "connected");
    }

    renderDashboard();
    renderCharts();
    renderForecastTab();
    renderHistoryTab();
    renderModelTab();
  }

  /* ---------- events ---------- */
  function bindTabs() {
    $("tabs").addEventListener("click", (ev) => {
      const btn = ev.target.closest(".tab-btn");
      if (!btn) return;
      document.querySelectorAll(".tab-btn").forEach((b) => b.classList.toggle("active", b === btn));
      document.querySelectorAll(".tab-panel").forEach((p) => p.classList.toggle("active", p.id === "tab-" + btn.dataset.tab));
      if (btn.dataset.tab === "history") renderCharts();
    });
  }

  function bindControls() {
    $("chart-range").addEventListener("click", (ev) => {
      const btn = ev.target.closest("button");
      if (!btn) return;
      state.chartRange = btn.dataset.range;
      selectRange("#chart-range", state.chartRange);
      renderCharts();
    });
    $("chart-horizon").addEventListener("click", (ev) => {
      const btn = ev.target.closest("button");
      if (!btn) return;
      state.chartHorizon = parseInt(btn.dataset.horizon, 10);
      document.querySelectorAll("#chart-horizon button").forEach((b) => b.classList.toggle("active", b === btn));
      renderCharts();
    });
    $("history-range").addEventListener("click", (ev) => {
      const btn = ev.target.closest("button");
      if (!btn) return;
      state.historyRange = btn.dataset.range;
      selectRange("#history-range", state.historyRange);
      renderCharts();
    });
    $("history-horizon").addEventListener("click", (ev) => {
      const btn = ev.target.closest("button");
      if (!btn) return;
      state.historyHorizon = parseInt(btn.dataset.horizon, 10);
      document.querySelectorAll("#history-horizon button").forEach((b) => b.classList.toggle("active", b === btn));
      renderCharts();
    });
    $("forecast-horizon").addEventListener("click", (ev) => {
      const btn = ev.target.closest("button");
      if (!btn) return;
      state.forecastHorizon = parseInt(btn.dataset.horizon, 10);
      document.querySelectorAll("#forecast-horizon button").forEach((b) => b.classList.toggle("active", b === btn));
      renderForecastTab();
    });
    $("refresh-btn").addEventListener("click", async () => {
      const btn = $("refresh-btn");
      btn.disabled = true;
      btn.textContent = "Loading…";
      await loadAll();
      btn.disabled = false;
      btn.textContent = "Refresh";
    });
  }

  document.addEventListener("DOMContentLoaded", () => {
    bindTabs();
    bindControls();
    loadAll();
  });
})();
