/**
 * TrinetriAI Jyotish Academy (`/learn`) — Main Lazy-Loading Controller.
 * Strictly stateless regarding Studio charts and Time Rectification Scrubber.
 * Dynamically loads curriculum chunks via `await import(...)` on demand.
 */

import { createAtlasController } from "./atlas.js";
import { renderAstroChartSvg } from "./chart_renderer.js";
import {
  formatPlanetDual,
  formatSignName,
  loadLearnConstants,
} from "./data_core.js";
import { GLOSSARY_TERMS, initGlossaryPopover } from "./glossary.js";
import { mountLab } from "./labs.js";
import {
  SYLLABUS_MODULES,
  TOTAL_LESSONS,
  TOTAL_MODULES,
  findLessonMeta,
  flattenLessons,
  getLiveLessonIds,
} from "./syllabus_index.js";

const PREFS_KEY = "trinetri_learn_prefs_v1";
const PROGRESS_KEY = "trinetri_learn_progress_v1";
const THEME_KEY = "trinetri_theme";

const savedPrefs = (() => {
  try {
    if (typeof localStorage === "undefined") return {};
    return JSON.parse(localStorage.getItem(PREFS_KEY) || "{}");
  } catch {
    return {};
  }
})();

const savedProgress = (() => {
  try {
    if (typeof localStorage === "undefined") return new Set();
    const arr = JSON.parse(localStorage.getItem(PROGRESS_KEY) || "[]");
    return new Set(Array.isArray(arr) ? arr : []);
  } catch {
    return new Set();
  }
})();

const drillAnswers = new Map();

const state = {
  mode: "course",
  activeLessonId: "m1-c1",
  chartStyle: savedPrefs.chartStyle === "south" ? "south" : "north",
  signMode: savedPrefs.signMode === "english" ? "english" : "sanskrit",
  themeMode: typeof localStorage !== "undefined" && localStorage.getItem(THEME_KEY) === "dark" ? "dark" : "light",
  searchQuery: "",
  constants: null,
  loadedChunks: new Map(),
  activeLessonData: null,
};

function esc(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function savePrefs() {
  localStorage.setItem(
    PREFS_KEY,
    JSON.stringify({ chartStyle: state.chartStyle, signMode: state.signMode })
  );
}

function saveProgress() {
  localStorage.setItem(PROGRESS_KEY, JSON.stringify([...savedProgress]));
}

function applyThemeAndToggles() {
  document.documentElement.setAttribute("data-theme", state.themeMode);
  const styleBtn = document.getElementById("learn-chart-style-toggle");
  const signBtn = document.getElementById("learn-sign-mode-toggle");
  const themeBtn = document.getElementById("learn-theme-toggle");

  if (styleBtn) styleBtn.textContent = state.chartStyle === "north" ? "North Diamond" : "South Grid";
  if (signBtn) signBtn.textContent = state.signMode === "sanskrit" ? "Sanskrit" : "English";
  if (themeBtn) themeBtn.textContent = state.themeMode === "dark" ? "☀️" : "🌙";
}

/**
 * Strips inline formatting tokens (`{{term:slug|Label}}`, backticks, bold/italic)
 * to clean plain text for ARIA labels and responsive `data-label` attributes.
 */
export function stripRichTokens(raw) {
  return String(raw ?? "")
    .replace(/\{\{term:[a-z0-9-]+\|([^}]+)\}\}/g, "$1")
    .replace(/`([^`]+)`/g, "$1")
    .replace(/\*\*(.+?)\*\*/g, "$1")
    .replace(/\*(.+?)\*/g, "$1");
}

/**
 * Safely renders prose text with inline code spans, `**bold**`, `*italic*`,
 * and `{{term:slug|Label}}` etymology triggers without allowing arbitrary HTML injection.
 */
export function renderRichText(raw) {
  const escaped = esc(raw);
  const withCode = escaped.replace(/`([^`]+)`/g, '<code class="learn-code">$1</code>');
  const withBold = withCode.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
  const withItalic = withBold.replace(/\*(.+?)\*/g, "<em>$1</em>");
  return withItalic.replace(/\{\{term:([a-z0-9-]+)\|([^}]+)\}\}/g, (_, slug, label) => {
    if (!GLOSSARY_TERMS[slug]) return label;
    return `<button type="button" class="jsk-term" data-term="${esc(slug)}" aria-expanded="false">${label}</button>`;
  });
}

