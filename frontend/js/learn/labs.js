/**
 * Interactive SVG Micro-Labs for `/learn` Phase 1:
 * - Lab #1 (`precession_ring`): Sidereal (Nirayana) vs. Tropical (Sayana) Precession Ring
 * - Lab #2 (`navagraha_inspector`): 9-Graha Deep-Inspector Matrix synced with North/South SVG
 */

import { renderAstroChartSvg } from "./chart_renderer.js";
import {
  formatPlanetDual,
  formatSignName,
  getDignitySummaryForPlanet,
} from "./data_core.js";
import { decimalToDms, normalizeDegrees } from "./astro_math.js";

const SVG_NS = "http://www.w3.org/2000/svg";

function svgEl(tag, attrs = {}) {
  const el = document.createElementNS(SVG_NS, tag);
  for (const [k, v] of Object.entries(attrs)) {
    el.setAttribute(k, String(v));
  }
  return el;
}

const labState = {
  precession: { presetKey: "lahiri", year: 2026, tropicalDeg: 40 },
  navagraha: { selectedPlanet: "Sun" },
};

const GRAHA_CURATED_META = {
  Sun: {
    cabinet: "King (Raja) • BPHS Ch. 3",
    nature: "Mild Malefic (Krura)",
    guna: "Sattva",
    tattva: "Agni (Fire)",
    varna: "Kshatriya",
    karakas: "Soul (Atman), Vitality, Father, Authority, Right/Left Eye (M/F), Bones & Heart",
    naturalDirection: "East (BPHS Ch. 3)",
    digBalaPeak: "South — House 10 (BPHS Ch. 27)",
    essence: "Surya is the radiant nucleus of coherence and dharma. It does not react; it anchors identity, purpose, and vital stamina.",
  },
  Moon: {
    cabinet: "Queen (Rani) • BPHS Ch. 3",
    nature: "Saumya (Shukla 8th–Krishna 8th); Kshina/Krura near Amavasya",
    guna: "Sattva",
    tattva: "Jala (Water)",
    varna: "Vaishya",
    karakas: "Mind (Manas), Mother, Emotions, Memory, Fluids, Left/Right Eye (M/F) & Nourishment",
    naturalDirection: "North-West (BPHS Ch. 3)",
    digBalaPeak: "North — House 4 (BPHS Ch. 27)",
    essence: "Chandra translates cosmic rhythm into lived feeling. Every natal chart is read from both Lagna and Chandra Lagna.",
  },
  Mars: {
    cabinet: "Commander (Senapati) • BPHS Ch. 3",
    nature: "Natural Malefic (Krura)",
    guna: "Tamas",
    tattva: "Agni (Fire)",
    varna: "Kshatriya",
    karakas: "Courage, Younger Siblings, Land, Engineering, Surgery, Blood & Marrow",
    naturalDirection: "South (BPHS Ch. 3)",
    digBalaPeak: "South — House 10 (BPHS Ch. 27)",
    essence: "Mangala is focused kinetic force — protection, decisive execution, and disciplined boundaries when channeled well.",
  },
  Mercury: {
    cabinet: "Crown Prince (Yuvaraja) • BPHS Ch. 3",
    nature: "Benefic alone/with benefics; adopts Malefic tone if conjunct malefics",
    guna: "Rajas",
    tattva: "Prithvi (Earth)",
    varna: "Vaishya",
    karakas: "Intellect (Buddhi), Speech, Trade, Mathematics, Writing, Skin & Nerves",
    naturalDirection: "North (BPHS Ch. 3)",
    digBalaPeak: "East — House 1 (BPHS Ch. 27)",
    essence: "Budha is agile analytical discrimination — connecting ideas, pricing value, translating complexity, and adapting rapidly.",
  },
  Jupiter: {
    cabinet: "Minister & Preceptor (Mantri / Deva Guru) • BPHS Ch. 3",
    nature: "Supreme Natural Benefic (Saumya)",
    guna: "Sattva",
    tattva: "Akasha (Ether / Space)",
    varna: "Brahmin",
    karakas: "Wisdom, Dharma, Children, Treasury, Grace, Teachers & Higher Education",
    naturalDirection: "North-East (BPHS Ch. 3)",
    digBalaPeak: "East — House 1 (BPHS Ch. 27)",
    essence: "Guru expands whatever it touches with coherence, faith, and long-horizon meaning — stabilizing chaos through principles.",
  },
  Venus: {
    cabinet: "Minister & Preceptor (Mantri / Daitya Guru) • BPHS Ch. 3",
    nature: "Natural Benefic (Saumya)",
    guna: "Rajas",
    tattva: "Jala (Water)",
    varna: "Brahmin",
    karakas: "Spouse/Partnership, Aesthetics, Diplomacy, Comfort, Vehicles & Ojas",
    naturalDirection: "South-East (BPHS Ch. 3)",
    digBalaPeak: "North — House 4 (BPHS Ch. 27)",
    essence: "Shukra governs refinement, relational magnetism, craft, and the restorative capacity to sustain harmony amid material life.",
  },
  Saturn: {
    cabinet: "Servant & Timekeeper (Sevaka) • BPHS Ch. 3",
    nature: "Natural Malefic (Krura)",
    guna: "Tamas",
    tattva: "Vayu (Air)",
    varna: "Shudra / Labor",
    karakas: "Longevity, Discipline, Karma, Delays, Structure, Humility & Joints",
    naturalDirection: "West (BPHS Ch. 3)",
    digBalaPeak: "West — House 7 (BPHS Ch. 27)",
    essence: "Shani tests whether a structure deserves to endure. It strips away hype and rewards patient mastery over time.",
  },
  Rahu: {
    cabinet: "Chaya Graha (later commentary: Frontier / Army)",
    nature: "Natural Malefic (Krura)",
    guna: "Tamas",
    tattva: "Vayu (Air) / Shadow",
    varna: "Antyaja / Outside 4-Varna order (BPHS Ch. 3)",
    karakas: "Ambition, Amplification, Innovation, Foreign Realms & Obsession",
    naturalDirection: "South-West (BPHS Ch. 3)",
    digBalaPeak: "None (Shadow Node)",
    essence: "The ascending lunar node magnifies hunger for uncharted territory — breaking inherited molds to explore the new.",
  },
  Ketu: {
    cabinet: "Chaya Graha (later commentary: Mystic Flag)",
    nature: "Natural Malefic (Krura)",
    guna: "Tamas (Moksha karaka)",
    tattva: "Agni (Fire) / Shadow",
    varna: "Antyaja / Outside 4-Varna order (Moksha is its Karaka)",
    karakas: "Detachment, Moksha, Past-Life Mastery, Occult Research & Intuition",
    naturalDirection: "South-West / Nadir (classical tradition)",
    digBalaPeak: "None (Shadow Node)",
    essence: "The descending lunar node sharpens discrimination by subtracting illusion — pointing to innate mastery and spiritual release.",
  },
};

