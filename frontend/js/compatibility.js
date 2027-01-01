// TrinetriAI — Dedicated Multi-System Compatibility Controller

const compatState = {
  chart_style: "north",
  sign_mode: "sanskrit",
  theme_mode: localStorage.getItem("trinetri_theme") || "light",
  dual_varga: "D1",
  inspect_dir: "AtoB",
  selected_planet: "Moon",
  aspect_filter: "all",
  show_all_aspects: false,
  event_filter: "all",
  dossier_mode: "markdown",
  report: null,
};

const cityDirty = { pa: false, pb: false };

const SVG_NS = "http://www.w3.org/2000/svg";

const NORTH_HOUSE_POLYGONS = {
  1:  "400,0 600,200 400,400 200,200",
  2:  "0,0 400,0 200,200",
  3:  "0,0 200,200 0,400",
  4:  "200,200 400,400 200,600 0,400",
  5:  "0,400 200,600 0,800",
  6:  "0,800 200,600 400,800",
  7:  "200,600 400,400 600,600 400,800",
  8:  "400,800 600,600 800,800",
  9:  "800,800 600,600 800,400",
  10: "400,400 600,200 800,400 600,600",
  11: "800,0 800,400 600,200",
  12: "400,0 800,0 600,200",
};

const NORTH_HOUSE_CENTERS = {
  1:  { x: 400, y: 120 },
  2:  { x: 200, y: 55 },
  3:  { x: 65,  y: 165 },
  4:  { x: 135, y: 400 },
  5:  { x: 65,  y: 635 },
  6:  { x: 200, y: 745 },
  7:  { x: 400, y: 680 },
  8:  { x: 600, y: 745 },
  9:  { x: 735, y: 635 },
  10: { x: 665, y: 400 },
  11: { x: 735, y: 165 },
  12: { x: 600, y: 55 },
};

const SOUTH_SIGN_CELLS = {
  12: { col: 0, row: 0 }, 1: { col: 1, row: 0 }, 2: { col: 2, row: 0 }, 3: { col: 3, row: 0 },
  4:  { col: 3, row: 1 }, 5: { col: 3, row: 2 }, 6: { col: 3, row: 3 },
  7:  { col: 2, row: 3 }, 8: { col: 1, row: 3 }, 9: { col: 0, row: 3 },
  10: { col: 0, row: 2 }, 11: { col: 0, row: 1 },
};

const MONTHS = [
  "Jan (01)", "Feb (02)", "Mar (03)", "Apr (04)", "May (05)", "Jun (06)",
  "Jul (07)", "Aug (08)", "Sep (09)", "Oct (10)", "Nov (11)", "Dec (12)",
];

function escapeHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function qualityTagClass(q) {
  const s = String(q || "").toLowerCase();
  if (s.includes("excellent") || s.includes("deep") || s.includes("strong") || s.includes("high") || s.includes("nourishing") || s.includes("harmonious") || s.includes("auspicious") || s.includes("balanced")) {
    return "tag-good";
  }
  if (s.includes("karmic") || s.includes("intense")) return "tag-karmic";
  if (s.includes("dosha") && !s.includes("cancelled")) return "tag-bad";
  if (s.includes("friction") || s.includes("challenging") || s.includes("low") || s.includes("caution") || s.includes("imbalance")) {
    return "tag-bad";
  }
  return "tag-warn";
}

// =============================================================================
// Initialization & Dropdown Population
// =============================================================================

const daySyncHandlers = {};

function populateDateTimeSelects(prefix, defaults) {
  const dayEl = document.getElementById(`${prefix}-day`);
  const monthEl = document.getElementById(`${prefix}-month`);
  const yearEl = document.getElementById(`${prefix}-year`);
  const hourEl = document.getElementById(`${prefix}-hour`);
  const minEl = document.getElementById(`${prefix}-minute`);
  const secEl = document.getElementById(`${prefix}-second`);

  monthEl.innerHTML = MONTHS.map((m, i) => `<option value="${i + 1}">${m}</option>`).join("");
  const years = [];
  for (let y = 2030; y >= 1920; y--) years.push(`<option value="${y}">${y}</option>`);
  yearEl.innerHTML = years.join("");

  hourEl.innerHTML = Array.from({ length: 24 }, (_, i) => `<option value="${i}">${String(i).padStart(2, "0")}h</option>`).join("");
  minEl.innerHTML = Array.from({ length: 60 }, (_, i) => `<option value="${i}">${String(i).padStart(2, "0")}m</option>`).join("");
  secEl.innerHTML = Array.from({ length: 60 }, (_, i) => `<option value="${i}">${String(i).padStart(2, "0")}s</option>`).join("");

  const syncDays = (preferredDay) => {
    const y = parseInt(yearEl.value, 10) || defaults.year;
    const m = parseInt(monthEl.value, 10) || defaults.month;
    const maxDay = new Date(y, m, 0).getDate();
    const cur = preferredDay !== undefined ? preferredDay : (parseInt(dayEl.value, 10) || defaults.day);
    dayEl.innerHTML = Array.from({ length: maxDay }, (_, i) => `<option value="${i + 1}">${String(i + 1).padStart(2, "0")}</option>`).join("");
    dayEl.value = String(Math.max(1, Math.min(cur, maxDay)));
  };
  daySyncHandlers[prefix] = syncDays;

  monthEl.value = String(defaults.month);
  yearEl.value = String(defaults.year);
  syncDays(defaults.day);
  hourEl.value = String(defaults.hour);
  minEl.value = String(defaults.minute);
  secEl.value = String(defaults.second || 0);

  monthEl.addEventListener("change", () => syncDays());
  yearEl.addEventListener("change", () => syncDays());
}

function applyTheme(mode) {
  compatState.theme_mode = mode;
  document.documentElement.setAttribute("data-theme", mode);
  localStorage.setItem("trinetri_theme", mode);
  const btn = document.getElementById("compat-theme-toggle");
  if (btn) btn.textContent = mode === "dark" ? "☀️" : "🌙";
}

function readPartnerForm(prefix) {
  return {
    label: (document.getElementById(`${prefix}-label`).value || (prefix === "pa" ? "Partner A" : "Partner B")).trim(),
    year: parseInt(document.getElementById(`${prefix}-year`).value, 10),
    month: parseInt(document.getElementById(`${prefix}-month`).value, 10),
    day: parseInt(document.getElementById(`${prefix}-day`).value, 10),
    hour: parseInt(document.getElementById(`${prefix}-hour`).value, 10),
    minute: parseInt(document.getElementById(`${prefix}-minute`).value, 10),
    second: parseFloat(document.getElementById(`${prefix}-second`).value || "0"),
    city: document.getElementById(`${prefix}-city`).value.trim(),
    latitude: parseFloat(document.getElementById(`${prefix}-lat`).value),
    longitude: parseFloat(document.getElementById(`${prefix}-lon`).value),
    timezone_str: document.getElementById(`${prefix}-tz`).value,
    gender: document.getElementById(`${prefix}-gender`).value,
  };
}

function writePartnerForm(prefix, data) {
  document.getElementById(`${prefix}-label`).value = data.label || (prefix === "pa" ? "Partner A" : "Partner B");
  document.getElementById(`${prefix}-gender`).value = data.gender || "male";
  document.getElementById(`${prefix}-city`).value = data.city || "";
  document.getElementById(`${prefix}-lat`).value = data.latitude;
  document.getElementById(`${prefix}-lon`).value = data.longitude;
  document.getElementById(`${prefix}-tz`).value = data.timezone_str || "Asia/Kolkata";
  document.getElementById(`${prefix}-month`).value = String(data.month);
  document.getElementById(`${prefix}-year`).value = String(data.year);
  if (typeof daySyncHandlers[prefix] === "function") {
    daySyncHandlers[prefix](data.day);
  } else {
    document.getElementById(`${prefix}-day`).value = String(data.day);
  }
  document.getElementById(`${prefix}-hour`).value = String(data.hour);
  document.getElementById(`${prefix}-minute`).value = String(data.minute);
  document.getElementById(`${prefix}-second`).value = String(Math.floor(data.second || 0));
  cityDirty[prefix] = false;
  updateGeoStatus(prefix, data.latitude, data.longitude, data.timezone_str);
}