function updateProgressUI() {
  const liveIds = getLiveLessonIds();
  const doneCount = liveIds.filter((id) => savedProgress.has(id)).length;
  const pct = liveIds.length ? Math.round((doneCount / liveIds.length) * 100) : 0;

  const countEl = document.getElementById("progress-count");
  const trackEl = document.getElementById("progress-bar-track");
  const fillEl = document.getElementById("progress-bar-fill");
  const noteEl = document.getElementById("progress-total-note");

  if (countEl) countEl.textContent = `${doneCount} / ${liveIds.length} live`;
  if (trackEl) {
    trackEl.setAttribute("aria-valuemax", String(liveIds.length));
    trackEl.setAttribute("aria-valuenow", String(doneCount));
  }
  if (fillEl) fillEl.style.width = `${pct}%`;
  if (noteEl) noteEl.textContent = `${TOTAL_MODULES} Modules • ${TOTAL_LESSONS} Lessons`;
}

function renderSyllabusTree() {
  const tree = document.getElementById("syllabus-tree");
  if (!tree) return;
  const q = state.searchQuery.trim().toLowerCase();
  const activeMeta = findLessonMeta(state.activeLessonId);

  tree.innerHTML = "";

  for (const mod of SYLLABUS_MODULES) {
    const matchingLessons = mod.lessons.filter((l) => {
      if (!q) return true;
      return `${mod.title} ${l.title} ${l.tags.join(" ")} ${l.terms.join(" ")}`.toLowerCase().includes(q);
    });
    if (!matchingLessons.length) continue;

    const details = document.createElement("details");
    details.className = "syllabus-module";
    if (q || (activeMeta && activeMeta.moduleId === mod.id) || mod.number <= 2) {
      details.open = true;
    }

    const summary = document.createElement("summary");
    const modChip = mod.isAvailable
      ? `<span class="mod-phase-chip is-live">Live</span>`
      : `<span class="mod-phase-chip">Phase ${mod.phase}</span>`;
    summary.innerHTML = `
      <div>
        <div>M${mod.number}. ${esc(mod.shortTitle)}</div>
        <div class="syllabus-mod-meta">${modChip}<span>${matchingLessons.length} lessons</span></div>
      </div>
    `;
    details.appendChild(summary);

    const ul = document.createElement("ul");
    ul.className = "syllabus-lesson-list";

    for (const lesson of matchingLessons) {
      const li = document.createElement("li");
      const btn = document.createElement("button");
      const isDone = savedProgress.has(lesson.id);
      const isActive = lesson.id === state.activeLessonId;
      btn.type = "button";
      btn.className = `syllabus-lesson-btn${isActive ? " is-active" : ""}${!mod.isAvailable ? " is-upcoming" : ""}`;
      btn.innerHTML = `
        <span class="lesson-status-dot${isDone ? " is-done" : ""}" aria-hidden="true">${isDone ? "✓" : mod.isAvailable ? "○" : "·"}</span>
        <span>${esc(lesson.title)}</span>
      `;
      btn.addEventListener("click", () => {
        setMode("course");
        closeMobileSidebar();
        openLesson(lesson.id);
      });
      li.appendChild(btn);
      ul.appendChild(li);
    }

    details.appendChild(ul);
    tree.appendChild(details);
  }
}

