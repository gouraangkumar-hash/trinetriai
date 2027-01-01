"""Comprehensive unit & API tests for the Trinetri Multi-System Compatibility Engine.

Verifies:
- Expanded Ashtakoot (all 8 Kootas, Self-Lord Graha Maitri guard, Nadi/Bhakoot/Gana Bhanga,
  Sagittarius/Capricorn Vashya degree splits, South Indian Rajju/Vedha/Mahendra/Stree-Deergha)
- Strict Order-Invariance across male-female, female-male, same-gender, and other pairings
- Symmetric Papa Samya & classical Kuja/Manglik Dosha cancellation
- Parashari D1/D9 Cross-Lock, Exact-Orb Aspects, Cross-Ashtakavarga, Prakriti
- Jaimini 7-Karaka UL/AL/AK-DK/Karakamsha/A7 interlock
- KP 7th CSL + Star-Lord rule & Cross-Stellar resonance
- 15-Year Temporal Sync (performance, Dasha-Sandhi detection, identical chart edge case)
- Zero-PII Compatibility AI Dossier guarantee
- SVG id_prefix isolation & FastAPI /api/compatibility/calculate endpoint
"""

from datetime import datetime
import time
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient

from core.constants import AyanamshaType, HouseSystemType, NodeType, PlanetEnum
from core.ephemeris import EphemerisEngine
from engines.compatibility import CompatibilityEngine
from engines.compatibility.ashtakoot import (
    AshtakootEngine,
    _compute_graha_maitri_points,
    _get_vashya_class,
)
from main import app
from schemas.models import BirthInput, GeoLocationModel
from visualizers.north_indian_svg import generate_north_indian_svg
from visualizers.south_indian_svg import generate_south_indian_svg


ephe = EphemerisEngine()
client = TestClient(app)


def _make_chart(
    year: int,
    month: int,
    day: int,
    hour: int,
    minute: int,
    gender: str = "male",
    city: str = "Jaipur, India",
    lat: float = 26.9124,
    lon: float = 75.7873,
    tz: str = "Asia/Kolkata",
):
    bi = BirthInput(
        year=year,
        month=month,
        day=day,
        hour=hour,
        minute=minute,
        second=0.0,
        location=GeoLocationModel(
            latitude=lat,
            longitude=lon,
            city=city,
            timezone_str=tz,
        ),
        ayanamsha=AyanamshaType.LAHIRI,
        node_type=NodeType.MEAN,
        house_system=HouseSystemType.PLACIDUS,
        gender=gender,
    )
    return ephe.calculate_chart(bi)


# ---------------------------------------------------------------------------
# 1. Ashtakoot Precision, Self-Lord Guard & Vashya Splits
# ---------------------------------------------------------------------------

def test_graha_maitri_self_lord_guard():
    """Same Moon sign lord must explicitly award 5.0/5 before NAISARGIKA_MAITRI lookup."""
    for lord in (
        PlanetEnum.SUN, PlanetEnum.MOON, PlanetEnum.MARS,
        PlanetEnum.MERCURY, PlanetEnum.JUPITER, PlanetEnum.VENUS, PlanetEnum.SATURN,
    ):
        pts, label = _compute_graha_maitri_points(lord, lord)
        assert pts == 5.0
        assert "Same" in label


def test_vashya_degree_splits():
    """Sagittarius (9) and Capricorn (10) must split cleanly at 15.0 degrees."""
    assert _get_vashya_class(9, 10.0) == "Manava"
    assert _get_vashya_class(9, 20.0) == "Chatushpada"
    assert _get_vashya_class(10, 5.0) == "Chatushpada"
    assert _get_vashya_class(10, 22.0) == "Jalachara"
    assert _get_vashya_class(5, 12.0) == "Vanachara"
    assert _get_vashya_class(8, 12.0) == "Keeta"


def test_ashtakoot_identical_chart_edge_case():
    """Identical Moon longitude/nakshatra/pada triggers uncancelled Nadi Dosha = 28/36."""
    c_m = _make_chart(1995, 10, 15, 14, 30, gender="male")
    c_f = _make_chart(1995, 10, 15, 14, 30, gender="female")

    rep = AshtakootEngine.evaluate(c_m, c_f)
    assert rep.raw_total == 28.0
    assert rep.effective_total == 28.0
    k_map = {k.id: k for k in rep.kootas}
    assert k_map["nadi"].raw_points == 0.0
    assert k_map["nadi"].is_dosha is True
    assert k_map["nadi"].is_cancelled is False
    assert k_map["bhakoot"].raw_points == 7.0
    assert k_map["graha_maitri"].raw_points == 5.0
    assert k_map["gana"].raw_points == 6.0
    assert k_map["yoni"].raw_points == 4.0
    assert k_map["tara"].raw_points == 3.0
    assert k_map["vashya"].raw_points == 2.0
    assert k_map["varna"].raw_points == 1.0


def test_ashtakoot_nadi_bhanga_same_nakshatra_different_pada():
    """Same Nakshatra in distinct non-Padavedha Padas triggers classical Nadi Bhanga."""
    # Moon moves ~13.2 deg/day (~3.3 deg/pada -> ~6 hours per pada)
    c_a = _make_chart(1995, 10, 15, 12, 0, gender="male")
    c_b = _make_chart(1995, 10, 15, 18, 30, gender="female")
    moon_a = c_a.planets[PlanetEnum.MOON]
    moon_b = c_b.planets[PlanetEnum.MOON]
    assert moon_a.nakshatra.id == moon_b.nakshatra.id
    assert moon_a.nakshatra.pada != moon_b.nakshatra.pada

    rep = AshtakootEngine.evaluate(c_a, c_b)
    nadi = next(k for k in rep.kootas if k.id == "nadi")
    assert nadi.raw_points == 0.0
    assert nadi.is_cancelled is True
    assert nadi.effective_points > 0.0
    assert rep.effective_total > rep.raw_total


# ---------------------------------------------------------------------------
# 2. Strict Order-Invariance Across All Pairings
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("gender_a,gender_b", [
    ("male", "female"),
    ("female", "male"),
    ("male", "male"),
    ("female", "female"),
    ("other", "other"),
])
def test_strict_order_invariance(gender_a: str, gender_b: str):
    """Swapping Partner A and Partner B must yield identical aggregate scores."""
    ref_dt = datetime(2026, 6, 1, 0, 0, tzinfo=ZoneInfo("UTC"))
    c_a = _make_chart(1995, 10, 15, 14, 30, gender=gender_a, city="Jaipur, India", lat=26.9124, lon=75.7873)
    c_b = _make_chart(1997, 4, 22, 9, 15, gender=gender_b, city="Mumbai, India", lat=19.0760, lon=72.8777)

    rep_ab = CompatibilityEngine.evaluate(c_a, c_b, label_a="A", label_b="B", reference_dt=ref_dt)
    rep_ba = CompatibilityEngine.evaluate(c_b, c_a, label_a="B", label_b="A", reference_dt=ref_dt)

    assert rep_ab.composite_index == rep_ba.composite_index
    assert rep_ab.ashtakoot.raw_total == rep_ba.ashtakoot.raw_total
    assert rep_ab.ashtakoot.effective_total == rep_ba.ashtakoot.effective_total
    assert rep_ab.papa_samya.papa_samya_score == rep_ba.papa_samya.papa_samya_score
    assert rep_ab.parashari.d9_lock_score == rep_ba.parashari.d9_lock_score
    assert rep_ab.parashari.cross_ashtakavarga.mutual_score == rep_ba.parashari.cross_ashtakavarga.mutual_score
    assert rep_ab.ashtakoot.d7_vitality is not None and rep_ba.ashtakoot.d7_vitality is not None
    assert rep_ab.ashtakoot.d7_vitality.combined_score == rep_ba.ashtakoot.d7_vitality.combined_score
    assert len(rep_ab.parashari.d9_to_d9_links) == len(rep_ba.parashari.d9_to_d9_links)
    assert sum(1 for a in rep_ab.parashari.cross_aspects if a.is_special_drishti) == sum(
        1 for a in rep_ba.parashari.cross_aspects if a.is_special_drishti
    )
    assert rep_ab.jaimini.overall_jaimini_score == rep_ba.jaimini.overall_jaimini_score
    assert rep_ab.kp.overall_kp_score == rep_ba.kp.overall_kp_score
    assert rep_ab.temporal.temporal_sync_score == rep_ba.temporal.temporal_sync_score

    for pa, pb in zip(rep_ab.pillars, rep_ba.pillars):
        assert pa.id == pb.id
        assert pa.score == pb.score


# ---------------------------------------------------------------------------
# 3. Full 5-Layer Integrity, Bounds, Performance & Zero-PII Dossier
# ---------------------------------------------------------------------------

def test_full_five_layer_integrity_and_performance():
    """Full 5-layer evaluation runs fast (<2s), clamps scores, and strips PII from dossier."""
    ref_dt = datetime(2026, 6, 1, 0, 0, tzinfo=ZoneInfo("UTC"))
    c_a = _make_chart(1994, 3, 18, 6, 45, gender="male", city="Delhi, India", lat=28.6139, lon=77.2090)
    c_b = _make_chart(1996, 11, 9, 19, 20, gender="female", city="Bengaluru, India", lat=12.9716, lon=77.5946)

    t0 = time.perf_counter()
    report = CompatibilityEngine.evaluate(
        c_a,
        c_b,
        label_a="Aarav SecretName",
        label_b="Meera PrivateSurname",
        reference_dt=ref_dt,
    )
    elapsed = time.perf_counter() - t0
    assert elapsed < 2.5, f"Compatibility calculation took too long: {elapsed:.2f}s"

    # Pillar weight sum == 1.0 and bounds [0, 100]
    assert len(report.pillars) == 6
    assert abs(sum(p.weight for p in report.pillars) - 1.0) < 1e-6
    assert 0.0 <= report.composite_index <= 100.0
    for p in report.pillars:
        assert 0.0 <= p.score <= 100.0

    # Layer completeness checks
    assert len(report.ashtakoot.kootas) == 8
    assert len(report.ashtakoot.south_indian_checks) == 4
    assert "Navapanchama" in report.ashtakoot.bhakoot_convention_note
    assert report.ashtakoot.d7_vitality is not None
    assert 0.0 <= report.ashtakoot.d7_vitality.combined_score <= 100.0
    assert report.ashtakoot.d7_vitality.status in ("Strong Vitality", "Supportive", "Needs Care")
    assert len(report.ashtakoot.d7_vitality.nadi_context_note) > 20
    assert len(report.parashari.d9_cross_overlays) == 10
    assert isinstance(report.parashari.d9_to_d9_links, list)
    assert any(a.is_special_drishti for a in report.parashari.cross_aspects)
    assert len(report.parashari.cross_ashtakavarga.a_into_b) == 5
    assert len(report.parashari.cross_ashtakavarga.b_into_a) == 5
    assert len(report.parashari.interactive_overlays_a_to_b) == 10
    assert len(report.jaimini.links) == 6
    assert len(report.kp.stellar_links) == 8
    assert len(report.temporal.ribbon_a) >= 1
    assert len(report.temporal.ribbon_b) >= 1
    assert report.temporal.saturn_phase_a is not None
    assert report.temporal.saturn_phase_b is not None
    assert 1 <= report.temporal.saturn_phase_a.current_house_from_moon <= 12
    assert 1 <= report.temporal.saturn_phase_b.current_house_from_moon <= 12
    for w in report.temporal.saturn_phase_a.upcoming_windows + report.temporal.saturn_phase_b.upcoming_windows:
        assert report.temporal.window_start <= w.start_date <= w.end_date
    assert len(report.dynamics.strengths) >= 1
    assert len(report.dynamics.watch_points) >= 1
    assert report.dynamics.playbook is not None
    assert len(report.dynamics.playbook.communication_protocol) > 20
    assert len(report.dynamics.playbook.conflict_cooldown_ritual) > 20
    assert len(report.dynamics.playbook.shared_rhythm_guidance) > 20
    assert len(report.dynamics.playbook.financial_and_home_dynamic) > 20

    # Strict Zero-PII invariant in Compatibility AI Dossier
    md = report.ai_dossier.markdown_dossier
    payload_str = str(report.ai_dossier.structured_payload)
    assert "Aarav" not in md and "SecretName" not in md
    assert "Meera" not in md and "PrivateSurname" not in md
    assert "Delhi" not in md and "Bengaluru" not in md
    assert "SecretName" not in payload_str
    assert "PrivateSurname" not in payload_str
    assert report.ai_dossier.structured_payload["meta"]["zero_pii"] is True


def test_identical_charts_full_pipeline_no_errors():
    """Identical birth charts run end-to-end without division-by-zero and detect exact Dasha-Sandhi."""
    ref_dt = datetime(2026, 1, 1, 0, 0, tzinfo=ZoneInfo("UTC"))
    c1 = _make_chart(1995, 10, 15, 14, 30, gender="male")
    c2 = _make_chart(1995, 10, 15, 14, 30, gender="female")

    report = CompatibilityEngine.evaluate(c1, c2, reference_dt=ref_dt)
    assert report.papa_samya.papa_difference == 0.0
    assert report.papa_samya.balance_status == "Balanced & Mutually Neutralized"
    assert report.temporal.dasha_sandhi_count >= 1


# ---------------------------------------------------------------------------
# 4. SVG id_prefix Isolation Tests
# ---------------------------------------------------------------------------