function showFormError(msg) {
  const banner = document.getElementById("compat-form-error");
  if (!banner) return;
  banner.textContent = msg;
  banner.hidden = false;
  banner.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

function clearFormError() {
  const banner = document.getElementById("compat-form-error");
  if (!banner) return;
  banner.textContent = "";
  banner.hidden = true;
}

function updateGeoStatus(prefix, lat, lon, tz, isDirty = false) {
  const el = document.getElementById(`${prefix}-geo-status`);
  if (!el) return;
  el.classList.remove("geo-locked", "geo-dirty");
  if (isDirty) {
    el.textContent = "City edited — auto-resolves on calculate";
    el.classList.add("geo-dirty");
    return;
  }
  const ns = lat >= 0 ? "N" : "S";
  const ew = lon >= 0 ? "E" : "W";
  el.textContent = `${Math.abs(lat).toFixed(4)}°${ns}, ${Math.abs(lon).toFixed(4)}°${ew} • ${tz} — Locked`;
  el.classList.add("geo-locked");
}

async function geocodePartner(prefix) {
  const cityInput = document.getElementById(`${prefix}-city`);
  const statusEl = document.getElementById(`${prefix}-geo-status`);
  const q = cityInput.value.trim();
  if (q.length < 2) return false;
  statusEl.textContent = "Resolving coordinates…";
  try {
    const res = await fetch(`/api/geocode?query=${encodeURIComponent(q)}`);
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Lookup failed");
    cityInput.value = data.display_name || data.city;
    document.getElementById(`${prefix}-lat`).value = data.latitude;
    document.getElementById(`${prefix}-lon`).value = data.longitude;
    document.getElementById(`${prefix}-tz`).value = data.timezone_str;
    cityDirty[prefix] = false;
    updateGeoStatus(prefix, data.latitude, data.longitude, data.timezone_str);
    return true;
  } catch (err) {
    statusEl.textContent = `Location error: ${err.message}`;
    return false;
  }
}

function checkStudioHandoff() {
  try {
    const raw = localStorage.getItem("trinetri_studio_chart");
    if (!raw) return;
    const saved = JSON.parse(raw);
    if (saved && saved.year && saved.latitude !== undefined) {
      const btn = document.getElementById("btn-import-studio");
      if (btn) {
        btn.hidden = false;
        btn.addEventListener("click", () => {
          writePartnerForm("pa", {
            label: "Partner A (Studio)",
            year: saved.year,
            month: saved.month,
            day: saved.day,
            hour: saved.hour,
            minute: saved.minute,
            second: saved.second || 0,
            city: saved.city || "Studio Chart",
            latitude: saved.latitude,
            longitude: saved.longitude,
            timezone_str: saved.timezone_str || "Asia/Kolkata",
            gender: saved.gender || "male",
          });
          if (saved.ayanamsha) {
            const ay = document.getElementById("compat-ayanamsha");
            if (ay) ay.value = saved.ayanamsha;
          }
          btn.textContent = "✓ Imported";
          setTimeout(() => { btn.textContent = "↓ Import Studio Chart"; }, 1800);
        });
      }
    }
  } catch (_) {
    // Ignore localStorage parsing errors
  }
}

// =============================================================================
// API Calculation
// =============================================================================

async function runCompatibilityCalculation(collapseInputs = true) {
  clearFormError();
  const loader = document.getElementById("compat-loading");
  loader.hidden = false;

  // Auto-geocode any dirty city fields so stale coordinates are never submitted
  for (const prefix of ["pa", "pb"]) {
    if (cityDirty[prefix]) {
      const ok = await geocodePartner(prefix);
      if (!ok) {
        loader.hidden = true;
        showFormError(`Could not resolve birth city for Partner ${prefix === "pa" ? "A" : "B"}. Please enter a valid city name and try again.`);
        return;
      }
    }
  }

  compatState.show_all_aspects = false;
  if (collapseInputs) {
    compatState.aspect_filter = "all";
    compatState.event_filter = "all";
    document.querySelectorAll("[data-asp-filter]").forEach((b) => b.classList.toggle("active", b.dataset.aspFilter === "all"));
    document.querySelectorAll("[data-ev-filter]").forEach((b) => b.classList.toggle("active", b.dataset.evFilter === "all"));
  }

  const payload = {
    partner_a: readPartnerForm("pa"),
    partner_b: readPartnerForm("pb"),
    ayanamsha: document.getElementById("compat-ayanamsha").value,
    node_type: document.getElementById("compat-node-type").value,
    chart_style: compatState.chart_style,
    sign_mode: compatState.sign_mode,
    theme_mode: compatState.theme_mode,
    reference_date: document.getElementById("compat-ref-date").value || null,
  };

  try {
    const res = await fetch("/api/compatibility/calculate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Compatibility calculation failed");

    compatState.report = data;
    renderFullReport(data);

    document.getElementById("compat-results").hidden = false;
    document.getElementById("couple-capsule-wrap").hidden = false;
    document.getElementById("btn-compat-dossier").hidden = false;
    if (collapseInputs) {
      document.getElementById("compat-input-stage").hidden = true;
    }
  } catch (err) {
    showFormError(`Compatibility calculation error: ${err.message}`);
  } finally {
    loader.hidden = true;
  }
}

// =============================================================================
// Master Renderers
// =============================================================================

function renderFullReport(r) {
  const la = r.partner_a_summary.label;
  const lb = r.partner_b_summary.label;

  document.getElementById("couple-capsule-text").textContent =
    `${la} (${r.partner_a_summary.lagna_sign} / ${r.partner_a_summary.moon_sign})  ⚭  ${lb} (${r.partner_b_summary.lagna_sign} / ${r.partner_b_summary.moon_sign})`;

  renderVerdictDashboard(r);
  renderDualChartsTab(r);
  renderAshtakootAndPapaTab(r);
  renderParashariTab(r);
  renderJaiminiAndKpTab(r);
  renderTimelineTab(r);
  renderDynamicsTab(r);
  renderDossierPreview();
}

function renderVerdictDashboard(r) {
  // 1. Ring Gauge
  const circumference = 2 * Math.PI * 76; // 477.52
  const offset = circumference * (1 - Math.max(0, Math.min(100, r.composite_index)) / 100);
  const arc = document.getElementById("composite-ring-arc");
  arc.style.strokeDasharray = String(circumference);
  requestAnimationFrame(() => { arc.style.strokeDashoffset = String(offset); });

  document.getElementById("composite-score-num").textContent = `${r.composite_index.toFixed(1)}%`;
  document.getElementById("composite-tier-title").textContent = r.harmony_tier;
  document.getElementById("composite-tier-sub").textContent = r.harmony_tier_subtitle;

  const vetoPill = document.getElementById("composite-veto-pill");
  const vetoDetails = document.getElementById("composite-veto-details");
  const flags = r.structural_veto_flags || [];
  const isCapped = flags.length >= 2 && r.veto_cap_applied !== null && r.veto_cap_applied !== undefined;
  if (vetoPill) {
    if (isCapped) {
      vetoPill.hidden = false;
      vetoPill.setAttribute("aria-expanded", "false");
      vetoPill.textContent = `⚠ ${flags.length} Structural Flags • Raw ${r.raw_composite_index.toFixed(1)}% → Cap ≤ ${r.veto_cap_applied.toFixed(0)}% (Tap details)`;
      vetoPill.title = r.veto_cap_note || flags.join(" • ");
      if (vetoDetails) {
        vetoDetails.hidden = true;
        vetoDetails.innerHTML = `<ul>${flags.map((f) => `<li>${escapeHtml(f)}</li>`).join("")}</ul>`;
      }
    } else {
      vetoPill.hidden = true;
      vetoPill.textContent = "";
      if (vetoDetails) {
        vetoDetails.hidden = true;
        vetoDetails.innerHTML = "";
      }
    }
  }

  document.getElementById("pill-ashtakoot-val").textContent = `${r.ashtakoot.effective_total.toFixed(1)} / 36`;
  document.getElementById("pill-ashtakoot-raw").textContent =
    r.ashtakoot.cancelled_doshas.length > 0
      ? `Raw ${r.ashtakoot.raw_total.toFixed(1)} • ${r.ashtakoot.cancelled_doshas.length} Bhanga`
      : `Raw ${r.ashtakoot.raw_total.toFixed(1)} / 36`;

  document.getElementById("pill-papa-val").textContent = r.papa_samya.balance_status.split(" ")[0];
  document.getElementById("pill-papa-sub").textContent = `Score ${r.papa_samya.papa_samya_score.toFixed(0)}% (Δ ${r.papa_samya.papa_difference.toFixed(1)})`;

  // 2. Radar & Clickable Pillar Bars
  document.getElementById("compat-radar-container").innerHTML = r.radar_svg;
  const barsHost = document.getElementById("compat-pillars-list");
  barsHost.innerHTML = r.pillars.map((p) => {
    const fillCls = p.score >= 74 ? "fill-good" : (p.score < 50 ? "fill-bad" : "");
    return `
      <button type="button" class="pillar-bar-btn" data-jump-tab="${escapeHtml(p.target_tab)}" title="${escapeHtml(p.summary)}">
        <div class="pillar-bar-top">
          <span class="pillar-bar-name">${escapeHtml(p.name)} <span class="muted-mono">(${Math.round(p.weight * 100)}%)</span></span>
          <span class="pillar-bar-val">${p.score.toFixed(1)}%</span>
        </div>
        <div class="pillar-track"><div class="pillar-fill ${fillCls}" style="width: ${p.score}%;"></div></div>
      </button>
    `;
  }).join("");

  barsHost.querySelectorAll(".pillar-bar-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const target = btn.dataset.jumpTab;
      const tabBtn = document.getElementById(`tab-btn-${target}`);
      if (tabBtn) {
        selectTab(tabBtn);
        tabBtn.scrollIntoView({ behavior: "smooth", block: "nearest", inline: "nearest" });
      }
    });
  });

  // 3. Redesigned Quick Snapshot & Multi-System Audit Card
  const sortedPillars = [...r.pillars].sort((a, b) => b.score - a.score);
  const topP = sortedPillars[0];
  const lowP = sortedPillars[sortedPillars.length - 1];
  const topName = document.getElementById("snap-top-pillar-name");
  const topScore = document.getElementById("snap-top-pillar-score");
  const lowName = document.getElementById("snap-low-pillar-name");
  const lowScore = document.getElementById("snap-low-pillar-score");
  if (topName && topP) topName.textContent = topP.short_label || topP.name;
  if (topScore && topP) topScore.textContent = `${topP.score.toFixed(1)}%`;
  if (lowName && lowP) lowName.textContent = lowP.short_label || lowP.name;
  if (lowScore && lowP) lowScore.textContent = `${lowP.score.toFixed(1)}%`;

  const outlook = String(r.temporal.near_term_outlook || "");
  const olLow = outlook.toLowerCase();
  let hzCls = "hz-warn";
  let hzLabel = "3-Yr: Steady";
  if (olLow.includes("favorable")) {
    hzCls = "hz-good";
    hzLabel = "3-Yr: Favorable";
  } else if (olLow.includes("balanced")) {
    hzCls = "hz-good";
    hzLabel = "3-Yr: Balanced";
  } else if (olLow.includes("high-awareness") || olLow.includes("pivotal")) {
    hzCls = "hz-bad";
    hzLabel = "3-Yr: Transitional";
  } else if (olLow.includes("character-building")) {
    hzCls = "hz-warn";
    hzLabel = "3-Yr: Pressure-Aware";
  }
  const hzBadge = document.getElementById("snapshot-horizon-badge");
  if (hzBadge) {
    hzBadge.hidden = false;
    hzBadge.className = `snapshot-horizon-badge ${hzCls}`;
    hzBadge.textContent = hzLabel;
  }
  const hzStrip = document.getElementById("snapshot-horizon-strip");
  if (hzStrip) {
    hzStrip.className = `snapshot-horizon-strip ${hzCls}`;
    hzStrip.innerHTML = `<strong>${hzCls === "hz-good" ? "✦" : "◈"} Near-Term Outlook:</strong> ${escapeHtml(outlook)}`;
  }

  document.getElementById("snapshot-strengths-list").innerHTML = r.dynamics.strengths
    .slice(0, 3)
    .map((s) => `<span class="snapshot-chip snapshot-chip-good" title="${escapeHtml(s.astrological_basis)}">✦ ${escapeHtml(s.title)} <small>${escapeHtml(s.tag)}</small></span>`)
    .join("");
  document.getElementById("snapshot-watch-list").innerHTML = r.dynamics.watch_points
    .slice(0, 2)
    .map((w) => `<span class="snapshot-chip snapshot-chip-warn" title="${escapeHtml(w.astrological_basis)}">◈ ${escapeHtml(w.title)} <small>${escapeHtml(w.tag)}</small></span>`)
    .join("");

  const auditCard = document.getElementById("snapshot-audit-card");
  if (auditCard) auditCard.classList.toggle("is-capped", isCapped);
  const capChip = document.getElementById("audit-cap-chip");
  if (capChip) {
    capChip.hidden = !isCapped;
    capChip.textContent = isCapped ? `Cap ≤ ${r.veto_cap_applied.toFixed(0)}%` : "";
  }
  const bridge = document.getElementById("snapshot-score-bridge");
  if (bridge) {
    const hasBhanga = Math.abs(r.ashtakoot.effective_total - r.ashtakoot.raw_total) > 0.05;
    const akStep = hasBhanga
      ? `${r.ashtakoot.raw_total.toFixed(1)}→${r.ashtakoot.effective_total.toFixed(1)}/36`
      : `${r.ashtakoot.effective_total.toFixed(1)}/36`;
    const rawIdx = (r.raw_composite_index ?? r.composite_index).toFixed(1);
    bridge.innerHTML = isCapped
      ? `
        <div class="bridge-step"><span>Guna Milan</span><strong>${escapeHtml(akStep)}</strong></div>
        <span class="bridge-arrow">→</span>
        <div class="bridge-step"><span>Pre-Cap</span><strong>${rawIdx}%</strong></div>
        <span class="bridge-arrow">→</span>
        <div class="bridge-step bridge-final"><span>Final Index</span><strong>${r.composite_index.toFixed(1)}%</strong></div>
      `
      : `
        <div class="bridge-step"><span>Guna Milan</span><strong>${escapeHtml(akStep)}</strong></div>
        <span class="bridge-arrow">→</span>
        <div class="bridge-step bridge-final"><span>Trinetri Index</span><strong>${r.composite_index.toFixed(1)}%</strong></div>
      `;
  }
  const vetoBox = document.getElementById("snapshot-veto-flags");
  if (vetoBox) {
    if (flags.length >= 1) {
      vetoBox.hidden = false;
      const chipCls = flags.length === 1 ? "veto-flag-chip is-single" : "veto-flag-chip";
      vetoBox.innerHTML = flags.map((f) => `<span class="${chipCls}">${escapeHtml(f)}</span>`).join("");
    } else {
      vetoBox.hidden = true;
      vetoBox.innerHTML = "";
    }
  }
  document.getElementById("snapshot-ashtakoot-context").textContent = r.dynamics.ashtakoot_context_note;
}