function computeAyanamshaDeg(presetKey, year, constants) {
  const anchors = constants?.ayanamsha_anchors || {};
  const p = anchors[presetKey] || anchors.lahiri || { j2000_deg: 23.857092, rate_arcsec_per_year: 50.290966 };
  return p.j2000_deg + ((year - 2000) * p.rate_arcsec_per_year) / 3600.0;
}

function buildPrecessionSvg(ayanamshaDeg, tropicalPlanetDeg, themeMode, signMode, constants) {
  const isDark = themeMode === "dark";
  const bg = isDark ? "#181614" : "#FAF8F5";
  const ringStroke = isDark ? "#574E45" : "#8E8477";
  const siderealCol = isDark ? "#86EFAC" : "#166534";
  const tropicalCol = isDark ? "#F59E0B" : "#B45309";
  const planetCol = isDark ? "#F87171" : "#991B1B";
  const textCol = isDark ? "#F5F2EB" : "#1C1917";

  const svg = svgEl("svg", {
    viewBox: "0 0 400 400",
    role: "img",
    "aria-label": "Dual ring showing Tropical vs Sidereal zodiac offset",
  });
  svg.appendChild(svgEl("rect", { x: 0, y: 0, width: 400, height: 400, fill: bg, rx: 14 }));

  const cx = 200;
  const cy = 200;
  const rOuter = 166;
  const rMid = 122;
  const rInner = 84;

  // Outer fixed Sidereal ring
  svg.appendChild(svgEl("circle", { cx, cy, r: rOuter, fill: "none", stroke: siderealCol, "stroke-width": 2.4 }));
  svg.appendChild(svgEl("circle", { cx, cy, r: rMid, fill: "none", stroke: ringStroke, "stroke-width": 1.6 }));
  // Inner precessing Tropical ring
  svg.appendChild(svgEl("circle", { cx, cy, r: rInner, fill: "none", stroke: tropicalCol, "stroke-width": 2.2, "stroke-dasharray": "6 4" }));

  // 12 Sidereal ticks + labels (fixed at 0° top counter-clockwise)
  for (let i = 0; i < 12; i += 1) {
    const aDeg = -90 - i * 30;
    const rad = (aDeg * Math.PI) / 180;
    svg.appendChild(svgEl("line", {
      x1: (cx + Math.cos(rad) * rMid).toFixed(1),
      y1: (cy + Math.sin(rad) * rMid).toFixed(1),
      x2: (cx + Math.cos(rad) * rOuter).toFixed(1),
      y2: (cy + Math.sin(rad) * rOuter).toFixed(1),
      stroke: siderealCol,
      "stroke-width": i === 0 ? 3 : 1.2,
    }));

    const lRad = ((-90 - (i * 30 + 15)) * Math.PI) / 180;
    const lbl = svgEl("text", {
      x: (cx + Math.cos(lRad) * (rMid + 22)).toFixed(1),
      y: (cy + Math.sin(lRad) * (rMid + 22)).toFixed(1),
      "text-anchor": "middle",
      "dominant-baseline": "middle",
      fill: textCol,
      "font-family": "JetBrains Mono, monospace",
      "font-size": "10.5",
      "font-weight": "700",
    });
    lbl.textContent = formatSignName(i + 1, signMode, constants).slice(0, 4);
    svg.appendChild(lbl);
  }

  // Tropical 0° Aries rotated backwards (precession) relative to Sidereal 0° Mesha
  for (let i = 0; i < 12; i += 1) {
    const aDeg = -90 - (i * 30 - ayanamshaDeg);
    const rad = (aDeg * Math.PI) / 180;
    svg.appendChild(svgEl("line", {
      x1: (cx + Math.cos(rad) * rInner).toFixed(1),
      y1: (cy + Math.sin(rad) * rInner).toFixed(1),
      x2: (cx + Math.cos(rad) * rMid).toFixed(1),
      y2: (cy + Math.sin(rad) * rMid).toFixed(1),
      stroke: tropicalCol,
      "stroke-width": i === 0 ? 3 : 1,
      opacity: i === 0 ? "1" : "0.65",
    }));
  }

  // Highlight marker for sample planet in the real sky (fixed Sidereal position)
  const siderealPlanetDeg = normalizeDegrees(tropicalPlanetDeg - ayanamshaDeg);
  const pRad = ((-90 - siderealPlanetDeg) * Math.PI) / 180;
  const px = cx + Math.cos(pRad) * (rOuter - 8);
  const py = cy + Math.sin(pRad) * (rOuter - 8);
  svg.appendChild(svgEl("line", {
    x1: cx,
    y1: cy,
    x2: px.toFixed(1),
    y2: py.toFixed(1),
    stroke: planetCol,
    "stroke-width": 2,
    "stroke-dasharray": "4 3",
  }));
  svg.appendChild(svgEl("circle", { cx: px.toFixed(1), cy: py.toFixed(1), r: 7, fill: planetCol }));

  // Center readout
  const c1 = svgEl("text", { x: cx, y: cy - 10, "text-anchor": "middle", fill: tropicalCol, "font-family": "JetBrains Mono, monospace", "font-size": "13", "font-weight": "800" });
  c1.textContent = "AYANAMSHA";
  svg.appendChild(c1);
  const c2 = svgEl("text", { x: cx, y: cy + 12, "text-anchor": "middle", fill: textCol, "font-family": "JetBrains Mono, monospace", "font-size": "19", "font-weight": "800" });
  c2.textContent = `${ayanamshaDeg >= 0 ? "" : "-"}${Math.abs(ayanamshaDeg).toFixed(2)}°`;
  svg.appendChild(c2);

  return svg;
}

