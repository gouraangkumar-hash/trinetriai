"""Automated verification suite for `/learn` Jyotish Academy (Blueprint v1.1, Phase 1).

Audits:
1. Byte-for-byte parity between live Python engines and `frontend/data/learn_constants.json`.
2. `/learn` and `/api/learn/constants` routes, cross-page nav links, and env-gated cache headers.
3. Stateless decoupling (no Studio chart/scrubber coupling), clean code, and lazy `import()` split.
4. Zero-blue/zero-cyan palette audit, `#F59E0B` Light Mode ban, and WCAG 2.1 AA contrast ratios.
5. ES module syllabus/lesson schema integrity (10 modules / 44 lessons) and glossary coverage.
6. 72-point client-side JS vs. Python engine math boundary parity via Node.js.
"""

from __future__ import annotations

import colorsys
import json
import re
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Tuple

import pytest
from starlette.testclient import TestClient

from core.astro_utils import (
    get_gandanta_status,
    get_nakshatra_placement,
    is_pushkara_navamsha,
)
from core.constants import PlanetEnum
from engines.dignity import DignityEngine
from engines.friendships import FriendshipEngine
from engines.parashari import (
    DAYS_PER_SOLAR_YEAR,
    VargaChartEngine,
    VargaType,
    VimshottariDashaEngine,
)
from main import app
from scripts.export_learn_constants import (
    DEFAULT_OUTPUT_PATH,
    build_learn_constants_payload,
    serialize_learn_constants,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
FRONTEND_DIR = REPO_ROOT / "frontend"
LEARN_HTML = FRONTEND_DIR / "learn.html"
LEARN_CSS = FRONTEND_DIR / "css" / "learn.css"
LEARN_JS_DIR = FRONTEND_DIR / "js" / "learn"

client = TestClient(app)


# --- Color & WCAG Contrast Helpers ---

def _hex_to_rgb01(hex_color: str) -> Tuple[float, float, float]:
    h = hex_color.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0


def _relative_luminance(hex_color: str) -> float:
    def _lin(c: float) -> float:
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = _hex_to_rgb01(hex_color)
    return 0.2126 * _lin(r) + 0.7152 * _lin(g) + 0.0722 * _lin(b)


def _contrast_ratio(c1: str, c2: str) -> float:
    l1 = _relative_luminance(c1)
    l2 = _relative_luminance(c2)
    lighter, darker = max(l1, l2), min(l1, l2)
    return (lighter + 0.05) / (darker + 0.05)


def _extract_css_block(css_text: str, selector: str) -> str:
    pattern = rf"{re.escape(selector)}\s*\{{([^}}]*)\}}"
    match = re.search(pattern, css_text, flags=re.DOTALL)
    assert match, f"Missing CSS block for {selector}"
    return match.group(1)


def _parse_css_vars(block: str) -> Dict[str, str]:
    vars_map: Dict[str, str] = {}
    for name, val in re.findall(r"(--[a-z0-9-]+)\s*:\s*([^;]+);", block):
        vars_map[name] = val.strip()
    return vars_map


# --- 1. Single Source of Truth Parity ---

def test_learn_constants_json_matches_python_engines_byte_for_byte():
    """Generated JSON snapshot must match live Python engines byte-for-byte."""
    assert DEFAULT_OUTPUT_PATH.exists(), "Run `python -m scripts.export_learn_constants`"
    actual = DEFAULT_OUTPUT_PATH.read_text(encoding="utf-8")
    expected = serialize_learn_constants()
    assert actual == expected


def test_api_learn_constants_endpoint_matches_exporter():
    """GET /api/learn/constants must match the exporter payload exactly."""
    res = client.get("/api/learn/constants")
    assert res.status_code == 200
    assert res.json() == build_learn_constants_payload()


# --- 2. Routes, Nav Links & Environment-Gated Cache Headers ---

def test_learn_page_route_and_cross_page_nav(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv("TRINETRI_ENV", raising=False)
    monkeypatch.delenv("TRINETRI_DEBUG", raising=False)

    res_learn = client.get("/learn")
    assert res_learn.status_code == 200
    assert "TrinetriAI Jyotish Academy" in res_learn.text
    assert 'type="module"' in res_learn.text
    assert "/static/js/learn/app.js" in res_learn.text

    # Production default: cacheable with ETag, no `no-store`
    cc_prod = res_learn.headers.get("cache-control", "")
    assert "public" in cc_prod
    assert "max-age=" in cc_prod
    assert "no-store" not in cc_prod
    assert "etag" in res_learn.headers

    res_static_prod = client.get("/static/js/learn/app.js")
    assert res_static_prod.status_code == 200
    cc_static_prod = res_static_prod.headers.get("cache-control", "")
    assert "public" in cc_static_prod
    assert "max-age=" in cc_static_prod
    assert "etag" in res_static_prod.headers

    # Dev/debug mode: strict no-cache
    monkeypatch.setenv("TRINETRI_DEBUG", "1")
    res_learn_dev = client.get("/learn")
    assert res_learn_dev.status_code == 200
    assert res_learn_dev.headers.get("cache-control") == "no-cache, no-store, must-revalidate"

    res_static_dev = client.get("/static/js/learn/app.js")
    assert "no-cache" in res_static_dev.headers.get("cache-control", "")

    # Cross-page navigation pills
    assert 'href="/learn"' in client.get("/").text
    assert 'href="/learn"' in client.get("/compatibility").text


# --- 3. Stateless Decoupling, Clean Code & Lazy Import Split ---

def test_learn_assets_stateless_clean_and_lazy_loaded():
    files = [LEARN_HTML, LEARN_CSS, *sorted(LEARN_JS_DIR.rglob("*.js"))]
    banned_patterns = ("trinetri_studio_chart", "scrub-", "scrubber", "# TODO", "// TODO", "FIXME", "console.log(")
    for fp in files:
        text = fp.read_text(encoding="utf-8")
        for pat in banned_patterns:
            assert pat not in text, f"Forbidden token `{pat}` found in {fp}"

    app_js = (LEARN_JS_DIR / "app.js").read_text(encoding="utf-8")
    assert "import(" in app_js, "app.js must lazily import module chunks via dynamic import()"
    assert 'from "./modules/module_' not in app_js, "app.js must NOT eagerly import curriculum modules"


# --- 4. Zero-Blue / Zero-Cyan & WCAG 2.1 AA Contrast Audit ---

def test_learn_css_zero_blue_light_amber_rule_and_wcag_aa():
    css_text = LEARN_CSS.read_text(encoding="utf-8")
    all_hex = re.findall(r"#[0-9a-fA-F]{6}\b", css_text)
    assert all_hex, "Expected hex color definitions in learn.css"

    for hx in set(all_hex):
        r, g, b = _hex_to_rgb01(hx)
        h, _l, s = colorsys.rgb_to_hls(r, g, b)
        hue_deg = h * 360.0
        if s >= 0.12:
            assert not (175.0 <= hue_deg <= 265.0), f"Disallowed blue/cyan color {hx} (hue {hue_deg:.1f}°)"

    root_vars = _parse_css_vars(_extract_css_block(css_text, ":root"))
    dark_vars = _parse_css_vars(_extract_css_block(css_text, '[data-theme="dark"]'))

    # #F59E0B must NEVER appear in Light Mode :root
    for k, v in root_vars.items():
        assert "#f59e0b" not in v.lower(), f"Forbidden Light Mode #F59E0B in {k}: {v}"
    assert root_vars["--learn-accent"].lower() == "#b45309"
    assert dark_vars["--learn-accent"].lower() == "#f59e0b"

    # WCAG AA >= 4.5:1 on all 6 functional role badges (Light & Dark)
    roles = ("yogakaraka", "benefic", "malefic", "neutral", "maraka", "badhaka")
    for mode_name, vmap in (("light", root_vars), ("dark", dark_vars)):
        for role in roles:
            bg = vmap[f"--role-{role}-bg"]
            fg = vmap[f"--role-{role}-fg"]
            ratio = _contrast_ratio(bg, fg)
            assert ratio >= 4.5, f"{mode_name} role `{role}` contrast {ratio:.2f} < 4.5 ({fg} on {bg})"

    # WCAG AA non-text >= 3.0:1 on all 3 Drishti SVG rays vs canvas background
    for mode_name, vmap, canvas_hex in (("light", root_vars, "#FAF8F5"), ("dark", dark_vars, "#181614")):
        for ray_var in ("--ray-parashari-7th", "--ray-parashari-vishesha", "--ray-jaimini-rashi"):
            ray_hex = vmap[ray_var]
            ratio = _contrast_ratio(ray_hex, canvas_hex)
            assert ratio >= 3.0, f"{mode_name} ray `{ray_var}` contrast {ratio:.2f} < 3.0 ({ray_hex} on {canvas_hex})"


# --- 5. ES Module Schema Integrity & Glossary Coverage ---

def _run_node_module_script(js_source: str) -> dict:
    node_bin = shutil.which("node")
    assert node_bin is not None, "Node.js is required for ES module & math parity verification"
    proc = subprocess.run(
        [node_bin, "--input-type=module", "-e", js_source],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, f"Node check failed:\nSTDOUT: {proc.stdout}\nSTDERR: {proc.stderr}"
    return json.loads(proc.stdout)


def test_syllabus_modules_and_glossary_coverage_in_node():
    script = """
import { SYLLABUS_MODULES, TOTAL_MODULES, TOTAL_LESSONS } from "./frontend/js/learn/syllabus_index.js";
import { GLOSSARY_TERMS } from "./frontend/js/learn/glossary.js";
import { LESSONS as M1 } from "./frontend/js/learn/modules/module_01.js";
import { LESSONS as M2 } from "./frontend/js/learn/modules/module_02.js";
import { LESSONS as M3 } from "./frontend/js/learn/modules/module_03.js";
import { LESSONS as M4 } from "./frontend/js/learn/modules/module_04.js";
import { LESSONS as M5 } from "./frontend/js/learn/modules/module_05.js";

const allTerms = [];
const allLessons = { ...M1, ...M2, ...M3, ...M4, ...M5 };
const termRe = /\\{\\{term:([a-z0-9-]+)\\|[^}]+\\}\\}/g;

for (const [lid, lesson] of Object.entries(allLessons)) {
  const txt = JSON.stringify(lesson);
  let m;
  while ((m = termRe.exec(txt)) !== null) {
    allTerms.push({ lid, slug: m[1] });
  }
}

const missingTerms = allTerms.filter((t) => !GLOSSARY_TERMS[t.slug]);
const drillIssues = [];
for (const [lid, lesson] of Object.entries(allLessons)) {
  if (!Array.isArray(lesson.sections) || lesson.sections.length === 0) drillIssues.push(`${lid}:no-sections`);
  if (!Array.isArray(lesson.drills) || lesson.drills.length < 3) drillIssues.push(`${lid}:lt3-drills`);
  for (const d of (lesson.drills || [])) {
    if (!d.options.some((o) => o.id === d.correctOptionId)) drillIssues.push(`${lid}:${d.id}:bad-answer`);
  }
}

console.log(JSON.stringify({
  declaredModules: TOTAL_MODULES,
  actualModules: SYLLABUS_MODULES.length,
  declaredLessons: TOTAL_LESSONS,
  lessonCounts: SYLLABUS_MODULES.map((m) => m.lessons.length),
  liveModuleIds: SYLLABUS_MODULES.filter((m) => m.isAvailable).map((m) => m.id),
  m1Ids: Object.keys(M1),
  m2Ids: Object.keys(M2),
  m3Ids: Object.keys(M3),
  m4Ids: Object.keys(M4),
  m5Ids: Object.keys(M5),
  missingTerms,
  drillIssues,
  glossaryCount: Object.keys(GLOSSARY_TERMS).length,
}));
"""
    res = _run_node_module_script(script)
    assert res["declaredModules"] == 10
    assert res["actualModules"] == 10
    assert res["declaredLessons"] == 44
    assert res["lessonCounts"] == [3, 5, 4, 5, 5, 5, 3, 5, 4, 5]
    assert sum(res["lessonCounts"]) == 44
    assert res["liveModuleIds"] == ["m1", "m2", "m3", "m4", "m5"]
    assert res["m1Ids"] == ["m1-c1", "m1-c2", "m1-c3"]
    assert res["m2Ids"] == ["m2-c1", "m2-c2", "m2-c3", "m2-c4", "m2-c5"]
    assert res["m3Ids"] == ["m3-c1", "m3-c2", "m3-c3", "m3-c4"]
    assert res["m4Ids"] == ["m4-c1", "m4-c2", "m4-c3", "m4-c4", "m4-c5"]
    assert res["m5Ids"] == ["m5-c1", "m5-c2", "m5-c3", "m5-c4", "m5-c5"]
    assert res["missingTerms"] == [], f"Unregistered glossary terms: {res['missingTerms']}"
    assert res["drillIssues"] == [], f"Drill schema errors: {res['drillIssues']}"
    assert res["glossaryCount"] >= 80


# --- 6. 72-Point JS ↔ Python Engine Math Boundary Parity ---

def test_astro_math_boundary_parity_against_python_engines():
    boundary_angles = [0.0, 3.0, 40.0 / 3.0, 15.0, 20.0, 29.0 + 59.0 / 60.0]
    test_longitudes = [
        (sign_id - 1) * 30.0 + intra
        for sign_id in range(1, 13)
        for intra in boundary_angles
    ]
    assert len(test_longitudes) == 72

    dignity_cases = [
        ("Moon", 2, 0.0),
        ("Moon", 2, 3.0),
        ("Moon", 2, 3.01),
        ("Moon", 2, 15.0),
        ("Moon", 4, 10.0),
        ("Sun", 1, 10.0),
        ("Sun", 5, 10.0),
        ("Sun", 5, 20.0),
        ("Sun", 5, 25.0),
        ("Mercury", 6, 10.0),
        ("Mercury", 6, 15.0),
        ("Mercury", 6, 18.0),
        ("Mercury", 6, 20.0),
        ("Mercury", 6, 25.0),
        ("Mercury", 3, 12.0),
        ("Mars", 1, 6.0),
        ("Mars", 1, 18.0),
        ("Jupiter", 9, 5.0),
        ("Jupiter", 9, 15.0),
        ("Venus", 7, 10.0),
        ("Venus", 7, 20.0),
        ("Saturn", 11, 10.0),
        ("Saturn", 11, 25.0),
        ("Rahu", 2, 15.0),
        ("Ketu", 8, 15.0),
    ]

    maitri_cases = [
        ("Sun", 1, "Jupiter", 4),
        ("Sun", 1, "Saturn", 7),
        ("Moon", 2, "Mercury", 3),
        ("Mars", 1, "Mercury", 6),
        ("Jupiter", 9, "Venus", 11),
    ]

    js_payload = json.dumps({
        "longitudes": test_longitudes,
        "dignityCases": dignity_cases,
        "maitriCases": maitri_cases,
    })

    script = f"""
import fs from "node:fs";
import {{
  getNakshatraPlacement,
  calculateVargaSign,
  decimalToDms,
  getSignPlacement,
  isPushkaraNavamsha,
  getGandantaStatus,
  evaluateDignity,
  computePanchadhaMaitri,
  computeVimshottariBalanceAndAntardashas,
}} from "./frontend/js/learn/astro_math.js";

const constants = JSON.parse(fs.readFileSync("./frontend/data/learn_constants.json", "utf8"));
const input = {js_payload};

const points = input.longitudes.map((lon) => {{
  const signId = Math.floor(lon / 30.0) + 1;
  const intra = lon % 30.0;
    return {{
      lon,
      nak: getNakshatraPlacement(lon, constants),
      vargas: {{
        D1: calculateVargaSign(lon, "D1").sign_id,
        D2: calculateVargaSign(lon, "D2").sign_id,
        D3: calculateVargaSign(lon, "D3").sign_id,
        D4: calculateVargaSign(lon, "D4").sign_id,
        D7: calculateVargaSign(lon, "D7").sign_id,
        D9: calculateVargaSign(lon, "D9").sign_id,
        D10: calculateVargaSign(lon, "D10").sign_id,
        D12: calculateVargaSign(lon, "D12").sign_id,
        D16: calculateVargaSign(lon, "D16").sign_id,
        D20: calculateVargaSign(lon, "D20").sign_id,
        D24: calculateVargaSign(lon, "D24").sign_id,
        D27: calculateVargaSign(lon, "D27").sign_id,
        D30: calculateVargaSign(lon, "D30").sign_id,
        D40: calculateVargaSign(lon, "D40").sign_id,
        D45: calculateVargaSign(lon, "D45").sign_id,
        D60: calculateVargaSign(lon, "D60").sign_id,
      }},
      pushkara: isPushkaraNavamsha(signId, intra),
      gandanta: getGandantaStatus(signId, intra),
      vim: computeVimshottariBalanceAndAntardashas(lon, constants),
    }};
}});

const dignities = input.dignityCases.map(([planet, signId, deg]) =>
  evaluateDignity(planet, signId, deg, constants)
);

const maitris = input.maitriCases.map(([sP, sS, tP, tS]) =>
  computePanchadhaMaitri(sP, sS, tP, tS, constants).compoundScore
);

const dmsRollover = decimalToDms(10 + 59.996 / 3600).formatted;
const signClampDeg = getSignPlacement(29.9999999, constants).dms.degrees;
console.log(JSON.stringify({{ points, dignities, maitris, dmsRollover, signClampDeg }}));
"""
    js_res = _run_node_module_script(script)
    sample_dt = datetime(2000, 1, 1, 0, 0, 0, tzinfo=timezone.utc)

    for idx, lon in enumerate(test_longitudes):
        jp = js_res["points"][idx]
        sign_id = int(lon // 30.0) + 1
        intra = lon % 30.0

        py_nak = get_nakshatra_placement(lon)
        assert jp["nak"]["id"] == py_nak["id"], f"Nak mismatch at {lon}: {jp['nak']} vs {py_nak}"
        assert jp["nak"]["pada"] == py_nak["pada"], f"Pada mismatch at {lon}"

        for v_enum in list(VargaType):
            py_v = VargaChartEngine.calculate_point_varga(lon, v_enum).sign_id
            assert jp["vargas"][v_enum.value] == py_v, f"{v_enum.value} mismatch at {lon}: {jp['vargas'][v_enum.value]} vs {py_v}"

        assert jp["pushkara"] == is_pushkara_navamsha(sign_id, intra), f"Pushkara mismatch at {lon}"
        assert jp["gandanta"] == get_gandanta_status(sign_id, intra), f"Gandanta mismatch at {lon}"

        py_tree = VimshottariDashaEngine.generate_dasha_tree(sample_dt, lon)
        assert jp["vim"]["birth_mahadasha_lord"] == py_tree.birth_mahadasha_lord.value
        assert abs(jp["vim"]["balance_years"] - py_tree.birth_balance_years) < 1e-6
        assert abs(jp["vim"]["balance_days"] - py_tree.birth_balance_years * DAYS_PER_SOLAR_YEAR) < 1e-6

    for idx, (planet_str, sign_id, deg) in enumerate(dignity_cases):
        p_enum = PlanetEnum(planet_str)
        py_dig = DignityEngine.evaluate_planet_dignity(p_enum, sign_id, str(sign_id), degree_in_sign=deg)
        assert js_res["dignities"][idx] == py_dig.dignity.value, (
            f"Dignity mismatch for {planet_str} sign {sign_id} deg {deg}: "
            f"{js_res['dignities'][idx]} vs {py_dig.dignity.value}"
        )

    for idx, (s_p, s_s, t_p, t_s) in enumerate(maitri_cases):
        _, nat_s = FriendshipEngine.get_natural_relationship(PlanetEnum(s_p), PlanetEnum(t_p))
        offset = ((t_s - s_s) % 12) + 1
        _, temp_s = FriendshipEngine.get_temporal_relationship(offset)
        _, comp_s = FriendshipEngine.compute_compound(nat_s, temp_s)
        assert js_res["maitris"][idx] == comp_s, f"Maitri mismatch at idx {idx}"

    assert js_res["dmsRollover"] == '10° 01\' 00.00"'
    assert js_res["signClampDeg"] == 29


# --- 7. Audit Regression Tests: Rich Text, Engines, Ayanamsha & Dark Mode Pill ---

def test_rich_text_renderer_leaves_zero_raw_tokens_or_backticks():
    script = """
import { renderRichText, stripRichTokens } from "./frontend/js/learn/app.js";
import { LESSONS as M1 } from "./frontend/js/learn/modules/module_01.js";
import { LESSONS as M2 } from "./frontend/js/learn/modules/module_02.js";
import { LESSONS as M3 } from "./frontend/js/learn/modules/module_03.js";
import { LESSONS as M4 } from "./frontend/js/learn/modules/module_04.js";
import { LESSONS as M5 } from "./frontend/js/learn/modules/module_05.js";

const leaks = [];
const check = (loc, raw) => {
  const html = renderRichText(raw);
  const plain = stripRichTokens(raw);
  if (html.includes("{{term:") || html.includes("`")) leaks.push({ loc, kind: "html", sample: html });
  if (plain.includes("{{term:") || plain.includes("`") || plain.includes("**")) leaks.push({ loc, kind: "plain", sample: plain });
};

for (const [lid, lesson] of Object.entries({ ...M1, ...M2, ...M3, ...M4, ...M5 })) {
  check(`${lid}:subtitle`, lesson.subtitle);
  for (const sec of lesson.sections) {
    for (const [bi, b] of sec.blocks.entries()) {
      if (b.type === "prose") check(`${lid}:${sec.id}:b${bi}`, b.text);
      if (b.type === "list") b.items.forEach((it, ii) => check(`${lid}:${sec.id}:l${ii}`, it));
      if (b.type === "callout") {
        check(`${lid}:${sec.id}:ct${bi}`, b.title);
        check(`${lid}:${sec.id}:c${bi}`, b.body);
      }
      if (b.type === "key_grid") b.items.forEach((it, ki) => {
        check(`${lid}:${sec.id}:kt${ki}`, it.title);
        check(`${lid}:${sec.id}:kb${ki}`, it.body);
      });
      if (b.type === "table") {
        b.headers.forEach((h, hi) => check(`${lid}:${sec.id}:th${hi}`, h));
        b.rows.forEach((r, ri) => r.forEach((c, ci) => check(`${lid}:${sec.id}:td${ri}_${ci}`, c)));
      }
    }
  }
  (lesson.drills || []).forEach((d) => {
    check(`${lid}:${d.id}:prompt`, d.prompt);
    check(`${lid}:${d.id}:exp`, d.explanation);
  });
}
console.log(JSON.stringify({ leaks }));
"""
    res = _run_node_module_script(script)
    assert res["leaks"] == [], f"Raw markup leaked: {res['leaks']}"


def test_core_engines_classical_consistency_and_ayanamsha_anchors():
    import swisseph as swe
    from engines.friendships import NAISARGIKA_MAITRI
    from engines.functional import BPHS_CH34_RULES

    # 1. Seven physical planets strictly partition the other 6 physical planets
    seven = {
        PlanetEnum.SUN,
        PlanetEnum.MOON,
        PlanetEnum.MARS,
        PlanetEnum.MERCURY,
        PlanetEnum.JUPITER,
        PlanetEnum.VENUS,
        PlanetEnum.SATURN,
    }
    for p in seven:
        entry = NAISARGIKA_MAITRI[p]
        combined = set(entry["friends"]) | set(entry["neutrals"]) | set(entry["enemies"])
        assert combined == (seven - {p}), f"Asymmetric 7-planet maitri for {p}: {combined}"
        assert len(entry["friends"]) + len(entry["neutrals"]) + len(entry["enemies"]) == 6

    # 2. Contradictory nodal descriptions and mid-sentence typos removed from BPHS_CH34_RULES
    all_descs = " ".join(rule[2] for rules in BPHS_CH34_RULES.values() for rule in rules.values())
    for forbidden in ("Exalted/Friendly in Gemini", "Co-rules Virgo", "Exalted in watery Pisces", "Bestows"):
        assert forbidden not in all_descs, f"Contradiction/typo remains in functional.py: {forbidden}"

    # 3. Swiss Ephemeris J2000 Ayanamsha anchor accuracy for Lab #1 (2026 check within 0.02°)
    data = json.loads(DEFAULT_OUTPUT_PATH.read_text(encoding="utf-8"))
    jd_2026 = swe.julday(2026, 1, 1, 0.0)
    try:
        for key, mode in (("lahiri", swe.SIDM_LAHIRI), ("kp", swe.SIDM_KRISHNAMURTI), ("raman", swe.SIDM_RAMAN)):
            anchor = data["ayanamsha_anchors"][key]
            computed_2026 = anchor["j2000_deg"] + ((2026 - 2000) * anchor["rate_arcsec_per_year"]) / 3600.0
            swe.set_sid_mode(mode)
            live_2026 = float(swe.get_ayanamsa_ut(jd_2026))
            assert abs(computed_2026 - live_2026) < 0.02, f"{key} drift: {computed_2026} vs {live_2026}"
    finally:
        swe.set_sid_mode(swe.SIDM_LAHIRI)


def test_learn_css_sticky_and_dark_primary_pill_contrast():
    css_text = LEARN_CSS.read_text(encoding="utf-8")
    body_block = _extract_css_block(css_text, ".learn-body")
    assert "overflow-x: clip" in body_block
    assert '[data-theme="dark"] .learn-header .primary-action-pill' in css_text
    assert _contrast_ratio("#121110", "#F59E0B") >= 4.5


def test_phase2_ashtakoot_nakshatra_and_varna_parity():
    from engines.compatibility.ashtakoot import (
        _NAKSHATRA_GANA,
        _NAKSHATRA_NADI,
        _NAKSHATRA_YONI,
        _SIGN_VARNA,
        _TARA_NAMES,
    )

    data = json.loads(DEFAULT_OUTPUT_PATH.read_text(encoding="utf-8"))
    for s in data["zodiac_signs"]:
        assert s["varna"] == _SIGN_VARNA[s["id"]][0]
    assert len(data["nakshatras"]) == 27
    for n in data["nakshatras"]:
        assert n["gana"] == _NAKSHATRA_GANA[n["id"]]
        assert n["nadi"] == _NAKSHATRA_NADI[n["id"]]
        assert n["yoni"] == _NAKSHATRA_YONI[n["id"]]
    assert len(data["tara_cycle"]) == 9
    for t in data["tara_cycle"]:
        name, is_ausp = _TARA_NAMES[t["index"]]
        assert t["name"] == name
        assert t["is_auspicious"] is is_ausp