function renderEngineTable(tableKind) {
  const { constants, signMode } = state;
  if (tableKind === "navagraha_overview") {
    return `
      <div tabindex="0" role="region" aria-label="Navagraha canonical dignity summary" class="learn-table-wrap">
        <table class="learn-table is-stackable">
          <caption>Live Engine Data: 9 Grahas — Exaltation, Moolatrikona, Own Sign, Debilitation &amp; Aspects</caption>
          <thead><tr><th>Graha</th><th>Exaltation</th><th>Moolatrikona</th><th>Own Sign(s)</th><th>Debilitation</th><th>Aspects</th></tr></thead>
          <tbody>
            ${constants.graha_order.map((p) => {
              const exS = formatSignName(constants.dignity.exaltation_signs[p], signMode, constants);
              const exD = constants.dignity.deep_exaltation_degrees[p];
              const debS = formatSignName(constants.dignity.debilitation_signs[p], signMode, constants);
              const debD = constants.dignity.deep_debilitation_degrees[p];
              const mt = constants.dignity.moolatrikona_ranges[p];
              const mtStr = mt ? `${formatSignName(mt.sign_id, signMode, constants)} ${mt.min_deg}°–${mt.max_deg}°` : "—";
              const ownStr = constants.dignity.own_signs[p].map((id) => formatSignName(id, signMode, constants)).join(", ");
              const aspStr = constants.aspects.parashari_full_aspects[p].map((h) => `${h}th`).join(", ");
              return `
                <tr>
                  <th scope="row">${esc(constants.planet_glyphs[p])} ${esc(formatPlanetDual(p))}</th>
                  <td data-label="Exaltation" class="mono-cell">${esc(exS)} (${exD}°)</td>
                  <td data-label="Moolatrikona" class="mono-cell">${esc(mtStr)}</td>
                  <td data-label="Own Sign(s)">${esc(ownStr)}</td>
                  <td data-label="Debilitation" class="mono-cell">${esc(debS)} (${debD}°)</td>
                  <td data-label="Aspects" class="mono-cell">${esc(aspStr)}</td>
                </tr>`;
            }).join("")}
          </tbody>
        </table>
      </div>`;
  }
  if (tableKind === "rashis_overview") {
    return `
      <div tabindex="0" role="region" aria-label="12 Rashis canonical summary" class="learn-table-wrap">
        <table class="learn-table is-stackable">
          <caption>Live Engine Data: 12 Sidereal Rashis — Lord, Element, Modality, Varna &amp; Span</caption>
          <thead><tr><th>#</th><th>Rashi</th><th>Lord</th><th>Element</th><th>Modality</th><th>Varna</th><th>Arc Span</th></tr></thead>
          <tbody>
            ${constants.zodiac_signs.map((s) => `
              <tr>
                <th scope="row" class="mono-cell">${s.id}</th>
                <td data-label="Rashi"><strong>${esc(signMode === "english" ? s.english_name : s.sanskrit_name)}</strong> (${esc(signMode === "english" ? s.sanskrit_name : s.english_name)})</td>
                <td data-label="Lord">${esc(formatPlanetDual(s.lord))}</td>
                <td data-label="Element">${esc(s.element)}</td>
                <td data-label="Modality">${esc(s.modality)}</td>
                <td data-label="Varna">${esc(s.varna || "—")}</td>
                <td data-label="Arc Span" class="mono-cell">${s.start_deg}°–${s.end_deg}°</td>
              </tr>`).join("")}
          </tbody>
        </table>
      </div>`;
  }
  return "";
}