// --- Tab 1: Dual Charts, Interactive Cross-Overlay & Prakriti ---

function renderDualChartsTab(r) {
  const la = r.partner_a_summary.label;
  const lb = r.partner_b_summary.label;
  document.getElementById("chart-head-a").textContent = `${la} (${compatState.dual_varga})`;
  document.getElementById("chart-meta-a").textContent = `${r.partner_a_summary.lagna_sign} Lagna • ${r.partner_a_summary.moon}`;
  document.getElementById("chart-head-b").textContent = `${lb} (${compatState.dual_varga})`;
  document.getElementById("chart-meta-b").textContent = `${r.partner_b_summary.lagna_sign} Lagna • ${r.partner_b_summary.moon}`;

  document.getElementById("btn-dir-ab").textContent = `${la} → ${lb}`;
  document.getElementById("btn-dir-ba").textContent = `${lb} → ${la}`;

  const isD9 = compatState.dual_varga === "D9";
  document.getElementById("svg-host-a").innerHTML = isD9 ? r.partner_a_d9_svg : r.partner_a_d1_svg;
  document.getElementById("svg-host-b").innerHTML = isD9 ? r.partner_b_d9_svg : r.partner_b_d1_svg;

  renderCrossInspector(r);
  renderPrakritiComparison(r);
}

function renderCrossInspector(r) {
  const isAtoB = compatState.inspect_dir === "AtoB";
  const list = isAtoB ? r.parashari.interactive_overlays_a_to_b : r.parashari.interactive_overlays_b_to_a;
  const srcName = isAtoB ? r.partner_a_summary.label : r.partner_b_summary.label;
  const tgtName = isAtoB ? r.partner_b_summary.label : r.partner_a_summary.label;

  const pillsHost = document.getElementById("inspector-planet-pills");
  pillsHost.innerHTML = list.map((ov) => `
    <button type="button" class="planet-inspect-pill ${ov.planet === compatState.selected_planet ? "active" : ""}" data-planet="${escapeHtml(ov.planet)}">
      ${escapeHtml(ov.glyph)} ${escapeHtml(ov.planet)}
    </button>
  `).join("");

  const active = list.find((o) => o.planet === compatState.selected_planet) || list[0];
  updateInspectorReadout(active, srcName, tgtName, isAtoB);

  pillsHost.querySelectorAll(".planet-inspect-pill").forEach((btn) => {
    const activate = () => {
      compatState.selected_planet = btn.dataset.planet;
      pillsHost.querySelectorAll(".planet-inspect-pill").forEach((b) => b.classList.toggle("active", b === btn));
      const item = list.find((o) => o.planet === compatState.selected_planet);
      if (item) updateInspectorReadout(item, srcName, tgtName, isAtoB);
    };
    btn.addEventListener("click", activate);
    btn.addEventListener("mouseenter", activate);
  });
}

function updateInspectorReadout(ov, srcName, tgtName, isAtoB) {
  const readout = document.getElementById("inspector-readout");
  const bavText = ov.partner_bav_bindus !== null && ov.partner_bav_bindus !== undefined
    ? ` • BAV: <strong>${ov.partner_bav_bindus}/8</strong>`
    : "";
  const aspectsHtml = ov.key_synastry_notes.length
    ? `<br><span class="muted-mono">Direct Synastry Aspects: ${escapeHtml(ov.key_synastry_notes.join(" | "))}</span>`
    : "";

  const isD9Mode = compatState.dual_varga === "D9";
  readout.innerHTML = isD9Mode
    ? `
      <strong>${escapeHtml(srcName)}'s ${escapeHtml(ov.glyph)} ${escapeHtml(ov.planet)}</strong>
      (D1 ${escapeHtml(ov.own_d1_sign)}, own H${ov.own_d1_house}) projects into
      <strong>${escapeHtml(tgtName)}'s D9 Navamsha House ${ov.partner_d9_house}</strong>
      (and D1 House ${ov.partner_d1_house}; own D9 sign: ${escapeHtml(ov.own_d9_sign)}) — activating
      <strong>${ov.partner_sav_bindus} SAV bindus</strong>${bavText}.${aspectsHtml}
    `
    : `
      <strong>${escapeHtml(srcName)}'s ${escapeHtml(ov.glyph)} ${escapeHtml(ov.planet)}</strong>
      (D1 ${escapeHtml(ov.own_d1_sign)}, own H${ov.own_d1_house}) lands in
      <strong>${escapeHtml(tgtName)}'s D1 House ${ov.partner_d1_house}</strong> and
      <strong>D9 Navamsha House ${ov.partner_d9_house}</strong> — activating
      <strong>${ov.partner_sav_bindus} SAV bindus</strong>${bavText}.${aspectsHtml}
    `;

  // Highlight target chart frame + show live overlay pill
  const boxA = document.getElementById("chart-box-a");
  const boxB = document.getElementById("chart-box-b");
  const badgeA = document.getElementById("overlay-badge-a");
  const badgeB = document.getElementById("overlay-badge-b");
  boxA.classList.toggle("highlight-target", !isAtoB);
  boxB.classList.toggle("highlight-target", isAtoB);
  badgeA.hidden = isAtoB;
  badgeB.hidden = !isAtoB;
  const activeBadge = isAtoB ? badgeB : badgeA;
  const houseShow = compatState.dual_varga === "D9" ? ov.partner_d9_house : ov.partner_d1_house;
  activeBadge.textContent = `${ov.glyph} ${ov.planet} → ${compatState.dual_varga} H${houseShow} • ${ov.partner_sav_bindus} SAV`;

  // True In-Chart SVG Highlight Layer (namespace-safe createElementNS)
  document.querySelectorAll(".compat-svg-highlight-layer").forEach((el) => el.remove());
  const targetSvg = document.querySelector(isAtoB ? "#svg-host-b svg" : "#svg-host-a svg");
  if (!targetSvg) return;

  const isDark = compatState.theme_mode === "dark";
  const fillCol = isDark ? "#F59E0B" : "#D97706";
  const strokeCol = isDark ? "#FBBF24" : "#B45309";
  const pillBg = isDark ? "#292524" : "#FEF3C7";
  const pillText = isDark ? "#FDE68A" : "#92400E";
  const shortTag = `${ov.glyph} ${ov.planet === "Ascendant" ? "As" : ov.planet.slice(0, 2)}`;

  const layer = document.createElementNS(SVG_NS, "g");
  layer.setAttribute("class", "compat-svg-highlight-layer");
  layer.setAttribute("pointer-events", "none");

  let badgeX = 400;
  let badgeY = 400;

  if (compatState.chart_style === "north" && NORTH_HOUSE_POLYGONS[houseShow]) {
    const poly = document.createElementNS(SVG_NS, "polygon");
    poly.setAttribute("points", NORTH_HOUSE_POLYGONS[houseShow]);
    poly.setAttribute("fill", fillCol);
    poly.setAttribute("fill-opacity", isDark ? "0.26" : "0.22");
    poly.setAttribute("stroke", strokeCol);
    poly.setAttribute("stroke-width", "4");
    poly.setAttribute("stroke-linejoin", "round");
    poly.setAttribute("class", "compat-svg-highlight-shape");
    layer.appendChild(poly);

    const c = NORTH_HOUSE_CENTERS[houseShow];
    badgeX = c.x;
    badgeY = c.y;
  } else if (compatState.chart_style === "south" && SOUTH_SIGN_CELLS[ov.own_d1_sign_id]) {
    const cell = SOUTH_SIGN_CELLS[ov.own_d1_sign_id];
    const rx = cell.col * 200;
    const ry = cell.row * 200;
    const rect = document.createElementNS(SVG_NS, "rect");
    rect.setAttribute("x", String(rx + 4));
    rect.setAttribute("y", String(ry + 4));
    rect.setAttribute("width", "192");
    rect.setAttribute("height", "192");
    rect.setAttribute("rx", "8");
    rect.setAttribute("fill", fillCol);
    rect.setAttribute("fill-opacity", isDark ? "0.24" : "0.20");
    rect.setAttribute("stroke", strokeCol);
    rect.setAttribute("stroke-width", "4");
    rect.setAttribute("class", "compat-svg-highlight-shape");
    layer.appendChild(rect);

    badgeX = rx + 100;
    badgeY = ry + 174;
  }

  const pRect = document.createElementNS(SVG_NS, "rect");
  pRect.setAttribute("x", String(badgeX - 38));
  pRect.setAttribute("y", String(badgeY - 14));
  pRect.setAttribute("width", "76");
  pRect.setAttribute("height", "28");
  pRect.setAttribute("rx", "14");
  pRect.setAttribute("fill", pillBg);
  pRect.setAttribute("stroke", strokeCol);
  pRect.setAttribute("stroke-width", "2");
  layer.appendChild(pRect);

  const pText = document.createElementNS(SVG_NS, "text");
  pText.setAttribute("x", String(badgeX));
  pText.setAttribute("y", String(badgeY + 5));
  pText.setAttribute("text-anchor", "middle");
  pText.setAttribute("fill", pillText);
  pText.setAttribute("font-family", "JetBrains Mono, monospace");
  pText.setAttribute("font-size", "15");
  pText.setAttribute("font-weight", "800");
  pText.textContent = shortTag;
  layer.appendChild(pText);

  targetSvg.appendChild(layer);
}

