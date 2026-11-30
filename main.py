"""
main.py
Entry point for Smart Trip Planner.
Uses Python's built-in http.server and webbrowser modules to open the
Smart Trip Planner web interface directly in your browser when you run
this file from Python IDLE (F5) or VS Code.

All logic runs through your Python modules:
- destinations.py (sample Indian destinations)
- budget.py       (expense calculations)
- itinerary.py    (day-wise itinerary generator)
- visualization.py (Matplotlib charts rendered as PNGs)
- database.py     (SQLite persistence in smart_trip_planner.db)
"""

from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import threading
import webbrowser

from destinations import DESTINATIONS
from budget import calculate_budget, calculate_trip_duration
from itinerary import generate_itinerary
from visualization import generate_chart_images
from database import (
    delete_trip,
    get_all_trips,
    get_trip_by_id,
    initialize_database,
    save_trip,
)


HTML_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Smart Trip Planner</title>
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: #f8fafc;
      color: #0f172a;
      line-height: 1.5;
    }
    .layout { display: flex; min-height: 100vh; }
    .sidebar {
      width: 256px;
      background: #ffffff;
      border-right: 1px solid #e2e8f0;
      display: flex;
      flex-direction: column;
      flex-shrink: 0;
    }
    .brand {
      height: 64px;
      padding: 0 24px;
      display: flex;
      align-items: center;
      border-bottom: 1px solid #e2e8f0;
      font-size: 16px;
      font-weight: 700;
      color: #0f172a;
    }
    .nav { padding: 16px; display: flex; flex-direction: column; gap: 6px; }
    .nav-btn {
      width: 100%;
      text-align: left;
      padding: 10px 12px;
      border: none;
      border-radius: 8px;
      background: transparent;
      color: #475569;
      font-size: 14px;
      font-weight: 500;
      cursor: pointer;
    }
    .nav-btn:hover { background: #f1f5f9; color: #0f172a; }
    .nav-btn.active { background: #0f172a; color: #ffffff; }
    .sidebar-note {
      margin-top: auto;
      padding: 16px;
      border-top: 1px solid #e2e8f0;
      font-size: 12px;
      color: #64748b;
    }
    .sidebar-note strong { display: block; color: #334155; margin-bottom: 4px; }
    .main-col { flex: 1; min-width: 0; display: flex; flex-direction: column; }
    .topbar {
      height: 64px;
      background: #ffffff;
      border-bottom: 1px solid #e2e8f0;
      padding: 0 24px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
    }
    .breadcrumb { font-size: 14px; font-weight: 500; color: #475569; }
    .topbar-right { display: flex; align-items: center; gap: 12px; }
    .notice { font-size: 12px; font-weight: 600; color: #047857; }
    .btn-primary {
      background: #0f172a;
      color: #ffffff;
      border: none;
      border-radius: 8px;
      padding: 9px 16px;
      font-size: 13px;
      font-weight: 500;
      cursor: pointer;
      white-space: nowrap;
    }
    .btn-primary:hover { background: #1e293b; }
    .btn-secondary {
      background: #ffffff;
      color: #334155;
      border: 1px solid #cbd5e1;
      border-radius: 8px;
      padding: 9px 16px;
      font-size: 13px;
      font-weight: 500;
      cursor: pointer;
      white-space: nowrap;
    }
    .btn-secondary:hover { background: #f8fafc; }
    .btn-danger {
      background: #ffffff;
      color: #b91c1c;
      border: 1px solid #fecaca;
      border-radius: 6px;
      padding: 5px 10px;
      font-size: 12px;
      font-weight: 500;
      cursor: pointer;
    }
    .btn-danger:hover { background: #fef2f2; }
    .content { max-width: 1120px; width: 100%; margin: 0 auto; padding: 24px; }
    .grid-planner { display: grid; grid-template-columns: 5fr 7fr; gap: 24px; align-items: start; }
    .stack { display: flex; flex-direction: column; gap: 24px; }
    .card {
      background: #ffffff;
      border: 1px solid #e2e8f0;
      border-radius: 10px;
      padding: 20px;
    }
    .card-title { font-size: 16px; font-weight: 600; color: #0f172a; }
    .card-sub { font-size: 12px; color: #64748b; margin-top: 2px; }
    .form-group { margin-top: 14px; }
    .form-row { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; margin-top: 14px; }
    label { display: block; font-size: 12px; font-weight: 500; color: #334155; margin-bottom: 6px; }
    input, select {
      width: 100%;
      padding: 9px 12px;
      border: 1px solid #cbd5e1;
      border-radius: 8px;
      font-size: 14px;
      color: #0f172a;
      background: #ffffff;
    }
    input:focus, select:focus { outline: 2px solid #0f172a; outline-offset: -1px; }
    .error-msg { font-size: 12px; color: #dc2626; margin-top: 6px; }
    .meta-line { font-size: 12px; color: #475569; margin-top: 8px; }
    .meta-line strong { color: #0f172a; }
    .btn-row { display: flex; gap: 10px; margin-top: 18px; }
    .btn-row .btn-primary { flex: 1; padding: 10px 16px; }
    .divider { border-top: 1px solid #e2e8f0; margin-top: 14px; padding-top: 12px; }
    .summary-header {
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      flex-wrap: wrap;
      gap: 8px;
      border-bottom: 1px solid #f1f5f9;
      padding-bottom: 14px;
    }
    .status-ok { font-size: 12px; font-weight: 600; color: #047857; }
    .status-bad { font-size: 12px; font-weight: 600; color: #b91c1c; }
    .metrics-grid {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 16px;
      margin-top: 16px;
    }
    .metric-label { font-size: 12px; color: #64748b; }
    .metric-val {
      font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
      font-size: 14px;
      font-weight: 600;
      color: #0f172a;
      margin-top: 4px;
    }
    .totals-bar {
      margin-top: 18px;
      padding-top: 14px;
      border-top: 1px solid #e2e8f0;
      display: flex;
      justify-content: space-between;
      align-items: center;
      flex-wrap: wrap;
      gap: 12px;
    }
    .total-big {
      font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
      font-size: 20px;
      font-weight: 700;
      color: #0f172a;
    }
    .day-block { padding: 16px 0; border-bottom: 1px solid #f1f5f9; }
    .day-block:last-child { border-bottom: none; padding-bottom: 0; }
    .day-title { font-size: 14px; font-weight: 600; color: #0f172a; }
    .day-row { display: grid; grid-template-columns: 95px 1fr; gap: 8px; font-size: 12.5px; margin-top: 6px; }
    .day-key { font-weight: 600; color: #64748b; }
    .day-val { color: #334155; }
    .chart-tabs {
      display: inline-flex;
      background: #f1f5f9;
      padding: 4px;
      border-radius: 8px;
      gap: 4px;
    }
    .chart-tab {
      border: none;
      background: transparent;
      color: #475569;
      font-size: 12px;
      font-weight: 500;
      padding: 6px 12px;
      border-radius: 6px;
      cursor: pointer;
    }
    .chart-tab.active { background: #ffffff; color: #0f172a; box-shadow: 0 1px 2px rgba(0,0,0,0.06); }
    .chart-box {
      margin-top: 16px;
      background: #ffffff;
      border: 1px solid #e2e8f0;
      border-radius: 10px;
      padding: 20px;
      text-align: center;
    }
    .chart-box img { max-width: 100%; height: auto; border-radius: 6px; }
    table { width: 100%; border-collapse: collapse; font-size: 13px; }
    th {
      text-align: left;
      padding: 12px 14px;
      background: #f8fafc;
      border-bottom: 1px solid #e2e8f0;
      color: #475569;
      font-size: 12px;
      font-weight: 600;
    }
    td { padding: 12px 14px; border-bottom: 1px solid #f1f5f9; color: #334155; }
    .num { text-align: right; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; }
    .dest-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 20px; margin-top: 16px; }
    .hidden { display: none; }
    @media (max-width: 900px) {
      .layout { flex-direction: column; }
      .sidebar { width: 100%; border-right: none; border-bottom: 1px solid #e2e8f0; }
      .nav { flex-direction: row; overflow-x: auto; }
      .nav-btn { width: auto; white-space: nowrap; }
      .sidebar-note { display: none; }
      .grid-planner, .dest-grid { grid-template-columns: 1fr; }
    }
  </style>
</head>
<body>
  <div class="layout">
    <aside class="sidebar">
      <div class="brand">Smart Trip Planner</div>
      <nav class="nav">
        <button class="nav-btn active" onclick="showSection('planner', this)">Plan Trip</button>
        <button class="nav-btn" onclick="showSection('charts', this)">Expense Charts</button>
        <button class="nav-btn" onclick="showSection('saved', this)">Saved Trips</button>
        <button class="nav-btn" onclick="showSection('destinations', this)">Destinations</button>
      </nav>
      <div class="sidebar-note">
        <strong>Estimate Notice</strong>
        Budget figures use sample rates stored in Python dictionaries and are not live market prices.
      </div>
    </aside>

    <div class="main-col">
      <header class="topbar">
        <div id="breadcrumb" class="breadcrumb">Planner / Jaipur</div>
        <div class="topbar-right">
          <span id="notice" class="notice"></span>
          <button id="top-action-btn" class="btn-primary" onclick="handleTopAction()">Save Trip</button>
        </div>
      </header>

      <main class="content">
        <!-- SECTION 1: PLANNER -->
        <section id="sec-planner">
          <div class="grid-planner">
            <div class="stack">
              <div class="card">
                <h1 class="card-title">Trip Configuration</h1>
                <p class="card-sub">Select an Indian destination and enter your travel details.</p>

                <div class="form-group">
                  <label for="dest-select">Destination</label>
                  <select id="dest-select" onchange="onDestinationChange()"></select>
                  <div id="dest-meta" class="meta-line"></div>
                </div>

                <div class="form-group">
                  <label for="starting-city">Starting City</label>
                  <input id="starting-city" type="text" value="Delhi" placeholder="e.g. Delhi, Mumbai" />
                </div>

                <div class="form-row">
                  <div>
                    <label for="dep-date">Departure Date</label>
                    <input id="dep-date" type="date" value="2026-12-10" />
                  </div>
                  <div>
                    <label for="ret-date">Return Date</label>
                    <input id="ret-date" type="date" value="2026-12-13" />
                  </div>
                </div>

                <div class="form-row">
                  <div>
                    <label for="travellers">Travellers</label>
                    <input id="travellers" type="number" min="1" value="2" />
                  </div>
                  <div>
                    <label for="budget">Total Budget (INR)</label>
                    <input id="budget" type="number" min="1" step="100" value="35000" />
                  </div>
                </div>

                <div id="form-error" class="error-msg"></div>

                <div class="btn-row">
                  <button class="btn-primary" onclick="calculateTrip()">Calculate &amp; Generate Plan</button>
                  <button class="btn-secondary" onclick="showSectionByName('charts')">View Charts</button>
                </div>
              </div>

              <div class="card">
                <h2 id="overview-title" class="card-title">Destination Overview</h2>
                <p id="overview-desc" class="card-sub" style="margin-top:8px; font-size:13px; color:#475569;"></p>
                <div class="divider">
                  <div style="font-size:12px; font-weight:600; color:#334155;">Famous Places</div>
                  <div id="overview-places" style="font-size:12.5px; color:#475569; margin-top:4px;"></div>
                </div>
              </div>
            </div>

            <div class="stack">
              <div class="card">
                <div class="summary-header">
                  <div>
                    <h2 class="card-title">Estimated Budget Summary</h2>
                    <p id="budget-route-meta" class="card-sub"></p>
                  </div>
                  <span id="budget-status" class="status-ok"></span>
                </div>

                <div class="metrics-grid">
                  <div><div class="metric-label">Transportation</div><div id="m-transport" class="metric-val">-</div></div>
                  <div><div class="metric-label">Hotel Stay</div><div id="m-hotel" class="metric-val">-</div></div>
                  <div><div class="metric-label">Food &amp; Dining</div><div id="m-food" class="metric-val">-</div></div>
                  <div><div class="metric-label">Sightseeing</div><div id="m-sightseeing" class="metric-val">-</div></div>
                  <div><div class="metric-label">Other Expenses</div><div id="m-other" class="metric-val">-</div></div>
                  <div><div class="metric-label">Available Budget</div><div id="m-avail" class="metric-val">-</div></div>
                </div>

                <div class="totals-bar">
                  <div>
                    <div class="metric-label">Total Estimated Cost</div>
                    <div id="m-total" class="total-big">-</div>
                  </div>
                  <div style="text-align:right;">
                    <div id="m-rem-label" class="metric-label">Remaining Budget</div>
                    <div id="m-rem" class="total-big">-</div>
                  </div>
                </div>
              </div>

              <div class="card">
                <h2 id="itin-heading" class="card-title">Day-wise Travel Itinerary</h2>
                <p id="itin-sub" class="card-sub"></p>
                <div id="itin-list" style="margin-top:8px;"></div>
              </div>
            </div>
          </div>
        </section>

        <!-- SECTION 2: CHARTS (MATPLOTLIB) -->
        <section id="sec-charts" class="hidden">
          <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px;">
            <div>
              <h2 id="charts-title" class="card-title">Expense Visualization (Matplotlib)</h2>
              <p class="card-sub">Real charts generated by Python Matplotlib in visualization.py.</p>
            </div>
            <div class="chart-tabs">
              <button class="chart-tab active" onclick="switchChart('all', this)">All Charts</button>
              <button class="chart-tab" onclick="switchChart('pie', this)">Pie Chart</button>
              <button class="chart-tab" onclick="switchChart('bar', this)">Category Bar</button>
              <button class="chart-tab" onclick="switchChart('compare', this)">Budget vs Estimated</button>
            </div>
          </div>

          <div class="chart-box">
            <img id="chart-img" alt="Matplotlib expense chart" />
            <p id="chart-missing" class="error-msg hidden"></p>
          </div>
        </section>

        <!-- SECTION 3: SAVED TRIPS (SQLITE) -->
        <section id="sec-saved" class="hidden">
          <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px; margin-bottom:16px;">
            <div>
              <h2 class="card-title">Saved Trips (SQLite Database)</h2>
              <p class="card-sub">Stored persistently in smart_trip_planner.db via database.py.</p>
            </div>
            <input id="saved-search" type="text" placeholder="Filter by city or date..." style="max-width:250px;" oninput="renderSavedTrips()" />
          </div>

          <div class="card" style="padding:0; overflow-x:auto;">
            <table id="saved-table">
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Route</th>
                  <th>Dates</th>
                  <th class="num">Days</th>
                  <th class="num">Travellers</th>
                  <th class="num">Estimated</th>
                  <th class="num">Budget</th>
                  <th class="num">Actions</th>
                </tr>
              </thead>
              <tbody id="saved-tbody"></tbody>
            </table>
            <div id="saved-empty" style="padding:32px; text-align:center; color:#64748b; font-size:13px;" class="hidden">
              No saved trips found. Plan a trip and click Save Trip to store it in SQLite.
            </div>
          </div>
        </section>

        <!-- SECTION 4: DESTINATIONS DIRECTORY -->
        <section id="sec-destinations" class="hidden">
          <h2 class="card-title">Indian Tourist Destinations</h2>
          <p class="card-sub">Explore highlights and sample daily rates, then click Plan Trip.</p>
          <div id="dest-cards" class="dest-grid"></div>
        </section>
      </main>
    </div>
  </div>

  <script>
    let allDestinations = {};
    let currentPlan = null;
    let currentCharts = null;
    let activeChartType = "all";
    let savedTripsList = [];
    let currentSection = "planner";

    function formatINR(num) {
      return "Rs. " + Number(num).toLocaleString("en-IN", { maximumFractionDigits: 2 });
    }

    function showNotice(msg) {
      const el = document.getElementById("notice");
      el.textContent = msg;
      setTimeout(() => { if (el.textContent === msg) el.textContent = ""; }, 3500);
    }

    function showSectionByName(name) {
      const buttons = document.querySelectorAll(".nav-btn");
      const order = ["planner", "charts", "saved", "destinations"];
      const idx = order.indexOf(name);
      if (idx >= 0) showSection(name, buttons[idx]);
    }

    function showSection(name, btn) {
      currentSection = name;
      document.querySelectorAll(".nav-btn").forEach(b => b.classList.remove("active"));
      if (btn) btn.classList.add("active");

      ["planner", "charts", "saved", "destinations"].forEach(sec => {
        document.getElementById("sec-" + sec).classList.toggle("hidden", sec !== name);
      });

      const topBtn = document.getElementById("top-action-btn");
      const crumb = document.getElementById("breadcrumb");
      if (name === "planner") {
        topBtn.textContent = "Save Trip";
        crumb.textContent = "Planner / " + (currentPlan ? currentPlan.trip_info.destination : "India");
      } else if (name === "charts") {
        topBtn.textContent = "Save Trip";
        crumb.textContent = "Expense Charts / " + (currentPlan ? currentPlan.trip_info.destination : "Overview");
      } else if (name === "saved") {
        topBtn.textContent = "Plan New Trip";
        crumb.textContent = "Saved Trips / " + savedTripsList.length + " Total";
        loadSavedTrips();
      } else {
        topBtn.textContent = "Plan New Trip";
        crumb.textContent = "Destinations / India Directory";
      }
    }

    function handleTopAction() {
      if (currentSection === "saved" || currentSection === "destinations") {
        showSectionByName("planner");
      } else {
        saveCurrentTrip();
      }
    }

    function onDestinationChange() {
      const key = document.getElementById("dest-select").value;
      const d = allDestinations[key];
      if (!d) return;
      document.getElementById("dest-meta").innerHTML =
        "<strong>" + d.tagline + "</strong> &middot; Best time: " + d.best_time;
      document.getElementById("overview-title").textContent = d.name + " Overview";
      document.getElementById("overview-desc").textContent = d.description;
      document.getElementById("overview-places").textContent = d.famous_places.join(" · ");
    }

    async function calculateTrip() {
      const errorBox = document.getElementById("form-error");
      errorBox.textContent = "";

      const payload = {
        dest_key: document.getElementById("dest-select").value,
        starting_city: document.getElementById("starting-city").value,
        departure_date: document.getElementById("dep-date").value,
        return_date: document.getElementById("ret-date").value,
        num_travellers: document.getElementById("travellers").value,
        total_budget: document.getElementById("budget").value
      };

      const res = await fetch("/api/plan", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
      });
      const data = await res.json();

      if (!res.ok) {
        errorBox.textContent = data.error || "Please check your inputs.";
        return;
      }

      applyPlanData(data);
      showNotice("Calculated " + data.trip_info.num_days + "-day plan for " + data.trip_info.destination + ".");
    }

    function applyPlanData(data) {
      currentPlan = data;
      currentCharts = data.charts;
      const t = data.trip_info;
      const b = data.budget;

      document.getElementById("budget-route-meta").textContent =
        t.starting_city + " to " + t.destination + " · " + t.num_days + " Days / " + t.nights +
        " Nights · " + t.num_travellers + " Travellers (" + b.rooms_needed + " Room" + (b.rooms_needed > 1 ? "s" : "") + ")";

      const statusEl = document.getElementById("budget-status");
      if (b.is_within_budget) {
        statusEl.textContent = "Within Budget";
        statusEl.className = "status-ok";
      } else {
        statusEl.textContent = "Exceeds Budget";
        statusEl.className = "status-bad";
      }

      document.getElementById("m-transport").textContent = formatINR(b.transportation);
      document.getElementById("m-hotel").textContent = formatINR(b.hotel);
      document.getElementById("m-food").textContent = formatINR(b.food);
      document.getElementById("m-sightseeing").textContent = formatINR(b.sightseeing);
      document.getElementById("m-other").textContent = formatINR(b.other);
      document.getElementById("m-avail").textContent = formatINR(t.total_budget);
      document.getElementById("m-total").textContent = formatINR(b.total_estimated);

      const remLabel = document.getElementById("m-rem-label");
      const remVal = document.getElementById("m-rem");
      remLabel.textContent = b.is_within_budget ? "Remaining Budget" : "Budget Shortfall";
      remVal.textContent = formatINR(Math.abs(b.remaining_budget));
      remVal.style.color = b.is_within_budget ? "#047857" : "#b91c1c";

      document.getElementById("itin-heading").textContent = "Day-wise Travel Itinerary · " + t.destination;
      document.getElementById("itin-sub").textContent = "Suggested schedule for " + t.num_days + " days.";

      const itinList = document.getElementById("itin-list");
      itinList.innerHTML = data.itinerary.map(day => `
        <div class="day-block">
          <div class="day-title">Day ${day.day}: ${day.title}</div>
          <div class="day-row"><div class="day-key">Morning</div><div class="day-val">${day.morning}</div></div>
          <div class="day-row"><div class="day-key">Afternoon</div><div class="day-val">${day.afternoon}</div></div>
          <div class="day-row"><div class="day-key">Evening</div><div class="day-val">${day.evening}</div></div>
          <div class="day-row"><div class="day-key">Places</div><div class="day-val"><strong>${day.places.join(" · ")}</strong></div></div>
        </div>
      `).join("");

      document.getElementById("charts-title").textContent = "Expense Visualization · " + t.destination;
      renderChartImage();

      if (currentSection === "planner") {
        document.getElementById("breadcrumb").textContent = "Planner / " + t.destination;
      }
    }

    function switchChart(type, btn) {
      activeChartType = type;
      document.querySelectorAll(".chart-tab").forEach(b => b.classList.remove("active"));
      btn.classList.add("active");
      renderChartImage();
    }

    function renderChartImage() {
      const img = document.getElementById("chart-img");
      const msg = document.getElementById("chart-missing");
      if (!currentCharts || !currentCharts.available) {
        img.classList.add("hidden");
        msg.classList.remove("hidden");
        msg.textContent = "Matplotlib is not installed. Run: pip install matplotlib and restart main.py.";
        return;
      }
      msg.classList.add("hidden");
      img.classList.remove("hidden");
      img.src = currentCharts[activeChartType];
    }

    async function saveCurrentTrip() {
      if (!currentPlan) return;
      const res = await fetch("/api/trips", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          trip_info: currentPlan.trip_info,
          budget: currentPlan.budget
        })
      });
      const data = await res.json();
      if (res.ok) {
        showNotice("Saved Trip #" + data.id + " to SQLite.");
        loadSavedTrips();
      }
    }

    async function loadSavedTrips() {
      const res = await fetch("/api/trips");
      savedTripsList = await res.json();
      renderSavedTrips();
    }

    function renderSavedTrips() {
      const q = document.getElementById("saved-search").value.trim().toLowerCase();
      const filtered = savedTripsList.filter(t =>
        !q ||
        t.destination.toLowerCase().includes(q) ||
        t.starting_city.toLowerCase().includes(q) ||
        t.departure_date.includes(q)
      );

      const tbody = document.getElementById("saved-tbody");
      const empty = document.getElementById("saved-empty");
      if (filtered.length === 0) {
        tbody.innerHTML = "";
        empty.classList.remove("hidden");
        return;
      }
      empty.classList.add("hidden");
      tbody.innerHTML = filtered.map(t => `
        <tr>
          <td style="font-family:monospace;">#${t.id}</td>
          <td><strong>${t.starting_city} &rarr; ${t.destination}</strong></td>
          <td style="font-family:monospace;">${t.departure_date} to ${t.return_date}</td>
          <td class="num">${t.num_days}</td>
          <td class="num">${t.num_travellers}</td>
          <td class="num">${formatINR(t.total_estimated)}</td>
          <td class="num">${formatINR(t.total_budget)}</td>
          <td class="num">
            <button class="btn-secondary" style="padding:5px 10px; font-size:12px;" onclick="loadTripById(${t.id})">Load</button>
            <button class="btn-danger" onclick="deleteTripById(${t.id})">Delete</button>
          </td>
        </tr>
      `).join("");
    }

    async function loadTripById(id) {
      const res = await fetch("/api/trips/" + id);
      if (!res.ok) return;
      const data = await res.json();
      const t = data.trip_info;
      document.getElementById("dest-select").value = t.dest_key;
      onDestinationChange();
      document.getElementById("starting-city").value = t.starting_city;
      document.getElementById("dep-date").value = t.departure_date;
      document.getElementById("ret-date").value = t.return_date;
      document.getElementById("travellers").value = t.num_travellers;
      document.getElementById("budget").value = t.total_budget;
      applyPlanData(data);
      showSectionByName("planner");
      showNotice("Loaded Trip #" + id + " from SQLite.");
    }

    async function deleteTripById(id) {
      const res = await fetch("/api/trips/" + id, { method: "DELETE" });
      if (res.ok) {
        showNotice("Deleted Trip #" + id + ".");
        loadSavedTrips();
      }
    }

    function renderDestinationsDirectory() {
      const container = document.getElementById("dest-cards");
      container.innerHTML = Object.entries(allDestinations).map(([key, d]) => `
        <div class="card">
          <div style="font-size:16px; font-weight:600; color:#0f172a;">${d.name}</div>
          <div style="font-size:12px; color:#64748b; margin-top:2px;">
            ${d.state} &middot; ${d.tagline} &middot; ${d.best_time}
          </div>
          <p style="font-size:12.5px; color:#475569; margin-top:10px;">${d.description}</p>
          <div class="divider">
            <div style="font-size:12px; font-weight:600; color:#334155;">Key Attractions</div>
            <div style="font-size:12px; color:#475569; margin-top:3px;">${d.famous_places.join(" · ")}</div>
          </div>
          <div class="divider" style="display:flex; justify-content:space-between; align-items:center; gap:10px;">
            <span style="font-size:12px; font-family:monospace; color:#475569;">
              Hotel Rs. ${d.hotel_per_night_per_room}/night &middot; Food Rs. ${d.food_per_person_per_day}/day
            </span>
            <button class="btn-primary" style="padding:6px 12px; font-size:12px;" onclick="pickDestination('${key}')">Plan Trip</button>
          </div>
        </div>
      `).join("");
    }

    function pickDestination(key) {
      document.getElementById("dest-select").value = key;
      onDestinationChange();
      showSectionByName("planner");
    }

    async function init() {
      const res = await fetch("/api/destinations");
      allDestinations = await res.json();
      const select = document.getElementById("dest-select");
      select.innerHTML = Object.entries(allDestinations).map(([key, d]) =>
        `<option value="${key}">${d.name} (${d.state})</option>`
      ).join("");
      onDestinationChange();
      renderDestinationsDirectory();
      await calculateTrip();
      await loadSavedTrips();
    }

    init();
  </script>
</body>
</html>
"""


def validate_trip_payload(data):
    """Validate incoming trip calculation fields from the web form."""
    dest_key = str(data.get("dest_key", "")).strip().lower()
    if dest_key not in DESTINATIONS:
        return False, "Please select a valid destination.", None

    city = str(data.get("starting_city", "")).strip()
    if not city:
        return False, "Starting city cannot be empty.", None

    cleaned_city = city.replace(" ", "").replace("-", "")
    if not cleaned_city.isalpha():
        return False, "Starting city must contain letters only.", None

    dep_str = str(data.get("departure_date", "")).strip()
    ret_str = str(data.get("return_date", "")).strip()
    try:
        dep_dt = datetime.strptime(dep_str, "%Y-%m-%d")
        ret_dt = datetime.strptime(ret_str, "%Y-%m-%d")
    except ValueError:
        return False, "Dates must be in YYYY-MM-DD format.", None

    if ret_dt <= dep_dt:
        return False, "Return date must be after departure date (at least 1 night).", None

    try:
        travellers = int(data.get("num_travellers", 0))
        if travellers <= 0:
            return False, "Number of travellers must be greater than 0.", None
    except (ValueError, TypeError):
        return False, "Number of travellers must be a whole number.", None

    try:
        total_budget = float(data.get("total_budget", 0))
        if total_budget <= 0:
            return False, "Total trip budget must be greater than 0.", None
    except (ValueError, TypeError):
        return False, "Total budget must be a valid number.", None

    return True, "", {
        "dest_key": dest_key,
        "starting_city": city.title(),
        "departure_date": dep_str,
        "return_date": ret_str,
        "num_travellers": travellers,
        "total_budget": round(total_budget, 2),
    }


class TripPlannerHandler(BaseHTTPRequestHandler):
    """HTTP request handler connecting the browser UI to Python modules."""

    def _send_json(self, status_code, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_html(self, html_text):
        body = html_text.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json_body(self):
        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length).decode("utf-8") if length > 0 else "{}"
        return json.loads(raw)

    def log_message(self, format, *args):
        """Suppress noisy HTTP request logs in the console."""
        return

    def do_GET(self):
        if self.path == "/" or self.path == "/index.html":
            self._send_html(HTML_PAGE)
        elif self.path == "/api/destinations":
            self._send_json(200, DESTINATIONS)
        elif self.path == "/api/trips":
            self._send_json(200, get_all_trips())
        elif self.path.startswith("/api/trips/"):
            trip_id_str = self.path.split("/")[-1]
            if not trip_id_str.isdigit():
                self._send_json(400, {"error": "Invalid trip ID."})
                return
            trip = get_trip_by_id(int(trip_id_str))
            if trip is None:
                self._send_json(404, {"error": "Trip not found."})
                return

            trip_info = {
                "starting_city": trip["starting_city"],
                "destination": trip["destination"],
                "dest_key": trip["dest_key"],
                "departure_date": trip["departure_date"],
                "return_date": trip["return_date"],
                "num_days": trip["num_days"],
                "nights": trip["nights"],
                "num_travellers": trip["num_travellers"],
                "total_budget": trip["total_budget"],
            }
            budget_data = {
                "transportation": trip["transportation"],
                "hotel": trip["hotel"],
                "food": trip["food"],
                "sightseeing": trip["sightseeing"],
                "other": trip["other"],
                "total_estimated": trip["total_estimated"],
                "remaining_budget": trip["remaining_budget"],
                "rooms_needed": (trip["num_travellers"] + 1) // 2,
                "is_within_budget": trip["remaining_budget"] >= 0,
            }
            itinerary_list = generate_itinerary(trip["dest_key"], trip["num_days"])
            charts = generate_chart_images(
                budget_data, trip["total_budget"], trip["destination"]
            )
            self._send_json(
                200,
                {
                    "trip_info": trip_info,
                    "budget": budget_data,
                    "itinerary": itinerary_list,
                    "charts": charts,
                },
            )
        else:
            self._send_json(404, {"error": "Not found"})

    def do_POST(self):
        if self.path == "/api/plan":
            data = self._read_json_body()
            ok, err_msg, cleaned = validate_trip_payload(data)
            if not ok:
                self._send_json(400, {"error": err_msg})
                return

            dest_info = DESTINATIONS[cleaned["dest_key"]]
            nights, num_days = calculate_trip_duration(
                cleaned["departure_date"], cleaned["return_date"]
            )
            trip_info = {
                "starting_city": cleaned["starting_city"],
                "destination": dest_info["name"],
                "dest_key": cleaned["dest_key"],
                "departure_date": cleaned["departure_date"],
                "return_date": cleaned["return_date"],
                "num_days": num_days,
                "nights": nights,
                "num_travellers": cleaned["num_travellers"],
                "total_budget": cleaned["total_budget"],
            }
            budget_data = calculate_budget(
                dest_key=cleaned["dest_key"],
                starting_city=cleaned["starting_city"],
                num_days=num_days,
                nights=nights,
                num_travellers=cleaned["num_travellers"],
                total_budget=cleaned["total_budget"],
            )
            itinerary_list = generate_itinerary(cleaned["dest_key"], num_days)
            charts = generate_chart_images(
                budget_data, cleaned["total_budget"], dest_info["name"]
            )
            self._send_json(
                200,
                {
                    "trip_info": trip_info,
                    "budget": budget_data,
                    "itinerary": itinerary_list,
                    "charts": charts,
                },
            )
        elif self.path == "/api/trips":
            data = self._read_json_body()
            trip_id = save_trip(data["trip_info"], data["budget"])
            if trip_id is None:
                self._send_json(500, {"error": "Failed to save trip."})
                return
            self._send_json(201, {"id": trip_id})
        else:
            self._send_json(404, {"error": "Not found"})

    def do_DELETE(self):
        if self.path.startswith("/api/trips/"):
            trip_id_str = self.path.split("/")[-1]
            if not trip_id_str.isdigit():
                self._send_json(400, {"error": "Invalid trip ID."})
                return
            deleted = delete_trip(int(trip_id_str))
            self._send_json(200, {"deleted": deleted})
        else:
            self._send_json(404, {"error": "Not found"})


def main():
    """Start the local Python server and open the web interface in your browser."""
    initialize_database()
    # Port 0 picks an available port automatically if 8000 is already in use
    try:
        server = ThreadingHTTPServer(("127.0.0.1", 8000), TripPlannerHandler)
    except OSError:
        server = ThreadingHTTPServer(("127.0.0.1", 0), TripPlannerHandler)

    port = server.server_address[1]
    url = f"http://127.0.0.1:{port}"

    print("=" * 60)
    print("        SMART TRIP PLANNER IS RUNNING")
    print("=" * 60)
    print(f"Open in browser: {url}")
    print("Close this window or press Ctrl+C to stop the server.")
    print("=" * 60)

    threading.Timer(0.8, lambda: webbrowser.open(url)).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped. Goodbye!")
        server.server_close()


if __name__ == "__main__":
    main()