function renderBlock(block) {
  if (block.type === "prose") {
    const p = document.createElement("p");
    p.className = "lesson-prose";
    p.innerHTML = renderRichText(block.text);
    return p;
  }

  if (block.type === "subheading") {
    const h3 = document.createElement("h3");
    h3.textContent = block.text;
    return h3;
  }

  if (block.type === "list") {
    const ul = document.createElement("ul");
    ul.className = "lesson-list";
    for (const item of block.items) {
      const li = document.createElement("li");
      li.innerHTML = renderRichText(item);
      ul.appendChild(li);
    }
    return ul;
  }

  if (block.type === "callout") {
    const div = document.createElement("aside");
    const kind = block.kind || "intuition";
    div.className = `lesson-callout callout-${esc(kind)}`;
    const quoteHtml = block.quote ? `<p class="callout-quote">${esc(block.quote)}</p>` : "";
    div.innerHTML = `<div class="callout-title">${esc(block.title)}</div>${quoteHtml}<p class="callout-body">${renderRichText(block.body)}</p>`;
    return div;
  }

  if (block.type === "key_grid") {
    const grid = document.createElement("div");
    grid.className = "key-grid";
    for (const item of block.items) {
      const card = document.createElement("div");
      card.className = "key-card";
      card.innerHTML = `
        <div class="key-card-head">${esc(item.kicker || "")}</div>
        <h3 class="key-card-title">${renderRichText(item.title)}</h3>
        <p class="key-card-body">${renderRichText(item.body)}</p>
      `;
      grid.appendChild(card);
    }
    return grid;
  }

  if (block.type === "table") {
    const wrap = document.createElement("div");
    wrap.className = "learn-table-wrap";
    wrap.tabIndex = 0;
    wrap.setAttribute("role", "region");
    wrap.setAttribute("aria-label", block.caption || "Lesson reference table");
    wrap.innerHTML = `
      <table class="learn-table is-stackable">
        ${block.caption ? `<caption>${esc(block.caption)}</caption>` : ""}
        <thead><tr>${block.headers.map((h) => `<th>${renderRichText(h)}</th>`).join("")}</tr></thead>
        <tbody>
          ${block.rows.map((row) => `
            <tr>
              ${row.map((cell, idx) =>
                idx === 0
                  ? `<th scope="row">${renderRichText(cell)}</th>`
                  : `<td data-label="${esc(stripRichTokens(block.headers[idx] || ""))}">${renderRichText(cell)}</td>`
              ).join("")}
            </tr>`).join("")}
        </tbody>
      </table>`;
    return wrap;
  }

  if (block.type === "engine_table") {
    const div = document.createElement("div");
    div.innerHTML = renderEngineTable(block.tableKind);
    return div;
  }

  if (block.type === "chart_demo") {
    const box = document.createElement("div");
    box.className = "lab-card";
    const svgBox = document.createElement("div");
    svgBox.className = "lab-svg-box";
    svgBox.appendChild(
      renderAstroChartSvg(block.config, {
        chartStyle: state.chartStyle,
        signMode: state.signMode,
        themeMode: state.themeMode,
        constants: state.constants,
      })
    );
    const cap = document.createElement("div");
    cap.className = "lab-caption";
    cap.textContent = block.caption || "";
    svgBox.appendChild(cap);
    box.appendChild(svgBox);
    return box;
  }

  if (block.type === "lab") {
    const host = document.createElement("div");
    mountLab(host, block.labId, {
      chartStyle: state.chartStyle,
      signMode: state.signMode,
      themeMode: state.themeMode,
      constants: state.constants,
    });
    return host;
  }

  if (block.type === "cta_bridge") {
    const div = document.createElement("div");
    div.className = "cta-bridge";
    div.innerHTML = `
      <div>
        <h3 class="cta-bridge-title">${esc(block.title)}</h3>
        <p class="cta-bridge-text">${esc(block.text)}</p>
      </div>
      <a href="${esc(block.href)}" class="cta-bridge-link">${esc(block.ctaLabel)} →</a>
    `;
    return div;
  }

  return document.createElement("div");
}

function renderDrills(drills = []) {
  const mount = document.getElementById("lesson-drills-mount");
  if (!mount) return;
  if (!drills.length) {
    mount.innerHTML = "";
    return;
  }
  mount.innerHTML = `
    <h2 class="drills-heading">Check Your Eye</h2>
    <p class="drills-intro">Test first-principles understanding before moving to the next chapter.</p>
  `;
  drills.forEach((drill, idx) => {
    const card = document.createElement("div");
    card.className = "drill-card";
    const prompt = document.createElement("p");
    prompt.className = "drill-prompt";
    prompt.innerHTML = `${idx + 1}. ${renderRichText(drill.prompt)}`;
    card.appendChild(prompt);

    const optsDiv = document.createElement("div");
    optsDiv.className = "drill-options";
    const feedback = document.createElement("div");
    feedback.className = "drill-feedback";
    feedback.hidden = true;

    const applyDrillAnswer = (selectedOptId) => {
      const isRight = selectedOptId === drill.correctOptionId;
      optsDiv.querySelectorAll(".drill-option-btn").forEach((el) => {
        el.classList.remove("is-correct", "is-wrong");
        el.disabled = true;
        if (el.dataset.optId === drill.correctOptionId) {
          el.classList.add("is-correct");
        } else if (el.dataset.optId === selectedOptId) {
          el.classList.add("is-wrong");
        }
      });
      feedback.hidden = false;
      feedback.className = `drill-feedback ${isRight ? "is-correct" : "is-wrong"}`;
      feedback.innerHTML = `<strong>${isRight ? "✓ Exact!" : "✕ Not quite."}</strong> ${renderRichText(drill.explanation)}`;
    };

    drill.options.forEach((opt) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "drill-option-btn";
      btn.textContent = opt.label;
      btn.dataset.optId = opt.id;
      btn.addEventListener("click", () => {
        drillAnswers.set(drill.id, opt.id);
        applyDrillAnswer(opt.id);
      });
      optsDiv.appendChild(btn);
    });

    if (drillAnswers.has(drill.id)) {
      applyDrillAnswer(drillAnswers.get(drill.id));
    }

    card.appendChild(optsDiv);
    card.appendChild(feedback);
    mount.appendChild(card);
  });
}