export function mountLab(container, labId, context) {
  container.innerHTML = "";
  if (labId === "precession_ring") {
    mountPrecessionLab(container, context);
  } else if (labId === "navagraha_inspector") {
    mountNavagrahaLab(container, context);
  }
}

function mountPrecessionLab(container, context) {
  const st = labState.precession;
  const anchors = context.constants.ayanamsha_anchors;

  const card = document.createElement("div");
  card.className = "lab-card";
  card.innerHTML = `
    <div class="lab-header">
      <div>
        <div class="lab-kicker">Interactive Lab #1 • Sky Mechanics</div>
        <h3 class="lab-title">Sidereal vs. Tropical Precession Ring</h3>
      </div>
    </div>
    <div class="lab-grid">
      <div class="lab-svg-box">
        <div data-slot="svg"></div>
        <div class="ray-legend">
          <span class="ray-swatch"><span class="ray-swatch-line is-jaimini"></span>Outer: Fixed Sidereal (Nirayana)</span>
          <span class="ray-swatch"><span class="ray-swatch-line"></span>Inner: Tropical Equinox (Sayana)</span>
        </div>
      </div>
      <div>
        <div class="lab-control-group">
          <div class="lab-label"><span>Ayanamsha System (Swiss Ephemeris J2000 Anchor)</span></div>
          <div class="lab-pill-row" data-slot="presets"></div>
        </div>
        <div class="lab-control-group">
          <label class="lab-label" for="lab-prec-year">
            <span>Epoch Year</span>
            <span class="mono-cell" data-slot="year-val">${st.year} CE</span>
          </label>
          <input id="lab-prec-year" class="lab-slider" type="range" min="285" max="4000" step="1" value="${st.year}" />
        </div>
        <div class="lab-control-group">
          <label class="lab-label" for="lab-prec-lon">
            <span>Sample Planet (Tropical Longitude)</span>
            <span class="mono-cell" data-slot="trop-val">10°00' Taurus</span>
          </label>
          <input id="lab-prec-lon" class="lab-slider" type="range" min="0" max="359" step="1" value="${st.tropicalDeg}" />
        </div>
        <div class="lab-readout" data-slot="readout"></div>
      </div>
    </div>
  `;
  container.appendChild(card);

  const svgSlot = card.querySelector('[data-slot="svg"]');
  const presetsSlot = card.querySelector('[data-slot="presets"]');
  const yearSlider = card.querySelector("#lab-prec-year");
  const lonSlider = card.querySelector("#lab-prec-lon");
  const yearVal = card.querySelector('[data-slot="year-val"]');
  const tropVal = card.querySelector('[data-slot="trop-val"]');
  const readout = card.querySelector('[data-slot="readout"]');

  const render = () => {
    const ayan = computeAyanamshaDeg(st.presetKey, st.year, context.constants);
    const ayanDms = decimalToDms(Math.abs(ayan));
    const sidDeg = normalizeDegrees(st.tropicalDeg - ayan);
    const tropSignId = Math.floor(st.tropicalDeg / 30) + 1;
    const sidSignId = Math.floor(sidDeg / 30) + 1;
    const tropIntra = st.tropicalDeg % 30;
    const sidIntra = sidDeg % 30;
    const sidDms = decimalToDms(sidIntra);

    yearVal.textContent = `${st.year} CE`;
    tropVal.textContent = `${tropIntra.toFixed(0)}°00' ${formatSignName(tropSignId, context.signMode, context.constants)}`;

    svgSlot.innerHTML = "";
    svgSlot.appendChild(buildPrecessionSvg(ayan, st.tropicalDeg, context.themeMode, context.signMode, context.constants));

    readout.innerHTML = `
      <div class="lab-readout-grid">
        <div>
          <div class="lab-metric-label">Ayanamsha Gap</div>
          <div class="lab-metric-val">${ayan < 0 ? "-" : ""}${ayanDms.degrees}° ${String(ayanDms.minutes).padStart(2, "0")}' ${Math.floor(ayanDms.seconds)}"</div>
        </div>
        <div>
          <div class="lab-metric-label">Sign Shift?</div>
          <div class="lab-metric-val">${tropSignId === sidSignId ? "Same Sign" : "Shifts Previous Sign"}</div>
        </div>
        <div>
          <div class="lab-metric-label">Sayana (Tropical)</div>
          <div class="lab-metric-val">${tropIntra.toFixed(0)}°00' ${formatSignName(tropSignId, context.signMode, context.constants)}</div>
        </div>
        <div>
          <div class="lab-metric-label">Nirayana (Sidereal)</div>
          <div class="lab-metric-val">${sidDms.degrees}°${String(sidDms.minutes).padStart(2, "0")}' ${formatSignName(sidSignId, context.signMode, context.constants)}</div>
        </div>
      </div>
    `;
  };

  Object.entries(anchors).forEach(([key, meta]) => {
    const b = document.createElement("button");
    b.type = "button";
    b.className = `lab-pill-btn${key === st.presetKey ? " is-active" : ""}`;
    b.textContent = meta.label;
    b.addEventListener("click", () => {
      st.presetKey = key;
      presetsSlot.querySelectorAll(".lab-pill-btn").forEach((el) => el.classList.remove("is-active"));
      b.classList.add("is-active");
      render();
    });
    presetsSlot.appendChild(b);
  });

  yearSlider.addEventListener("input", () => {
    st.year = Number(yearSlider.value);
    render();
  });
  lonSlider.addEventListener("input", () => {
    st.tropicalDeg = Number(lonSlider.value);
    render();
  });

  render();
}