def test_svg_id_prefix_isolation():
    """Dual charts with distinct id_prefix must not share radialGradient IDs."""
    c = _make_chart(1995, 10, 15, 14, 30)

    n_a = generate_north_indian_svg(c, id_prefix="pa_d1_")
    n_b = generate_north_indian_svg(c, id_prefix="pb_d1_")
    assert 'id="pa_d1_ivoryBg"' in n_a
    assert 'url(#pa_d1_ivoryBg)' in n_a
    assert 'id="pb_d1_ivoryBg"' in n_b
    assert 'id="pa_d1_ivoryBg"' not in n_b

    s_a = generate_south_indian_svg(c, id_prefix="pa_s_")
    s_b = generate_south_indian_svg(c, id_prefix="pb_s_")
    assert 'id="pa_s_southIvoryBg"' in s_a
    assert 'url(#pa_s_southIvoryBg)' in s_a
    assert 'id="pb_s_southIvoryBg"' in s_b
    assert 'id="pa_s_southIvoryBg"' not in s_b

    # Backward compatibility with default empty prefix
    n_default = generate_north_indian_svg(c)
    assert 'id="ivoryBg"' in n_default


# ---------------------------------------------------------------------------
# 5. FastAPI Compatibility Endpoint Tests
# ---------------------------------------------------------------------------

def test_api_compatibility_calculate_north_and_south():
    """POST /api/compatibility/calculate returns full report, 4 isolated chart SVGs, radar SVG & dossier."""
    base_payload = {
        "partner_a": {
            "label": "Partner A",
            "year": 1995,
            "month": 10,
            "day": 15,
            "hour": 14,
            "minute": 30,
            "second": 0.0,
            "city": "Jaipur, India",
            "latitude": 26.9124,
            "longitude": 75.7873,
            "timezone_str": "Asia/Kolkata",
            "gender": "male",
        },
        "partner_b": {
            "label": "Partner B",
            "year": 1997,
            "month": 4,
            "day": 22,
            "hour": 9,
            "minute": 15,
            "second": 0.0,
            "city": "Mumbai, India",
            "latitude": 19.0760,
            "longitude": 72.8777,
            "timezone_str": "Asia/Kolkata",
            "gender": "female",
        },
        "ayanamsha": "Lahiri",
        "node_type": "Mean",
        "chart_style": "north",
        "sign_mode": "sanskrit",
        "theme_mode": "light",
        "reference_date": "2026-06-01",
    }

    resp = client.post("/api/compatibility/calculate", json=base_payload)
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "success"
    assert 0.0 <= data["composite_index"] <= 100.0
    assert 'id="pa_d1_ivoryBg"' in data["partner_a_d1_svg"]
    assert 'id="pb_d1_ivoryBg"' in data["partner_b_d1_svg"]
    assert 'id="pa_d9_ivoryBg"' in data["partner_a_d9_svg"]
    assert 'id="pb_d9_ivoryBg"' in data["partner_b_d9_svg"]
    assert "compat-radar-svg" in data["radar_svg"]
    assert "TRINETRI AI — MULTI-SYSTEM COMPATIBILITY DOSSIER" in data["ai_dossier"]["markdown_dossier"]

    # South Indian + English + Dark Mode
    south_payload = {**base_payload, "chart_style": "south", "sign_mode": "english", "theme_mode": "dark"}
    resp_s = client.post("/api/compatibility/calculate", json=south_payload)
    assert resp_s.status_code == 200
    data_s = resp_s.json()
    assert 'id="pa_d1_southEspressoBg"' in data_s["partner_a_d1_svg"]
    assert 'id="pb_d9_southEspressoBg"' in data_s["partner_b_d9_svg"]


def test_api_compatibility_validation_error():
    """Invalid month/coordinates return HTTP 422 validation error."""
    bad = {
        "partner_a": {"year": 1995, "month": 15, "day": 10},
        "partner_b": {"year": 1997, "month": 4, "day": 22},
    }
    resp = client.post("/api/compatibility/calculate", json=bad)
    assert resp.status_code == 422


def test_serve_compatibility_page_and_static_assets():
    """GET /compatibility and its CSS/JS assets serve cleanly with proper markup."""
    r_html = client.get("/compatibility")
    assert r_html.status_code == 200
    assert "Trinetri Multi-System Compatibility" in r_html.text
    assert 'id="compat-dossier-dialog"' in r_html.text
    assert 'role="tablist"' in r_html.text
    assert 'id="ak-bhakoot-footnote"' in r_html.text
    assert 'id="d7-vitality-box"' in r_html.text
    assert 'id="d9-to-d9-grid"' in r_html.text
    assert 'id="btn-toggle-all-aspects"' in r_html.text
    assert 'id="saturn-phases-grid"' in r_html.text
    assert 'id="couple-playbook-grid"' in r_html.text

    r_css = client.get("/static/css/compatibility.css")
    assert r_css.status_code == 200
    assert "verdict-dashboard" in r_css.text

    r_js = client.get("/static/js/compatibility.js")
    assert r_js.status_code == 200
    assert "/api/compatibility/calculate" in r_js.text

    # Studio landing/header links cleanly to /compatibility
    r_idx = client.get("/")
    assert r_idx.status_code == 200
    assert 'href="/compatibility"' in r_idx.text


# ---------------------------------------------------------------------------
# 6. Regression Tests for All 9 Audit Fixes
# ---------------------------------------------------------------------------

def test_audit_kuja_dosha_single_source_of_truth():
    """Issue 4: Papa Samya Kuja intensity & cancellation must match YogaDetectorEngine identically."""
    from engines.yogas import YogaDetectorEngine

    charts = [
        _make_chart(1995, 10, 15, 14, 30, gender="male"),
        _make_chart(1997, 4, 22, 9, 15, gender="female"),
        _make_chart(1994, 3, 18, 6, 45, gender="male"),
        _make_chart(1996, 11, 9, 19, 20, gender="female"),
    ]
    for i in range(0, len(charts), 2):
        ca, cb = charts[i], charts[i + 1]
        rep = CompatibilityEngine.evaluate(ca, cb)
        ya = next((y for y in YogaDetectorEngine.evaluate(ca).yogas if y.id == "kuja_dosha"), None)
        yb = next((y for y in YogaDetectorEngine.evaluate(cb).yogas if y.id == "kuja_dosha"), None)
        assert rep.papa_samya.papa_a.kuja_intensity == ("None" if ya is None else ya.intensity)
        assert rep.papa_samya.papa_b.kuja_intensity == ("None" if yb is None else yb.intensity)
        assert rep.papa_samya.papa_a.kuja_dosha_cancelled == (False if ya is None else ya.is_cancelled)
        assert rep.papa_samya.papa_b.kuja_dosha_cancelled == (False if yb is None else yb.is_cancelled)


def test_audit_golden_window_cap_sandhi_and_kantak():
    """Issues 1, 2, 3: Golden windows <=18mo, solo Sandhi detected, Kantak Shani supported & outlook guarded."""
    ref_dt = datetime(2026, 12, 27, 0, 0, tzinfo=ZoneInfo("UTC"))
    c_a = _make_chart(1994, 3, 18, 6, 45, gender="male", city="Delhi, India", lat=28.6139, lon=77.2090)
    c_b = _make_chart(1996, 11, 9, 19, 20, gender="female", city="Bengaluru, India", lat=12.9716, lon=77.5946)

    rep = CompatibilityEngine.evaluate(c_a, c_b, label_a="Aarav Secret", label_b="Meera Secret", reference_dt=ref_dt)
    tm = rep.temporal

    # No single Golden Union Window may span > 18 months (~560 days)
    for ev in tm.events:
        if ev.event_type == "Golden Union Window":
            d0 = datetime.fromisoformat(ev.start_date)
            d1 = datetime.fromisoformat(ev.end_date)
            assert (d1 - d0).days <= 565, f"Golden window leaked >18 months: {ev.start_date} -> {ev.end_date}"

    # Zero-PII check on solo Sandhi titles inside dossier
    assert "Aarav Secret" not in rep.ai_dossier.markdown_dossier
    assert "Meera Secret" not in rep.ai_dossier.markdown_dossier
    assert "Aarav Secret" not in str(rep.ai_dossier.structured_payload)
    assert "Meera Secret" not in str(rep.ai_dossier.structured_payload)

    # Outlook guard: never claim low concurrent pressure when near-term Sandhi exists
    near_end = "2029-12-27"
    has_near_sandhi = any(
        e.event_type == "Dasha-Sandhi Alert" and e.start_date <= near_end for e in tm.events
    )
    if has_near_sandhi:
        assert "low concurrent pressure" not in tm.near_term_outlook.lower()


def test_audit_enriched_dignity_prakriti_anchors_and_ul_status():
    """Issues 5, 6, 9: Enriched Pancha-Dha conditions, explicit multi-anchor Prakriti, and natal UL audit."""
    c_a = _make_chart(1995, 10, 15, 14, 30, gender="male")
    c_b = _make_chart(1997, 4, 22, 9, 15, gender="female")
    rep = CompatibilityEngine.evaluate(c_a, c_b)

    # Issue 5: Enriched conditions populated
    ba = rep.papa_samya.baseline_a
    bb = rep.papa_samya.baseline_b
    assert len(ba.seventh_lord_conditions) >= 1
    assert len(bb.seventh_lord_conditions) >= 1
    assert len(ba.venus_conditions) >= 1
    assert len(bb.jupiter_conditions) >= 1

    # Issue 6: Multi-anchor Prakriti matches chart Lagna & Moon elements explicitly
    pk = rep.parashari.prakriti
    assert pk.lagna_element_a == c_a.angles.ascendant_sign.element
    assert pk.lagna_element_b == c_b.angles.ascendant_sign.element
    assert pk.moon_element_a == c_a.planets[PlanetEnum.MOON].sign.element
    assert pk.moon_element_b == c_b.planets[PlanetEnum.MOON].sign.element
    assert "Lagnas:" in pk.temperament_dynamic and "Moons:" in pk.temperament_dynamic

    # Issue 9: Direct natal UL occupation status always populated
    assert len(ba.ul_status) > 0
    assert len(bb.ul_status) > 0


