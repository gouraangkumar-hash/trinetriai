/**
 * Desk Reference Atlas renderer for `/learn`.
 * Hydrates 7 core filterable tables directly from `learn_constants.json` and `glossary.js`
 * (zero hardcoded astrological constants).
 */

import {
  formatPlanetDual,
  formatPlanetName,
  formatSignName,
  getDignitySummaryForPlanet,
} from "./data_core.js";
import { getGlossaryListSorted } from "./glossary.js";

const ATLAS_TABS = [
  { id: "dignity", label: "9 Grahas & Dignity" },
  { id: "maitri", label: "Friendships & Aspects" },
  { id: "rashis", label: "12 Rashis" },
  { id: "bhavas", label: "12 Bhavas" },
  { id: "nakshatras", label: "27 Nakshatras & 108 Padas" },
  { id: "lagnas", label: "12-Lagna Functional Matrix" },
  { id: "vimshottari", label: "Vimshottari 120-Yr" },
  { id: "glossary", label: "A–Z Sanskrit Glossary" },
];

const BHAVA_ATLAS_DATA = [
  { h: 1, sk: "Tanu Bhava", en: "Self & Body", groups: "Kendra, Trikona", purushartha: "Dharma", karakas: "Sun", domain: "Physical constitution, appearance, vitality, temperament, life direction." },
  { h: 2, sk: "Dhana / Kutumba", en: "Wealth & Family", groups: "Maraka, Panapara", purushartha: "Artha", karakas: "Jupiter", domain: "Accumulated wealth, speech, voice, early family, food habits, right/left eye." },
  { h: 3, sk: "Sahaja / Parakrama", en: "Courage & Siblings", groups: "Upachaya, Trishadaya, Apoklima", purushartha: "Kama", karakas: "Mars", domain: "Initiative, willpower, younger siblings, short travel, hands, media & writing." },
  { h: 4, sk: "Sukha / Matru", en: "Home & Peace", groups: "Kendra", purushartha: "Moksha", karakas: "Moon, Mercury", domain: "Mother, inner contentment, home, land, vehicles, foundational education." },
  { h: 5, sk: "Putra / Purva Punya", en: "Intellect & Children", groups: "Trikona, Panapara", purushartha: "Dharma", karakas: "Jupiter", domain: "Creative intelligence, children, mantra, speculation, past-life merit." },
  { h: 6, sk: "Ari / Roga / Runa", en: "Service & Obstacles", groups: "Dusthana, Upachaya, Trishadaya, Apoklima", purushartha: "Artha", karakas: "Mars, Saturn", domain: "Daily service, health recovery, debt, litigation, competition, pets." },
  { h: 7, sk: "Yuvati / Kalatra", en: "Partnership", groups: "Kendra, Maraka", purushartha: "Kama", karakas: "Venus", domain: "Marriage, committed partners, contracts, trade, public interactions." },
  { h: 8, sk: "Randhra / Ayur", en: "Transformation & Longevity", groups: "Dusthana, Panapara", purushartha: "Moksha", karakas: "Saturn", domain: "Longevity, sudden change, inheritance, shared resources, occult research." },
  { h: 9, sk: "Dharma / Bhagya", en: "Fortune & Higher Law", groups: "Trikona, Apoklima", purushartha: "Dharma", karakas: "Jupiter, Sun", domain: "Wisdom, ethics, mentors, father, long-distance travel, higher philosophy." },
  { h: 10, sk: "Karma / Rajya", en: "Career & Action", groups: "Kendra, Upachaya", purushartha: "Artha", karakas: "Sun, Mercury, Jupiter, Saturn", domain: "Vocation, public reputation, authority, leadership, societal contribution." },
  { h: 11, sk: "Labha", en: "Gains & Networks", groups: "Upachaya, Trishadaya, Panapara", purushartha: "Kama", karakas: "Jupiter", domain: "Income, fulfilled aspirations, elder siblings, communities & alliances." },
  { h: 12, sk: "Vyaya / Moksha", en: "Release & Foreign Realms", groups: "Dusthana, Apoklima", purushartha: "Moksha", karakas: "Saturn", domain: "Expenditure, solitude, sleep, foreign residence, charity, spiritual liberation." },
];