function mountNavagrahaLab(container, context) {
  const st = labState.navagraha;
  const { constants } = context;

  const card = document.createElement("div");
  card.className = "lab-card";
  card.innerHTML = `
    <div class="lab-header">
      <div>
        <div class="lab-kicker">Interactive Lab #2 • Navagraha Anatomy</div>
        <h3 class="lab-title">9-Graha Deep-Inspector Matrix</h3>
      </div>
    </div>
    <div class="lab-control-group">
      <div class="lab-pill-row" data-slot="graha-pills"></div>
    </div>
    <div class="lab-grid">
      <div class="lab-svg-box">
        <div data-slot="svg"></div>
        <div class="ray-legend">
          <span class="ray-swatch"><span class="ray-swatch-line"></span>7th Aspect</span>
          <span class="ray-swatch"><span class="ray-swatch-line is-vishesha"></span>Vishesha Aspect</span>
        </div>
        <div class="lab-caption" data-slot="caption"></div>
      </div>
      <div class="lab-readout" data-slot="profile"></div>
    </div>
  `;
  container.appendChild(card);

  const pillsSlot = card.querySelector('[data-slot="graha-pills"]');
  const svgSlot = card.querySelector('[data-slot="svg"]');
  const captionSlot = card.querySelector('[data-slot="caption"]');
  const profileSlot = card.querySelector('[data-slot="profile"]');

  const render = () => {
    const p = st.selectedPlanet;
    const isNode = p === "Rahu" || p === "Ketu";
    const meta = GRAHA_CURATED_META[p];
    const dig = getDignitySummaryForPlanet(p, context.signMode, constants);
    const friends = constants.friendships.naisargika_maitri[p];
    const aspects = constants.aspects.parashari_full_aspects[p] || [7];
    const comb = constants.combustion_thresholds[p];
    const combText = comb
      ? comb.retrograde
        ? `${comb.direct}° (Direct) / ${comb.retrograde}° (Retro)`
        : `${comb.direct}° from Sun`
      : p === "Sun"
      ? "Source of combustion"
      : "Causes eclipses (Nodes do not combust)";

    const exDisplay = isNode ? `${dig.exaltationLabel}*` : dig.exaltationLabel;
    const debDisplay = isNode ? `${dig.debilitationLabel}*` : dig.debilitationLabel;

    // Preview planet sitting in House 1 anchored to its Exaltation sign
    const ascSignId = dig.exaltationSignId;
    const rays = aspects.map((offset) => ({
      fromHouse: 1,
      toHouse: offset,
      type: offset === 7 ? "7th" : "vishesha",
    }));

    svgSlot.innerHTML = "";
    svgSlot.appendChild(
      renderAstroChartSvg(
        {
          ascSignId,
          placements: [{ planet: p, signId: ascSignId, note: "Ex" }],
          highlightHouses: [1],
          rays,
          centerTitle: formatPlanetDual(p),
          centerSubtitle: `Exalted: ${exDisplay}`,
        },
        context
      )
    );
    captionSlot.textContent = `${p} shown in its Exaltation sign (${exDisplay}) at House 1, casting Parashari aspects to house(s): ${aspects.join(", ")}.`;

    const fmtList = (arr) => (arr.length ? arr.map((x) => formatPlanetDual(x)).join(", ") : "None");
    const maitriNote = isNode
      ? "Post-Parashari dispositor affinity (BPHS Ch. 3 defines Naisargika Maitri strictly for Sun–Saturn)."
      : "BPHS Ch. 3 Naisargika Maitri (strictly among the 7 physical planets).";
    const nodeMidpointNote = isNode
      ? `<div style="margin-top:0.4rem; color: var(--learn-text-muted); font-size:0.74rem;">*BPHS Ch. 3, Sloka 49–50 gives exact Paramochcha degrees only for Sun–Saturn; 15° is a sign-midpoint software convention for the Nodes.</div>`
      : "";

    profileSlot.innerHTML = `
      <div style="margin-block-end: 0.7rem;">
        <div class="lab-metric-label">${constants.planet_glyphs[p]} ${meta.cabinet}</div>
        <h4 style="margin: 0.2rem 0 0.35rem; font-family: var(--learn-font-serif); font-size: 1.15rem;">${formatPlanetDual(p)}</h4>
        <p style="margin: 0; font-size: 0.86rem; color: var(--learn-text-secondary); line-height: 1.52;">${meta.essence}</p>
      </div>
      <div class="lab-readout-grid" style="margin-block-end: 0.65rem;">
        <div><div class="lab-metric-label">Natural Tone</div><div class="lab-metric-val" style="font-size:0.78rem;">${meta.nature}</div></div>
        <div><div class="lab-metric-label">Guna / Tattva</div><div class="lab-metric-val" style="font-size:0.78rem;">${meta.guna} • ${meta.tattva}</div></div>
        <div><div class="lab-metric-label">Exaltation</div><div class="lab-metric-val" style="font-size:0.78rem;">${exDisplay}</div></div>
        <div><div class="lab-metric-label">Debilitation</div><div class="lab-metric-val" style="font-size:0.78rem;">${debDisplay}</div></div>
        <div><div class="lab-metric-label">Moolatrikona</div><div class="lab-metric-val" style="font-size:0.78rem;">${dig.moolatrikona ? dig.moolatrikona.label : "N/A (Nodes)"}</div></div>
        <div><div class="lab-metric-label">Own Sign(s)</div><div class="lab-metric-val" style="font-size:0.78rem;">${dig.ownLabels.join(", ")}</div></div>
        <div><div class="lab-metric-label">Aspects (Houses)</div><div class="lab-metric-val" style="font-size:0.78rem;">${aspects.map((h) => `${h}th`).join(", ")}</div></div>
        <div><div class="lab-metric-label">Combustion Orb</div><div class="lab-metric-val" style="font-size:0.78rem;">${combText}</div></div>
      </div>
      <div style="font-size: 0.8rem; line-height: 1.5; border-block-start: 1px solid var(--learn-border); padding-block-start: 0.55rem;">
        <div><strong>Varna:</strong> ${meta.varna}</div>
        <div><strong>Natural Friends:</strong> ${fmtList(friends.friends)}</div>
        <div><strong>Natural Neutrals:</strong> ${fmtList(friends.neutrals)}</div>
        <div><strong>Natural Enemies:</strong> ${fmtList(friends.enemies)}</div>
        <div style="font-size:0.73rem; color: var(--learn-text-muted); margin-bottom:0.25rem;">${maitriNote}</div>
        <div><strong>Key Karakas:</strong> ${meta.karakas}</div>
        <div><strong>Natural Direction (BPHS Ch. 3):</strong> ${meta.naturalDirection}</div>
        <div><strong>Dig Bala Peak (BPHS Ch. 27):</strong> ${meta.digBalaPeak}</div>
        ${nodeMidpointNote}
      </div>
    `;
  };

  constants.graha_order.forEach((planet) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = `lab-pill-btn${planet === st.selectedPlanet ? " is-active" : ""}`;
    btn.textContent = `${constants.planet_glyphs[planet]} ${planet}`;
    btn.addEventListener("click", () => {
      st.selectedPlanet = planet;
      pillsSlot.querySelectorAll(".lab-pill-btn").forEach((el) => el.classList.remove("is-active"));
      btn.classList.add("is-active");
      render();
    });
    pillsSlot.appendChild(btn);
  });

  render();
}