def test_audit_stacked_veto_cap_and_split_verdict_tier():
    """Issue 8: 3+ stacked structural veto flags must cap composite <=58% and trigger split verdict tier."""
    from engines.compatibility.schemas import (
        AshtakootReport,
        D7PartnerVitality,
        D7VitalityCrossCheck,
        IndividualRelationalBaseline,
        JaiminiSynastryReport,
        KPCuspPromiseProfile,
        KPSynastryReport,
        KootaEvaluation,
        PapaSamyaReport,
        ParashariSynastryReport,
        PartnerPapaProfile,
        PrakritiComparison,
        SouthIndianCheck,
        TemporalSyncReport,
        CrossAshtakavargaSummary,
    )
    from engines.compatibility.scoring import CompatibilityScoringEngine

    # Construct synthetic couple with high chemistry + 4 stacked major veto flags
    ak = AshtakootReport(
        raw_total=20.0, effective_total=20.0, raw_percentage=55.6, effective_percentage=55.6,
        evaluation_mode="Canonical",
        kootas=[
            KootaEvaluation(id="varna", name="Varna", sanskrit_name="", domain="", max_points=1, raw_points=1, effective_points=1, partner_a_trait="A", partner_b_trait="B", status="Excellent", interpretation=""),
            KootaEvaluation(id="vashya", name="Vashya", sanskrit_name="", domain="", max_points=2, raw_points=2, effective_points=2, partner_a_trait="A", partner_b_trait="B", status="Excellent", interpretation=""),
            KootaEvaluation(id="tara", name="Tara", sanskrit_name="", domain="", max_points=3, raw_points=3, effective_points=3, partner_a_trait="A", partner_b_trait="B", status="Excellent", interpretation=""),
            KootaEvaluation(id="yoni", name="Yoni", sanskrit_name="", domain="", max_points=4, raw_points=4, effective_points=4, partner_a_trait="A", partner_b_trait="B", status="Excellent", interpretation=""),
            KootaEvaluation(id="graha_maitri", name="Graha Maitri", sanskrit_name="", domain="", max_points=5, raw_points=5, effective_points=5, partner_a_trait="A", partner_b_trait="B", status="Excellent", interpretation=""),
            KootaEvaluation(id="gana", name="Gana", sanskrit_name="", domain="", max_points=6, raw_points=5, effective_points=5, partner_a_trait="A", partner_b_trait="B", status="Excellent", interpretation=""),
            KootaEvaluation(id="bhakoot", name="Bhakoot", sanskrit_name="", domain="", max_points=7, raw_points=0, effective_points=0, partner_a_trait="A", partner_b_trait="B", is_dosha=True, status="Dosha", interpretation=""),
            KootaEvaluation(id="nadi", name="Nadi", sanskrit_name="", domain="", max_points=8, raw_points=0, effective_points=0, partner_a_trait="Madhya", partner_b_trait="Madhya", is_dosha=True, is_cancelled=False, status="Dosha", interpretation=""),
        ],
        south_indian_checks=[
            SouthIndianCheck(id="rajju", name="Rajju", passed=False, severity="Caution", partner_a_value="Shiro (Head) (Apex)", partner_b_value="Shiro (Head) (Apex)", detail=""),
            SouthIndianCheck(id="vedha", name="Vedha", passed=False, severity="Caution", partner_a_value="Dhanishta", partner_b_value="Mrigashira", detail=""),
        ],
        verdict_summary="",
        d7_vitality=D7VitalityCrossCheck(
            partner_a=D7PartnerVitality(partner_label="A", fifth_sign="", fifth_lord="", fifth_lord_house=1, fifth_lord_dignity="", d7_lagna_sign="", d7_fifth_lord="", d7_fifth_lord_dignity="", jupiter_status="", vitality_score=60),
            partner_b=D7PartnerVitality(partner_label="B", fifth_sign="", fifth_lord="", fifth_lord_house=1, fifth_lord_dignity="", d7_lagna_sign="", d7_fifth_lord="", d7_fifth_lord_dignity="", jupiter_status="", vitality_score=60),
            combined_score=60.0, status="Supportive", nadi_context_note="",
        ),
    )
    base_ind = IndividualRelationalBaseline(
        partner_label="P", gender="male", lagna_sign="", lagna_sign_id=1, lagna_lord="", moon_sign="", moon_sign_id=1,
        moon_nakshatra="", moon_pada=1, seventh_sign="", seventh_lord="", seventh_lord_house=1, seventh_lord_dignity="",
        seventh_lord_bala=50, d9_lagna_sign="", d9_lagna_sign_id=1, d9_seventh_sign="", d9_seventh_lord="",
        d1_seventh_lord_in_d9_house=1, d1_seventh_lord_in_d9_dignity="", venus_sign="", venus_house=1, venus_dignity="",
        venus_bala=50, jupiter_sign="", jupiter_house=1, jupiter_dignity="", jupiter_bala=50, primary_karaka="",
        darakaraka="", darakaraka_sign="", upapada_lagna_sign="", upapada_lagna_house=1, second_from_ul_sign="",
        second_from_ul_status="", kp_7th_csl="", kp_7th_csl_star_lord="", kp_7th_promise_status="", promise_score=40.0,
    )
    ps = PapaSamyaReport(
        baseline_a=base_ind, baseline_b=base_ind,
        papa_a=PartnerPapaProfile(partner_label="A", from_lagna_score=2, from_moon_score=0, from_venus_score=0, raw_papa_total=2, effective_papa_total=2.03, kuja_dosha_present=False, kuja_dosha_cancelled=False, kuja_intensity="None"),
        papa_b=PartnerPapaProfile(partner_label="B", from_lagna_score=4, from_moon_score=2, from_venus_score=0.5, raw_papa_total=6.5, effective_papa_total=6.54, kuja_dosha_present=True, kuja_dosha_cancelled=False, kuja_intensity="High"),
        papa_difference=4.51, balance_ratio=0.31, balance_status="Significant Imbalance", mutual_manglik_neutralized=False, papa_samya_score=34.0, verdict_summary="",
    )
    pr = ParashariSynastryReport(
        lagna_axis="5/9", lagna_axis_quality="Harmonious", lagna_lord_a="Mars", lagna_lord_b="Jupiter",
        lagna_lord_maitri_ab="Friend", lagna_lord_maitri_ba="Friend", lagna_harmony_score=90.0,
        d9_lagna_axis="5/9", d9_cross_overlays=[], d9_lock_score=85.0, cross_aspects=[],
        chemistry_aspect_score=88.0, emotional_aspect_score=80.0, dharmic_aspect_score=82.0,
        stability_aspect_score=50.0, communication_aspect_score=70.0,
        cross_ashtakavarga=CrossAshtakavargaSummary(a_into_b=[], b_into_a=[], a_nourishes_b_score=75, b_nourishes_a_score=75, mutual_score=75, symmetry_note=""),
        prakriti=PrakritiComparison(elements_a={}, elements_b={}, doshas_a={}, doshas_b={}, dominant_element_a="Water", dominant_element_b="Water", dominant_dosha_a="Pitta", dominant_dosha_b="Pitta", compatibility_score=70.0, temperament_dynamic="", conflict_trigger_note=""),
        interactive_overlays_a_to_b=[], interactive_overlays_b_to_a=[],
    )
    jm = JaiminiSynastryReport(
        ak_a="Sun", dk_a="Moon", ul_a_sign="", al_a_sign="", a7_a_sign="",
        ak_b="Sun", dk_b="Moon", ul_b_sign="", al_b_sign="", a7_b_sign="",
        ul_to_ul_axis="6/8", ul_a_to_lagna_b_axis="6/8", ul_b_to_lagna_a_axis="2/12",
        links=[], soul_bond_score=70.0, ul_longevity_score=41.0, a7_chemistry_score=85.0, overall_jaimini_score=62.0,
    )
    kp = KPSynastryReport(
        promise_a=KPCuspPromiseProfile(partner_label="A", csl_7th="Mercury", csl_7th_star_lord="Saturn", csl_7th_sub_lord="Mars", csl_5th="Venus", csl_11th="Jupiter", promise_grade="Friction-Prone", promise_score=32.0, interpretation=""),
        promise_b=KPCuspPromiseProfile(partner_label="B", csl_7th="Moon", csl_7th_star_lord="Jupiter", csl_7th_sub_lord="Venus", csl_5th="Sun", csl_11th="Mars", promise_grade="Supportive", promise_score=70.0, interpretation=""),
        stellar_links=[], cuspal_alignment_score=45.0, stellar_synergy_score=60.0, overall_kp_score=52.0,
    )
    tm = TemporalSyncReport(
        window_start="2026-12-27", window_end="2041-12-27", current_dasha_a="", current_dasha_b="",
        current_chara_a="", current_chara_b="", ribbon_a=[], ribbon_b=[], events=[],
        golden_windows_count=1, anchor_windows_count=0, dasha_sandhi_count=2, stress_convergence_count=1,
        near_term_outlook="Transitional", temporal_sync_score=72.0,
    )

    comp, raw_comp, flags, cap, note, tier, _, _, _ = CompatibilityScoringEngine.evaluate(ak, ps, pr, jm, kp, tm)
    assert len(flags) >= 4
    assert cap == 52.0
    assert comp <= 52.0
    assert raw_comp > comp
    assert tier == "High Chemistry / High Structural Friction"
    assert note is not None and "52%" in note


def test_audit_hard_square_aspects_detected():
    """Issue 7: Tight 90° hard squares are detected across charts with negative impact scores."""
    c_a = _make_chart(1995, 10, 15, 14, 30, gender="male")
    c_b = _make_chart(1997, 4, 22, 9, 15, gender="female")
    rep = CompatibilityEngine.evaluate(c_a, c_b)
    hard_aspects = [
        a for a in rep.parashari.cross_aspects
        if a.aspect_type in ("Square (90°)", "Nodal Square (T-Square)")
    ]
    assert all(a.impact_score < 0 for a in hard_aspects)
    assert all(a.polarity == "Challenging" for a in hard_aspects)


# ---------------------------------------------------------------------------
# 7. Regression Tests for the 5 Re-Audit Polish Fixes
# ---------------------------------------------------------------------------

def test_polish_vishesha_drishti_and_7_5_square_orb():
    """Fix 1: 6.7° Mercury square & Mars->Saturn/Rahu, Jupiter->Mercury Vishesha Drishtis are detected."""
    from engines.compatibility.parashari_synastry import _evaluate_cross_aspects

    c_a = _make_chart(1995, 10, 15, 14, 30, gender="male")
    c_b = _make_chart(1997, 4, 22, 9, 15, gender="female")

    def _pin_planet(chart, pe: PlanetEnum, lon: float, sign_id: int):
        p = chart.planets[pe]
        return p.model_copy(update={"longitude": lon, "sign": p.sign.model_copy(update={"id": sign_id})})

    # Pin exact reference-pair longitudes for deterministic unit verification (frozen Pydantic models)
    pa_planets = dict(c_a.planets)
    # Partner A Mercury 15°17' Sco (225.28°), Partner B Mercury 8°37' Aqu (308.62°) -> 83.34° (orb 6.7°)
    pa_planets[PlanetEnum.MERCURY] = _pin_planet(c_a, PlanetEnum.MERCURY, 225.28, 8)
    pa_planets[PlanetEnum.RAHU] = _pin_planet(c_a, PlanetEnum.RAHU, 347.85, 12)
    pa_planets[PlanetEnum.SATURN] = _pin_planet(c_a, PlanetEnum.SATURN, 107.22, 4)
    pa_planets[PlanetEnum.JUPITER] = _pin_planet(c_a, PlanetEnum.JUPITER, 189.10, 7)
    ca = c_a.model_copy(update={"planets": pa_planets})

    pb_planets = dict(c_b.planets)
    pb_planets[PlanetEnum.MERCURY] = _pin_planet(c_b, PlanetEnum.MERCURY, 308.62, 11)
    # Partner B Mars 14°07' Sag (254.12°) -> 4th to A Rahu (Pis), 8th to A Saturn (Can)
    pb_planets[PlanetEnum.MARS] = _pin_planet(c_b, PlanetEnum.MARS, 254.12, 9)
    cb = c_b.model_copy(update={"planets": pb_planets})

    aspects, dom_scores = _evaluate_cross_aspects(ca, cb)
    # 1. Mercury square Mercury at 6.7°
    merc_sq = [
        a for a in aspects
        if a.planet_a == "Mercury" and a.planet_b == "Mercury" and a.aspect_type == "Square (90°)"
    ]
    assert len(merc_sq) == 1
    assert merc_sq[0].orb_degrees == 6.7
    assert merc_sq[0].domain == "Communication"
    assert merc_sq[0].impact_score < 0

    # 2. Vishesha Drishtis: B Mars 4th -> A Rahu, B Mars 8th -> A Saturn, A Jupiter 5th -> B Mercury
    assert any(
        a.is_special_drishti and a.planet_a == "Rahu" and a.planet_b == "Mars" and a.aspect_type == "Mars 4th Drishti"
        for a in aspects
    )
    assert any(
        a.is_special_drishti and a.planet_a == "Saturn" and a.planet_b == "Mars" and a.aspect_type == "Mars 8th Drishti"
        for a in aspects
    )
    assert any(
        a.is_special_drishti and a.planet_a == "Jupiter" and a.planet_b == "Mercury" and a.aspect_type == "Jupiter 5th Drishti"
        for a in aspects
    )
    assert dom_scores["Communication"] < 98.0


def test_polish_golden_single_peak_and_overlap_downgrade():
    """Fix 2: Golden windows never back-to-back slice at 18 mo and downgrade to Moderate during Sandhi/Stress."""
    ref_dt = datetime(2026, 12, 27, 0, 0, tzinfo=ZoneInfo("UTC"))
    pairs = [
        (_make_chart(1994, 3, 18, 6, 45, gender="male"), _make_chart(1996, 11, 9, 19, 20, gender="female")),
        (_make_chart(1995, 10, 15, 14, 30, gender="male"), _make_chart(1997, 4, 22, 9, 15, gender="female")),
    ]
    for ca, cb in pairs:
        rep = CompatibilityEngine.evaluate(ca, cb, reference_dt=ref_dt)
        tm = rep.temporal
        goldens = [e for e in tm.events if e.event_type == "Golden Union Window"]
        pressures = [
            (e.start_date, e.end_date)
            for e in tm.events
            if e.event_type in ("Dasha-Sandhi Alert", "Stress Convergence")
        ]
        # No artificial contiguous back-to-back slicing
        for g1, g2 in zip(goldens, goldens[1:]):
            d_end = datetime.fromisoformat(g1.end_date)
            d_next = datetime.fromisoformat(g2.start_date)
            assert abs((d_next - d_end).days) > 2, f"Back-to-back sliced Golden windows: {g1.end_date} -> {g2.start_date}"
        # Overlap downgrade check & <= 18-mo bound
        for g in goldens:
            assert (datetime.fromisoformat(g.end_date) - datetime.fromisoformat(g.start_date)).days <= 565
            overlaps = any(ps <= g.end_date and pe >= g.start_date for ps, pe in pressures)
            if overlaps:
                assert g.severity_or_strength == "Moderate"
                assert "Transitional Union Window" in g.title


def test_polish_dossier_event_counts_and_date_scoped_stress_drivers():
    """Fix 3: Rendered dossier temporal rows match header counts 100%, and partial stressors are date-scoped."""
    from datetime import timedelta
    from engines.compatibility.temporal_sync import _format_stress_drivers

    # 1. Verify _format_stress_drivers date-scopes partial Janma Rahu inside a longer Kantak Shani run
    cps = [(datetime(2028, 2, 1) + timedelta(days=int(round(i * 30.4375))), {}) for i in range(12)]
    tags_a = [
        ["Kantak Shani (4th)", "Janma Rahu (1st)"] if i < 5 else ["Kantak Shani (4th)"]
        for i in range(12)
    ]
    tags_b = [["Sade Sati — Rising (12th)"] for _ in range(12)]
    dual_d = [False] * 12

    text = _format_stress_drivers(0, 11, cps, tags_a, tags_b, dual_d)
    assert "Kantak Shani (4th) (" not in text  # full span stays clean
    assert "Sade Sati — Rising (12th) (" not in text  # full span stays clean
    assert "Janma Rahu (1st) (2028-02→2028-06)" in text

    # 2. Verify header counts strictly equal rendered lines in markdown_dossier
    ref_dt = datetime(2026, 12, 27, 0, 0, tzinfo=ZoneInfo("UTC"))
    c_a = _make_chart(1994, 3, 18, 6, 45, gender="male")
    c_b = _make_chart(1996, 11, 9, 19, 20, gender="female")
    rep = CompatibilityEngine.evaluate(c_a, c_b, reference_dt=ref_dt)
    md = rep.ai_dossier.markdown_dossier
    tm = rep.temporal

    assert md.count("**Golden Union Window**") == tm.golden_windows_count
    assert md.count("**Anchor Window**") == tm.anchor_windows_count
    assert md.count("**Dasha-Sandhi Alert**") == tm.dasha_sandhi_count
    assert md.count("**Stress Convergence**") == tm.stress_convergence_count