function renderContextRail(lessonMeta, lessonData) {
  const tocEl = document.getElementById("lesson-toc-list");
  const termsEl = document.getElementById("lesson-terms-list");

  if (tocEl) {
    tocEl.innerHTML = "";
    (lessonData?.sections || []).forEach((sec) => {
      const li = document.createElement("li");
      const a = document.createElement("a");
      a.href = `#${sec.id}`;
      a.textContent = sec.heading;
      a.addEventListener("click", (e) => {
        e.preventDefault();
        document.getElementById(sec.id)?.scrollIntoView({ behavior: "smooth" });
      });
      li.appendChild(a);
      tocEl.appendChild(li);
    });
  }

  if (termsEl) {
    termsEl.innerHTML = "";
    const termSlugs = lessonMeta?.terms || [];
    termSlugs.forEach((slug) => {
      const entry = GLOSSARY_TERMS[slug];
      if (!entry) return;
      const b = document.createElement("button");
      b.type = "button";
      b.className = "jsk-term";
      b.dataset.term = slug;
      b.setAttribute("aria-expanded", "false");
      b.textContent = entry.term.split(" (")[0];
      termsEl.appendChild(b);
    });
  }
}

async function loadModuleChunk(chunkPath) {
  if (state.loadedChunks.has(chunkPath)) {
    return state.loadedChunks.get(chunkPath);
  }
  const mod = await import(chunkPath);
  state.loadedChunks.set(chunkPath, mod);
  return mod;
}

function updateFooterNav(lessonId) {
  const flat = flattenLessons();
  const idx = flat.findIndex((l) => l.id === lessonId);
  const prevBtn = document.getElementById("btn-prev-lesson");
  const nextBtn = document.getElementById("btn-next-lesson");
  const markBtn = document.getElementById("btn-mark-complete");
  const curMeta = flat[idx];

  if (prevBtn) {
    prevBtn.disabled = idx <= 0;
    prevBtn.onclick = () => {
      if (idx > 0) openLesson(flat[idx - 1].id);
    };
  }
  if (nextBtn) {
    nextBtn.disabled = idx < 0 || idx >= flat.length - 1;
    nextBtn.onclick = () => {
      if (idx >= 0 && idx < flat.length - 1) openLesson(flat[idx + 1].id);
    };
  }
  if (markBtn && curMeta) {
    const isDone = savedProgress.has(lessonId);
    markBtn.disabled = !curMeta.isAvailable;
    markBtn.classList.toggle("is-done", isDone);
    markBtn.textContent = !curMeta.isAvailable
      ? `Arriving in Phase ${curMeta.phase}`
      : isDone
      ? "✓ Completed"
      : "Mark Lesson Complete";
  }
}