function renderPrakritiComparison(r) {
  const pk = r.parashari.prakriti;
  const la = r.partner_a_summary.label;
  const lb = r.partner_b_summary.label;
  document.getElementById("prakriti-summary-line").textContent = pk.temperament_dynamic;
  document.getElementById("prakriti-score-badge").textContent = `Prakriti Harmony: ${pk.compatibility_score.toFixed(0)}%`;
  document.getElementById("prakriti-conflict-note").textContent = pk.conflict_trigger_note;

  const anchorsStrip = document.getElementById("prakriti-anchors-strip");
  if (anchorsStrip && pk.lagna_element_a) {
    anchorsStrip.innerHTML = `
      <span class="badge-muted">Lagna: ${escapeHtml(la)} ${escapeHtml(pk.lagna_element_a)} / ${escapeHtml(lb)} ${escapeHtml(pk.lagna_element_b)}</span>
      <span class="badge-muted">Moon: ${escapeHtml(la)} ${escapeHtml(pk.moon_element_a)} / ${escapeHtml(lb)} ${escapeHtml(pk.moon_element_b)}</span>
      <span class="badge-muted">Nadi: ${escapeHtml(pk.nadi_prakriti_a)} vs ${escapeHtml(pk.nadi_prakriti_b)}</span>
    `;
  }

  document.getElementById("elements-compare-bars").innerHTML = ["Fire", "Earth", "Air", "Water"].map((el) => {
    const va = pk.elements_a[el] || 0;
    const vb = pk.elements_b[el] || 0;
    return `
      <div class="dual-bar-row">
        <div class="dual-bar-labels">
          <strong>${el}</strong>
          <span>${escapeHtml(la)}: ${va}% | ${escapeHtml(lb)}: ${vb}%</span>
        </div>
        <div class="dual-bar-tracks">
          <div class="mini-track"><div class="mini-fill-a" style="width:${va}%"></div></div>
          <div class="mini-track"><div class="mini-fill-b" style="width:${vb}%"></div></div>
        </div>
      </div>
    `;
  }).join("");

  document.getElementById("doshas-compare-bars").innerHTML = ["vata", "pitta", "kapha"].map((d) => {
    const va = pk.doshas_a[d] || 0;
    const vb = pk.doshas_b[d] || 0;
    const label = d.charAt(0).toUpperCase() + d.slice(1);
    return `
      <div class="dual-bar-row">
        <div class="dual-bar-labels">
          <strong>${label}</strong>
          <span>${escapeHtml(la)}: ${va}% | ${escapeHtml(lb)}: ${vb}%</span>
        </div>
        <div class="dual-bar-tracks">
          <div class="mini-track"><div class="mini-fill-a" style="width:${va}%"></div></div>
          <div class="mini-track"><div class="mini-fill-b" style="width:${vb}%"></div></div>
        </div>
      </div>
    `;
  }).join("");
}

// --- Tab 2: Expanded Ashtakoot & Papa Samya ---

function renderAshtakootAndPapaTab(r) {
  const ak = r.ashtakoot;
  document.getElementById("ak-eval-mode-note").textContent = `${ak.evaluation_mode} • ${ak.verdict_summary}`;
  document.getElementById("ak-raw-badge").textContent = `Raw: ${ak.raw_total.toFixed(1)} / 36 (${ak.raw_percentage}%)`;
  document.getElementById("ak-eff-badge").textContent = `Effective: ${ak.effective_total.toFixed(1)} / 36 (${ak.effective_percentage}%)`;
  document.getElementById("th-ak-a").textContent = r.partner_a_summary.label;
  document.getElementById("th-ak-b").textContent = r.partner_b_summary.label;

  document.getElementById("ashtakoot-tbody").innerHTML = ak.kootas.map((k) => {
    const cls = qualityTagClass(k.status);
    const statusText = k.is_cancelled ? "Cancelled Dosha" : k.status;
    const ruleLine = k.cancellation_rule ? `<div class="muted-mono" style="margin-top:3px;">${escapeHtml(k.cancellation_rule)}</div>` : "";
    return `
      <tr>
        <td>
          <strong>${escapeHtml(k.name)}</strong> <span class="muted-mono">(${escapeHtml(k.sanskrit_name)})</span>
          <span class="koota-domain-sub">${escapeHtml(k.domain)}</span>
        </td>
        <td>${escapeHtml(k.partner_a_trait)}</td>
        <td>${escapeHtml(k.partner_b_trait)}</td>
        <td class="muted-mono">${k.raw_points.toFixed(1)} / ${k.max_points.toFixed(0)}</td>
        <td class="muted-mono"><strong>${k.effective_points.toFixed(1)}</strong> / ${k.max_points.toFixed(0)}</td>
        <td><span class="${cls}">${escapeHtml(statusText)}</span>${ruleLine}</td>
        <td>${escapeHtml(k.interpretation)}</td>
      </tr>
    `;
  }).join("");

  const bhNote = document.getElementById("ak-bhakoot-footnote");
  if (bhNote) {
    bhNote.textContent = ak.bhakoot_convention_note || "";
  }

  // D7 Saptamsha & 5th-House Progeny / Vitality Cross-Check
  const d7Box = document.getElementById("d7-vitality-box");
  if (d7Box && ak.d7_vitality) {
    const d7 = ak.d7_vitality;
    const renderD7Mini = (p) => `
      <div class="d7-partner-mini">
        <div class="si-card-head">
          <strong>${escapeHtml(p.partner_label)}</strong>
          <span class="${qualityTagClass(p.vitality_score >= 70 ? "Good" : (p.vitality_score >= 55 ? "Moderate" : "Low"))}">${p.vitality_score.toFixed(0)}%</span>
        </div>
        <div class="muted-mono">D1 5th: ${escapeHtml(p.fifth_sign)} (Lord ${escapeHtml(p.fifth_lord)} H${p.fifth_lord_house}, ${escapeHtml(p.fifth_lord_dignity)})</div>
        <div class="muted-mono" style="margin-top:3px;">D7 Lagna: ${escapeHtml(p.d7_lagna_sign)} • D7 5L: ${escapeHtml(p.d7_fifth_lord)} (${escapeHtml(p.d7_fifth_lord_dignity)})</div>
        <div class="muted-mono" style="margin-top:3px;">Jupiter (Putrakaraka): ${escapeHtml(p.jupiter_status)}</div>
      </div>
    `;
    d7Box.innerHTML = `
      <div class="si-card-head">
        <h3 class="sub-section-title" style="margin:0;">D7 Saptamsha &amp; 5th-House Vitality Cross-Check (Nadi Context)</h3>
        <span class="${qualityTagClass(d7.status)}">${escapeHtml(d7.status)} (${d7.combined_score.toFixed(0)}%)</span>
      </div>
      <div class="d7-cards-row">
        ${renderD7Mini(d7.partner_a)}
        ${renderD7Mini(d7.partner_b)}
      </div>
      <p class="d7-nadi-note">${escapeHtml(d7.nadi_context_note)}</p>
    `;
  }

  document.getElementById("south-indian-grid").innerHTML = ak.south_indian_checks.map((c) => `
    <div class="si-card">
      <div class="si-card-head">
        <strong>${escapeHtml(c.name)}</strong>
        <span class="${qualityTagClass(c.severity)}">${escapeHtml(c.severity)}</span>
      </div>
      <div class="si-card-vals">${escapeHtml(c.partner_a_value)} ↔ ${escapeHtml(c.partner_b_value)}</div>
      <p style="font-size:0.8rem;color:var(--text-secondary);">${escapeHtml(c.detail)}</p>
    </div>
  `).join("");

  // Papa Samya
  const ps = r.papa_samya;
  document.getElementById("papa-verdict-line").textContent = ps.verdict_summary;
  document.getElementById("papa-status-badge").textContent = `${ps.balance_status} (${ps.papa_samya_score.toFixed(0)}%)`;

  const renderPapaBox = (p) => {
    const contribs = p.contributions || [];
    const breakdownHtml = contribs.length
      ? `
        <details class="papa-breakdown-details">
          <summary>View ${contribs.length} malefic placement(s) ▾</summary>
          <div class="papa-breakdown-list">
            ${contribs.map((c) => `
              <div class="papa-contrib-row">
                <span><strong>${escapeHtml(c.planet)}</strong> H${c.house_from_ref} from ${escapeHtml(c.reference)}${c.is_mitigated && c.mitigation_reason ? ` <span class="papa-contrib-mit">(${escapeHtml(c.mitigation_reason)})</span>` : ""}</span>
                <strong class="muted-mono">${c.effective_weight.toFixed(2)}</strong>
              </div>
            `).join("")}
          </div>
        </details>
      `
      : "";
    return `
      <h3 class="sub-section-title">${escapeHtml(p.partner_label)}</h3>
      <div class="papa-row-stat"><span>From Lagna (×1.0)</span><strong>${p.from_lagna_score.toFixed(2)}</strong></div>
      <div class="papa-row-stat"><span>From Moon (×0.5)</span><strong>${p.from_moon_score.toFixed(2)}</strong></div>
      <div class="papa-row-stat"><span>From Venus (×0.25)</span><strong>${p.from_venus_score.toFixed(2)}</strong></div>
      <div class="papa-row-stat"><span>Effective Papa Total</span><strong style="color:var(--accent-primary);">${p.effective_papa_total.toFixed(2)}</strong></div>
      <div class="papa-row-stat">
        <span>Kuja / Manglik</span>
        <span class="${qualityTagClass(p.kuja_intensity === "None" || p.kuja_intensity === "Cancelled" ? "Good" : "Friction")}">${escapeHtml(p.kuja_intensity)}</span>
      </div>
      <div class="muted-mono" style="margin-top:0.45rem;">
        Mars Houses: Lagna H${p.kuja_houses.Lagna} • Moon H${p.kuja_houses.Moon} • Venus H${p.kuja_houses.Venus}
      </div>
      ${p.kuja_cancellation_reasons.length ? `<p style="font-size:0.76rem;color:var(--compat-good-text);margin-top:0.35rem;">✓ ${escapeHtml(p.kuja_cancellation_reasons.join("; "))}</p>` : ""}
      ${breakdownHtml}
    `;
  };

  document.getElementById("papa-card-a").innerHTML = renderPapaBox(ps.papa_a);
  document.getElementById("papa-card-b").innerHTML = renderPapaBox(ps.papa_b);
  document.getElementById("papa-balance-mid").innerHTML = `
    <span class="verdict-eyebrow">Symmetry Delta</span>
    <strong style="font-family:var(--font-mono);font-size:1.65rem;color:var(--accent-primary);">Δ ${ps.papa_difference.toFixed(2)}</strong>
    <span class="${qualityTagClass(ps.balance_status)}">${escapeHtml(ps.balance_status)}</span>
    <small style="font-size:0.76rem;color:var(--text-muted);margin-top:0.25rem;">
      ${ps.mutual_manglik_neutralized ? "Mutual Manglik Neutralized ✓" : `Balance Ratio: ${(ps.balance_ratio * 100).toFixed(0)}%`}
    </small>
  `;
}

