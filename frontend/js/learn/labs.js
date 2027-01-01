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
import {
  calculateVargaSign,
  decimalToDms,
  getGandantaStatus,
  getNakshatraPlacement,
  getSignPlacement,
  isPushkaraNavamsha,
  normalizeDegrees,
} from "./astro_math.js";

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
  rashiWheel: { filterValue: "All", primarySignId: 1, compareSignId: 7 },
  rosetta: { ascSignId: 1, selectedHouse: 1 },
  nakshatra: { longitude: 45.0, janmaNakId: 4 },
};

const RASHI_CLASSICAL_META = {
  1:  { rising: "Prishtodaya", strength: "Night-Strong", body: "Head & Brain", symbol: "Ram", dmj: "Dhatu", habitat: "Forests, rocky hills, forge" },
  2:  { rising: "Prishtodaya", strength: "Night-Strong", body: "Face, Throat & Neck", symbol: "Bull", dmj: "Moola", habitat: "Pastures, farmland, treasury" },
  3:  { rising: "Shirshodaya", strength: "Night-Strong", body: "Shoulders, Arms & Lungs", symbol: "Twins (M/F)", dmj: "Jeeva", habitat: "Studies, libraries, markets" },
  4:  { rising: "Prishtodaya", strength: "Night-Strong", body: "Chest & Heart", symbol: "Crab", dmj: "Dhatu", habitat: "Lakes, wells, coastal shores" },
  5:  { rising: "Shirshodaya", strength: "Day-Strong", body: "Upper Abdomen & Spine", symbol: "Lion", dmj: "Moola", habitat: "Mountains, royal courts, caves" },
  6:  { rising: "Shirshodaya", strength: "Day-Strong", body: "Intestines & Waist", symbol: "Maiden in boat", dmj: "Jeeva", habitat: "Grain fields, clinics, workshops" },
  7:  { rising: "Shirshodaya", strength: "Day-Strong", body: "Lower Abdomen & Kidneys", symbol: "Merchant w/ Scales", dmj: "Dhatu", habitat: "Bazaars, courts, urban plazas" },
  8:  { rising: "Shirshodaya", strength: "Day-Strong", body: "Pelvic & Reproductive", symbol: "Scorpion", dmj: "Moola", habitat: "Caverns, swamps, subterranean" },
  9:  { rising: "Prishtodaya", strength: "Night-Strong", body: "Hips & Thighs", symbol: "Archer / Centaur", dmj: "Jeeva", habitat: "Highlands, hermitages, battlefields" },
  10: { rising: "Prishtodaya", strength: "Night-Strong", body: "Knees & Joints", symbol: "Makara (Croc-Deer)", dmj: "Dhatu", habitat: "Rivers, marshes, steep cliffs" },
  11: { rising: "Shirshodaya", strength: "Day-Strong", body: "Calves & Ankles", symbol: "Pot-Bearer", dmj: "Moola", habitat: "Watering places, civic halls" },
  12: { rising: "Ubhayodaya", strength: "Day-Strong", body: "Feet & Lymphatics", symbol: "Two Opposite Fish", dmj: "Jeeva", habitat: "Oceans, sanctuaries, distant seas" },
};