async function openLesson(lessonId, { scrollTop = true } = {}) {
  const meta = findLessonMeta(lessonId) || findLessonMeta("m1-c1");
  if (!meta) return;

  state.activeLessonId = meta.id;
  if (window.location.hash !== `#${meta.id}`) {
    history.replaceState(null, "", `#${meta.id}`);
  }

  document.getElementById("lesson-module-badge").textContent = `Module ${meta.moduleNumber} • ${meta.moduleShortTitle}`;
  document.getElementById("lesson-read-time").textContent = `~${meta.readMinutes} min`;
  document.getElementById("lesson-phase-pill").textContent = meta.isAvailable ? `Phase ${meta.phase} Live` : `Scheduled • Phase ${meta.phase}`;
  document.getElementById("lesson-title").textContent = meta.title;
  document.getElementById("mobile-lesson-indicator").textContent = `M${meta.moduleNumber} • ${meta.title}`;

  const contentMount = document.getElementById("lesson-content-mount");
  const drillsMount = document.getElementById("lesson-drills-mount");

  if (!meta.isAvailable) {
    state.activeLessonData = null;
    document.getElementById("lesson-subtitle").textContent = `${meta.moduleTitle} — structured syllabus locked in Blueprint v1.1.`;
    contentMount.innerHTML = `
      <div class="upcoming-card">
        <div class="sidebar-eyebrow">Roadmap Phase ${meta.phase}</div>
        <h2>${esc(meta.title)}</h2>
        <p class="lesson-prose">This lesson is part of our 10-Module / 44-Lesson Jyotish Academy and will be authored in full encyclopedic depth in <strong>Phase ${meta.phase}</strong>.</p>
        <p class="context-note-text">Meanwhile, explore the canonical engine tables for Rashis, Nakshatras, 12-Lagna Functional Natures, and Vimshottari periods right now in the <strong>Desk Reference Atlas</strong>.</p>
      </div>`;
    drillsMount.innerHTML = "";
    renderContextRail(meta, null);
    renderSyllabusTree();
    updateFooterNav(meta.id);
    if (scrollTop) window.scrollTo({ top: 0, behavior: "auto" });
    return;
  }

  const chunkMod = await loadModuleChunk(meta.moduleChunk);
  const lessonData = chunkMod.LESSONS[meta.id];
  state.activeLessonData = lessonData;

  document.getElementById("lesson-subtitle").textContent = lessonData.subtitle;
  contentMount.innerHTML = "";
  for (const sec of lessonData.sections) {
    const secEl = document.createElement("section");
    secEl.id = sec.id;
    secEl.className = "lesson-section";
    const h2 = document.createElement("h2");
    h2.textContent = sec.heading;
    secEl.appendChild(h2);
    for (const block of sec.blocks) {
      secEl.appendChild(renderBlock(block));
    }
    contentMount.appendChild(secEl);
  }

  renderDrills(lessonData.drills || []);
  renderContextRail(meta, lessonData);
  renderSyllabusTree();
  updateFooterNav(meta.id);
  if (scrollTop) window.scrollTo({ top: 0, behavior: "auto" });
}

let atlasCtrl = null;

function setMode(mode) {
  state.mode = mode === "atlas" ? "atlas" : "course";
  const courseView = document.getElementById("learn-course-view");
  const atlasView = document.getElementById("learn-atlas-view");
  const courseBtn = document.getElementById("mode-course-btn");
  const atlasBtn = document.getElementById("mode-atlas-btn");

  const isAtlas = state.mode === "atlas";
  courseView.hidden = isAtlas;
  atlasView.hidden = !isAtlas;
  courseBtn.classList.toggle("is-active", !isAtlas);
  courseBtn.setAttribute("aria-selected", String(!isAtlas));
  atlasBtn.classList.toggle("is-active", isAtlas);
  atlasBtn.setAttribute("aria-selected", String(isAtlas));

  if (isAtlas && atlasCtrl) {
    atlasCtrl.refresh();
  }
}

function closeMobileSidebar() {
  const sidebar = document.getElementById("learn-sidebar");
  const backdrop = document.getElementById("learn-sidebar-backdrop");
  const toggleBtn = document.getElementById("mobile-syllabus-toggle");
  sidebar?.classList.remove("is-open");
  if (backdrop) backdrop.hidden = true;
  toggleBtn?.setAttribute("aria-expanded", "false");
}

function rerenderActiveViews() {
  applyThemeAndToggles();
  if (state.mode === "atlas" && atlasCtrl) {
    atlasCtrl.refresh();
  } else if (state.activeLessonData) {
    openLesson(state.activeLessonId, { scrollTop: false });
  }
}