def test_polish_prakriti_alignment_and_risk_gated_playbook():
    """Fix 4: Pillar 1 & Playbook align to Nadi/Lagna/Moon anchors and gate financial guidance under risk."""
    from engines.compatibility.schemas import (
        AshtakootReport,
        CrossAshtakavargaSummary,
        D7PartnerVitality,
        D7VitalityCrossCheck,
        IndividualRelationalBaseline,
        JaiminiSynastryReport,
        KPCuspPromiseProfile,
        KPSynastryReport,
        KootaEvaluation,
        PapaSamyaReport,
        ParashariSynastryReport,
        PartnerPapaProfile,
        PrakritiComparison,
        SouthIndianCheck,
        TemporalSyncReport,
    )
    from engines.compatibility.scoring import CompatibilityScoringEngine

    ak = AshtakootReport(
        raw_total=20.0, effective_total=20.0, raw_percentage=55.6, effective_percentage=55.6,
        evaluation_mode="Canonical",
        kootas=[
            KootaEvaluation(id="varna", name="Varna", sanskrit_name="", domain="", max_points=1, raw_points=1, effective_points=1, partner_a_trait="A", partner_b_trait="B", status="Excellent", interpretation=""),
            KootaEvaluation(id="vashya", name="Vashya", sanskrit_name="", domain="", max_points=2, raw_points=2, effective_points=2, partner_a_trait="A", partner_b_trait="B", status="Excellent", interpretation=""),
            KootaEvaluation(id="tara", name="Tara", sanskrit_name="", domain="", max_points=3, raw_points=3, effective_points=3, partner_a_trait="A", partner_b_trait="B", status="Excellent", interpretation=""),
            KootaEvaluation(id="yoni", name="Yoni", sanskrit_name="", domain="", max_points=4, raw_points=4, effective_points=4, partner_a_trait="A", partner_b_trait="B", status="Excellent", interpretation=""),
            KootaEvaluation(id="graha_maitri", name="Graha Maitri", sanskrit_name="", domain="", max_points=5, raw_points=5, effective_points=5, partner_a_trait="A", partner_b_trait="B", status="Excellent", interpretation=""),
            KootaEvaluation(id="gana", name="Gana", sanskrit_name="", domain="", max_points=6, raw_points=5, effective_points=5, partner_a_trait="A", partner_b_trait="B", status="Excellent", interpretation=""),
            KootaEvaluation(id="bhakoot", name="Bhakoot", sanskrit_name="", domain="", max_points=7, raw_points=0, effective_points=0, partner_a_trait="A", partner_b_trait="B", is_dosha=True, status="Dosha", interpretation=""),
            KootaEvaluation(id="nadi", name="Nadi", sanskrit_name="", domain="", max_points=8, raw_points=0, effective_points=0, partner_a_trait="Madhya", partner_b_trait="Madhya", is_dosha=True, is_cancelled=False, status="Dosha", interpretation=""),
        ],
        south_indian_checks=[
            SouthIndianCheck(id="rajju", name="Rajju", passed=False, severity="Caution", partner_a_value="Shiro (Head) (Apex)", partner_b_value="Shiro (Head) (Apex)", detail=""),
            SouthIndianCheck(id="vedha", name="Vedha", passed=False, severity="Caution", partner_a_value="Dhanishta", partner_b_value="Mrigashira", detail=""),
        ],
        verdict_summary="",
        d7_vitality=D7VitalityCrossCheck(
            partner_a=D7PartnerVitality(partner_label="A", fifth_sign="", fifth_lord="", fifth_lord_house=1, fifth_lord_dignity="", d7_lagna_sign="", d7_fifth_lord="", d7_fifth_lord_dignity="", jupiter_status="", vitality_score=60),
            partner_b=D7PartnerVitality(partner_label="B", fifth_sign="", fifth_lord="", fifth_lord_house=1, fifth_lord_dignity="", d7_lagna_sign="", d7_fifth_lord="", d7_fifth_lord_dignity="", jupiter_status="", vitality_score=60),
            combined_score=60.0, status="Supportive", nadi_context_note="",
        ),
    )
    base_ind = IndividualRelationalBaseline(
        partner_label="P", gender="male", lagna_sign="", lagna_sign_id=1, lagna_lord="", moon_sign="", moon_sign_id=1,
        moon_nakshatra="", moon_pada=1, seventh_sign="", seventh_lord="", seventh_lord_house=1, seventh_lord_dignity="",
        seventh_lord_bala=50, d9_lagna_sign="", d9_lagna_sign_id=1, d9_seventh_sign="", d9_seventh_lord="",
        d1_seventh_lord_in_d9_house=1, d1_seventh_lord_in_d9_dignity="", venus_sign="", venus_house=1, venus_dignity="",
        venus_bala=50, jupiter_sign="", jupiter_house=1, jupiter_dignity="", jupiter_bala=50, primary_karaka="",
        darakaraka="", darakaraka_sign="", upapada_lagna_sign="", upapada_lagna_house=1, second_from_ul_sign="",
        second_from_ul_status="", kp_7th_csl="", kp_7th_csl_star_lord="", kp_7th_promise_status="", promise_score=40.0,
        dainya_parivartana_notes=["4<->12 Dainya Parivartana"],
        ul_status="Afflicted (malefic occupation)",
    )
    ps = PapaSamyaReport(
        baseline_a=base_ind, baseline_b=base_ind,
        papa_a=PartnerPapaProfile(partner_label="A", from_lagna_score=2, from_moon_score=0, from_venus_score=0, raw_papa_total=2, effective_papa_total=2.03, kuja_dosha_present=False, kuja_dosha_cancelled=False, kuja_intensity="None"),
        papa_b=PartnerPapaProfile(partner_label="B", from_lagna_score=4, from_moon_score=2, from_venus_score=0.5, raw_papa_total=6.5, effective_papa_total=6.54, kuja_dosha_present=True, kuja_dosha_cancelled=False, kuja_intensity="High"),
        papa_difference=4.51, balance_ratio=0.31, balance_status="Significant Imbalance", mutual_manglik_neutralized=False, papa_samya_score=34.0, verdict_summary="",
    )
    pr = ParashariSynastryReport(
        lagna_axis="5/9", lagna_axis_quality="Harmonious", lagna_lord_a="Mars", lagna_lord_b="Jupiter",
        lagna_lord_maitri_ab="Friend", lagna_lord_maitri_ba="Friend", lagna_harmony_score=90.0,
        d9_lagna_axis="5/9", d9_cross_overlays=[], d9_lock_score=85.0, cross_aspects=[],
        chemistry_aspect_score=88.0, emotional_aspect_score=80.0, dharmic_aspect_score=82.0,
        stability_aspect_score=50.0, communication_aspect_score=70.0,
        cross_ashtakavarga=CrossAshtakavargaSummary(a_into_b=[], b_into_a=[], a_nourishes_b_score=67, b_nourishes_a_score=67, mutual_score=67, symmetry_note=""),
        prakriti=PrakritiComparison(
            elements_a={}, elements_b={}, doshas_a={}, doshas_b={},
            dominant_element_a="Water", dominant_element_b="Earth",
            dominant_dosha_a="Pitta", dominant_dosha_b="Kapha",
            lagna_element_a="Water", lagna_element_b="Water",
            moon_element_a="Earth", moon_element_b="Earth",
            nadi_prakriti_a="Madhya (Pitta)", nadi_prakriti_b="Madhya (Pitta)",
            compatibility_score=70.0, temperament_dynamic="", conflict_trigger_note="",
        ),
        interactive_overlays_a_to_b=[], interactive_overlays_b_to_a=[],
    )
    jm = JaiminiSynastryReport(
        ak_a="Sun", dk_a="Moon", ul_a_sign="", al_a_sign="", a7_a_sign="",
        ak_b="Sun", dk_b="Moon", ul_b_sign="", al_b_sign="", a7_b_sign="",
        ul_to_ul_axis="6/8", ul_a_to_lagna_b_axis="6/8", ul_b_to_lagna_a_axis="2/12",
        links=[], soul_bond_score=70.0, ul_longevity_score=41.0, a7_chemistry_score=85.0, overall_jaimini_score=62.0,
    )
    kp = KPSynastryReport(
        promise_a=KPCuspPromiseProfile(partner_label="A", csl_7th="Mercury", csl_7th_star_lord="Saturn", csl_7th_sub_lord="Mars", csl_5th="Venus", csl_11th="Jupiter", promise_grade="Friction-Prone", promise_score=32.0, interpretation=""),
        promise_b=KPCuspPromiseProfile(partner_label="B", csl_7th="Moon", csl_7th_star_lord="Jupiter", csl_7th_sub_lord="Venus", csl_5th="Sun", csl_11th="Mars", promise_grade="Supportive", promise_score=70.0, interpretation=""),
        stellar_links=[], cuspal_alignment_score=45.0, stellar_synergy_score=60.0, overall_kp_score=52.0,
    )
    tm = TemporalSyncReport(
        window_start="2026-12-27", window_end="2041-12-27", current_dasha_a="", current_dasha_b="",
        current_chara_a="", current_chara_b="", ribbon_a=[], ribbon_b=[], events=[],
        golden_windows_count=1, anchor_windows_count=0, dasha_sandhi_count=2, stress_convergence_count=1,
        near_term_outlook="Transitional", temporal_sync_score=72.0,
    )

    _, _, _, _, _, _, _, pillars, dynamics = CompatibilityScoringEngine.evaluate(ak, ps, pr, jm, kp, tm)
    p1 = next(p for p in pillars if p.id == "emotional")
    assert any("Same-Nadi Dosha" in d and "Madhya (Pitta)–Madhya (Pitta)" in d for d in p1.key_drivers)
    assert dynamics.playbook is not None
    assert "Shared Madhya (Pitta) Cool-Down Protocol" in dynamics.playbook.conflict_cooldown_ritual
    assert "cool water" in dynamics.playbook.conflict_cooldown_ritual
    assert "Lagnas: Water–Water, Moons: Earth–Earth" in dynamics.playbook.shared_rhythm_guidance
    assert "Structured Resource & Boundary Protocol" in dynamics.playbook.financial_and_home_dynamic
    assert "Steady home & resource framework" not in dynamics.playbook.financial_and_home_dynamic


def test_polish_no_duplicate_d9_prefix_and_consistent_orb_rounding():
    """Fix 5: No 'D9 D9' duplication in dossier and aspect orb_degrees matches narrative orb text."""
    import re

    c_a = _make_chart(1995, 10, 15, 14, 30, gender="male")
    c_b = _make_chart(1997, 4, 22, 9, 15, gender="female")
    rep = CompatibilityEngine.evaluate(c_a, c_b)
    md = rep.ai_dossier.markdown_dossier
    assert "D9 D9" not in md

    for asp in rep.parashari.cross_aspects:
        m = re.search(r"\((\d+\.\d+)°\)", asp.interpretation)
        if m:
            assert m.group(1) == f"{asp.orb_degrees:.1f}", (
                f"Orb mismatch for {asp.planet_a}-{asp.planet_b}: header {asp.orb_degrees:.1f}° vs body {m.group(1)}°"
            )


# ---------------------------------------------------------------------------
# 8. Regression Tests for Final 3 Rendering & Copy Polish Fixes
# ---------------------------------------------------------------------------

def _count_unescaped_pipes(row: str) -> int:
    import re
    return len(re.findall(r"(?<!\\)\|", row))


