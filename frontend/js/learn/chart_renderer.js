/**
 * Client-side North Indian Diamond & South Indian Grid SVG chart renderer for `/learn`.
 * Uses semantic zero-blue CSS tokens (`--ray-parashari-7th`, `--ray-parashari-vishesha`,
 * `--ray-jaimini-rashi`) and reacts live to chartStyle, signMode, and themeMode toggles.
 */

import { formatSignName, getPlanetShortLabel } from "./data_core.js";

const SVG_NS = "http://www.w3.org/2000/svg";

const NORTH_POLYGONS = {
  1: "400,0 600,200 400,400 200,200",
  2: "0,0 400,0 200,200",
  3: "0,0 200,200 0,400",
  4: "200,200 400,400 200,600 0,400",
  5: "0,400 200,600 0,800",
  6: "0,800 200,600 400,800",
  7: "200,600 400,400 600,600 400,800",
  8: "400,800 600,600 800,800",
  9: "800,800 600,600 800,400",
  10: "400,400 600,200 800,400 600,600",
  11: "800,0 800,400 600,200",
  12: "400,0 800,0 600,200",
};

const NORTH_CENTERS = {
  1: { x: 400, y: 185 },
  2: { x: 200, y: 80 },
  3: { x: 80, y: 200 },
  4: { x: 195, y: 400 },
  5: { x: 80, y: 600 },
  6: { x: 200, y: 720 },
  7: { x: 400, y: 615 },
  8: { x: 600, y: 720 },
  9: { x: 720, y: 600 },
  10: { x: 605, y: 400 },
  11: { x: 720, y: 200 },
  12: { x: 600, y: 80 },
};

const NORTH_SIGN_POS = {
  1: { x: 400, y: 362 },
  2: { x: 200, y: 165 },
  3: { x: 160, y: 204 },
  4: { x: 358, y: 404 },
  5: { x: 160, y: 604 },
  6: { x: 200, y: 642 },
  7: { x: 400, y: 444 },
  8: { x: 600, y: 642 },
  9: { x: 640, y: 604 },
  10: { x: 442, y: 404 },
  11: { x: 640, y: 204 },
  12: { x: 600, y: 165 },
};

const SOUTH_CELLS = {
  12: { col: 0, row: 0 },
  1: { col: 1, row: 0 },
  2: { col: 2, row: 0 },
  3: { col: 3, row: 0 },
  4: { col: 3, row: 1 },
  5: { col: 3, row: 2 },
  6: { col: 3, row: 3 },
  7: { col: 2, row: 3 },
  8: { col: 1, row: 3 },
  9: { col: 0, row: 3 },
  10: { col: 0, row: 2 },
  11: { col: 0, row: 1 },
};

function svgEl(tag, attrs = {}) {
  const el = document.createElementNS(SVG_NS, tag);
  for (const [k, v] of Object.entries(attrs)) {
    el.setAttribute(k, String(v));
  }
  return el;
}

function getPalette(themeMode) {
  const isDark = themeMode === "dark";
  return {
    bg: isDark ? "#181614" : "#FAF8F5",
    line: isDark ? "#574E45" : "#8E8477",
    outerLine: isDark ? "#F59E0B" : "#B45309",
    highlightFill: isDark ? "rgba(245, 158, 11, 0.16)" : "rgba(180, 83, 9, 0.12)",
    targetFill: isDark ? "rgba(134, 239, 172, 0.13)" : "rgba(22, 101, 52, 0.10)",
    textPrimary: isDark ? "#F5F2EB" : "#1C1917",
    textMuted: isDark ? "#BDB7AE" : "#57534E",
    accent: isDark ? "#F59E0B" : "#B45309",
    ray7: isDark ? "#F59E0B" : "#B45309",
    rayVishesha: isDark ? "#F87171" : "#991B1B",
    rayJaimini: isDark ? "#86EFAC" : "#166534",
  };
}

let _svgUidCounter = 0;

/**
 * Renders a North or South Indian SVG chart into a container element.
 * @param {object} config
 * @param {number} config.ascSignId - 1..12
 * @param {Array<{planet: string, signId: number, note?: string}>} config.placements
 * @param {Array<number>} [config.highlightHouses] - 1..12
 * @param {Array<{fromHouse: number, toHouse: number, type: '7th'|'vishesha'|'jaimini'}>} [config.rays]
 * @param {string} [config.centerTitle]
 * @param {string} [config.centerSubtitle]
 * @param {object} options - { chartStyle, signMode, themeMode, constants }
 */