// --- Tab 3: Parashari D1/D9 & Cross-Ashtakavarga ---

function renderParashariTab(r) {
  const pr = r.parashari;
  const la = r.partner_a_summary.label;
  const lb = r.partner_b_summary.label;

  document.getElementById("p-lagna-axis").textContent = `${pr.lagna_axis} (${pr.lagna_harmony_score.toFixed(0)}%)`;
  document.getElementById("p-lagna-lords").textContent = `Lords: ${pr.lagna_lord_a} ↔ ${pr.lagna_lord_b} (${pr.lagna_lord_maitri_ab} / ${pr.lagna_lord_maitri_ba})`;
  document.getElementById("p-d9-score").textContent = `${pr.d9_lock_score.toFixed(1)}%`;
  document.getElementById("p-d9-axis").textContent = `D9 Lagna Axis: ${pr.d9_lagna_axis}`;
  document.getElementById("p-cross-av-score").textContent = `${pr.cross_ashtakavarga.mutual_score.toFixed(1)}%`;
  document.getElementById("p-cross-av-sym").textContent = `A→B ${pr.cross_ashtakavarga.a_nourishes_b_score.toFixed(0)}% • B→A ${pr.cross_ashtakavarga.b_nourishes_a_score.toFixed(0)}%`;

  document.getElementById("d9-cross-tbody").innerHTML = pr.d9_cross_overlays.map((o) => `
    <tr>
      <td class="muted-mono">${o.source_partner === "A" ? `${escapeHtml(la)} → ${escapeHtml(lb)}` : `${escapeHtml(lb)} → ${escapeHtml(la)}`}</td>
      <td><strong>${escapeHtml(o.source_point)}</strong></td>
      <td>${escapeHtml(o.source_d1_sign)}</td>
      <td class="muted-mono"><strong>D9 House ${o.target_d9_house}</strong></td>
      <td><span class="${qualityTagClass(o.quality)}">${escapeHtml(o.quality)}</span></td>
      <td>${escapeHtml(o.interpretation)}</td>
    </tr>
  `).join("");

  // D9-to-D9 Planetary Interlocks
  const d9Grid = document.getElementById("d9-to-d9-grid");
  if (d9Grid) {
    const links9 = pr.d9_to_d9_links || [];
    if (!links9.length) {
      d9Grid.innerHTML = `<p class="muted-mono">No major 1/1, 1/7, 5/9, or 6/8 D9-to-D9 planetary interlocks detected.</p>`;
    } else {
      d9Grid.innerHTML = links9.map((lk) => `
        <div class="d9-link-card">
          <div class="si-card-head">
            <strong style="font-size:0.82rem;">${escapeHtml(lk.planet_a)} ↔ ${escapeHtml(lk.planet_b)}</strong>
            <span class="${qualityTagClass(lk.quality)}">${escapeHtml(lk.quality)}</span>
          </div>
          <div class="muted-mono" style="margin:3px 0;">${escapeHtml(lk.axis)} • ${escapeHtml(lk.sign_a)} / ${escapeHtml(lk.sign_b)}</div>
          <p style="font-size:0.77rem;color:var(--text-secondary);">${escapeHtml(lk.detail)}</p>
        </div>
      `).join("");
    }
  }

  // D1 -> D1 Relational House Overlays (Bundle B)
  const d1OvBody = document.getElementById("d1-overlays-tbody");
  if (d1OvBody) {
    const ovs = pr.d1_house_overlays || [];
    if (!ovs.length) {
      d1OvBody.innerHTML = `<tr><td colspan="6" style="text-align:center;color:var(--text-muted);padding:1rem;">No standout D1 relational house overlays detected.</td></tr>`;
    } else {
      d1OvBody.innerHTML = ovs.map((o) => `
        <tr>
          <td class="muted-mono">${o.source_partner === "A" ? `${escapeHtml(la)} → ${escapeHtml(lb)}` : `${escapeHtml(lb)} → ${escapeHtml(la)}`}</td>
          <td><strong>${escapeHtml(o.planet)}</strong></td>
          <td>${escapeHtml(o.source_sign)}</td>
          <td class="muted-mono"><strong>D1 House ${o.target_house}</strong></td>
          <td><span class="${qualityTagClass(o.quality)}">${escapeHtml(o.quality)}</span></td>
          <td>${escapeHtml(o.interpretation)}</td>
        </tr>
      `).join("");
    }
  }

  document.getElementById("cross-av-note-line").textContent = pr.cross_ashtakavarga.symmetry_note;
  document.getElementById("cav-head-ab").textContent = `${la} Anchors in ${lb}'s Ashtakavarga (${pr.cross_ashtakavarga.a_nourishes_b_score.toFixed(0)}%)`;
  document.getElementById("cav-head-ba").textContent = `${lb} Anchors in ${la}'s Ashtakavarga (${pr.cross_ashtakavarga.b_nourishes_a_score.toFixed(0)}%)`;

  const renderCavRows = (rows) => rows.map((e) => `
    <tr>
      <td><strong>${escapeHtml(e.planet)}</strong></td>
      <td>${escapeHtml(e.sign_name)}</td>
      <td class="muted-mono">H${e.target_house}</td>
      <td class="muted-mono"><strong>${e.target_sav_bindus}</strong></td>
      <td class="muted-mono">${e.target_bav_bindus !== null && e.target_bav_bindus !== undefined ? `${e.target_bav_bindus}/8` : "—"}</td>
      <td><span class="${qualityTagClass(e.quality)}">${escapeHtml(e.quality)}</span></td>
    </tr>
  `).join("");

  document.getElementById("cross-av-ab-tbody").innerHTML = renderCavRows(pr.cross_ashtakavarga.a_into_b);
  document.getElementById("cross-av-ba-tbody").innerHTML = renderCavRows(pr.cross_ashtakavarga.b_into_a);

  document.getElementById("th-asp-a").textContent = la;
  document.getElementById("th-asp-b").textContent = lb;
  renderCrossAspectsTable(r);
}

function renderCrossAspectsTable(r) {
  const f = compatState.aspect_filter;
  const srcList = r.parashari.cross_aspects || [];
  const labelMap = {
    all: "All",
    Chemistry: "Chemistry",
    Emotional: "Emotional",
    Communication: "Communication",
    "Growth & Dharma": "Dharma",
    Stability: "Stability",
    Karmic: "Karmic Nodes",
    special: "Special Drishti",
  };
  document.querySelectorAll("[data-asp-filter]").forEach((btn) => {
    const key = btn.dataset.aspFilter;
    const cnt = key === "all"
      ? srcList.length
      : (key === "special"
        ? srcList.filter((a) => a.is_special_drishti).length
        : srcList.filter((a) => a.domain === key).length);
    btn.textContent = `${labelMap[key] || key} (${cnt})`;
    btn.classList.toggle("is-empty", key !== "all" && cnt === 0);
  });

  const allRows = srcList.filter((a) => (
    f === "all" ? true : (f === "special" ? a.is_special_drishti : a.domain === f)
  ));
  const tbody = document.getElementById("cross-aspects-tbody");
  const toggleWrap = document.getElementById("aspects-toggle-wrap");
  const toggleBtn = document.getElementById("btn-toggle-all-aspects");

  if (!allRows.length) {
    tbody.innerHTML = `<tr><td colspan="7" style="text-align:center;color:var(--text-muted);padding:1.25rem;">No cross-chart aspects found for this filter.</td></tr>`;
    if (toggleWrap) toggleWrap.hidden = true;
    return;
  }

  const limit = 8;
  const rows = compatState.show_all_aspects ? allRows : allRows.slice(0, limit);

  tbody.innerHTML = rows.map((a) => {
    const dirArrow = a.is_special_drishti && a.caster_partner
      ? (a.caster_partner === "B" ? " ←" : " →")
      : "";
    const spBadge = a.is_special_drishti ? `<span class="special-drishti-tag">Special Drishti${dirArrow}</span>` : "";
    return `
      <tr>
        <td><strong>${escapeHtml(a.planet_a)}</strong></td>
        <td class="muted-mono">${escapeHtml(a.aspect_type)}${spBadge}</td>
        <td><strong>${escapeHtml(a.planet_b)}</strong></td>
        <td class="muted-mono">${a.orb_degrees.toFixed(1)}°</td>
        <td><span class="badge-muted">${escapeHtml(a.domain)}</span></td>
        <td><span class="${qualityTagClass(a.polarity)}">${escapeHtml(a.polarity)}</span></td>
        <td>${escapeHtml(a.interpretation)}</td>
      </tr>
    `;
  }).join("");

  if (toggleWrap && toggleBtn) {
    if (allRows.length > limit) {
      toggleWrap.hidden = false;
      toggleBtn.textContent = compatState.show_all_aspects
        ? `Show top ${limit} ↑`
        : `Show all ${allRows.length} contacts ↓`;
    } else {
      toggleWrap.hidden = true;
    }
  }
}

// --- Tab 4: Jaimini & KP ---