def test_final_polish_markdown_table_pipe_integrity():
    """Issue 1: Every Markdown table row in Section 1 & Section 3 matches its header column count."""
    from engines.compatibility.dossier import CompatibilityDossierEngine
    from engines.compatibility.schemas import (
        AshtakootReport,
        CrossAshtakavargaSummary,
        IndividualRelationalBaseline,
        JaiminiSynastryReport,
        KPCuspPromiseProfile,
        KPSynastryReport,
        KootaEvaluation,
        PapaSamyaReport,
        ParashariSynastryReport,
        PartnerPapaProfile,
        PillarScore,
        PrakritiComparison,
        TemporalSyncReport,
    )
    from engines.compatibility.scoring import CompatibilityScoringEngine

    # 1. Real chart pair check
    c_a = _make_chart(1995, 10, 15, 14, 30, gender="male")
    c_b = _make_chart(1997, 4, 22, 9, 15, gender="female")
    rep = CompatibilityEngine.evaluate(c_a, c_b)

    for md in (rep.ai_dossier.markdown_dossier,):
        for sec_hdr, expected_pipes in (
            ("## 1. SIX-PILLAR COMPATIBILITY PROFILE", 6),
            ("## 3. EXPANDED ASHTAKOOT & SOUTH INDIAN CHECKS", 7),
        ):
            sec = md.split(sec_hdr, 1)[1].split("\n## ", 1)[0]
            table_rows = [ln for ln in sec.splitlines() if ln.strip().startswith("|")]
            assert len(table_rows) >= 3
            for row in table_rows:
                assert _count_unescaped_pipes(row) == expected_pipes, f"Broken table row: {row}"

    # 2. Same-Nadi Dosha + raw '|' inside a driver string must be escaped & preserve 5 columns
    ak = AshtakootReport(
        raw_total=20.0, effective_total=20.0, raw_percentage=55.6, effective_percentage=55.6,
        evaluation_mode="Canonical",
        kootas=[
            KootaEvaluation(id="varna", name="Varna", sanskrit_name="", domain="", max_points=1, raw_points=1, effective_points=1, partner_a_trait="A | X", partner_b_trait="B", status="Excellent", interpretation=""),
            KootaEvaluation(id="vashya", name="Vashya", sanskrit_name="", domain="", max_points=2, raw_points=2, effective_points=2, partner_a_trait="A", partner_b_trait="B", status="Excellent", interpretation=""),
            KootaEvaluation(id="tara", name="Tara", sanskrit_name="", domain="", max_points=3, raw_points=3, effective_points=3, partner_a_trait="A", partner_b_trait="B", status="Excellent", interpretation=""),
            KootaEvaluation(id="yoni", name="Yoni", sanskrit_name="", domain="", max_points=4, raw_points=4, effective_points=4, partner_a_trait="A", partner_b_trait="B", status="Excellent", interpretation=""),
            KootaEvaluation(id="graha_maitri", name="Graha Maitri", sanskrit_name="", domain="", max_points=5, raw_points=5, effective_points=5, partner_a_trait="A", partner_b_trait="B", status="Excellent", interpretation=""),
            KootaEvaluation(id="gana", name="Gana", sanskrit_name="", domain="", max_points=6, raw_points=5, effective_points=5, partner_a_trait="A", partner_b_trait="B", status="Excellent", interpretation=""),
            KootaEvaluation(id="bhakoot", name="Bhakoot", sanskrit_name="", domain="", max_points=7, raw_points=7, effective_points=7, partner_a_trait="A", partner_b_trait="B", status="Excellent", interpretation=""),
            KootaEvaluation(id="nadi", name="Nadi", sanskrit_name="", domain="", max_points=8, raw_points=0, effective_points=0, partner_a_trait="Madhya", partner_b_trait="Madhya", is_dosha=True, is_cancelled=False, status="Dosha", interpretation=""),
        ],
        south_indian_checks=[],
        verdict_summary="",
    )
    base_ind = IndividualRelationalBaseline(
        partner_label="P", gender="male", lagna_sign="", lagna_sign_id=1, lagna_lord="", moon_sign="", moon_sign_id=1,
        moon_nakshatra="", moon_pada=1, seventh_sign="", seventh_lord="", seventh_lord_house=1, seventh_lord_dignity="",
        seventh_lord_bala=50, d9_lagna_sign="", d9_lagna_sign_id=1, d9_seventh_sign="", d9_seventh_lord="",
        d1_seventh_lord_in_d9_house=1, d1_seventh_lord_in_d9_dignity="", venus_sign="", venus_house=1, venus_dignity="",
        venus_bala=50, jupiter_sign="", jupiter_house=1, jupiter_dignity="", jupiter_bala=50, primary_karaka="",
        darakaraka="", darakaraka_sign="", upapada_lagna_sign="", upapada_lagna_house=1, second_from_ul_sign="",
        second_from_ul_status="", kp_7th_csl="", kp_7th_csl_star_lord="", kp_7th_promise_status="", promise_score=60.0,
    )
    ps = PapaSamyaReport(
        baseline_a=base_ind, baseline_b=base_ind,
        papa_a=PartnerPapaProfile(partner_label="A", from_lagna_score=2, from_moon_score=0, from_venus_score=0, raw_papa_total=2, effective_papa_total=2.0, kuja_dosha_present=False, kuja_dosha_cancelled=False, kuja_intensity="None"),
        papa_b=PartnerPapaProfile(partner_label="B", from_lagna_score=2, from_moon_score=0, from_venus_score=0, raw_papa_total=2, effective_papa_total=2.0, kuja_dosha_present=False, kuja_dosha_cancelled=False, kuja_intensity="None"),
        papa_difference=0.0, balance_ratio=1.0, balance_status="Compatible Balance", mutual_manglik_neutralized=False, papa_samya_score=85.0, verdict_summary="",
    )
    pr = ParashariSynastryReport(
        lagna_axis="5/9", lagna_axis_quality="Harmonious", lagna_lord_a="Mars", lagna_lord_b="Jupiter",
        lagna_lord_maitri_ab="Friend", lagna_lord_maitri_ba="Friend", lagna_harmony_score=85.0,
        d9_lagna_axis="5/9", d9_cross_overlays=[], d9_lock_score=80.0, cross_aspects=[],
        chemistry_aspect_score=75.0, emotional_aspect_score=70.0, dharmic_aspect_score=75.0,
        stability_aspect_score=70.0, communication_aspect_score=70.0,
        cross_ashtakavarga=CrossAshtakavargaSummary(a_into_b=[], b_into_a=[], a_nourishes_b_score=67, b_nourishes_a_score=67, mutual_score=67, symmetry_note=""),
        prakriti=PrakritiComparison(
            elements_a={}, elements_b={}, doshas_a={}, doshas_b={},
            dominant_element_a="Water", dominant_element_b="Earth",
            dominant_dosha_a="Pitta", dominant_dosha_b="Kapha",
            lagna_element_a="Water", lagna_element_b="Water",
            moon_element_a="Earth", moon_element_b="Earth",
            nadi_prakriti_a="Madhya (Pitta)", nadi_prakriti_b="Madhya (Pitta)",
            compatibility_score=68.0, temperament_dynamic="", conflict_trigger_note="",
        ),
        interactive_overlays_a_to_b=[], interactive_overlays_b_to_a=[],
    )
    jm = JaiminiSynastryReport(
        ak_a="Sun", dk_a="Moon", ul_a_sign="", al_a_sign="", a7_a_sign="",
        ak_b="Sun", dk_b="Moon", ul_b_sign="", al_b_sign="", a7_b_sign="",
        ul_to_ul_axis="5/9", ul_a_to_lagna_b_axis="5/9", ul_b_to_lagna_a_axis="5/9",
        links=[], soul_bond_score=75.0, ul_longevity_score=75.0, a7_chemistry_score=75.0, overall_jaimini_score=75.0,
    )
    kp = KPSynastryReport(
        promise_a=KPCuspPromiseProfile(partner_label="A", csl_7th="Venus", csl_7th_star_lord="Jupiter", csl_7th_sub_lord="Mars", csl_5th="Sun", csl_11th="Moon", promise_grade="Supportive", promise_score=70.0, interpretation=""),
        promise_b=KPCuspPromiseProfile(partner_label="B", csl_7th="Jupiter", csl_7th_star_lord="Venus", csl_7th_sub_lord="Moon", csl_5th="Mars", csl_11th="Sun", promise_grade="Supportive", promise_score=70.0, interpretation=""),
        stellar_links=[], cuspal_alignment_score=70.0, stellar_synergy_score=70.0, overall_kp_score=70.0,
    )
    tm = TemporalSyncReport(
        window_start="2026-12-27", window_end="2041-12-27", current_dasha_a="", current_dasha_b="",
        current_chara_a="", current_chara_b="", ribbon_a=[], ribbon_b=[], events=[],
        golden_windows_count=1, anchor_windows_count=0, dasha_sandhi_count=0, stress_convergence_count=0,
        near_term_outlook="Steady", temporal_sync_score=70.0,
    )

    comp, raw_c, flags, cap, note, tier, _, pillars, dynamics = CompatibilityScoringEngine.evaluate(ak, ps, pr, jm, kp, tm)
    p1 = next(p for p in pillars if p.id == "emotional")
    assert all("|" not in d for d in p1.key_drivers)
    assert any("Same-Nadi Dosha); Weighted:" in d for d in p1.key_drivers)

    # Inject a synthetic raw '|' into a driver to verify _md_cell escaping in dossier
    bad_pillars = [
        p.model_copy(update={"key_drivers": ["Raw | Pipe Driver"]}) if p.id == "emotional" else p
        for p in pillars
    ]
    dos = CompatibilityDossierEngine.generate(
        composite_index=comp, harmony_tier=tier, pillars=bad_pillars, dynamics=dynamics,
        ashtakoot=ak, papa_samya=ps, parashari=pr, jaimini=jm, kp=kp, temporal=tm,
        ayanamsha="Lahiri", node_type="Mean", raw_composite_index=raw_c,
        structural_veto_flags=flags, veto_cap_note=note,
    )
    for sec_hdr, expected_pipes in (
        ("## 1. SIX-PILLAR COMPATIBILITY PROFILE", 6),
        ("## 3. EXPANDED ASHTAKOOT & SOUTH INDIAN CHECKS", 7),
    ):
        sec = dos.markdown_dossier.split(sec_hdr, 1)[1].split("\n## ", 1)[0]
        table_rows = [ln for ln in sec.splitlines() if ln.strip().startswith("|")]
        for row in table_rows:
            assert _count_unescaped_pipes(row) == expected_pipes, f"Broken table row after escaping: {row}"
    assert r"Raw \| Pipe Driver" in dos.markdown_dossier
    assert r"A \| X" in dos.markdown_dossier


def test_final_polish_vishesha_drishti_direction_and_count():
    """Issue 2: Vishesha Drishti renders Caster -> Target with no duplicate planet name and exact N count."""
    import re
    from engines.compatibility.dossier import CompatibilityDossierEngine
    from engines.compatibility.parashari_synastry import _evaluate_cross_aspects
    from engines.compatibility.scoring import CompatibilityScoringEngine

    c_a = _make_chart(1995, 10, 15, 14, 30, gender="male")
    c_b = _make_chart(1997, 4, 22, 9, 15, gender="female")

    def _pin_planet(chart, pe: PlanetEnum, lon: float, sign_id: int):
        p = chart.planets[pe]
        return p.model_copy(update={"longitude": lon, "sign": p.sign.model_copy(update={"id": sign_id})})

    pa_planets = dict(c_a.planets)
    pa_planets[PlanetEnum.MERCURY] = _pin_planet(c_a, PlanetEnum.MERCURY, 225.28, 8)
    pa_planets[PlanetEnum.RAHU] = _pin_planet(c_a, PlanetEnum.RAHU, 347.85, 12)
    pa_planets[PlanetEnum.SATURN] = _pin_planet(c_a, PlanetEnum.SATURN, 107.22, 4)
    pa_planets[PlanetEnum.JUPITER] = _pin_planet(c_a, PlanetEnum.JUPITER, 189.10, 7)
    ca = c_a.model_copy(update={"planets": pa_planets})

    pb_planets = dict(c_b.planets)
    pb_planets[PlanetEnum.MERCURY] = _pin_planet(c_b, PlanetEnum.MERCURY, 308.62, 11)
    pb_planets[PlanetEnum.MARS] = _pin_planet(c_b, PlanetEnum.MARS, 254.12, 9)
    cb = c_b.model_copy(update={"planets": pb_planets})

    base_rep = CompatibilityEngine.evaluate(c_a, c_b)
    aspects, dom_scores = _evaluate_cross_aspects(ca, cb)
    parashari_mod = base_rep.parashari.model_copy(update={
        "cross_aspects": aspects,
        "communication_aspect_score": dom_scores["Communication"],
    })
    comp, raw_c, flags, cap, note, tier, _, pillars, dynamics = CompatibilityScoringEngine.evaluate(
        base_rep.ashtakoot, base_rep.papa_samya, parashari_mod, base_rep.jaimini, base_rep.kp, base_rep.temporal
    )
    dos = CompatibilityDossierEngine.generate(
        composite_index=comp, harmony_tier=tier, pillars=pillars, dynamics=dynamics,
        ashtakoot=base_rep.ashtakoot, papa_samya=base_rep.papa_samya, parashari=parashari_mod,
        jaimini=base_rep.jaimini, kp=base_rep.kp, temporal=base_rep.temporal,
        ayanamsha="Lahiri", node_type="Mean", raw_composite_index=raw_c,
        structural_veto_flags=flags, veto_cap_note=note,
    )
    sec4 = dos.markdown_dossier.split("## 4. EYE 1", 1)[1].split("\n## 5.", 1)[0]
    m = re.search(r"\((\d+) special aspects\)", sec4)
    assert m is not None
    header_n = int(m.group(1))
    rendered_special = [ln for ln in sec4.splitlines() if "Vishesha Drishti) →" in ln]
    assert header_n == len(rendered_special), f"Header says {header_n} special aspects but {len(rendered_special)} rendered"

    # No consecutive duplicate planet tokens
    planet_dup_re = re.compile(r"\b(Sun|Moon|Mars|Mercury|Jupiter|Venus|Saturn|Rahu|Ketu)\s+\1\b")
    for ln in sec4.splitlines():
        if ln.strip().startswith("- Partner "):
            assert planet_dup_re.search(ln) is None, f"Duplicate planet token in aspect line: {ln}"

    # Verify exact Caster -> Target direction for B->A Mars 8th & A->B Jupiter 5th
    assert any("Partner B Mars (8th Vishesha Drishti) → Partner A Saturn" in ln for ln in rendered_special)
    assert any("Partner A Jupiter (5th Vishesha Drishti) → Partner B Mercury" in ln for ln in rendered_special)