export function renderAstroChartSvg(config, options) {
  const { chartStyle = "north", signMode = "sanskrit", themeMode = "light", constants } = options;
  const ascSignId = config.ascSignId || 1;
  const placements = config.placements || [];
  const highlightSet = new Set(config.highlightHouses || []);
  const rays = config.rays || [];
  const targetHouses = new Set(rays.map((r) => r.toHouse));
  const pal = getPalette(themeMode);
  const uid = `learn-svg-${++_svgUidCounter}`;

  const svg = svgEl("svg", {
    viewBox: "0 0 800 800",
    role: "img",
    "aria-label": config.ariaLabel || config.centerTitle || "Vedic chart diagram",
  });

  const defs = svgEl("defs");
  const addMarker = (id, color) => {
    const m = svgEl("marker", {
      id,
      viewBox: "0 0 10 10",
      refX: "8",
      refY: "5",
      markerWidth: "6",
      markerHeight: "6",
      orient: "auto-start-reverse",
    });
    m.appendChild(svgEl("path", { d: "M 0 1 L 10 5 L 0 9 z", fill: color }));
    defs.appendChild(m);
  };
  addMarker(`${uid}-m7`, pal.ray7);
  addMarker(`${uid}-mv`, pal.rayVishesha);
  addMarker(`${uid}-mj`, pal.rayJaimini);
  svg.appendChild(defs);

  svg.appendChild(svgEl("rect", { x: 0, y: 0, width: 800, height: 800, fill: pal.bg, rx: 14 }));

  const signToHouse = {};
  const houseToSign = {};
  for (let h = 1; h <= 12; h += 1) {
    const sId = ((ascSignId + h - 2) % 12) + 1;
    houseToSign[h] = sId;
    signToHouse[sId] = h;
  }

  const byHouse = {};
  for (let h = 1; h <= 12; h += 1) byHouse[h] = [];
  for (const pl of placements) {
    const h = pl.house || signToHouse[pl.signId];
    if (h >= 1 && h <= 12) byHouse[h].push(pl);
  }

  const anchorPointForHouse = (h) => {
    if (chartStyle === "north") return NORTH_CENTERS[h];
    const sId = houseToSign[h];
    const c = SOUTH_CELLS[sId];
    return { x: c.col * 200 + 100, y: c.row * 200 + 100 };
  };

  if (chartStyle === "north") {
    for (let h = 1; h <= 12; h += 1) {
      const fill = highlightSet.has(h)
        ? pal.highlightFill
        : targetHouses.has(h)
        ? pal.targetFill
        : "none";
      svg.appendChild(svgEl("polygon", { points: NORTH_POLYGONS[h], fill, stroke: "none" }));
    }

    // Diamond Geometry
    svg.appendChild(svgEl("rect", { x: 2, y: 2, width: 796, height: 796, fill: "none", stroke: pal.outerLine, "stroke-width": 4, rx: 10 }));
    svg.appendChild(svgEl("line", { x1: 0, y1: 0, x2: 800, y2: 800, stroke: pal.line, "stroke-width": 2.2 }));
    svg.appendChild(svgEl("line", { x1: 800, y1: 0, x2: 0, y2: 800, stroke: pal.line, "stroke-width": 2.2 }));
    svg.appendChild(svgEl("polygon", { points: "400,0 800,400 400,800 0,400", fill: "none", stroke: pal.outerLine, "stroke-width": 2.8 }));

    for (let h = 1; h <= 12; h += 1) {
      const sp = NORTH_SIGN_POS[h];
      const sNum = svgEl("text", {
        x: sp.x,
        y: sp.y,
        "text-anchor": "middle",
        "dominant-baseline": "middle",
        fill: pal.accent,
        "font-family": "JetBrains Mono, monospace",
        "font-size": "24",
        "font-weight": "700",
      });
      sNum.textContent = String(houseToSign[h]);
      svg.appendChild(sNum);

      const pt = NORTH_CENTERS[h];
      const list = byHouse[h];
      if (list.length === 0 && h === 1 && !placements.length) {
        const lbl = svgEl("text", {
          x: pt.x,
          y: pt.y,
          "text-anchor": "middle",
          fill: pal.textMuted,
          "font-family": "Cinzel, serif",
          "font-size": "24",
          "font-weight": "700",
        });
        lbl.textContent = signMode === "english" ? "ASC / H1" : "LAGNA";
        svg.appendChild(lbl);
      } else {
        const startY = pt.y - ((list.length - 1) * 19);
        list.forEach((pl, idx) => {
          const glyph = constants.planet_glyphs[pl.planet] || "";
          const short = getPlanetShortLabel(pl.planet, signMode);
          const t = svgEl("text", {
            x: pt.x,
            y: startY + idx * 38,
            "text-anchor": "middle",
            "dominant-baseline": "middle",
            fill: pal.textPrimary,
            "font-family": "JetBrains Mono, monospace",
            "font-size": "28",
            "font-weight": "800",
          });
          t.textContent = `${glyph} ${short}${pl.note ? " " + pl.note : ""}`;
          svg.appendChild(t);
        });
      }
    }
  } else {
    // South Indian Fixed-Sign Grid
    for (let sId = 1; sId <= 12; sId += 1) {
      const c = SOUTH_CELLS[sId];
      const h = signToHouse[sId];
      const fill = highlightSet.has(h)
        ? pal.highlightFill
        : targetHouses.has(h)
        ? pal.targetFill
        : "none";
      svg.appendChild(svgEl("rect", { x: c.col * 200, y: c.row * 200, width: 200, height: 200, fill, stroke: pal.line, "stroke-width": 2.2 }));

      if (h === 1) {
        svg.appendChild(svgEl("line", { x1: c.col * 200, y1: c.row * 200 + 36, x2: c.col * 200 + 36, y2: c.row * 200, stroke: pal.outerLine, "stroke-width": 4 }));
        svg.appendChild(svgEl("line", { x1: c.col * 200, y1: c.row * 200 + 50, x2: c.col * 200 + 50, y2: c.row * 200, stroke: pal.outerLine, "stroke-width": 2.5 }));
      }

      const sLabel = svgEl("text", {
        x: c.col * 200 + 14,
        y: c.row * 200 + 26,
        fill: pal.accent,
        "font-family": "JetBrains Mono, monospace",
        "font-size": "18",
        "font-weight": "700",
      });
      sLabel.textContent = formatSignName(sId, signMode, constants).slice(0, 9);
      svg.appendChild(sLabel);

      const hLabel = svgEl("text", {
        x: c.col * 200 + 186,
        y: c.row * 200 + 26,
        "text-anchor": "end",
        fill: pal.textMuted,
        "font-family": "JetBrains Mono, monospace",
        "font-size": "16",
      });
      hLabel.textContent = `H${h}`;
      svg.appendChild(hLabel);

      const list = byHouse[h];
      const cx = c.col * 200 + 100;
      const startY = c.row * 200 + 105 - ((list.length - 1) * 18);
      list.forEach((pl, idx) => {
        const glyph = constants.planet_glyphs[pl.planet] || "";
        const short = getPlanetShortLabel(pl.planet, signMode);
        const t = svgEl("text", {
          x: cx,
          y: startY + idx * 36,
          "text-anchor": "middle",
          "dominant-baseline": "middle",
          fill: pal.textPrimary,
          "font-family": "JetBrains Mono, monospace",
          "font-size": "26",
          "font-weight": "800",
        });
        t.textContent = `${glyph} ${short}${pl.note ? " " + pl.note : ""}`;
        svg.appendChild(t);
      });
    }

    // Outer frame
    svg.appendChild(svgEl("rect", { x: 2, y: 2, width: 796, height: 796, fill: "none", stroke: pal.outerLine, "stroke-width": 4, rx: 10 }));
  }

  // Semantic Drishti Rays (drawn before South center HUD so rays pass cleanly underneath)
  for (const ray of rays) {
    const a = anchorPointForHouse(ray.fromHouse);
    const b = anchorPointForHouse(ray.toHouse);
    const dx = b.x - a.x;
    const dy = b.y - a.y;
    const len = Math.hypot(dx, dy) || 1;
    const padStart = 38;
    const padEnd = 42;
    const x1 = a.x + (dx / len) * padStart;
    const y1 = a.y + (dy / len) * padStart;
    const x2 = b.x - (dx / len) * padEnd;
    const y2 = b.y - (dy / len) * padEnd;

    let stroke = pal.ray7;
    let strokeWidth = 4;
    let dash = "";
    let markerEnd = `url(#${uid}-m7)`;

    if (ray.type === "vishesha") {
      stroke = pal.rayVishesha;
      strokeWidth = 5;
      markerEnd = `url(#${uid}-mv)`;
    } else if (ray.type === "jaimini") {
      stroke = pal.rayJaimini;
      strokeWidth = 4;
      dash = "12 7";
      markerEnd = `url(#${uid}-mj)`;
    }

    const attrs = {
      x1: x1.toFixed(1),
      y1: y1.toFixed(1),
      x2: x2.toFixed(1),
      y2: y2.toFixed(1),
      stroke,
      "stroke-width": strokeWidth,
      "marker-end": markerEnd,
      opacity: "0.92",
    };
    if (dash) attrs["stroke-dasharray"] = dash;
    svg.appendChild(svgEl("line", attrs));
  }

  // South Indian center HUD backdrop + labels drawn ABOVE rays for crisp legibility
  if (chartStyle === "south") {
    svg.appendChild(svgEl("rect", {
      x: 220,
      y: 342,
      width: 360,
      height: 116,
      rx: 12,
      fill: pal.bg,
      stroke: pal.line,
      "stroke-width": 1.6,
    }));
    const titleEl = svgEl("text", {
      x: 400,
      y: 386,
      "text-anchor": "middle",
      fill: pal.outerLine,
      "font-family": "Cinzel, serif",
      "font-size": "26",
      "font-weight": "800",
    });
    titleEl.textContent = config.centerTitle || "South Grid";
    svg.appendChild(titleEl);

    if (config.centerSubtitle) {
      const subEl = svgEl("text", {
        x: 400,
        y: 422,
        "text-anchor": "middle",
        fill: pal.textMuted,
        "font-family": "JetBrains Mono, monospace",
        "font-size": "17",
      });
      subEl.textContent = config.centerSubtitle;
      svg.appendChild(subEl);
    }
  }

  return svg;
}
