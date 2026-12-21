/* Hardfence dashboard. Talks only to the local server that served this page.
 * All text from the ledger is inserted with textContent (never as HTML). */
(function () {
  "use strict";

  var REFRESH_MS = 15000;
  var SVG_NS = "http://www.w3.org/2000/svg"; // XML namespace identifier, not a network request
  var state = { token: "", fullPaths: false, sample: false, metric: "tokens_saved", data: null, timer: null };

  var $ = function (id) { return document.getElementById(id); };
  var nf = new Intl.NumberFormat(undefined);
  var compact = new Intl.NumberFormat(undefined, { notation: "compact", maximumFractionDigits: 1 });
  var usd = new Intl.NumberFormat(undefined, { style: "currency", currency: "USD", minimumFractionDigits: 2, maximumFractionDigits: 2 });
  var rtf = typeof Intl.RelativeTimeFormat === "function" ? new Intl.RelativeTimeFormat(undefined, { numeric: "auto" }) : null;
  var dayFmt = new Intl.DateTimeFormat(undefined, { month: "short", day: "numeric" });
  var longDay = new Intl.DateTimeFormat(undefined, { weekday: "short", month: "short", day: "numeric" });
  var timeFmt = new Intl.DateTimeFormat(undefined, { hour: "numeric", minute: "2-digit" });
  var dateTimeFmt = new Intl.DateTimeFormat(undefined, { month: "short", day: "numeric", hour: "numeric", minute: "2-digit" });

  function readToken() {
    var m = /[#&]k=([A-Za-z0-9_-]+)/.exec(location.hash || "");
    if (m) {
      try { sessionStorage.setItem("ag-token", m[1]); } catch (e) { /* private mode */ }
      // Keep the address bar clean so screenshots never show the access key.
      try { history.replaceState(null, "", location.pathname); } catch (e) { /* ignore */ }
      return m[1];
    }
    try { return sessionStorage.getItem("ag-token") || ""; } catch (e) { return ""; }
  }

  function show(id, visible) { $(id).hidden = !visible; }

  function el(tag, cls, text) {
    var node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text !== undefined && text !== null) node.textContent = String(text);
    return node;
  }

  function relTime(ts) {
    var diff = ts * 1000 - Date.now();
    var abs = Math.abs(diff) / 1000;
    if (!rtf) return dateTimeFmt.format(new Date(ts * 1000));
    if (abs < 45) return "just now";
    if (abs < 3600) return rtf.format(Math.round(diff / 60000), "minute");
    if (abs < 86400) return rtf.format(Math.round(diff / 3600000), "hour");
    if (abs < 86400 * 7) return rtf.format(Math.round(diff / 86400000), "day");
    return dateTimeFmt.format(new Date(ts * 1000));
  }

  function whenLabel(ts) {
    var d = new Date(ts * 1000);
    var today = new Date();
    var y = new Date(); y.setDate(today.getDate() - 1);
    if (d.toDateString() === today.toDateString()) return "Today, " + timeFmt.format(d);
    if (d.toDateString() === y.toDateString()) return "Yesterday, " + timeFmt.format(d);
    return dateTimeFmt.format(d);
  }

  function parseDay(iso) {
    var p = iso.split("-");
    return new Date(Number(p[0]), Number(p[1]) - 1, Number(p[2]));
  }

  function api(path, opts) {
    opts = opts || {};
    opts.headers = { "X-Guardrail-Token": state.token };
    opts.cache = "no-store";
    opts.credentials = "omit";
    return fetch(path, opts).then(function (r) {
      if (!r.ok) throw new Error("HTTP " + r.status);
      return r.json();
    });
  }

  function load() {
    var q = "/api/summary?full_paths=" + (state.fullPaths ? "1" : "0") + (state.sample ? "&sample=1" : "");
    return api(q).then(render, function () {
      show("loading", false); show("content", false); show("empty", false); show("sampleBanner", false);
      show("offline", true);
    });
  }

  function render(data) {
    state.data = data;
    show("loading", false); show("offline", false);
    show("sampleBanner", !!data.sample);
    show("backToReal", state.sample);
    $("ledgerPath").textContent = "Reading from: " + data.ledger.display_path;
    $("updated").textContent = "Updated " + timeFmt.format(new Date()) + " · refreshes every 15 seconds";
    if (data.empty) {
      show("content", false); show("empty", true);
      $("ledgerHint").textContent = data.ledger.exists
        ? "Your savings file exists but has no events yet."
        : "No savings file yet. It is created automatically on the first event.";
      return;
    }
    show("empty", false); show("content", true);
    renderHero(data);
    renderEngines(data);
    renderChart(data);
    renderRecent(data);
  }

  function renderHero(data) {
    var t = data.totals;
    $("totalTokens").textContent = nf.format(t.tokens_saved);
    var since = t.first_event_ts ? " since " + dayFmt.format(new Date(t.first_event_ts * 1000)) : "";
    $("heroSub").textContent = "Your guardrails stepped in " + nf.format(t.events) + (t.events === 1 ? " time" : " times") + since + ".";
    $("money").textContent = "≈ " + usd.format(t.est_usd_saved);
    $("pricing").textContent = data.pricing.assumption;
  }

  function renderEngines(data) {
    var box = $("engines");
    var tpl = $("engineTpl");
    box.textContent = "";
    data.engines.forEach(function (eng) {
      var card = tpl.content.firstElementChild.cloneNode(true);
      if (!eng.events) card.classList.add("idle");
      card.querySelector(".engine-name").textContent = eng.name;
      card.querySelector(".engine-blurb").textContent = eng.blurb;
      card.querySelector(".tokens").textContent = nf.format(eng.tokens_saved);
      card.querySelector(".count").textContent = nf.format(eng.events);
      var pct = Math.round(eng.share_of_tokens * 1000) / 10;
      var fill = card.querySelector(".fill");
      fill.style.setProperty("width", Math.max(0, Math.min(100, eng.share_of_tokens * 100)) + "%");
      var shareText = pct > 0 ? pct + "% of all tokens saved" : (eng.events ? "Protects you without saving tokens" : "No activity yet");
      card.querySelector(".bar").setAttribute("aria-label", shareText);
      card.querySelector(".share-label").textContent = shareText;
      var last = card.querySelector(".last");
      if (eng.last_event) {
        last.appendChild(el("span", null, "Most recent: "));
        last.appendChild(el("strong", null, eng.last_event.what));
        last.appendChild(el("span", null, " · " + relTime(eng.last_event.ts)));
        if (eng.last_event.detail) last.appendChild(el("div", "detail", eng.last_event.detail));
      } else {
        last.textContent = "Nothing yet. It will show up here the first time it helps.";
      }
      box.appendChild(card);
    });
  }

  function niceMax(v) {
    if (v <= 0) return 1;
    var p = Math.pow(10, Math.floor(Math.log10(v)));
    var steps = [1, 2, 2.5, 5, 10];
    for (var i = 0; i < steps.length; i++) if (steps[i] * p >= v) return steps[i] * p;
    return 10 * p;
  }

  function svg(tag, attrs) {
    var n = document.createElementNS(SVG_NS, tag);
    Object.keys(attrs || {}).forEach(function (k) { n.setAttribute(k, attrs[k]); });
    return n;
  }

  function barPath(x, y, w, h, r) {
    if (h <= 0) return "";
    r = Math.min(r, w / 2, h);
    return "M" + x + "," + (y + h) + "V" + (y + r) + "Q" + x + "," + y + " " + (x + r) + "," + y +
      "H" + (x + w - r) + "Q" + (x + w) + "," + y + " " + (x + w) + "," + (y + r) + "V" + (y + h) + "Z";
  }

  function renderChart(data) {
    var metric = state.metric;
    var days = data.trend.days;
    var chart = $("chart");
    var tip = $("tooltip");
    chart.textContent = "";
    $("trendHint").textContent = metric === "tokens_saved" ? "Tokens saved each day" : "Times a guardrail stepped in each day";
    var W = Math.max(chart.clientWidth, 320), H = chart.clientHeight || 280;
    var padL = 56, padR = 8, padT = 12, padB = 30;
    var plotW = W - padL - padR, plotH = H - padT - padB;
    var max = niceMax(Math.max.apply(null, days.map(function (d) { return d[metric]; })));
    var root = svg("svg", { viewBox: "0 0 " + W + " " + H, role: "img", "aria-label": "Bar chart of the last " + days.length + " days" });
    for (var g = 0; g <= 4; g++) {
      var gv = max * g / 4, gy = padT + plotH - plotH * g / 4;
      root.appendChild(svg("line", { x1: padL, x2: W - padR, y1: gy, y2: gy, "class": "grid-line" }));
      var lab = svg("text", { x: padL - 10, y: gy + 4, "text-anchor": "end", "class": "axis-label" });
      lab.textContent = compact.format(gv);
      root.appendChild(lab);
    }
    var slot = plotW / days.length;
    var bw = Math.max(2, Math.min(24, slot - 2));
    days.forEach(function (d, i) {
      var v = d[metric];
      var h = plotH * v / max;
      var x = padL + i * slot + (slot - bw) / 2;
      var hit = svg("rect", { x: padL + i * slot, y: padT, width: slot, height: plotH, "class": "bar-hit", tabindex: "0" });
      var day = parseDay(d.date);
      var label = longDay.format(day) + ": " + nf.format(d.tokens_saved) + " tokens saved, " + nf.format(d.events) + (d.events === 1 ? " time" : " times") + " stepped in";
      hit.setAttribute("aria-label", label);
      var mark = svg("path", { d: barPath(x, padT + plotH - h, bw, h, 4), "class": "bar-mark" });
      function showTip(ev) {
        tip.textContent = "";
        tip.appendChild(el("div", "t-day", longDay.format(day)));
        tip.appendChild(el("div", null, nf.format(d.tokens_saved) + " tokens saved"));
        tip.appendChild(el("div", null, nf.format(d.events) + (d.events === 1 ? " time" : " times") + " stepped in"));
        tip.hidden = false;
        var r = hit.getBoundingClientRect();
        var tx = ev && ev.clientX ? ev.clientX : r.left + r.width / 2;
        tip.style.setProperty("left", Math.min(window.innerWidth - tip.offsetWidth - 8, tx + 12) + "px");
        tip.style.setProperty("top", Math.max(8, r.top + 8) + "px");
        mark.classList.add("active");
      }
      function hideTip() { tip.hidden = true; mark.classList.remove("active"); }
      hit.addEventListener("mousemove", showTip);
      hit.addEventListener("focus", function () { showTip(null); });
      hit.addEventListener("mouseleave", hideTip);
      hit.addEventListener("blur", hideTip);
      root.appendChild(hit);
      root.appendChild(mark);
      if (i % 7 === (days.length - 1) % 7) {
        var xl = svg("text", { x: padL + i * slot + slot / 2, y: H - 8, "text-anchor": "middle", "class": "axis-label" });
        xl.textContent = dayFmt.format(day);
        root.appendChild(xl);
      }
    });
    chart.appendChild(root);
    var tbody = $("trendTable").querySelector("tbody");
    tbody.textContent = "";
    days.forEach(function (d) {
      var tr = document.createElement("tr");
      tr.appendChild(el("td", null, longDay.format(parseDay(d.date))));
      tr.appendChild(el("td", null, nf.format(d.tokens_saved)));
      tr.appendChild(el("td", null, nf.format(d.events)));
      tbody.appendChild(tr);
    });
  }

  function renderRecent(data) {
    var body = $("recent");
    body.textContent = "";
    data.recent.forEach(function (ev) {
      var tr = document.createElement("tr");
      var when = el("td", "when", whenLabel(ev.ts));
      when.title = new Date(ev.ts * 1000).toLocaleString();
      tr.appendChild(when);
      var eng = el("td"); eng.appendChild(el("span", "pill", ev.engine_name)); tr.appendChild(eng);
      var what = el("td");
      what.appendChild(el("div", null, ev.what));
      if (ev.detail) what.appendChild(el("div", "detail", ev.detail));
      tr.appendChild(what);
      tr.appendChild(el("td", "num", ev.tokens_saved ? nf.format(ev.tokens_saved) : "—"));
      body.appendChild(tr);
    });
  }

  function schedule() {
    if (state.timer) clearInterval(state.timer);
    state.timer = setInterval(function () { if (!document.hidden) load(); }, REFRESH_MS);
  }

  function init() {
    state.token = readToken();
    $("fullPaths").addEventListener("change", function (e) { state.fullPaths = e.target.checked; load(); });
    $("previewSample").addEventListener("click", function () { state.sample = true; load(); });
    $("backToReal").addEventListener("click", function () { state.sample = false; load(); });
    $("quitBtn").addEventListener("click", function () {
      api("/api/quit", { method: "POST" }).then(function () {
        if (state.timer) clearInterval(state.timer);
        show("content", false); show("empty", false); show("sampleBanner", false); show("offline", true);
      }, function () { show("offline", true); });
    });
    Array.prototype.forEach.call(document.querySelectorAll(".segmented button"), function (b) {
      b.addEventListener("click", function () {
        state.metric = b.getAttribute("data-metric");
        Array.prototype.forEach.call(document.querySelectorAll(".segmented button"), function (o) {
          o.setAttribute("aria-checked", o === b ? "true" : "false");
        });
        if (state.data && !state.data.empty) renderChart(state.data);
      });
    });
    var resizeTimer = null;
    window.addEventListener("resize", function () {
      clearTimeout(resizeTimer);
      resizeTimer = setTimeout(function () { if (state.data && !state.data.empty) renderChart(state.data); }, 150);
    });
    document.addEventListener("visibilitychange", function () { if (!document.hidden) load(); });
    load();
    schedule();
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