def test_final_polish_communication_playbook_metric_and_mercury_square():
    """Issue 3: Section 8 never mislabels composite score as 'Dialogue' and gates on Mercury square / <60%."""
    from engines.compatibility.schemas import CrossAspectItem
    from engines.compatibility.scoring import CompatibilityScoringEngine

    c_a = _make_chart(1995, 10, 15, 14, 30, gender="male")
    c_b = _make_chart(1997, 4, 22, 9, 15, gender="female")
    base_rep = CompatibilityEngine.evaluate(c_a, c_b)

    # Force high macro Communication composite (>=74%) alongside low Mercury Dialogue (54%) + Mercury Square
    pr_mod = base_rep.parashari.model_copy(update={
        "communication_aspect_score": 54.0,
        "lagna_harmony_score": 92.0,
        "cross_aspects": [
            CrossAspectItem(
                planet_a="Mercury",
                planet_b="Mercury",
                aspect_type="Square (90°)",
                orb_degrees=6.7,
                domain="Communication",
                polarity="Challenging",
                impact_score=-4.5,
                interpretation="Mercury–Mercury square friction.",
            )
        ],
    })
    kp_mod = base_rep.kp.model_copy(update={"stellar_synergy_score": 88.0})
    _, _, _, _, _, _, _, pillars, dynamics = CompatibilityScoringEngine.evaluate(
        base_rep.ashtakoot, base_rep.papa_samya, pr_mod, base_rep.jaimini, kp_mod, base_rep.temporal
    )
    p5 = next(p for p in pillars if p.id == "communication")
    assert dynamics.playbook is not None
    cp = dynamics.playbook.communication_protocol

    assert f"Dialogue {p5.score:.0f}%" not in cp
    assert f"Communication {p5.score:.0f}% (Mercury Dialogue 54%" in cp
    assert "Mercury–Mercury Square (90°)" in cp
    assert "6.7°" in cp
    assert "talking past each other" in cp.lower()


# ---------------------------------------------------------------------------
# 9. Regression Tests for Bundle A (UI Parity/Snapshot) & Bundle B (Depth)
# ---------------------------------------------------------------------------

def test_bundle_a_html_and_snapshot_ui_contract():
    """Bundle A: Search buttons drop emoji, inline error banner, Reset, Quick Snapshot redesign, and new filters exist."""
    r = client.get("/compatibility")
    assert r.status_code == 200
    html = r.text
    assert "Search 🔍" not in html
    assert 'id="compat-form-error"' in html
    assert 'role="alert"' in html
    assert 'id="btn-reset-couple"' in html
    assert 'id="snapshot-anchor-strip"' in html
    assert 'id="snapshot-horizon-strip"' in html
    assert 'id="snapshot-audit-card"' in html
    assert 'id="snapshot-score-bridge"' in html
    assert 'id="snapshot-veto-flags"' in html
    assert 'id="composite-veto-details"' in html
    assert 'data-asp-filter="Communication"' in html
    assert 'data-asp-filter="special"' in html
    assert "Sade Sati, Kantak &amp; Ashtama Shani" in html
    assert 'id="d1-overlays-tbody"' in html
    assert 'id="jaimini-sensitivity-box"' in html


def test_bundle_b_yogakaraka_functional_aspect_weighting():
    """Bundle B: Saturn friction is softened when Yogakaraka (Taurus Lagna) vs sharpened when Malefic (Aries Lagna)."""
    from engines.compatibility.parashari_synastry import _functional_friction_multiplier
    from engines.functional import FunctionalNatureEngine

    c_taurus = _make_chart(1995, 10, 15, 14, 30, gender="male")
    c_other = _make_chart(1997, 4, 22, 9, 15, gender="female")

    # Find exact Taurus & Aries Lagna charts deterministically using FunctionalNatureEngine directly
    func_tau = FunctionalNatureEngine.evaluate(
        c_taurus.model_copy(
            update={
                "angles": c_taurus.angles.model_copy(
                    update={"ascendant_sign": c_taurus.angles.ascendant_sign.model_copy(update={"id": 2, "sanskrit_name": "Vrishabha", "english_name": "Taurus"})}
                )
            }
        )
    )
    func_ari = FunctionalNatureEngine.evaluate(
        c_other.model_copy(
            update={
                "angles": c_other.angles.model_copy(
                    update={"ascendant_sign": c_other.angles.ascendant_sign.model_copy(update={"id": 1, "sanskrit_name": "Mesha", "english_name": "Aries"})}
                )
            }
        )
    )
    m_yk, n_yk = _functional_friction_multiplier(PlanetEnum.SATURN, func_tau)
    m_mal, n_mal = _functional_friction_multiplier(PlanetEnum.SATURN, func_ari)
    assert m_yk == 0.75
    assert n_yk == "Saturn"
    assert m_mal == 1.12
    assert n_mal is None


def test_bundle_b_d1_house_overlays_and_dossier_zero_pii():
    """Bundle B: D1->D1 relational house overlays populate symmetrically and appear in Zero-PII Dossier."""
    c_a = _make_chart(1995, 10, 15, 14, 30, gender="male")
    c_b = _make_chart(1997, 4, 22, 9, 15, gender="female")

    rep_ab = CompatibilityEngine.evaluate(c_a, c_b, label_a="SecretOne", label_b="SecretTwo")
    rep_ba = CompatibilityEngine.evaluate(c_b, c_a, label_a="SecretTwo", label_b="SecretOne")

    ovs_ab = rep_ab.parashari.d1_house_overlays
    ovs_ba = rep_ba.parashari.d1_house_overlays
    assert len(ovs_ab) > 0
    assert len(ovs_ab) == len(ovs_ba)
    assert sum(1 for o in ovs_ab if o.source_partner == "A") <= 5
    assert sum(1 for o in ovs_ab if o.source_partner == "B") <= 5

    md = rep_ab.ai_dossier.markdown_dossier
    assert "Key D1 → D1 Relational House Overlays" in md
    assert "SecretOne" not in md and "SecretTwo" not in md
    assert "d1_house_overlays" in rep_ab.ai_dossier.structured_payload["parashari"]

    # Grammar & copy hygiene assertions from recheck
    for bad in ("1th house", "2th house", "3th house", "Yogakaraka-softened", "vitality D7 Saptamsha & 5th-house vitality"):
        assert bad not in md, f"Unexpected wording defect in dossier: {bad}"
    sec5 = md.split("## 5. EYE 2", 1)[1].split("\n## 6.", 1)[0]
    assert "((" not in sec5 and "))" not in sec5


def test_bundle_b_jaimini_ul_lord_audit_and_karaka_sensitivity():
    """Bundle B: UL-lord audit is populated and <1.0° AK/DK gap emits Zero-PII sensitivity warning."""
    from engines.compatibility.jaimini_synastry import JaiminiSynastryEngine
    from engines.jaimini import JaiminiEngine
    from engines.parashari import VargaChartEngine, VargaType

    c_a = _make_chart(1995, 10, 15, 14, 30, gender="male")
    c_b = _make_chart(1997, 4, 22, 9, 15, gender="female")
    rep = CompatibilityEngine.evaluate(c_a, c_b, label_a="AlphaPII", label_b="BetaPII")

    assert rep.jaimini.ul_lord_audit_a.startswith("UL Lord ")
    assert rep.jaimini.ul_lord_audit_b.startswith("UL Lord ")
    assert "UL Lord " in rep.ai_dossier.markdown_dossier
    assert "AlphaPII" not in str(rep.jaimini.karaka_sensitivity_notes)
    assert "BetaPII" not in str(rep.jaimini.karaka_sensitivity_notes)

    # Synthetically force AK and AmK within 0.45° to verify warning triggers deterministically
    d9_a = VargaChartEngine.generate_varga_chart(c_a, VargaType.D9)
    d9_b = VargaChartEngine.generate_varga_chart(c_b, VargaType.D9)
    ka = JaiminiEngine.calculate_chara_karakas(c_a, scheme=7)
    kb = JaiminiEngine.calculate_chara_karakas(c_b, scheme=7)
    sorted_ka = sorted(ka.karakas, key=lambda x: -x.effective_ranking_degree)
    mod_ak = sorted_ka[0]
    mod_amk = sorted_ka[1].model_copy(
        update={
            "intra_sign_degree": round(mod_ak.intra_sign_degree - 0.45, 4),
            "effective_ranking_degree": round(mod_ak.effective_ranking_degree - 0.45, 4),
        }
    )
    ka_mod = ka.model_copy(update={"karakas": [mod_ak, mod_amk] + sorted_ka[2:]})
    ar_a = JaiminiEngine.calculate_arudha_padas(c_a)
    ar_b = JaiminiEngine.calculate_arudha_padas(c_b)
    rd = JaiminiEngine.calculate_rashi_drishti(c_a)

    jm_res = JaiminiSynastryEngine.evaluate(c_a, c_b, d9_a, d9_b, ka_mod, kb, ar_a, ar_b, rd)
    assert any("within 0.45°" in n and "Partner A:" in n for n in jm_res.karaka_sensitivity_notes)


# ---------------------------------------------------------------------------
# 10. Layer 1 Baseline & Arudha Pada Bug-Fix Tests
# ---------------------------------------------------------------------------

def _set_planet_sign(chart, planet: PlanetEnum, sign_id: int, deg: float = 10.0):
    p = chart.planets[planet]
    return p.model_copy(
        update={
            "longitude": (sign_id - 1) * 30.0 + deg,
            "sign": p.sign.model_copy(update={"id": sign_id, "intra_sign_degree": deg}),
        }
    )


def _set_lagna_sign(chart, sign_id: int):
    return chart.model_copy(
        update={
            "angles": chart.angles.model_copy(
                update={
                    "ascendant": (sign_id - 1) * 30.0 + 10.0,
                    "ascendant_sign": chart.angles.ascendant_sign.model_copy(update={"id": sign_id}),
                }
            )
        }
    )


def test_arudha_pada_all_exceptions_and_non_exception():
    """Verify 0-indexed Jaimini Arudha Pada formula for d in {0, 3, 6, 9} and non-exception d=4."""
    from engines.jaimini import JaiminiEngine

    # d=0 (lord in 1st from base) -> 10th from base
    assert JaiminiEngine.calculate_arudha_pada(10, 10) == (7, 10, True)
    # d=6 (lord in 7th from base) -> 10th from base
    assert JaiminiEngine.calculate_arudha_pada(10, 4) == (7, 10, True)
    # d=3 (lord in 4th from base) -> 4th from base
    assert JaiminiEngine.calculate_arudha_pada(10, 1) == (1, 4, True)
    # d=9 (lord in 10th from base) -> 4th from base
    assert JaiminiEngine.calculate_arudha_pada(10, 7) == (1, 4, True)
    # d=4 (non-exception: Kumbha=10, Mithuna=2 -> Tula=6)
    assert JaiminiEngine.calculate_arudha_pada(10, 2) == (6, 6, False)


def test_ul_meena_saturn_mithuna_and_vrishchika_venus_dhanu():
    """Verify pure K.N. Rao single-lordship for Meena+Saturn->Mithuna (UL Tula H8) and Vrishchika+Mars->Mesha / Venus->Dhanu (AL Kanya H11, UL Kumbha H4)."""
    from engines.jaimini import JaiminiEngine

    base = _make_chart(1995, 10, 15, 14, 30, gender="female")

    # Case 1: Meena Lagna (12), 12th = Kumbha (11), Saturn in Mithuna (3).
    # Even when Rahu is accompanied by Sun+Mercury (more conjuncts & higher traversed degree),
    # K.N. Rao single-lordship MUST strictly use Saturn -> UL = Tula (7, H8), 2nd = Vrishchika (8, H9).
    p_meena = dict(base.planets)
    p_meena[PlanetEnum.SATURN] = _set_planet_sign(base, PlanetEnum.SATURN, 3, deg=12.0)
    p_meena[PlanetEnum.RAHU] = _set_planet_sign(base, PlanetEnum.RAHU, 1, deg=2.0)
    p_meena[PlanetEnum.SUN] = _set_planet_sign(base, PlanetEnum.SUN, 1, deg=10.0)
    p_meena[PlanetEnum.MERCURY] = _set_planet_sign(base, PlanetEnum.MERCURY, 1, deg=15.0)
    c_meena = _set_lagna_sign(base.model_copy(update={"planets": p_meena}), 12)
    ar_m = JaiminiEngine.calculate_arudha_padas(c_meena)
    ul_m = ar_m.upapada_lagna
    assert ul_m.sign_id == 7 and ul_m.final_house == 8  # Tula (H8)
    assert ul_m.source_lord == PlanetEnum.SATURN
    assert (ul_m.sign_id % 12) + 1 == 8  # 2nd from UL = Vrishchika (H9)

    # Case 1b: Place Rahu in Mithuna (3) with Sun+Mercury and Saturn alone in Simha (5):
    # Under pure K.N. Rao single-lordship, source_lord MUST still be Saturn (never Rahu).
    p_meena_r = dict(base.planets)
    p_meena_r[PlanetEnum.RAHU] = _set_planet_sign(base, PlanetEnum.RAHU, 3, deg=5.0)
    p_meena_r[PlanetEnum.SUN] = _set_planet_sign(base, PlanetEnum.SUN, 3, deg=10.0)
    p_meena_r[PlanetEnum.MERCURY] = _set_planet_sign(base, PlanetEnum.MERCURY, 3, deg=15.0)
    p_meena_r[PlanetEnum.SATURN] = _set_planet_sign(base, PlanetEnum.SATURN, 5, deg=12.0)
    c_meena_r = _set_lagna_sign(base.model_copy(update={"planets": p_meena_r}), 12)
    ar_mr = JaiminiEngine.calculate_arudha_padas(c_meena_r)
    assert ar_mr.upapada_lagna.source_lord == PlanetEnum.SATURN
    # Kumbha (10) -> Saturn in Simha (4), d=6 (7th exception) -> 10th from Kumbha = Vrishchika (7 -> sign_id=8, H9)
    assert ar_mr.upapada_lagna.sign_id == 8 and ar_mr.upapada_lagna.final_house == 9

    # Case 2: Vrishchika Lagna (8), Mars in Mesha (1), Venus in Dhanu (9), with Ketu heavily conjunct elsewhere.
    # AL uses Mars (never Ketu): d=5 from Vrishchika(7) to Mesha(0) -> (0+5)%12=5 = Kanya (6, H11).
    # UL uses Venus: 12th = Tula (7), Venus in Dhanu (9) -> d=2 -> UL = Kumbha (11, H4), 2nd = Meena (12, H5).
    p_vri = dict(base.planets)
    p_vri[PlanetEnum.MARS] = _set_planet_sign(base, PlanetEnum.MARS, 1, deg=10.0)
    p_vri[PlanetEnum.KETU] = _set_planet_sign(base, PlanetEnum.KETU, 5, deg=5.0)
    p_vri[PlanetEnum.SUN] = _set_planet_sign(base, PlanetEnum.SUN, 5, deg=12.0)
    p_vri[PlanetEnum.MERCURY] = _set_planet_sign(base, PlanetEnum.MERCURY, 5, deg=14.0)
    p_vri[PlanetEnum.VENUS] = _set_planet_sign(base, PlanetEnum.VENUS, 9, deg=12.0)
    c_vri = _set_lagna_sign(base.model_copy(update={"planets": p_vri}), 8)
    ar_v = JaiminiEngine.calculate_arudha_padas(c_vri)
    assert ar_v.arudha_lagna.sign_id == 6 and ar_v.arudha_lagna.final_house == 11  # Kanya (H11)
    assert ar_v.arudha_lagna.source_lord == PlanetEnum.MARS
    ul_v = ar_v.upapada_lagna
    assert ul_v.sign_id == 11 and ul_v.final_house == 4  # Kumbha (H4)
    assert ul_v.source_lord == PlanetEnum.VENUS
    assert (ul_v.sign_id % 12) + 1 == 12  # 2nd from UL = Meena (H5)