function renderJaiminiAndKpTab(r) {
  const jm = r.jaimini;
  const kp = r.kp;
  const la = r.partner_a_summary.label;
  const lb = r.partner_b_summary.label;

  document.getElementById("jaimini-scheme-note").textContent = jm.scheme_note;
  document.getElementById("jaimini-overall-badge").textContent = `Jaimini Score: ${jm.overall_jaimini_score.toFixed(1)}%`;

  document.getElementById("jaimini-anchors-box").innerHTML = `
    <div class="jaimini-anchor-box">
      <h3 class="sub-section-title">${escapeHtml(la)}</h3>
      <div class="papa-row-stat"><span>Atmakaraka (AK)</span><strong>${escapeHtml(jm.ak_a)}</strong></div>
      <div class="papa-row-stat"><span>Darakaraka (DK)</span><strong>${escapeHtml(jm.dk_a)}</strong></div>
      <div class="papa-row-stat"><span>Upapada Lagna (UL)</span><strong>${escapeHtml(jm.ul_a_sign)}</strong></div>
      ${jm.ul_lord_audit_a ? `<div class="muted-mono" style="margin:0.2rem 0 0.3rem;">${escapeHtml(jm.ul_lord_audit_a)}</div>` : ""}
      <div class="papa-row-stat"><span>Arudha Lagna (AL) / A7</span><strong>${escapeHtml(jm.al_a_sign)} / ${escapeHtml(jm.a7_a_sign)}</strong></div>
    </div>
    <div class="jaimini-anchor-box">
      <h3 class="sub-section-title">${escapeHtml(lb)}</h3>
      <div class="papa-row-stat"><span>Atmakaraka (AK)</span><strong>${escapeHtml(jm.ak_b)}</strong></div>
      <div class="papa-row-stat"><span>Darakaraka (DK)</span><strong>${escapeHtml(jm.dk_b)}</strong></div>
      <div class="papa-row-stat"><span>Upapada Lagna (UL)</span><strong>${escapeHtml(jm.ul_b_sign)}</strong></div>
      ${jm.ul_lord_audit_b ? `<div class="muted-mono" style="margin:0.2rem 0 0.3rem;">${escapeHtml(jm.ul_lord_audit_b)}</div>` : ""}
      <div class="papa-row-stat"><span>Arudha Lagna (AL) / A7</span><strong>${escapeHtml(jm.al_b_sign)} / ${escapeHtml(jm.a7_b_sign)}</strong></div>
    </div>
  `;

  const sensBox = document.getElementById("jaimini-sensitivity-box");
  if (sensBox) {
    const notes = jm.karaka_sensitivity_notes || [];
    if (notes.length) {
      sensBox.hidden = false;
      sensBox.innerHTML = `<strong>Birth-Time Karaka Sensitivity:</strong> ${notes.map((n) => escapeHtml(n)).join(" • ")}`;
    } else {
      sensBox.hidden = true;
      sensBox.innerHTML = "";
    }
  }

  document.getElementById("jaimini-links-grid").innerHTML = jm.links.map((lk) => `
    <div class="jaimini-link-card">
      <div class="si-card-head">
        <span class="badge-muted">${escapeHtml(lk.category)}</span>
        <span class="${qualityTagClass(lk.quality)}">${escapeHtml(lk.quality)} (${lk.points.toFixed(0)}%)</span>
      </div>
      <h4 style="font-family:var(--font-heading);font-size:0.9rem;margin:0.45rem 0 0.3rem;">${escapeHtml(lk.title)}</h4>
      <p style="font-size:0.8rem;color:var(--text-secondary);">${escapeHtml(lk.detail)}</p>
    </div>
  `).join("");

  // KP
  document.getElementById("kp-overall-badge").textContent = `KP Score: ${kp.overall_kp_score.toFixed(1)}%`;
  const renderKpPromise = (pr) => `
    <div class="kp-promise-box">
      <div class="si-card-head">
        <strong>${escapeHtml(pr.partner_label)} — KP 7th Cusp Promise</strong>
        <span class="${qualityTagClass(pr.promise_grade)}">${escapeHtml(pr.promise_grade)} (${pr.promise_score.toFixed(0)}%)</span>
      </div>
      <div class="papa-row-stat"><span>7th Cusp Sub-Lord (CSL)</span><strong>${escapeHtml(pr.csl_7th)}${pr.csl_7th_is_untenanted ? " (Untenanted)" : ""}</strong></div>
      <div class="papa-row-stat"><span>7th CSL Star-Lord / Sub-Lord</span><strong>${escapeHtml(pr.csl_7th_star_lord)} / ${escapeHtml(pr.csl_7th_sub_lord)}</strong></div>
      <div class="papa-row-stat"><span>Primary Houses (A/B)</span><strong class="muted-mono">${pr.csl_7th_primary_houses.join(", ") || "—"}</strong></div>
      <div class="papa-row-stat"><span>5th / 11th CSLs</span><strong>${escapeHtml(pr.csl_5th)} / ${escapeHtml(pr.csl_11th)}</strong></div>
      <p style="font-size:0.8rem;color:var(--text-secondary);margin-top:0.5rem;">${escapeHtml(pr.interpretation)}</p>
    </div>
  `;
  document.getElementById("kp-promises-grid").innerHTML = renderKpPromise(kp.promise_a) + renderKpPromise(kp.promise_b);

  document.getElementById("kp-stellar-tbody").innerHTML = kp.stellar_links.map((s) => `
    <tr>
      <td class="muted-mono">${s.source_partner === "A" ? `${escapeHtml(la)} → ${escapeHtml(lb)}` : `${escapeHtml(lb)} → ${escapeHtml(la)}`}</td>
      <td><strong>${escapeHtml(s.anchor_point)}</strong></td>
      <td class="muted-mono">${escapeHtml(s.star_lord)} → [${s.target_signified_houses_star.join(",") || "-"}]</td>
      <td class="muted-mono">${escapeHtml(s.sub_lord)} → [${s.target_signified_houses_sub.join(",") || "-"}]</td>
      <td><span class="${qualityTagClass(s.quality)}">${escapeHtml(s.quality)}</span></td>
      <td>${escapeHtml(s.detail)}</td>
    </tr>
  `).join("");
}

// --- Tab 5: 15-Year Timeline & Dasha Sync ---

function renderTimelineTab(r) {
  const tm = r.temporal;
  const la = r.partner_a_summary.label;
  const lb = r.partner_b_summary.label;

  document.getElementById("timeline-outlook-line").textContent = tm.near_term_outlook;
  document.getElementById("timeline-score-badge").textContent = `Temporal Sync: ${tm.temporal_sync_score.toFixed(1)}%`;

  document.getElementById("td-lbl-a").textContent = `${la} Active Dasha`;
  document.getElementById("td-cur-a").textContent = tm.current_dasha_a;
  document.getElementById("td-chara-a").textContent = `Jaimini Chara MD: ${tm.current_chara_a}`;

  document.getElementById("td-lbl-b").textContent = `${lb} Active Dasha`;
  document.getElementById("td-cur-b").textContent = tm.current_dasha_b;
  document.getElementById("td-chara-b").textContent = `Jaimini Chara MD: ${tm.current_chara_b}`;

  document.getElementById("td-counts-summary").textContent =
    `${tm.golden_windows_count} Golden • ${tm.anchor_windows_count} Anchor • ${tm.dasha_sandhi_count} Sandhi • ${tm.stress_convergence_count} Stress`;
  document.getElementById("td-window-range").textContent = `${tm.window_start} → ${tm.window_end}`;

  document.getElementById("ribbon-tag-a").textContent = la;
  document.getElementById("ribbon-tag-b").textContent = lb;

  const renderTrack = (segs) => segs.map((s) => {
    const shortLbl = s.width_pct >= 6.5 ? `${s.lord.slice(0, 2)}-${s.sub_lord.slice(0, 2)}` : (s.width_pct >= 3.2 ? s.lord.slice(0, 2) : "");
    const title = `${s.lord} → ${s.sub_lord} (${s.start_date} to ${s.end_date}) | Tone: ${s.tone} | Chara: ${s.chara_md}${s.sade_sati_active ? " | Sade Sati / Ashtama Shani" : ""}`;
    return `<div class="ribbon-seg tone-${escapeHtml(s.tone)}" style="left:${s.start_pct}%;width:${s.width_pct}%;" title="${escapeHtml(title)}">${escapeHtml(shortLbl)}</div>`;
  }).join("");

  document.getElementById("ribbon-track-a").innerHTML = renderTrack(tm.ribbon_a);
  document.getElementById("ribbon-track-b").innerHTML = renderTrack(tm.ribbon_b);

  const startYear = parseInt(tm.window_start.slice(0, 4), 10);
  const ticks = [0, 3, 6, 9, 12, 15].map((off) => `<span>${startYear + off}</span>`).join("");
  document.getElementById("ribbon-year-axis").innerHTML = ticks;

  // Explicit Sade Sati & Ashtama Shani Phase Cards
  const spGrid = document.getElementById("saturn-phases-grid");
  if (spGrid && tm.saturn_phase_a && tm.saturn_phase_b) {
    const renderSpCard = (sp) => {
      const badgeCls = sp.current_status === "Clear" ? "tag-good" : (sp.current_status.includes("Peak") || sp.current_status.includes("Ashtama") ? "tag-bad" : "tag-warn");
      const winsHtml = sp.upcoming_windows.length
        ? sp.upcoming_windows.map((w) => {
          const shortPh = w.phase.replace("Sade Sati — ", "");
          return `<span class="saturn-win-pill ${w.is_active_now ? "is-active" : ""}">${w.is_active_now ? "● NOW • " : ""}${escapeHtml(shortPh)}: ${escapeHtml(w.start_date.slice(0, 7))} → ${escapeHtml(w.end_date.slice(0, 7))} (${w.months}m)</span>`;
        }).join("")
        : `<span class="muted-mono">No Sade Sati, Kantak Shani, or Ashtama Shani phase within this 15-year window.</span>`;
      return `
        <div class="saturn-phase-card">
          <div class="si-card-head">
            <strong>${escapeHtml(sp.partner_label)}</strong>
            <span class="${badgeCls}">${escapeHtml(sp.current_status)}</span>
          </div>
          <div class="muted-mono">Natal Moon: ${escapeHtml(sp.moon_sign)} • Current Saturn: ${escapeHtml(sp.current_saturn_sign)} (H${sp.current_house_from_moon} from Moon)</div>
          <div class="saturn-window-pills">${winsHtml}</div>
        </div>
      `;
    };
    spGrid.innerHTML = renderSpCard(tm.saturn_phase_a) + renderSpCard(tm.saturn_phase_b);
  }

  renderTimelineEvents(r);
}