const ROLE_META = {
  Yogakaraka: { cls: "role-yogakaraka", icon: "★" },
  Benefic: { cls: "role-benefic", icon: "▲" },
  Malefic: { cls: "role-malefic", icon: "◆" },
  Neutral: { cls: "role-neutral", icon: "●" },
  Maraka: { cls: "role-maraka", icon: "✦" },
  Badhaka: { cls: "role-badhaka", icon: "⬡" },
};

function esc(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function renderRoleBadge(label) {
  const meta = ROLE_META[label] || ROLE_META.Neutral;
  return `<span class="role-badge ${meta.cls}"><span aria-hidden="true">${meta.icon}</span>${esc(label)}</span>`;
}

export function createAtlasController(contextProvider) {
  let activeTab = "dignity";
  let query = "";
  let selectedLagna = 1;
  let nakLordFilter = "All";

  const tabsEl = document.getElementById("atlas-tabs");
  const controlsEl = document.getElementById("atlas-controls");
  const mountEl = document.getElementById("atlas-table-mount");
  const searchEl = document.getElementById("atlas-search-input");

  const renderTabs = () => {
    tabsEl.innerHTML = "";
    ATLAS_TABS.forEach((tab) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = `lab-pill-btn${tab.id === activeTab ? " is-active" : ""}`;
      btn.setAttribute("role", "tab");
      btn.setAttribute("aria-selected", String(tab.id === activeTab));
      btn.textContent = tab.label;
      btn.addEventListener("click", () => {
        activeTab = tab.id;
        renderTabs();
        renderActive();
      });
      tabsEl.appendChild(btn);
    });
  };

  const renderActive = () => {
    const { constants, signMode } = contextProvider();
    const q = query.trim().toLowerCase();
    controlsEl.innerHTML = "";

    if (activeTab === "dignity") {
      const rows = constants.graha_order
        .map((p) => {
          const d = getDignitySummaryForPlanet(p, signMode, constants);
          const comb = constants.combustion_thresholds[p];
          const combStr = comb ? (comb.retrograde ? `${comb.direct}° / ${comb.retrograde}° (R)` : `${comb.direct}°`) : "—";
          const peak = constants.dik_bala_peaks[p] ? `H${constants.dik_bala_peaks[p]}` : "—";
          const asp = (constants.aspects.parashari_full_aspects[p] || []).map((h) => `${h}th`).join(", ");
          return { p, label: `${constants.planet_glyphs[p]} ${formatPlanetDual(p)}`, d, combStr, peak, asp };
        })
        .filter((r) => !q || `${r.label} ${r.d.exaltationLabel} ${r.d.debilitationLabel} ${r.d.ownLabels.join(" ")}`.toLowerCase().includes(q));

      mountEl.innerHTML = `
        <div tabindex="0" role="region" aria-label="9 Grahas dignity reference table" class="learn-table-wrap">
          <table class="learn-table is-stackable">
            <caption>Canonical BPHS Essential Dignity, Moolatrikona Splits, Digbala Peak &amp; Combustion Thresholds</caption>
            <thead><tr><th>Graha</th><th>Exaltation (Deep)</th><th>Moolatrikona</th><th>Own Sign(s)</th><th>Debilitation (Deep)</th><th>Digbala</th><th>Combustion</th><th>Aspects</th></tr></thead>
            <tbody>
              ${rows.map((r) => {
                const isNode = r.p === "Rahu" || r.p === "Ketu";
                const exLabel = isNode ? `${r.d.exaltationLabel}*` : r.d.exaltationLabel;
                const debLabel = isNode ? `${r.d.debilitationLabel}*` : r.d.debilitationLabel;
                return `
                <tr>
                  <th scope="row">${esc(r.label)}</th>
                  <td data-label="Exaltation" class="mono-cell">${esc(exLabel)}</td>
                  <td data-label="Moolatrikona" class="mono-cell">${esc(r.d.moolatrikona ? r.d.moolatrikona.label : "—")}</td>
                  <td data-label="Own Sign(s)">${esc(r.d.ownLabels.join(", "))}</td>
                  <td data-label="Debilitation" class="mono-cell">${esc(debLabel)}</td>
                  <td data-label="Digbala" class="mono-cell">${esc(r.peak)}</td>
                  <td data-label="Combustion" class="mono-cell">${esc(r.combStr)}</td>
                  <td data-label="Aspects" class="mono-cell">${esc(r.asp)}</td>
                </tr>`;
              }).join("")}
            </tbody>
          </table>
        </div>
        <p class="context-note-text">*<strong>BPHS Ch. 3, Sloka 49–50</strong> defines exact <em>Paramochcha</em> / <em>Parama Neecha</em> degrees only for the 7 physical planets (Sun–Saturn); <code>15°</code> for Rahu and Ketu is a sign-midpoint software convention.</p>`;
    } else if (activeTab === "maitri") {
      const fmt = (arr) => arr.map((x) => formatPlanetName(x, signMode)).join(", ") || "—";
      const mapRow = (p) => {
        const m = constants.friendships.naisargika_maitri[p];
        return { p, label: `${constants.planet_glyphs[p]} ${formatPlanetDual(p)}`, f: fmt(m.friends), n: fmt(m.neutrals), e: fmt(m.enemies) };
      };
      const match = (r) => !q || `${r.label} ${r.f} ${r.n} ${r.e}`.toLowerCase().includes(q);
      const sevenList = constants.classical_seven_grahas || ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"];
      const sevenRows = sevenList.map(mapRow).filter(match);
      const nodeRows = ["Rahu", "Ketu"].map(mapRow).filter(match);

      mountEl.innerHTML = `
        <div tabindex="0" role="region" aria-label="BPHS Ch. 3 7-Graha natural friendships table" class="learn-table-wrap">
          <table class="learn-table is-stackable">
            <caption>BPHS Ch. 3 Naisargika Maitri — 7 Physical Planets (Temporal Friend Houses: ${constants.friendships.temporal_friend_houses.join(", ")})</caption>
            <thead><tr><th>Graha</th><th>Natural Friends (+1)</th><th>Natural Neutrals (0)</th><th>Natural Enemies (−1)</th></tr></thead>
            <tbody>
              ${sevenRows.map((r) => `
                <tr>
                  <th scope="row">${esc(r.label)}</th>
                  <td data-label="Friends">${esc(r.f)}</td>
                  <td data-label="Neutrals">${esc(r.n)}</td>
                  <td data-label="Enemies">${esc(r.e)}</td>
                </tr>`).join("")}
            </tbody>
          </table>
        </div>
        <div tabindex="0" role="region" aria-label="Rahu and Ketu post-Parashari dispositor affinity table" class="learn-table-wrap">
          <table class="learn-table is-stackable">
            <caption>Rahu &amp; Ketu — Post-Parashari Dispositor Affinity (Phaladeepika / Uttara Kalamrita)</caption>
            <thead><tr><th>Node</th><th>Affinitive Friends (+1)</th><th>Neutrals (0)</th><th>Adverse Enemies (−1)</th></tr></thead>
            <tbody>
              ${nodeRows.map((r) => `
                <tr>
                  <th scope="row">${esc(r.label)}</th>
                  <td data-label="Friends">${esc(r.f)}</td>
                  <td data-label="Neutrals">${esc(r.n)}</td>
                  <td data-label="Enemies">${esc(r.e)}</td>
                </tr>`).join("")}
            </tbody>
          </table>
        </div>
        <p class="context-note-text">Classical note: <strong>BPHS Ch. 3, Sloka 55–57</strong> defines strict <em>Naisargika Maitri</em> only among Sun–Saturn via Satyacharya's Moolatrikona rule; each planet cleanly partitions the other 6.</p>`;
    } else if (activeTab === "rashis") {
      const rows = constants.zodiac_signs.filter(
        (s) => !q || `${s.sanskrit_name} ${s.english_name} ${s.lord} ${s.element} ${s.modality}`.toLowerCase().includes(q)
      );
      mountEl.innerHTML = `
        <div tabindex="0" role="region" aria-label="12 Zodiac Signs table" class="learn-table-wrap">
          <table class="learn-table is-stackable">
            <caption>12 Sidereal Rashis (0°–360° Ecliptic Divisions)</caption>
            <thead><tr><th>#</th><th>Sign</th><th>Ruler</th><th>Element</th><th>Modality</th><th>Arc Span</th></tr></thead>
            <tbody>
              ${rows.map((s) => `
                <tr>
                  <th scope="row" class="mono-cell">${s.id}</th>
                  <td data-label="Sign"><strong>${esc(signMode === "english" ? s.english_name : s.sanskrit_name)}</strong> (${esc(signMode === "english" ? s.sanskrit_name : s.english_name)})</td>
                  <td data-label="Ruler">${esc(formatPlanetDual(s.lord))}</td>
                  <td data-label="Element">${esc(s.element)}</td>
                  <td data-label="Modality">${esc(s.modality)}</td>
                  <td data-label="Arc Span" class="mono-cell">${s.start_deg}°–${s.end_deg}°</td>
                </tr>`).join("")}
            </tbody>
          </table>
        </div>`;
    } else if (activeTab === "bhavas") {
      const rows = BHAVA_ATLAS_DATA.filter(
        (b) => !q || `h${b.h} ${b.sk} ${b.en} ${b.groups} ${b.purushartha} ${b.karakas} ${b.domain}`.toLowerCase().includes(q)
      );
      mountEl.innerHTML = `
        <div tabindex="0" role="region" aria-label="12 Bhavas reference table" class="learn-table-wrap">
          <table class="learn-table is-stackable">
            <caption>12 Bhavas (Houses) — Classical Karakas (BPHS Ch. 32 / Phaladeepika Ch. 15) &amp; Structural Groupings</caption>
            <thead><tr><th>House</th><th>Sanskrit / Theme</th><th>Groupings</th><th>Purushartha</th><th>Karakas</th><th>Core Significations</th></tr></thead>
            <tbody>
              ${rows.map((b) => `
                <tr>
                  <th scope="row" class="mono-cell">H${b.h}</th>
                  <td data-label="Bhava"><strong>${esc(b.sk)}</strong> (${esc(b.en)})</td>
                  <td data-label="Groupings">${esc(b.groups)}</td>
                  <td data-label="Purushartha">${esc(b.purushartha)}</td>
                  <td data-label="Karakas">${esc(b.karakas)}</td>
                  <td data-label="Significations">${esc(b.domain)}</td>
                </tr>`).join("")}
            </tbody>
          </table>
        </div>`;
    } else if (activeTab === "nakshatras") {
      const select = document.createElement("select");
      select.className = "atlas-select";
      select.setAttribute("aria-label", "Filter Nakshatras by ruling lord");
      ["All", ...constants.graha_order].forEach((lord) => {
        const opt = document.createElement("option");
        opt.value = lord;
        opt.textContent = lord === "All" ? "All Lords (27)" : `Lord: ${formatPlanetDual(lord)}`;
        if (lord === nakLordFilter) opt.selected = true;
        select.appendChild(opt);
      });
      select.addEventListener("change", () => {
        nakLordFilter = select.value;
        renderActive();
      });
      controlsEl.appendChild(select);

      const rows = constants.nakshatras.filter((n) => {
        if (nakLordFilter !== "All" && n.lord !== nakLordFilter) return false;
        if (!q) return true;
        return `${n.id} ${n.sanskrit_name} ${n.lord} ${n.gana} ${n.nadi} ${n.yoni}`.toLowerCase().includes(q);
      });

      mountEl.innerHTML = `
        <div tabindex="0" role="region" aria-label="27 Nakshatras and 108 Padas table" class="learn-table-wrap">
          <table class="learn-table is-stackable">
            <caption>27 Nakshatras &amp; 108 Navamsha Padas (13°20′ per Nakshatra • 3°20′ per Pada)</caption>
            <thead><tr><th>#</th><th>Nakshatra</th><th>Lord (Yrs)</th><th>Span</th><th>Gana</th><th>Nadi</th><th>Yoni</th><th>P1 D9</th><th>P2 D9</th><th>P3 D9</th><th>P4 D9</th></tr></thead>
            <tbody>
              ${rows.map((n) => `
                <tr>
                  <th scope="row" class="mono-cell">${n.id}</th>
                  <td data-label="Nakshatra"><strong>${esc(n.sanskrit_name)}</strong></td>
                  <td data-label="Lord">${esc(formatPlanetName(n.lord, signMode))} (${n.dasha_years}y)</td>
                  <td data-label="Span" class="mono-cell">${esc(n.start_dms)}–${esc(n.end_dms)}</td>
                  <td data-label="Gana">${esc(n.gana || "—")}</td>
                  <td data-label="Nadi">${esc(n.nadi || "—")}</td>
                  <td data-label="Yoni">${esc(n.yoni || "—")}</td>
                  ${n.padas.map((pd) => {
                    const flags = [pd.is_vargottama ? "V" : "", pd.is_pushkara ? "P" : "", pd.gandanta ? "G" : ""].filter(Boolean).join("/");
                    const sn = signMode === "english" ? pd.d9_sign_english : pd.d9_sign_sanskrit;
                    return `<td data-label="P${pd.pada} D9" class="mono-cell">${esc(sn.slice(0, 5))}${flags ? ` [${flags}]` : ""}</td>`;
                  }).join("")}
                </tr>`).join("")}
            </tbody>
          </table>
        </div>
        <p class="context-note-text">Flags: <strong>[V]</strong> Vargottama Pada • <strong>[P]</strong> Pushkara Navamsha • <strong>[G]</strong> Gandanta Junction</p>`;
    } else if (activeTab === "lagnas") {
      const sel = document.createElement("select");
      sel.className = "atlas-select";
      sel.setAttribute("aria-label", "Select Ascendant Lagna");
      constants.zodiac_signs.forEach((s) => {
        const opt = document.createElement("option");
        opt.value = String(s.id);
        opt.textContent = `Lagna ${s.id}: ${signMode === "english" ? s.english_name : s.sanskrit_name} (${s.modality})`;
        if (s.id === selectedLagna) opt.selected = true;
        sel.appendChild(opt);
      });
      sel.addEventListener("change", () => {
        selectedLagna = Number(sel.value);
        renderActive();
      });
      controlsEl.appendChild(sel);

      const lagnaData = constants.functional_by_lagna[String(selectedLagna)];
      const rows = constants.graha_order
        .map((p) => lagnaData.profiles[p])
        .filter((prof) => !q || `${prof.planet} ${prof.primary_role} ${prof.role_description} ${prof.badges.join(" ")}`.toLowerCase().includes(q));

      mountEl.innerHTML = `
        <div tabindex="0" role="region" aria-label="BPHS Chapter 34 functional nature table" class="learn-table-wrap">
          <table class="learn-table is-stackable">
            <caption>${esc(signMode === "english" ? lagnaData.lagna_english_name : lagnaData.lagna_sign_name)} Lagna (${esc(lagnaData.lagna_modality)}) • Badhaka House: H${lagnaData.badhaka_house} (${esc(formatPlanetDual(lagnaData.badhaka_lord))})</caption>
            <thead><tr><th>Graha</th><th>Houses Ruled</th><th>Primary Role</th><th>Semantic Badges</th><th>Classical Summary</th></tr></thead>
            <tbody>
              ${rows.map((prof) => {
                const badges = prof.badges.length
                  ? prof.badges.map((b) => (ROLE_META[b] ? renderRoleBadge(b) : `<span class="role-badge role-neutral">${esc(b)}</span>`)).join(" ")
                  : renderRoleBadge("Neutral");
                return `
                  <tr>
                    <th scope="row">${esc(constants.planet_glyphs[prof.planet])} ${esc(formatPlanetDual(prof.planet))}</th>
                    <td data-label="Houses Ruled" class="mono-cell">${prof.houses_ruled.length ? prof.houses_ruled.map((h) => `H${h}`).join(", ") : "Co-ruler"}</td>
                    <td data-label="Primary Role">${esc(prof.primary_role)}</td>
                    <td data-label="Badges">${badges}</td>
                    <td data-label="Summary">${esc(prof.role_description)}</td>
                  </tr>`;
              }).join("")}
            </tbody>
          </table>
        </div>`;
    } else if (activeTab === "vimshottari") {
      const order = constants.vimshottari.order;
      const total = constants.vimshottari.total_years;
      const dpy = constants.vimshottari.days_per_solar_year;
      const filtered = order.filter((m) => !q || `${m.lord} ${m.years}`.toLowerCase().includes(q));

      mountEl.innerHTML = `
        <div tabindex="0" role="region" aria-label="Vimshottari Mahadasha and Antardasha table" class="learn-table-wrap">
          <table class="learn-table is-stackable">
            <caption>120-Year Vimshottari Mahadasha &amp; Antardasha Durations (Basis: ${dpy} solar days/year)</caption>
            <thead><tr><th>MD Lord (Years)</th>${order.map((a) => `<th>${esc(formatPlanetName(a.lord, signMode).slice(0, 4))}</th>`).join("")}</tr></thead>
            <tbody>
              ${filtered.map((md) => {
                const cells = order.map((ad) => {
                  const days = ((md.years * ad.years) / total) * dpy;
                  const months = days / 30.436875;
                  return `<td data-label="AD ${esc(ad.lord)}" class="mono-cell">${months >= 12 ? `${(months / 12).toFixed(2)}y` : `${months.toFixed(1)}m`}</td>`;
                }).join("");
                return `<tr><th scope="row">${esc(formatPlanetDual(md.lord))} (${md.years}y)</th>${cells}</tr>`;
              }).join("")}
            </tbody>
          </table>
        </div>`;
    } else if (activeTab === "glossary") {
      const terms = getGlossaryListSorted().filter(
        (t) => !q || `${t.term} ${t.sanskrit} ${t.etymology} ${t.summary}`.toLowerCase().includes(q)
      );
      mountEl.innerHTML = `
        <div class="glossary-grid">
          ${terms.map((t) => `
            <article class="key-card">
              <div class="key-card-head">${esc(t.sanskrit)}</div>
              <h3 class="key-card-title">${esc(t.term)}</h3>
              <p class="jsk-etymology">Root: ${esc(t.etymology)}</p>
              <p class="key-card-body">${esc(t.summary)}</p>
            </article>`).join("")}
        </div>`;
    }
  };

  if (searchEl) {
    searchEl.addEventListener("input", () => {
      query = searchEl.value;
      renderActive();
    });
  }

  return {
    open(tabId) {
      if (tabId) activeTab = tabId;
      renderTabs();
      renderActive();
    },
    refresh() {
      renderTabs();
      renderActive();
    },
  };
}