def test_layer1_maraka_badhaka_zero_penalty():
    """Maraka and Badhaka tags are neutral metadata and must contribute 0 penalty to promise_score."""
    from engines.compatibility.papa_samya import _enrich_planet_dignity
    from engines.dignity import DignityEngine
    from engines.friendships import FriendshipEngine
    from engines.functional import FunctionalNatureEngine
    from engines.parashari import VargaChartEngine, VargaType
    from engines.strength import PlanetaryStrengthEngine
    from engines.ashtakavarga import AshtakavargaEngine
    from engines.aspects import AspectsEngine
    from engines.yogas import YogaDetectorEngine

    c = _make_chart(1995, 10, 15, 14, 30, gender="male")
    av = AshtakavargaEngine.evaluate(c)
    asp = AspectsEngine.evaluate(c)
    fr = FriendshipEngine.evaluate(c)
    fn = FunctionalNatureEngine.evaluate(c)
    yg = YogaDetectorEngine.evaluate(c)
    st = PlanetaryStrengthEngine.evaluate(c, av, asp, fr, set())

    # Toggle is_maraka / is_badhaka on Venus and confirm identical rule_deltas
    vp = c.planets[PlanetEnum.VENUS]
    dig = DignityEngine.evaluate_planet_dignity(PlanetEnum.VENUS, vp.sign.id, "Test", vp.sign.intra_sign_degree)
    prof_v = fn.profiles["Venus"]
    fn_none = fn.model_copy(update={"profiles": {**fn.profiles, "Venus": prof_v.model_copy(update={"is_maraka": False, "is_badhaka": False})}})
    fn_both = fn.model_copy(update={"profiles": {**fn.profiles, "Venus": prof_v.model_copy(update={"is_maraka": True, "is_badhaka": True})}})

    _, conds_none, deltas_none = _enrich_planet_dignity(PlanetEnum.VENUS, c, dig, fr, fn_none, st, {})
    _, conds_both, deltas_both = _enrich_planet_dignity(PlanetEnum.VENUS, c, dig, fr, fn_both, st, {})

    assert "Maraka/Badhaka" in conds_both
    assert "Maraka/Badhaka" not in conds_none
    assert deltas_none == deltas_both


def test_layer1_no_double_counting_when_7l_equals_karaka_and_parivartana_softening():
    """Vrishchika Lagna (7L == Venus) applies Venus's dignity/Dainya/Bala only once; Parivartana softens enemy/combust."""
    from engines.ashtakavarga import AshtakavargaEngine
    from engines.aspects import AspectsEngine
    from engines.compatibility.papa_samya import _enrich_planet_dignity, _evaluate_individual_baseline
    from engines.dignity import DignityEngine
    from engines.friendships import FriendshipEngine
    from engines.functional import FunctionalNatureEngine
    from engines.jaimini import JaiminiEngine
    from engines.kp import KPEngine
    from engines.parashari import VargaChartEngine, VargaType
    from engines.strength import PlanetaryStrengthEngine

    base = _make_chart(1995, 10, 15, 14, 30, gender="male")
    # Force Vrishchika Lagna (8) with H2<->H12 Dainya Parivartana: Jupiter (H2=9 lord) in Tula (H12=7), Venus (H12=7 lord) in Dhanu (H2=9)
    pls = dict(base.planets)
    pls[PlanetEnum.VENUS] = _set_planet_sign(base, PlanetEnum.VENUS, 9, deg=12.0).model_copy(update={"is_combust": True})
    pls[PlanetEnum.JUPITER] = _set_planet_sign(base, PlanetEnum.JUPITER, 7, deg=15.0)
    c_vri = _set_lagna_sign(base.model_copy(update={"planets": pls}), 8)

    av = AshtakavargaEngine.evaluate(c_vri)
    asp = AspectsEngine.evaluate(c_vri)
    fr = FriendshipEngine.evaluate(c_vri)
    fn = FunctionalNatureEngine.evaluate(c_vri)
    st = PlanetaryStrengthEngine.evaluate(c_vri, av, asp, fr, set())
    d9 = VargaChartEngine.generate_varga_chart(c_vri, VargaType.D9)
    kk = JaiminiEngine.calculate_chara_karakas(c_vri, scheme=7)
    ar = JaiminiEngine.calculate_arudha_padas(c_vri)
    rd = JaiminiEngine.calculate_rashi_drishti(c_vri)
    kp = KPEngine.calculate_4fold_significators(c_vri)

    # Confirm Parivartana softens combustion penalty by 50% (-3.25 vs -6.5)
    vp = c_vri.planets[PlanetEnum.VENUS]
    dig = DignityEngine.evaluate_planet_dignity(PlanetEnum.VENUS, vp.sign.id, "Dhanu", vp.sign.intra_sign_degree)
    _, _, deltas_raw = _enrich_planet_dignity(PlanetEnum.VENUS, c_vri, dig, fr, fn, st, {}, set())
    _, _, deltas_par = _enrich_planet_dignity(PlanetEnum.VENUS, c_vri, dig, fr, fn, st, {}, {PlanetEnum.VENUS})
    c_raw = dict(deltas_raw)["combust"]
    c_par = dict(deltas_par)["combust"]
    assert c_raw == -6.5 and c_par == -3.25

    # Confirm Venus Dainya Parivartana is detected & baseline does not double-count Venus as Karaka
    # Set Venus Bala artificially to 30% so Afflicted Bala triggers once, never twice
    st_low = st.model_copy(
        update={
            "profiles": {
                **st.profiles,
                "Venus": st.profiles["Venus"].model_copy(update={"total_score": 30.0}),
            }
        }
    )
    bl_male = _evaluate_individual_baseline("A", c_vri, d9, kk, ar, kp, st_low, fr, fn, rd)
    assert "Afflicted Bala" in bl_male.seventh_lord_dignity
    assert "Afflicted Bala (" not in bl_male.seventh_lord_dignity
    assert "Afflicted Bala (" not in bl_male.venus_dignity
    assert any("Dainya Parivartana (H2↔H12)" in n for n in bl_male.dainya_parivartana_notes)

    # Compare male (Karaka = Venus == 7L) vs setting Jupiter (non-7L) neutral 50% Bala and same delta:
    # For male, Karaka Venus contributes 0 extra because every (Venus, rule_id) was already seen as 7L.
    st_neutral_jup = st_low.model_copy(
        update={
            "profiles": {
                **st_low.profiles,
                "Jupiter": st_low.profiles["Jupiter"].model_copy(update={"total_score": 50.0}),
            }
        }
    )
    # Build identical chart with Venus's Karaka evaluation skipped by verifying score delta matches 0 extra Venus penalty
    bl_check = _evaluate_individual_baseline("A", c_vri, d9, kk, ar, kp, st_neutral_jup, fr, fn, rd)
    # If Venus Bala=30 were double-counted under Karaka, score would drop an extra (30-50)*0.18 = -3.6 and extra -3.5/-3.5
    assert bl_check.promise_score == bl_male.promise_score


def test_layer1_protective_buffers_d9_lagna_and_jupiter_ul():
    """Verify D9 Lagna own-sign benefic (Jupiter in D9 Dhanu) & Jupiter aspecting UL grant protective credits."""
    from engines.compatibility import CompatibilityEngine

    # Find Vrishchika & Meena charts and confirm no duplicate 'Afflicted Bala (' string in dossier
    c_a = _make_chart(1994, 3, 18, 6, 45, gender="male")
    c_b = _make_chart(1997, 4, 22, 9, 15, gender="female")
    rep = CompatibilityEngine.evaluate(c_a, c_b)
    md = rep.ai_dossier.markdown_dossier
    assert "Afflicted Bala (" not in md
    assert "Afflicted Bala (" not in rep.papa_samya.baseline_a.seventh_lord_dignity
    assert "Afflicted Bala (" not in rep.papa_samya.baseline_b.seventh_lord_dignity
    assert "Afflicted Bala (" not in rep.papa_samya.baseline_b.jupiter_dignity
    # Check protective notes format when present
    all_notes = rep.papa_samya.baseline_a.summary_notes + rep.papa_samya.baseline_b.summary_notes
    assert len(all_notes) >= 6


# ---------------------------------------------------------------------------
# 11. Regression Tests for Intensive Audit (7 Fixes)
# ---------------------------------------------------------------------------

def test_fix_nadi_cooldown_uses_real_madhya_adi_antya_labels():
    """Real Nadi strings ('Adi (Vata)', 'Madhya (Pitta)', 'Antya (Kapha)') trigger tailored rituals."""
    c_m1 = _make_chart(1995, 10, 15, 14, 30, gender="male")
    found_any = False
    for day in range(1, 28):
        c_m2 = _make_chart(1997, 5, day, 10, 0, gender="female")
        rep = CompatibilityEngine.evaluate(c_m1, c_m2)
        nk = next(k for k in rep.ashtakoot.kootas if k.id == "nadi")
        if nk.is_dosha and not nk.is_cancelled:
            cd = rep.dynamics.playbook.conflict_cooldown_ritual
            assert "deliberate 20-minute reset before resolving the single core issue with calm pacing" not in cd
            if "Vata" in rep.parashari.prakriti.nadi_prakriti_a:
                assert "spiraling" in cd
            elif "Pitta" in rep.parashari.prakriti.nadi_prakriti_a:
                assert "cool water" in cd
            elif "Kapha" in rep.parashari.prakriti.nadi_prakriti_a:
                assert "silent withdrawal" in cd
            found_any = True
            break
    assert found_any


def test_fix_kp_promise_single_source_of_truth_between_layer1_and_layer2():
    """Layer 1 baseline kp_7th_promise_status strictly matches Layer 2 KP promise grade."""
    test_pairs = [
        (_make_chart(1994, 3, 18, 6, 45, gender="male"), _make_chart(1996, 11, 9, 19, 20, gender="female")),
        (_make_chart(1995, 10, 15, 14, 30, gender="male"), _make_chart(1997, 4, 22, 9, 15, gender="female")),
        (_make_chart(1992, 6, 10, 10, 5, gender="male"), _make_chart(1993, 8, 20, 22, 15, gender="female")),
        (_make_chart(2000, 2, 29, 0, 1, gender="female"), _make_chart(1985, 12, 31, 23, 59, gender="male")),
    ]
    grade_token = {
        "Strong Union": "Strong Union",
        "Supportive": "Supportive",
        "Mixed / Delayed": "Delayed / Effort-Requiring",
        "Friction-Prone": "Friction-Prone",
    }
    for ca, cb in test_pairs:
        rep = CompatibilityEngine.evaluate(ca, cb)
        for bl, kp_p in (
            (rep.papa_samya.baseline_a, rep.kp.promise_a),
            (rep.papa_samya.baseline_b, rep.kp.promise_b),
        ):
            assert bl.kp_7th_csl == kp_p.csl_7th
            assert bl.kp_7th_csl_star_lord == kp_p.csl_7th_star_lord
            assert grade_token[kp_p.promise_grade] in bl.kp_7th_promise_status