const BHAVA_QUICK_META = {
  1:  { sk: "Tanu", en: "Self & Body", groups: "Kendra • Trikona", purushartha: "Dharma", karakas: "Sun" },
  2:  { sk: "Dhana", en: "Wealth & Speech", groups: "Maraka • Panapara", purushartha: "Artha", karakas: "Jupiter" },
  3:  { sk: "Sahaja", en: "Courage & Siblings", groups: "Upachaya • Trishadaya • Apoklima", purushartha: "Kama", karakas: "Mars" },
  4:  { sk: "Sukha", en: "Home & Inner Peace", groups: "Kendra", purushartha: "Moksha", karakas: "Moon, Mercury" },
  5:  { sk: "Putra", en: "Intellect & Children", groups: "Trikona • Panapara", purushartha: "Dharma", karakas: "Jupiter" },
  6:  { sk: "Ari", en: "Service & Obstacles", groups: "Dusthana • Upachaya • Trishadaya • Apoklima", purushartha: "Artha", karakas: "Mars, Saturn" },
  7:  { sk: "Yuvati", en: "Partnership", groups: "Kendra • Maraka", purushartha: "Kama", karakas: "Venus" },
  8:  { sk: "Randhra", en: "Longevity & Transformation", groups: "Dusthana • Panapara", purushartha: "Moksha", karakas: "Saturn" },
  9:  { sk: "Dharma", en: "Fortune & Higher Law", groups: "Trikona • Apoklima", purushartha: "Dharma", karakas: "Jupiter, Sun" },
  10: { sk: "Karma", en: "Career & Action", groups: "Kendra • Upachaya", purushartha: "Artha", karakas: "Sun, Mercury, Jupiter, Saturn" },
  11: { sk: "Labha", en: "Gains & Networks", groups: "Upachaya • Trishadaya • Panapara", purushartha: "Kama", karakas: "Jupiter" },
  12: { sk: "Vyaya", en: "Release & Foreign Realms", groups: "Dusthana • Apoklima", purushartha: "Moksha", karakas: "Saturn" },
};