function renderTimelineEvents(r) {
  const f = compatState.event_filter;
  const allEvs = r.temporal.events || [];
  const evLabelMap = {
    all: "All Events",
    "Golden Union Window": "Golden Windows",
    "Anchor Window": "Anchor Windows",
    "Dasha-Sandhi Alert": "Dasha-Sandhi",
    "Stress Convergence": "Stress Convergence",
    "Background Supportive Period": "Backdrop",
  };
  document.querySelectorAll("[data-ev-filter]").forEach((btn) => {
    const key = btn.dataset.evFilter;
    const cnt = key === "all" ? allEvs.length : allEvs.filter((e) => e.event_type === key).length;
    btn.textContent = `${evLabelMap[key] || key} (${cnt})`;
    btn.classList.toggle("is-empty", key !== "all" && cnt === 0);
  });

  const evs = allEvs.filter((e) => f === "all" || e.event_type === f);
  const host = document.getElementById("timeline-events-grid");
  if (!evs.length) {
    host.innerHTML = `<p style="color:var(--text-muted);font-size:0.85rem;">No events in this category across the 15-year horizon.</p>`;
    return;
  }

  const clsMap = {
    "Golden Union Window": "ev-golden",
    "Anchor Window": "ev-anchor",
    "Dasha-Sandhi Alert": "ev-sandhi",
    "Stress Convergence": "ev-stress",
    "Background Supportive Period": "ev-bg",
  };

  host.innerHTML = evs.map((e) => `
    <div class="timeline-ev-card ${clsMap[e.event_type] || ""}">
      <div class="si-card-head">
        <span class="${qualityTagClass(e.event_type === "Golden Union Window" ? "Good" : (e.event_type === "Dasha-Sandhi Alert" ? "Karmic" : (e.event_type === "Stress Convergence" ? "Friction" : "Moderate")))}">${escapeHtml(e.event_type)}</span>
        <span class="muted-mono">${escapeHtml(e.start_date)} → ${escapeHtml(e.end_date)}</span>
      </div>
      <h4 style="font-family:var(--font-heading);font-size:0.9rem;">${escapeHtml(e.title)}</h4>
      <p style="font-size:0.8rem;color:var(--text-secondary);">${escapeHtml(e.detail)}</p>
      <p style="font-size:0.78rem;color:var(--text-primary);padding-top:0.35rem;border-top:1px dashed var(--border-subtle);"><strong>Guidance:</strong> ${escapeHtml(e.guidance)}</p>
    </div>
  `).join("");
}

// --- Tab 6: Dynamics & Individual Baselines ---

function renderDynamicsTab(r) {
  // Couple Playbook Grid (Tab 6 Upgrade)
  const pbGrid = document.getElementById("couple-playbook-grid");
  if (pbGrid && r.dynamics.playbook) {
    const pb = r.dynamics.playbook;
    pbGrid.innerHTML = `
      <div class="playbook-card">
        <h4>💬 Communication Protocol</h4>
        <p>${escapeHtml(pb.communication_protocol)}</p>
      </div>
      <div class="playbook-card">
        <h4>🌿 Conflict Cool-Down Ritual</h4>
        <p>${escapeHtml(pb.conflict_cooldown_ritual)}</p>
      </div>
      <div class="playbook-card">
        <h4>◎ Shared Lifestyle Rhythm</h4>
        <p>${escapeHtml(pb.shared_rhythm_guidance)}</p>
      </div>
      <div class="playbook-card">
        <h4>◈ Home &amp; Financial Dynamic</h4>
        <p>${escapeHtml(pb.financial_and_home_dynamic)}</p>
      </div>
    `;
  }

  const renderCard = (c, isWatch = false) => `
    <div class="dyn-card">
      <div class="dyn-card-top">
        <h4>${escapeHtml(c.title)}</h4>
        <span class="${isWatch ? "tag-warn" : "tag-good"}">${escapeHtml(c.tag)}</span>
      </div>
      <div class="dyn-basis">${escapeHtml(c.astrological_basis)}</div>
      <p style="font-size:0.83rem;color:var(--text-secondary);">${escapeHtml(c.insight)}</p>
      ${c.actionable_guidance ? `<div class="dyn-guidance"><strong>Practical Guidance:</strong> ${escapeHtml(c.actionable_guidance)}</div>` : ""}
    </div>
  `;

  document.getElementById("dynamics-strengths-cards").innerHTML = r.dynamics.strengths.map((c) => renderCard(c, false)).join("");
  document.getElementById("dynamics-watch-cards").innerHTML = r.dynamics.watch_points.map((c) => renderCard(c, true)).join("");

  const k = r.dynamics.karmic_signature;
  document.getElementById("dynamics-karmic-card").innerHTML = `
    <div class="card-header">
      <span class="card-title">✧ ${escapeHtml(k.title)}</span>
      <span class="tag-karmic">${escapeHtml(k.tag)}</span>
    </div>
    <div class="dyn-basis">${escapeHtml(k.astrological_basis)}</div>
    <p style="font-size:0.86rem;color:var(--text-primary);margin-bottom:0.5rem;">${escapeHtml(k.insight)}</p>
    ${k.actionable_guidance ? `<p style="font-size:0.82rem;color:var(--text-secondary);"><strong>Soul Alignment Practice:</strong> ${escapeHtml(k.actionable_guidance)}</p>` : ""}
  `;

  const renderBaseline = (b) => {
    const renderCondChips = (label, list) => {
      if (!list || !list.length) return "";
      const chips = list.map((c) => {
        const low = String(c).toLowerCase();
        const cls = (low.includes("combust") || low.includes("debil") || low.includes("afflicted") || low.includes("adhi shatru"))
          ? "is-bad"
          : ((low.includes("retro") || low.includes("shatru")) ? "is-warn" : "");
        return `<span class="cond-chip ${cls}">${escapeHtml(c)}</span>`;
      }).join("");
      return `<div class="baseline-cond-row"><span class="baseline-cond-label">${label}</span>${chips}</div>`;
    };
    const condHtml = (
      (b.seventh_lord_conditions && b.seventh_lord_conditions.length) ||
      (b.venus_conditions && b.venus_conditions.length) ||
      (b.jupiter_conditions && b.jupiter_conditions.length)
    )
      ? `<div class="baseline-cond-group">
          ${renderCondChips("7th Lord", b.seventh_lord_conditions)}
          ${renderCondChips("Venus", b.venus_conditions)}
          ${renderCondChips("Jupiter", b.jupiter_conditions)}
        </div>`
      : "";
    return `
      <div class="si-card-head" style="margin-bottom:0.6rem;">
        <h3 class="sub-section-title" style="margin:0;">${escapeHtml(b.partner_label)} (${escapeHtml(b.gender)})</h3>
        <span class="status-pill-lg">Promise ${b.promise_score.toFixed(0)}%</span>
      </div>
      <div class="papa-row-stat"><span>Lagna / Moon</span><strong>${escapeHtml(b.lagna_sign)} / ${escapeHtml(b.moon_sign)} (${escapeHtml(b.moon_nakshatra)} P${b.moon_pada})</strong></div>
      <div class="papa-row-stat"><span>D1 7th House &amp; Lord</span><strong>${escapeHtml(b.seventh_sign)} • ${escapeHtml(b.seventh_lord)} in H${b.seventh_lord_house} (${escapeHtml(b.seventh_lord_dignity)}, ${b.seventh_lord_bala.toFixed(0)}%)</strong></div>
      <div class="papa-row-stat"><span>D9 Navamsha</span><strong>Lagna ${escapeHtml(b.d9_lagna_sign)} • D1 7L in D9 H${b.d1_seventh_lord_in_d9_house} (${escapeHtml(b.d1_seventh_lord_in_d9_dignity)})</strong></div>
      <div class="papa-row-stat"><span>Venus / Jupiter</span><strong>Ve H${b.venus_house} (${escapeHtml(b.venus_dignity)}, ${b.venus_bala.toFixed(0)}%) • Ju H${b.jupiter_house} (${escapeHtml(b.jupiter_dignity)}, ${b.jupiter_bala.toFixed(0)}%)</strong></div>
      ${condHtml}
      <div class="papa-row-stat"><span>Jaimini DK / UL</span><strong>DK ${escapeHtml(b.darakaraka)} • UL ${escapeHtml(b.upapada_lagna_sign)} (H${b.upapada_lagna_house})</strong></div>
      ${b.ul_status ? `<div class="papa-row-stat"><span>UL Condition</span><strong>${escapeHtml(b.ul_status)}</strong></div>` : ""}
      <div class="papa-row-stat"><span>2nd from UL</span><strong>${escapeHtml(b.second_from_ul_status)}</strong></div>
      ${b.ul_lord_resolution_note ? `<div class="muted-mono" style="margin-top:0.3rem;">${escapeHtml(b.ul_lord_resolution_note)}</div>` : ""}
      ${b.dainya_parivartana_notes && b.dainya_parivartana_notes.length ? `<div class="muted-mono" style="margin-top:0.3rem;color:var(--compat-warn-text);">Exchange: ${escapeHtml(b.dainya_parivartana_notes.join("; "))}</div>` : ""}
      <div class="papa-row-stat"><span>KP 7th CSL</span><strong>${escapeHtml(b.kp_7th_csl)} (Star ${escapeHtml(b.kp_7th_csl_star_lord)})</strong></div>
    `;
  };

  document.getElementById("baseline-card-a").innerHTML = renderBaseline(r.papa_samya.baseline_a);
  document.getElementById("baseline-card-b").innerHTML = renderBaseline(r.papa_samya.baseline_b);
}

// =============================================================================
// Accessible Tabs + Native <dialog> Dossier Export
// =============================================================================

function selectTab(tabBtn) {
  const allTabs = Array.from(document.querySelectorAll(".compat-tab-btn"));
  allTabs.forEach((btn) => {
    const isSel = btn === tabBtn;
    btn.setAttribute("aria-selected", String(isSel));
    const panel = document.getElementById(btn.dataset.panel);
    if (panel) {
      if (isSel) {
        panel.removeAttribute("hidden");
        panel.setAttribute("tabindex", "0");
      } else {
        panel.setAttribute("hidden", "until-found");
        panel.removeAttribute("tabindex");
      }
    }
  });
  tabBtn.scrollIntoView({ block: "nearest", inline: "nearest" });
}

function renderDossierPreview() {
  if (!compatState.report) return;
  const d = compatState.report.ai_dossier;
  const box = document.getElementById("dossier-preview-code");
  if (compatState.dossier_mode === "markdown") {
    box.textContent = d.markdown_dossier;
  } else if (compatState.dossier_mode === "json") {
    box.textContent = JSON.stringify(d.structured_payload, null, 2);
  } else {
    box.textContent = d.system_prompt_recommendation;
  }
}