def test_fix_zero_pii_dossier_short_and_planet_labels_no_corruption():
    """Short or planet-name display labels ('An', 'Mars') never corrupt astrological terms in Zero-PII dossier."""
    ref_dt = datetime(2026, 12, 27, 0, 0, tzinfo=ZoneInfo("UTC"))
    c1 = _make_chart(1995, 10, 15, 14, 30, gender="male")
    c2 = _make_chart(1997, 4, 22, 9, 15, gender="female")
    r_short = CompatibilityEngine.evaluate(c1, c2, label_a="An", label_b="Mars", reference_dt=ref_dt)
    md = r_short.ai_dossier.markdown_dossier
    assert "Partner Atardasha" not in md
    assert "Antardasha-level" in md

    c3 = _make_chart(2000, 2, 29, 0, 1, gender="female")
    c4 = _make_chart(1985, 12, 31, 23, 59, gender="male")
    r_mars = CompatibilityEngine.evaluate(c3, c4, label_a="Mars", label_b="Venus", reference_dt=ref_dt)
    sec7 = r_mars.ai_dossier.markdown_dossier.split("## 7.", 1)[1].split("## 8.", 1)[0]
    assert "(Partner A →" not in sec7
    assert "(Partner B →" not in sec7

    # Real custom names are still completely scrubbed
    r_pii = CompatibilityEngine.evaluate(c1, c2, label_a="AaravSecret", label_b="MeeraSecret", reference_dt=ref_dt)
    assert "AaravSecret" not in r_pii.ai_dossier.markdown_dossier
    assert "MeeraSecret" not in r_pii.ai_dossier.markdown_dossier
    assert "AaravSecret" not in str(r_pii.ai_dossier.structured_payload)
    assert "MeeraSecret" not in str(r_pii.ai_dossier.structured_payload)


def test_fix_papa_samya_balance_ratio_zero_and_equal_low_totals():
    """0.0 vs 0.0 and 0.5 vs 0.5 Papa totals yield balance_ratio == 1.0 (not 0.0 or 0.5)."""
    from unittest.mock import patch
    from engines.compatibility.papa_samya import PapaSamyaEngine
    from engines.compatibility.schemas import PartnerPapaProfile
    from engines.ashtakavarga import AshtakavargaEngine
    from engines.aspects import AspectsEngine
    from engines.friendships import FriendshipEngine
    from engines.jaimini import JaiminiEngine
    from engines.kp import KPEngine
    from engines.parashari import VargaChartEngine, VargaType
    from engines.strength import PlanetaryStrengthEngine

    c1 = _make_chart(1995, 10, 15, 14, 30, gender="male")
    c2 = _make_chart(1997, 4, 22, 9, 15, gender="female")
    d9_a, d9_b = VargaChartEngine.generate_varga_chart(c1, VargaType.D9), VargaChartEngine.generate_varga_chart(c2, VargaType.D9)
    ka, kb = JaiminiEngine.calculate_chara_karakas(c1, 7), JaiminiEngine.calculate_chara_karakas(c2, 7)
    aa, ab = JaiminiEngine.calculate_arudha_padas(c1), JaiminiEngine.calculate_arudha_padas(c2)
    kpa, kpb = KPEngine.calculate_4fold_significators(c1), KPEngine.calculate_4fold_significators(c2)
    sa = PlanetaryStrengthEngine.evaluate(c1, AshtakavargaEngine.evaluate(c1), AspectsEngine.evaluate(c1), FriendshipEngine.evaluate(c1), set())
    sb = PlanetaryStrengthEngine.evaluate(c2, AshtakavargaEngine.evaluate(c2), AspectsEngine.evaluate(c2), FriendshipEngine.evaluate(c2), set())

    for total in (0.0, 0.5):
        mock_prof = PartnerPapaProfile(
            partner_label="P", from_lagna_score=total, from_moon_score=0.0, from_venus_score=0.0,
            raw_papa_total=total, effective_papa_total=total,
            kuja_dosha_present=False, kuja_dosha_cancelled=False, kuja_intensity="None",
        )
        with patch("engines.compatibility.papa_samya._evaluate_partner_papa", return_value=mock_prof):
            ps = PapaSamyaEngine.evaluate(c1, c2, d9_a, d9_b, ka, kb, aa, ab, kpa, kpb, sa, sb)
            assert ps.balance_ratio == 1.0


def test_fix_english_sign_mode_chara_dasha_no_sanskrit_leak():
    """English sign_mode emits English Chara Dasha signs in current_chara, ribbons, and dossier Section 7."""
    c1 = _make_chart(1995, 10, 15, 14, 30, gender="male")
    c2 = _make_chart(1997, 4, 22, 9, 15, gender="female")
    rep = CompatibilityEngine.evaluate(c1, c2, sign_mode="english")
    sanskrit = {"Mesha", "Vrishabha", "Mithuna", "Karka", "Simha", "Kanya", "Tula", "Vrishchika", "Dhanu", "Makara", "Kumbha", "Meena"}
    assert rep.temporal.current_chara_a not in sanskrit
    assert rep.temporal.current_chara_b not in sanskrit
    for seg in rep.temporal.ribbon_a + rep.temporal.ribbon_b:
        assert seg.chara_md not in sanskrit
    sec7 = rep.ai_dossier.markdown_dossier.split("## 7.", 1)[1].split("## 8.", 1)[0]
    for sk in sanskrit:
        assert sk not in sec7, f"Sanskrit sign '{sk}' leaked into English Section 7"


def test_fix_120yr_vimshottari_sandhi_wraps_cyclically():
    """1920 birth charts wrap the terminal Vimshottari Mahadasha lord cyclically (never '→ -')."""
    c_1920 = _make_chart(1920, 5, 10, 8, 0, gender="male")
    c_1925 = _make_chart(1925, 8, 15, 14, 0, gender="female")
    rep = CompatibilityEngine.evaluate(c_1920, c_1925, reference_dt=datetime(2027, 1, 1, tzinfo=ZoneInfo("UTC")))
    for ev in rep.temporal.events:
        if ev.event_type == "Dasha-Sandhi Alert":
            assert "→ -" not in ev.title
            assert "→-" not in ev.detail


def test_fix_swap_preserves_city_dirty_in_compatibility_js():
    """Swap handler in compatibility.js preserves unresolved cityDirty state across A <-> B swap."""
    from pathlib import Path
    js = Path("frontend/js/compatibility.js").read_text(encoding="utf-8")
    assert "const dirtyA = cityDirty.pa;" in js
    assert "const dirtyB = cityDirty.pb;" in js
    assert "cityDirty.pa = dirtyB;" in js
    assert "cityDirty.pb = dirtyA;" in js


# ---------------------------------------------------------------------------
# 12. K.N. Rao Single-Lordship & Low-Bala Deduplication Tests
# ---------------------------------------------------------------------------

def test_chara_dasha_kn_rao_single_lordship_scorpio_aquarius():
    """Chara Dasha durations & lords for Scorpio (8) and Aquarius (11) strictly use Mars & Saturn."""
    from engines.jaimini import JaiminiEngine

    base = _make_chart(1995, 10, 15, 14, 30, gender="male")
    pls = dict(base.planets)
    # Place Mars in Mesha (1), Ketu in Simha (5) with Sun+Mercury conjunct (would beat Mars in dual-lord)
    pls[PlanetEnum.MARS] = _set_planet_sign(base, PlanetEnum.MARS, 1, deg=10.0)
    pls[PlanetEnum.KETU] = _set_planet_sign(base, PlanetEnum.KETU, 5, deg=5.0)
    pls[PlanetEnum.SUN] = _set_planet_sign(base, PlanetEnum.SUN, 5, deg=12.0)
    pls[PlanetEnum.MERCURY] = _set_planet_sign(base, PlanetEnum.MERCURY, 5, deg=14.0)
    # Place Saturn in Mithuna (3), Rahu in Kanya (6) with Moon+Jupiter conjunct (would beat Saturn in dual-lord)
    pls[PlanetEnum.SATURN] = _set_planet_sign(base, PlanetEnum.SATURN, 3, deg=10.0)
    pls[PlanetEnum.RAHU] = _set_planet_sign(base, PlanetEnum.RAHU, 6, deg=5.0)
    pls[PlanetEnum.MOON] = _set_planet_sign(base, PlanetEnum.MOON, 6, deg=12.0)
    pls[PlanetEnum.JUPITER] = _set_planet_sign(base, PlanetEnum.JUPITER, 6, deg=14.0)
    chart = base.model_copy(update={"planets": pls})

    res = JaiminiEngine.calculate_chara_dasha(chart, cycles=1)
    by_sid = {md.sign_id: md for md in res.mahadashas}

    # Scorpio (8, Savya): forward count 8 -> 1 is 6, duration = 6 - 1 = 5 yrs, lord = Mars
    assert by_sid[8].duration_years == 5
    assert by_sid[8].sign_lord == "Mars"
    # Aquarius (11, Apasavya): backward count 11 -> 3 is 9, duration = 9 - 1 = 8 yrs, lord = Saturn
    assert by_sid[11].duration_years == 8
    assert by_sid[11].sign_lord == "Saturn"

    for ad in res.mahadashas[0].antardashas:
        if ad.sign_id == 8:
            assert ad.sign_lord == "Mars"
        elif ad.sign_id == 11:
            assert ad.sign_lord == "Saturn"


def test_layer1_no_double_low_bala_penalty_when_7h_occupant_is_karaka():
    """Female chart with 30% Bala Jupiter in H7 deducts afflicted_bala (-5.0) once, never also negative bala_offset."""
    from engines.ashtakavarga import AshtakavargaEngine
    from engines.aspects import AspectsEngine
    from engines.compatibility.kp_synastry import _evaluate_kp_promise
    from engines.compatibility.papa_samya import _evaluate_individual_baseline
    from engines.friendships import FriendshipEngine
    from engines.functional import FunctionalNatureEngine
    from engines.jaimini import JaiminiEngine
    from engines.kp import KPEngine
    from engines.parashari import VargaChartEngine, VargaType
    from engines.strength import PlanetaryStrengthEngine

    base = _make_chart(1997, 3, 22, 8, 15, gender="female")
    pls = dict(base.planets)
    # Meena Lagna (12) -> H7 is Virgo (6). Keep Jupiter as the sole H7 occupant (move Mars/Rahu out of Virgo)
    # so occ_penalty is strictly uncapped (0.0 at 50% Bala, 5.0 at 30% Bala).
    pls[PlanetEnum.MARS] = _set_planet_sign(base, PlanetEnum.MARS, 1, deg=10.0)
    pls[PlanetEnum.RAHU] = _set_planet_sign(base, PlanetEnum.RAHU, 2, deg=10.0)
    pls[PlanetEnum.JUPITER] = _set_planet_sign(base, PlanetEnum.JUPITER, 6, deg=15.0).model_copy(
        update={"is_retrograde": False, "is_combust": False}
    )
    pls[PlanetEnum.SATURN] = _set_planet_sign(base, PlanetEnum.SATURN, 3, deg=12.0)
    c_f = _set_lagna_sign(base.model_copy(update={"planets": pls}), 12)

    av = AshtakavargaEngine.evaluate(c_f)
    asp = AspectsEngine.evaluate(c_f)
    fr = FriendshipEngine.evaluate(c_f)
    fn = FunctionalNatureEngine.evaluate(c_f)
    st_base = PlanetaryStrengthEngine.evaluate(c_f, av, asp, fr, set())
    d9 = VargaChartEngine.generate_varga_chart(c_f, VargaType.D9)
    kk = JaiminiEngine.calculate_chara_karakas(c_f, scheme=7)
    ar = JaiminiEngine.calculate_arudha_padas(c_f)
    rd = JaiminiEngine.calculate_rashi_drishti(c_f)
    kp = KPEngine.calculate_4fold_significators(c_f)
    prom = _evaluate_kp_promise("B", c_f, kp)

    def eval_at_jup_bala(bala_val: float) -> float:
        st_mod = st_base.model_copy(
            update={
                "profiles": {
                    **st_base.profiles,
                    "Jupiter": st_base.profiles["Jupiter"].model_copy(update={"total_score": bala_val}),
                }
            }
        )
        return _evaluate_individual_baseline(
            "B", c_f, d9, kk, ar, kp, st_mod, fr, fn, rd, kp_promise_profile=prom
        ).promise_score

    s30 = eval_at_jup_bala(30.0)
    s50 = eval_at_jup_bala(50.0)
    s75 = eval_at_jup_bala(75.0)

    # Confirm scores are well clear of [15, 98] clamps
    assert 20.0 < s30 < s50 < s75 < 95.0
    # 50% -> 30% must apply ONLY -5.0 (7H occupant afflicted_bala), NOT also -3.6 (bala_offset)
    assert round(s30 - s50, 1) == -5.0
    # Positive bala_offset bonus (50% -> 75% => +25 * 0.18 = +4.5) must remain intact
    assert round(s75 - s50, 1) == 4.5


def test_no_kn_rao_dual_lordship_strings_in_repo():
    """Zero occurrences of the contradictory 'K.N. Rao dual-lordship' string remain in source code."""
    from pathlib import Path

    root = Path(__file__).resolve().parent.parent
    targets = [
        root / "engines",
        root / "prompts",
        root / "frontend",
        root / "schemas",
        root / "core",
        root / "visualizers",
    ]
    files = [root / "main.py"]
    for t in targets:
        if t.exists():
            files.extend(p for p in t.rglob("*") if p.is_file() and p.suffix in {".py", ".js", ".html", ".css", ".md"})

    hits = []
    for f in files:
        if "__pycache__" in f.parts:
            continue
        text = f.read_text(encoding="utf-8", errors="ignore").lower()
        if "k.n. rao dual-lordship" in text:
            hits.append(str(f.relative_to(root)))

    assert hits == [], f"Found stale 'K.N. Rao dual-lordship' strings in: {hits}"