const NAKSHATRA_CLASSICAL_META = {
  1:  { deity: "Ashwini Kumaras", symbol: "Horse Head", shakti: "Shighravyapani (swift reaching & healing)" },
  2:  { deity: "Yama", symbol: "Yoni / Triangle", shakti: "Apabharani (carrying away & gestating)" },
  3:  { deity: "Agni", symbol: "Razor / Flame", shakti: "Dahana (burning & purifying)" },
  4:  { deity: "Prajapati / Brahma", symbol: "Ox-Cart / Chariot", shakti: "Rohana (making things grow)" },
  5:  { deity: "Soma", symbol: "Deer Head", shakti: "Prinana (giving fulfillment & quest)" },
  6:  { deity: "Rudra", symbol: "Teardrop / Diamond", shakti: "Yatna (focused striving & storm)" },
  7:  { deity: "Aditi", symbol: "Bow & Quiver", shakti: "Vasutva Prapana (restoring abundance)" },
  8:  { deity: "Brihaspati", symbol: "Cow's Udder / Lotus", shakti: "Brahmavarchasa (spiritual nourishment)" },
  9:  { deity: "Sarpa (Nagas)", symbol: "Coiled Serpent", shakti: "Visasleshana (penetrating poison/insight)" },
  10: { deity: "Pitris (Ancestors)", symbol: "Royal Throne", shakti: "Tyage Kshepani (leaving the body / legacy)" },
  11: { deity: "Bhaga", symbol: "Front Legs of Bed / Hammock", shakti: "Prajanana (procreation & delight)" },
  12: { deity: "Aryaman", symbol: "Back Legs of Bed", shakti: "Chayani (union & patronage wealth)" },
  13: { deity: "Savitr (Solar Artisan)", symbol: "Open Hand", shakti: "Asthapaniya (grasping & manifesting)" },
  14: { deity: "Tvashtr (Vishwakarma)", symbol: "Bright Jewel / Pearl", shakti: "Punya Chayani (accumulating merit & craft)" },
  15: { deity: "Vayu", symbol: "Young Shoot in Wind", shakti: "Pradhvamsa (scattering & dispersing)" },
  16: { deity: "Indra-Agni", symbol: "Triumphal Arch", shakti: "Vyapani (achieving & harvesting fruit)" },
  17: { deity: "Mitra", symbol: "Lotus / Archway", shakti: "Radhana (worship, devotion & friendship)" },
  18: { deity: "Indra", symbol: "Earring / Protective Amulet", shakti: "Arohana (courageous ascent & battle)" },
  19: { deity: "Nirriti", symbol: "Tied Roots", shakti: "Barhana (uprooting to rebuild)" },
  20: { deity: "Apas (Waters)", symbol: "Winnowing Basket / Fan", shakti: "Varchograhana (invigorating strength)" },
  21: { deity: "Vishvedevas", symbol: "Elephant Tusk", shakti: "Apradhrishya (unassailable victory)" },
  22: { deity: "Vishnu", symbol: "Ear / Three Footprints", shakti: "Samhanana (connecting & listening)" },
  23: { deity: "Ashta Vasus", symbol: "Drum (Mridanga)", shakti: "Khyapayitri (fame & rhythmic wealth)" },
  24: { deity: "Varuna", symbol: "Empty Circle / 100 Stars", shakti: "Bheshaja (deep systemic healing)" },
  25: { deity: "Aja Ekapada", symbol: "Sword / Two-Faced Man", shakti: "Yajamana Udyamana (spiritual fire rising)" },
  26: { deity: "Ahir Budhnya", symbol: "Twin / Back of Bed", shakti: "Varshodyamana (bringing rain & depth)" },
  27: { deity: "Pushan", symbol: "Fish / Drum", shakti: "Kshiradyapani (safe journey & nourishment)" },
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
  } else if (labId === "rashi_wheel") {
    mountRashiWheelLab(container, context);
  } else if (labId === "rosetta_stone") {
    mountRosettaStoneLab(container, context);
  } else if (labId === "nakshatra_explorer") {
    mountNakshatraExplorerLab(container, context);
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

// =============================================================================
// Lab #3: 360° Rashi Wheel & Attribute Filter (`m3-c4`)
// =============================================================================

const RASHI_FILTERS = [
  "All", "Fire", "Earth", "Air", "Water",
  "Movable", "Fixed", "Dual",
  "Shirshodaya", "Prishtodaya", "Ubhayodaya",
  "Day-Strong", "Night-Strong",
];

function matchesRashiFilter(signObj, filterVal) {
  if (filterVal === "All") return true;
  const meta = RASHI_CLASSICAL_META[signObj.id];
  return (
    signObj.element === filterVal ||
    signObj.modality === filterVal ||
    meta.rising === filterVal ||
    meta.strength === filterVal
  );
}

function buildRashiWheelSvg(context, st, onSelectSign) {
  const { constants, themeMode, signMode } = context;
  const isDark = themeMode === "dark";
  const bg = isDark ? "#181614" : "#FAF8F5";
  const border = isDark ? "#574E45" : "#8E8477";
  const accent = isDark ? "#F59E0B" : "#B45309";
  const accentSoft = isDark ? "rgba(245, 158, 11, 0.25)" : "rgba(180, 83, 9, 0.18)";
  const matchFill = isDark ? "rgba(134, 239, 172, 0.16)" : "rgba(22, 101, 52, 0.12)";
  const dimFill = isDark ? "#221F1C" : "#EFECE4";
  const textCol = isDark ? "#F5F2EB" : "#1C1917";
  const mutedCol = isDark ? "#BDB7AE" : "#57534E";

  const svg = svgEl("svg", {
    viewBox: "0 0 400 400",
    role: "img",
    "aria-label": "Interactive 360 degree 12 Rashi wheel",
  });
  svg.appendChild(svgEl("rect", { x: 0, y: 0, width: 400, height: 400, fill: bg, rx: 14 }));

  const cx = 200;
  const cy = 200;
  const rOut = 176;
  const rIn = 86;

  constants.zodiac_signs.forEach((s, idx) => {
    const startDeg = -90 + idx * 30;
    const endDeg = startDeg + 30;
    const a1 = (startDeg * Math.PI) / 180;
    const a2 = (endDeg * Math.PI) / 180;
    const x1o = cx + Math.cos(a1) * rOut;
    const y1o = cy + Math.sin(a1) * rOut;
    const x2o = cx + Math.cos(a2) * rOut;
    const y2o = cy + Math.sin(a2) * rOut;
    const x2i = cx + Math.cos(a2) * rIn;
    const y2i = cy + Math.sin(a2) * rIn;
    const x1i = cx + Math.cos(a1) * rIn;
    const y1i = cy + Math.sin(a1) * rIn;

    const isPrimary = s.id === st.primarySignId;
    const isCompare = s.id === st.compareSignId;
    const isMatch = matchesRashiFilter(s, st.filterValue);

    const fill = isPrimary
      ? accentSoft
      : isCompare
      ? matchFill
      : isMatch
      ? bg
      : dimFill;
    const strokeCol = isPrimary || isCompare ? accent : border;
    const sw = isPrimary || isCompare ? 2.8 : 1.3;

    const path = svgEl("path", {
      d: `M ${x1o.toFixed(1)} ${y1o.toFixed(1)} A ${rOut} ${rOut} 0 0 1 ${x2o.toFixed(1)} ${y2o.toFixed(1)} L ${x2i.toFixed(1)} ${y2i.toFixed(1)} A ${rIn} ${rIn} 0 0 0 ${x1i.toFixed(1)} ${y1i.toFixed(1)} Z`,
      fill,
      stroke: strokeCol,
      "stroke-width": sw,
      class: "rashi-wheel-slice",
    });
    path.addEventListener("click", () => onSelectSign(s.id));
    svg.appendChild(path);

    const midRad = (((startDeg + endDeg) / 2) * Math.PI) / 180;
    const lx = cx + Math.cos(midRad) * ((rOut + rIn) / 2);
    const ly = cy + Math.sin(midRad) * ((rOut + rIn) / 2);
    const lbl = svgEl("text", {
      x: lx.toFixed(1),
      y: (ly - 5).toFixed(1),
      "text-anchor": "middle",
      "dominant-baseline": "middle",
      fill: isMatch || isPrimary || isCompare ? textCol : mutedCol,
      "font-family": "JetBrains Mono, monospace",
      "font-size": "11",
      "font-weight": "700",
      "pointer-events": "none",
    });
    lbl.textContent = formatSignName(s.id, signMode, constants).slice(0, 6);
    svg.appendChild(lbl);

    const numLbl = svgEl("text", {
      x: lx.toFixed(1),
      y: (ly + 11).toFixed(1),
      "text-anchor": "middle",
      "dominant-baseline": "middle",
      fill: accent,
      "font-family": "JetBrains Mono, monospace",
      "font-size": "10",
      "font-weight": "700",
      "pointer-events": "none",
    });
    numLbl.textContent = `#${s.id}`;
    svg.appendChild(numLbl);
  });

  const cTitle = svgEl("text", {
    x: cx, y: cy - 8, "text-anchor": "middle", fill: accent,
    "font-family": "Cinzel, serif", "font-size": "14", "font-weight": "800",
  });
  cTitle.textContent = "12 RASHIS";
  svg.appendChild(cTitle);
  const cSub = svgEl("text", {
    x: cx, y: cy + 12, "text-anchor": "middle", fill: mutedCol,
    "font-family": "JetBrains Mono, monospace", "font-size": "11",
  });
  const matchCount = constants.zodiac_signs.filter((s) => matchesRashiFilter(s, st.filterValue)).length;
  cSub.textContent = `${matchCount} match`;
  svg.appendChild(cSub);

  return svg;
}

function mountRashiWheelLab(container, context) {
  const st = labState.rashiWheel;
  const { constants } = context;

  const card = document.createElement("div");
  card.className = "lab-card";
  card.innerHTML = `
    <div class="lab-header">
      <div>
        <div class="lab-kicker">Interactive Lab #3 • Zodiac Environments</div>
        <h3 class="lab-title">360° Rashi Wheel &amp; Side-by-Side Attribute Comparator</h3>
      </div>
    </div>
    <div class="lab-control-group">
      <div class="lab-label"><span>Filter Rashis by Classical Attribute</span></div>
      <div class="lab-pill-row" data-slot="filters"></div>
    </div>
    <div class="lab-grid">
      <div class="lab-svg-box">
        <div data-slot="svg"></div>
        <div class="lab-caption">Click any slice to set Primary Sign, or choose both signs using the dropdowns.</div>
      </div>
      <div>
        <div class="lab-select-row">
          <label for="lab-rashi-a">Primary:</label>
          <select id="lab-rashi-a" class="atlas-select"></select>
          <label for="lab-rashi-b">Compare:</label>
          <select id="lab-rashi-b" class="atlas-select"></select>
        </div>
        <div class="compare-grid" data-slot="compare"></div>
      </div>
    </div>
  `;
  container.appendChild(card);

  const filtersSlot = card.querySelector('[data-slot="filters"]');
  const svgSlot = card.querySelector('[data-slot="svg"]');
  const selA = card.querySelector("#lab-rashi-a");
  const selB = card.querySelector("#lab-rashi-b");
  const compareSlot = card.querySelector('[data-slot="compare"]');

  const fillSelects = () => {
    [selA, selB].forEach((sel, idx) => {
      sel.innerHTML = "";
      constants.zodiac_signs.forEach((s) => {
        const opt = document.createElement("option");
        opt.value = String(s.id);
        opt.textContent = `#${s.id} ${formatSignName(s.id, context.signMode, constants)}`;
        if (s.id === (idx === 0 ? st.primarySignId : st.compareSignId)) opt.selected = true;
        sel.appendChild(opt);
      });
    });
  };

  const renderCard = (signId, roleLabel) => {
    const s = constants.zodiac_signs[signId - 1];
    const m = RASHI_CLASSICAL_META[signId];
    const polarity = signId % 2 === 1 ? "Odd / Oja (Projective)" : "Even / Yugma (Receptive)";
    return `
      <div class="compare-card">
        <div class="lab-metric-label">${roleLabel} • #${s.id} (${s.start_deg}°–${s.end_deg}°)</div>
        <h4>${formatSignName(s.id, context.signMode, constants)}</h4>
        <div><strong>Lord:</strong> ${formatPlanetDual(s.lord)}</div>
        <div><strong>Element / Modality:</strong> ${s.element} • ${s.modality}</div>
        <div><strong>Polarity:</strong> ${polarity}</div>
        <div><strong>Rising / Strength:</strong> ${m.rising} • ${m.strength}</div>
        <div><strong>Varna / D-M-J:</strong> ${s.varna} • ${m.dmj}</div>
        <div><strong>Symbol:</strong> ${m.symbol}</div>
        <div><strong>Kala Purusha:</strong> ${m.body}</div>
        <div><strong>Habitat:</strong> ${m.habitat}</div>
      </div>
    `;
  };

  const render = () => {
    fillSelects();
    svgSlot.innerHTML = "";
    svgSlot.appendChild(
      buildRashiWheelSvg(context, st, (sid) => {
        st.primarySignId = sid;
        render();
      })
    );
    compareSlot.innerHTML =
      renderCard(st.primarySignId, "Primary") +
      renderCard(st.compareSignId, "Compare");
  };

  RASHI_FILTERS.forEach((fv) => {
    const b = document.createElement("button");
    b.type = "button";
    b.className = `lab-pill-btn${fv === st.filterValue ? " is-active" : ""}`;
    b.textContent = fv;
    b.addEventListener("click", () => {
      st.filterValue = fv;
      filtersSlot.querySelectorAll(".lab-pill-btn").forEach((el) => el.classList.remove("is-active"));
      b.classList.add("is-active");
      render();
    });
    filtersSlot.appendChild(b);
  });

  selA.addEventListener("change", () => {
    st.primarySignId = Number(selA.value);
    render();
  });
  selB.addEventListener("change", () => {
    st.compareSignId = Number(selB.value);
    render();
  });

  render();
}

// =============================================================================
// Lab #4: North <-> South Chart Rosetta Stone Trainer (`m4-c1`)
// =============================================================================

function mountRosettaStoneLab(container, context) {
  const st = labState.rosetta;
  const { constants } = context;

  const card = document.createElement("div");
  card.className = "lab-card";
  card.innerHTML = `
    <div class="lab-header">
      <div>
        <div class="lab-kicker">Interactive Lab #4 • Chart Geometry</div>
        <h3 class="lab-title">North Diamond ↔ South Grid Rosetta Stone Trainer</h3>
      </div>
    </div>
    <div class="lab-select-row">
      <label for="lab-rosetta-lagna">Rotate Lagna (House 1 Sign):</label>
      <select id="lab-rosetta-lagna" class="atlas-select"></select>
    </div>
    <div class="lab-control-group">
      <div class="lab-label"><span>Click any House (H1–H12) to highlight its exact twin across both chart formats</span></div>
      <div class="house-pill-grid" data-slot="house-pills"></div>
    </div>
    <div class="rosetta-grid">
      <div class="lab-svg-box">
        <div class="rosetta-pane-title">North Indian Diamond (Fixed Houses)</div>
        <div data-slot="north"></div>
      </div>
      <div class="lab-svg-box">
        <div class="rosetta-pane-title">South Indian Grid (Fixed Signs)</div>
        <div data-slot="south"></div>
      </div>
    </div>
    <div class="lab-readout" data-slot="readout"></div>
  `;
  container.appendChild(card);

  const lagnaSel = card.querySelector("#lab-rosetta-lagna");
  const housePills = card.querySelector('[data-slot="house-pills"]');
  const northSlot = card.querySelector('[data-slot="north"]');
  const southSlot = card.querySelector('[data-slot="south"]');
  const readoutSlot = card.querySelector('[data-slot="readout"]');

  constants.zodiac_signs.forEach((s) => {
    const opt = document.createElement("option");
    opt.value = String(s.id);
    opt.textContent = `Lagna #${s.id} — ${formatSignName(s.id, context.signMode, constants)}`;
    if (s.id === st.ascSignId) opt.selected = true;
    lagnaSel.appendChild(opt);
  });

  const render = () => {
    const h = st.selectedHouse;
    const signId = ((st.ascSignId + h - 2) % 12) + 1;
    const signObj = constants.zodiac_signs[signId - 1];
    const hMeta = BHAVA_QUICK_META[h];

    const chartCfg = {
      ascSignId: st.ascSignId,
      placements: [],
      highlightHouses: [h],
      centerTitle: `${formatSignName(st.ascSignId, context.signMode, constants)} Lagna`,
      centerSubtitle: `Active: H${h} → #${signId}`,
    };

    northSlot.innerHTML = "";
    northSlot.appendChild(renderAstroChartSvg(chartCfg, { ...context, chartStyle: "north" }));
    southSlot.innerHTML = "";
    southSlot.appendChild(renderAstroChartSvg(chartCfg, { ...context, chartStyle: "south" }));

    readoutSlot.innerHTML = `
      <div class="lab-readout-grid">
        <div>
          <div class="lab-metric-label">House (Bhava)</div>
          <div class="lab-metric-val">H${h} • ${hMeta.sk} (${hMeta.en})</div>
        </div>
        <div>
          <div class="lab-metric-label">Occupying Sign (Rashi)</div>
          <div class="lab-metric-val">#${signId} ${formatSignName(signId, context.signMode, constants)} (Lord: ${formatPlanetDual(signObj.lord)})</div>
        </div>
        <div>
          <div class="lab-metric-label">Classifications</div>
          <div class="lab-metric-val" style="font-size:0.8rem;">${hMeta.groups} • ${hMeta.purushartha}</div>
        </div>
        <div>
          <div class="lab-metric-label">Classical Karakas</div>
          <div class="lab-metric-val" style="font-size:0.8rem;">${hMeta.karakas}</div>
        </div>
      </div>
    `;
  };

  for (let h = 1; h <= 12; h += 1) {
    const b = document.createElement("button");
    b.type = "button";
    b.className = `house-pill-btn${h === st.selectedHouse ? " is-active" : ""}`;
    b.textContent = `H${h}`;
    b.addEventListener("click", () => {
      st.selectedHouse = h;
      housePills.querySelectorAll(".house-pill-btn").forEach((el) => el.classList.remove("is-active"));
      b.classList.add("is-active");
      render();
    });
    housePills.appendChild(b);
  }

  lagnaSel.addEventListener("change", () => {
    st.ascSignId = Number(lagnaSel.value);
    render();
  });

  render();
}

// =============================================================================
// Lab #5: 27-Nakshatra & 108-Pada Ecliptic Explorer + Tarabala (`m5-c5`)
// =============================================================================

const NAK_QUICK_JUMPS = [
  { label: "0°00′ Ashwini (Gandanta)", lon: 0.0 },
  { label: "13°20′ Bharani", lon: 13.34 },
  { label: "40°00′ Rohini P1", lon: 40.0 },
  { label: "50°01′ Rohini P4", lon: 50.02 },
  { label: "117°00′ Ashlesha (Gandanta)", lon: 117.0 },
  { label: "240°15′ Mula (Gandanta)", lon: 240.25 },
  { label: "357°00′ Revati (Gandanta)", lon: 357.0 },
];

function mountNakshatraExplorerLab(container, context) {
  const st = labState.nakshatra;
  const { constants } = context;

  const card = document.createElement("div");
  card.className = "lab-card";
  card.innerHTML = `
    <div class="lab-header">
      <div>
        <div class="lab-kicker">Interactive Lab #5 • Lunar Mansions &amp; Tarabala</div>
        <h3 class="lab-title">27-Nakshatra &amp; 108-Pada Ecliptic Explorer</h3>
      </div>
    </div>
    <div class="lab-control-group">
      <label class="lab-label" for="lab-nak-slider">
        <span>Sidereal Longitude (0°00′ – 359°59′)</span>
        <span class="mono-cell" data-slot="lon-val"></span>
      </label>
      <input id="lab-nak-slider" class="lab-slider" type="range" min="0" max="359.75" step="0.25" value="${st.longitude}" />
    </div>
    <div class="lab-control-group">
      <div class="lab-pill-row" data-slot="jumps"></div>
    </div>
    <div class="lab-select-row">
      <label for="lab-janma-nak">Birth (Janma) Nakshatra for Tarabala:</label>
      <select id="lab-janma-nak" class="atlas-select"></select>
    </div>
    <div class="lab-readout" data-slot="readout"></div>
    <div class="tara-grid" data-slot="tara-grid"></div>
  `;
  container.appendChild(card);

  const slider = card.querySelector("#lab-nak-slider");
  const lonVal = card.querySelector('[data-slot="lon-val"]');
  const jumpsSlot = card.querySelector('[data-slot="jumps"]');
  const janmaSel = card.querySelector("#lab-janma-nak");
  const readoutSlot = card.querySelector('[data-slot="readout"]');
  const taraGrid = card.querySelector('[data-slot="tara-grid"]');

  constants.nakshatras.forEach((n) => {
    const opt = document.createElement("option");
    opt.value = String(n.id);
    opt.textContent = `#${n.id} ${n.sanskrit_name} (${n.lord})`;
    if (n.id === st.janmaNakId) opt.selected = true;
    janmaSel.appendChild(opt);
  });

  const render = () => {
    const lon = st.longitude;
    const signP = getSignPlacement(lon, constants);
    const nakP = getNakshatraPlacement(lon, constants);
    const d9 = calculateVargaSign(lon, "D9");
    const nakObj = constants.nakshatras[nakP.id - 1];
    const nakMeta = NAKSHATRA_CLASSICAL_META[nakP.id];
    const pushkara = isPushkaraNavamsha(signP.id, signP.intra_sign_degree);
    const gandanta = getGandantaStatus(signP.id, signP.intra_sign_degree);
    const vargottama = signP.id === d9.sign_id;
    const globalPada = (nakP.id - 1) * 4 + nakP.pada;

    const taraIdx = (((nakP.id - st.janmaNakId) % 27) + 27) % 27 % 9 + 1;
    const taraEntry = constants.tara_cycle[taraIdx - 1];

    const absDms = decimalToDms(lon);
    lonVal.textContent = `${absDms.degrees}° ${String(absDms.minutes).padStart(2, "0")}' (${signP.dms.degrees}°${String(signP.dms.minutes).padStart(2, "0")}' ${formatSignName(signP.id, context.signMode, constants)})`;

    const flagsHtml = [
      vargottama ? `<span class="role-badge role-yogakaraka">★ Vargottama</span>` : "",
      pushkara ? `<span class="role-badge role-benefic">▲ Pushkara Navamsha</span>` : "",
      gandanta ? `<span class="role-badge role-malefic">◆ ${gandanta}</span>` : "",
    ].filter(Boolean).join(" ") || `<span class="role-badge role-neutral">● Standard Zone</span>`;

    readoutSlot.innerHTML = `
      <div class="lab-readout-grid" style="margin-block-end:0.65rem;">
        <div>
          <div class="lab-metric-label">Nakshatra &amp; Pada</div>
          <div class="lab-metric-val">#${nakP.id} ${nakP.sanskrit_name} • Pada ${nakP.pada} (${globalPada}/108)</div>
        </div>
        <div>
          <div class="lab-metric-label">Vimshottari Lord</div>
          <div class="lab-metric-val">${formatPlanetDual(nakP.lord)} (${nakP.dasha_years} yrs)</div>
        </div>
        <div>
          <div class="lab-metric-label">D9 Navamsha Sign</div>
          <div class="lab-metric-val">${formatSignName(d9.sign_id, context.signMode, constants)}</div>
        </div>
        <div>
          <div class="lab-metric-label">Gana / Nadi / Yoni</div>
          <div class="lab-metric-val" style="font-size:0.78rem;">${nakObj.gana} • ${nakObj.nadi.split(" ")[0]} • ${nakObj.yoni}</div>
        </div>
        <div>
          <div class="lab-metric-label">Vedic Deity &amp; Symbol</div>
          <div class="lab-metric-val" style="font-size:0.78rem;">${nakMeta.deity} • ${nakMeta.symbol}</div>
        </div>
        <div>
          <div class="lab-metric-label">Tarabala vs #${st.janmaNakId}</div>
          <div><span class="tara-badge ${taraEntry.is_auspicious ? "is-good" : "is-caution"}">${taraEntry.is_auspicious ? "▲" : "◆"} ${taraIdx}. ${taraEntry.name}</span></div>
        </div>
      </div>
      <div style="font-size:0.82rem; margin-block-end:0.5rem;"><strong>Shakti (Taittiriya Brahmana):</strong> ${nakMeta.shakti}</div>
      <div style="display:flex; flex-wrap:wrap; gap:0.4rem;">${flagsHtml}</div>
    `;

    taraGrid.innerHTML = constants.tara_cycle
      .map((t) => `
        <div class="tara-mini-item${t.index === taraIdx ? " is-active" : ""}">
          <div>${t.index}. ${t.name}</div>
          <div style="font-size:0.65rem; opacity:0.82;">${t.is_auspicious ? "Auspicious" : "Caution"}</div>
        </div>`)
      .join("");
  };

  NAK_QUICK_JUMPS.forEach((j) => {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "lab-pill-btn";
    b.textContent = j.label;
    b.addEventListener("click", () => {
      st.longitude = j.lon;
      slider.value = String(j.lon);
      render();
    });
    jumpsSlot.appendChild(b);
  });

  slider.addEventListener("input", () => {
    st.longitude = Number(slider.value);
    render();
  });
  janmaSel.addEventListener("change", () => {
    st.janmaNakId = Number(janmaSel.value);
    render();
  });

  render();
}