function downloadBlob(content, filename, mimeType) {
  const blob = new Blob([content], { type: mimeType });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

// =============================================================================
// Event Listeners & Bootstrap
// =============================================================================

document.addEventListener("DOMContentLoaded", () => {
  applyTheme(compatState.theme_mode);

  populateDateTimeSelects("pa", { year: 1995, month: 10, day: 15, hour: 14, minute: 30, second: 0 });
  populateDateTimeSelects("pb", { year: 1997, month: 4, day: 22, hour: 9, minute: 15, second: 0 });

  // Default reference date to today
  const refInput = document.getElementById("compat-ref-date");
  if (refInput) refInput.value = new Date().toISOString().slice(0, 10);

  checkStudioHandoff();

  // Geocode search buttons + auto-geocode on dirty city blur
  document.getElementById("btn-pa-geocode").addEventListener("click", () => geocodePartner("pa"));
  document.getElementById("btn-pb-geocode").addEventListener("click", () => geocodePartner("pb"));
  for (const prefix of ["pa", "pb"]) {
    const input = document.getElementById(`${prefix}-city`);
    input.addEventListener("input", () => {
      cityDirty[prefix] = true;
      updateGeoStatus(prefix, 0, 0, "", true);
    });
    input.addEventListener("blur", () => {
      if (cityDirty[prefix] && input.value.trim().length >= 2) {
        geocodePartner(prefix);
      }
    });
  }

  // Hero veto pill interactive expand/collapse for touch/mobile
  const vetoPillBtn = document.getElementById("composite-veto-pill");
  if (vetoPillBtn) {
    vetoPillBtn.addEventListener("click", () => {
      const details = document.getElementById("composite-veto-details");
      if (!details) return;
      const expanded = vetoPillBtn.getAttribute("aria-expanded") === "true";
      vetoPillBtn.setAttribute("aria-expanded", String(!expanded));
      details.hidden = expanded;
    });
  }

  // Reset form defaults
  const resetBtn = document.getElementById("btn-reset-couple");
  if (resetBtn) {
    resetBtn.addEventListener("click", () => {
      clearFormError();
      writePartnerForm("pa", {
        label: "Partner A",
        year: 1995, month: 10, day: 15, hour: 14, minute: 30, second: 0,
        city: "Jaipur, India", latitude: 26.9124, longitude: 75.7873, timezone_str: "Asia/Kolkata", gender: "male",
      });
      writePartnerForm("pb", {
        label: "Partner B",
        year: 1997, month: 4, day: 22, hour: 9, minute: 15, second: 0,
        city: "Mumbai, India", latitude: 19.0760, longitude: 72.8777, timezone_str: "Asia/Kolkata", gender: "female",
      });
      const ay = document.getElementById("compat-ayanamsha");
      if (ay) ay.value = "Lahiri";
      const nt = document.getElementById("compat-node-type");
      if (nt) nt.value = "Mean";
    });
  }

  // Hero Snapshot jump to Playbook button
  const jumpPb = document.getElementById("btn-jump-playbook");
  if (jumpPb) {
    jumpPb.addEventListener("click", () => {
      const tabBtn = document.getElementById("tab-btn-dynamics");
      if (tabBtn) {
        selectTab(tabBtn);
        tabBtn.scrollIntoView({ behavior: "smooth", block: "nearest", inline: "nearest" });
      }
    });
  }

  // Aspect Top-8 / Show All toggle
  const toggleAspBtn = document.getElementById("btn-toggle-all-aspects");
  if (toggleAspBtn) {
    toggleAspBtn.addEventListener("click", () => {
      compatState.show_all_aspects = !compatState.show_all_aspects;
      if (compatState.report) renderCrossAspectsTable(compatState.report);
    });
  }

  // Swap A <-> B (preserve unresolved dirty-city state across swap)
  document.getElementById("btn-swap-partners").addEventListener("click", () => {
    const a = readPartnerForm("pa");
    const b = readPartnerForm("pb");
    const dirtyA = cityDirty.pa;
    const dirtyB = cityDirty.pb;
    writePartnerForm("pa", b);
    writePartnerForm("pb", a);
    cityDirty.pa = dirtyB;
    cityDirty.pb = dirtyA;
    if (dirtyB) updateGeoStatus("pa", b.latitude, b.longitude, b.timezone_str, true);
    if (dirtyA) updateGeoStatus("pb", a.latitude, a.longitude, a.timezone_str, true);
  });

  // Sample couple preset
  document.getElementById("btn-load-sample-couple").addEventListener("click", () => {
    writePartnerForm("pa", {
      label: "Partner A",
      year: 1994, month: 3, day: 18, hour: 6, minute: 45, second: 0,
      city: "Delhi, India", latitude: 28.6139, longitude: 77.2090, timezone_str: "Asia/Kolkata", gender: "male",
    });
    writePartnerForm("pb", {
      label: "Partner B",
      year: 1996, month: 11, day: 9, hour: 19, minute: 20, second: 0,
      city: "Bengaluru, India", latitude: 12.9716, longitude: 77.5946, timezone_str: "Asia/Kolkata", gender: "female",
    });
    runCompatibilityCalculation(true);
  });

  // Submit form
  document.getElementById("compat-birth-form").addEventListener("submit", (e) => {
    e.preventDefault();
    runCompatibilityCalculation(true);
  });

  // Edit capsule toggle
  document.getElementById("btn-toggle-inputs").addEventListener("click", () => {
    const stage = document.getElementById("compat-input-stage");
    stage.hidden = !stage.hidden;
    if (!stage.hidden) stage.scrollIntoView({ behavior: "smooth", block: "start" });
  });

  // Header toggles (Chart Style, Sign Mode, Theme)
  document.getElementById("compat-chart-style-toggle").addEventListener("click", (e) => {
    compatState.chart_style = compatState.chart_style === "north" ? "south" : "north";
    e.currentTarget.textContent = compatState.chart_style === "north" ? "North Diamond" : "South Grid";
    if (compatState.report) runCompatibilityCalculation(false);
  });

  document.getElementById("compat-sign-mode-toggle").addEventListener("click", (e) => {
    compatState.sign_mode = compatState.sign_mode === "sanskrit" ? "english" : "sanskrit";
    e.currentTarget.textContent = compatState.sign_mode === "sanskrit" ? "Sanskrit" : "English";
    if (compatState.report) runCompatibilityCalculation(false);
  });

  document.getElementById("compat-theme-toggle").addEventListener("click", () => {
    applyTheme(compatState.theme_mode === "dark" ? "light" : "dark");
    if (compatState.report) runCompatibilityCalculation(false);
  });

  // Accessible Tabs + keyboard arrows + find-in-page beforematch sync
  const tabBtns = Array.from(document.querySelectorAll(".compat-tab-btn"));
  tabBtns.forEach((btn, idx) => {
    btn.addEventListener("click", () => selectTab(btn));
    btn.addEventListener("keydown", (e) => {
      if (e.key === "ArrowRight") {
        const next = tabBtns[(idx + 1) % tabBtns.length];
        next.focus();
        selectTab(next);
      } else if (e.key === "ArrowLeft") {
        const prev = tabBtns[(idx - 1 + tabBtns.length) % tabBtns.length];
        prev.focus();
        selectTab(prev);
      }
    });
    const panel = document.getElementById(btn.dataset.panel);
    if (panel) {
      panel.addEventListener("beforematch", () => selectTab(btn));
    }
  });

  // Dual Varga switcher (D1 / D9)
  document.querySelectorAll("[data-dual-varga]").forEach((btn) => {
    btn.addEventListener("click", () => {
      compatState.dual_varga = btn.dataset.dualVarga;
      document.querySelectorAll("[data-dual-varga]").forEach((b) => b.classList.toggle("active", b === btn));
      if (compatState.report) renderDualChartsTab(compatState.report);
    });
  });

  // Cross-inspector direction
  document.querySelectorAll("[data-inspect-dir]").forEach((btn) => {
    btn.addEventListener("click", () => {
      compatState.inspect_dir = btn.dataset.inspectDir;
      document.querySelectorAll("[data-inspect-dir]").forEach((b) => b.classList.toggle("active", b === btn));
      if (compatState.report) renderCrossInspector(compatState.report);
    });
  });

  // Aspect filters
  document.querySelectorAll("[data-asp-filter]").forEach((btn) => {
    btn.addEventListener("click", () => {
      compatState.aspect_filter = btn.dataset.aspFilter;
      compatState.show_all_aspects = false;
      document.querySelectorAll("[data-asp-filter]").forEach((b) => b.classList.toggle("active", b === btn));
      if (compatState.report) renderCrossAspectsTable(compatState.report);
    });
  });

  // Timeline event filters
  document.querySelectorAll("[data-ev-filter]").forEach((btn) => {
    btn.addEventListener("click", () => {
      compatState.event_filter = btn.dataset.evFilter;
      document.querySelectorAll("[data-ev-filter]").forEach((b) => b.classList.toggle("active", b === btn));
      if (compatState.report) renderTimelineEvents(compatState.report);
    });
  });

  // Native <dialog> Dossier Export + Safari light-dismiss fallback
  const dialog = document.getElementById("compat-dossier-dialog");
  document.getElementById("btn-compat-dossier").addEventListener("click", () => {
    renderDossierPreview();
    dialog.showModal();
  });

  dialog.addEventListener("close", () => {
    dialog.returnValue = "";
  });

  if (!("closedBy" in HTMLDialogElement.prototype)) {
    const isOutside = (e) => {
      const rect = dialog.getBoundingClientRect();
      return e.clientX < rect.left || e.clientX > rect.right || e.clientY < rect.top || e.clientY > rect.bottom;
    };
    let pressedOut = false;
    dialog.addEventListener("pointerdown", (e) => { pressedOut = isOutside(e); });
    dialog.addEventListener("pointerup", (e) => { if (pressedOut && isOutside(e)) dialog.close(); });
  }

  document.querySelectorAll("[data-dossier-mode]").forEach((btn) => {
    btn.addEventListener("click", () => {
      compatState.dossier_mode = btn.dataset.dossierMode;
      document.querySelectorAll("[data-dossier-mode]").forEach((b) => b.classList.toggle("active", b === btn));
      renderDossierPreview();
    });
  });

  document.getElementById("btn-copy-dossier").addEventListener("click", async () => {
    const text = document.getElementById("dossier-preview-code").textContent;
    const fb = document.getElementById("dossier-copy-feedback");
    try {
      await navigator.clipboard.writeText(text);
      fb.textContent = "✓ Copied to clipboard!";
      setTimeout(() => { fb.textContent = ""; }, 2200);
    } catch (_) {
      fb.textContent = "Select text to copy manually.";
    }
  });

  document.getElementById("btn-download-md").addEventListener("click", () => {
    if (!compatState.report) return;
    downloadBlob(compatState.report.ai_dossier.markdown_dossier, "trinetri_compatibility_dossier.md", "text/markdown;charset=utf-8");
  });

  document.getElementById("btn-download-json").addEventListener("click", () => {
    if (!compatState.report) return;
    downloadBlob(
      JSON.stringify(compatState.report.ai_dossier.structured_payload, null, 2),
      "trinetri_compatibility_dossier.json",
      "application/json;charset=utf-8",
    );
  });
});