async function bootstrap() {
  applyThemeAndToggles();
  state.constants = await loadLearnConstants();

  atlasCtrl = createAtlasController(() => ({
    constants: state.constants,
    signMode: state.signMode,
    themeMode: state.themeMode,
  }));

  initGlossaryPopover(
    (targetLessonId) => {
      setMode("course");
      openLesson(targetLessonId);
    },
    () => state.activeLessonId
  );

  document.getElementById("mode-course-btn").addEventListener("click", () => setMode("course"));
  document.getElementById("mode-atlas-btn").addEventListener("click", () => {
    setMode("atlas");
    atlasCtrl.open();
  });
  document.getElementById("btn-open-atlas-glossary").addEventListener("click", () => {
    setMode("atlas");
    atlasCtrl.open("glossary");
  });

  document.getElementById("learn-chart-style-toggle").addEventListener("click", () => {
    state.chartStyle = state.chartStyle === "north" ? "south" : "north";
    savePrefs();
    rerenderActiveViews();
  });
  document.getElementById("learn-sign-mode-toggle").addEventListener("click", () => {
    state.signMode = state.signMode === "sanskrit" ? "english" : "sanskrit";
    savePrefs();
    rerenderActiveViews();
  });
  document.getElementById("learn-theme-toggle").addEventListener("click", () => {
    state.themeMode = state.themeMode === "light" ? "dark" : "light";
    localStorage.setItem(THEME_KEY, state.themeMode);
    rerenderActiveViews();
  });

  document.getElementById("syllabus-search-input").addEventListener("input", (e) => {
    state.searchQuery = e.target.value;
    renderSyllabusTree();
  });

  const toggleAllBtn = document.getElementById("btn-toggle-all-modules");
  const syncToggleAllBtn = () => {
    const items = [...document.querySelectorAll("#syllabus-tree > details")];
    const allOpen = items.length > 0 && items.every((d) => d.open);
    toggleAllBtn.setAttribute("aria-expanded", String(allOpen));
    toggleAllBtn.textContent = allOpen ? "Collapse All Modules" : "Expand All Modules";
  };

  toggleAllBtn.addEventListener("click", () => {
    const expand = toggleAllBtn.getAttribute("aria-expanded") !== "true";
    document.querySelectorAll("#syllabus-tree > details").forEach((d) => {
      d.open = expand;
    });
    syncToggleAllBtn();
  });

  document.getElementById("syllabus-tree").addEventListener(
    "toggle",
    (e) => {
      if (e.target.matches("#syllabus-tree > details")) {
        syncToggleAllBtn();
      }
    },
    { capture: true }
  );

  document.getElementById("btn-mark-complete").addEventListener("click", () => {
    if (savedProgress.has(state.activeLessonId)) {
      savedProgress.delete(state.activeLessonId);
    } else {
      savedProgress.add(state.activeLessonId);
    }
    saveProgress();
    updateProgressUI();
    renderSyllabusTree();
    updateFooterNav(state.activeLessonId);
  });

  document.getElementById("btn-reset-progress").addEventListener("click", () => {
    savedProgress.clear();
    saveProgress();
    updateProgressUI();
    renderSyllabusTree();
    updateFooterNav(state.activeLessonId);
  });

  const mobileToggle = document.getElementById("mobile-syllabus-toggle");
  const sidebar = document.getElementById("learn-sidebar");
  const backdrop = document.getElementById("learn-sidebar-backdrop");
  mobileToggle?.addEventListener("click", () => {
    const open = sidebar.classList.toggle("is-open");
    backdrop.hidden = !open;
    mobileToggle.setAttribute("aria-expanded", String(open));
  });
  backdrop?.addEventListener("click", closeMobileSidebar);

  updateProgressUI();
  const initialHash = window.location.hash.replace(/^#/, "");
  const initialId = findLessonMeta(initialHash) ? initialHash : "m1-c1";
  await openLesson(initialId, { scrollTop: false });
}

if (typeof document !== "undefined") {
  bootstrap().catch((err) => {
    const titleEl = document.getElementById("lesson-title");
    const subEl = document.getElementById("lesson-subtitle");
    if (titleEl) titleEl.textContent = "Unable to Initialize Academy";
    if (subEl) subEl.textContent = String(err.message || err);
  });
}
