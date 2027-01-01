"""Deterministic exporter serializing canonical Vedic astrology constants for `/learn`.

Reads directly from `core/` and `engines/` and writes `frontend/data/learn_constants.json`
so the `/learn` Academy maintains a true single source of mathematical truth with zero
manual constant duplication in JavaScript.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import swisseph as swe

from core.astro_utils import decimal_to_dms, get_gandanta_status, is_pushkara_navamsha
from core.ephemeris import SWE_LOCK
from core.constants import (
    COMBUSTION_THRESHOLDS,
    NAKSHATRA_ARC_DEG,
    NAKSHATRAS,
    PADA_ARC_DEG,
    SWE_SIDM_KRISHNAMURTI,
    SWE_SIDM_LAHIRI,
    SWE_SIDM_RAMAN,
    TOTAL_VIMSHOTTARI_YEARS,
    VIMSHOTTARI_DASHA_ORDER,
    ZODIAC_SIGNS,
    PlanetEnum,
)
from engines.ashtakavarga import (
    BPHS_CONTRIBUTIONS,
    KAKSHA_LORDS,
    KAKSHA_LORDS_SANSKRIT,
    TRIKONAS,
)
from engines.compatibility.ashtakoot import (
    _NAKSHATRA_GANA,
    _NAKSHATRA_NADI,
    _NAKSHATRA_YONI,
    _SIGN_VARNA,
    _TARA_NAMES,
)
from engines.aspects import (
    NATURAL_BENEFICS,
    NATURAL_MALEFICS,
    PARASHARI_FULL_ASPECTS,
    PLANET_GLYPHS,
)
from engines.dignity import (
    DEBILITATION_SIGNS,
    DEEP_DEBILITATION_DEGREES,
    DEEP_EXALTATION_DEGREES,
    EXALTATION_SIGNS,
    MOOLATRIKONA_RANGES,
    OWN_SIGNS,
)
from engines.friendships import (
    NAISARGIKA_MAITRI,
    TEMPORAL_ENEMY_HOUSES,
    TEMPORAL_FRIEND_HOUSES,
)
from engines.functional import BPHS_CH34_RULES, FunctionalNatureEnum
from engines.gochar import PHALADEEPIKA_BENEFIC_HOUSES
from engines.jaimini import JaiminiEngine, JaiminiKarakaRole
from engines.parashari import DAYS_PER_SOLAR_YEAR, VargaChartEngine, VargaType
from engines.strength import DIK_BALA_PEAKS

DEFAULT_OUTPUT_PATH: Path = (
    Path(__file__).resolve().parent.parent / "frontend" / "data" / "learn_constants.json"
)

CLASSICAL_GRAHAS: tuple[PlanetEnum, ...] = (
    PlanetEnum.SUN,
    PlanetEnum.MOON,
    PlanetEnum.MARS,
    PlanetEnum.MERCURY,
    PlanetEnum.JUPITER,
    PlanetEnum.VENUS,
    PlanetEnum.SATURN,
    PlanetEnum.RAHU,
    PlanetEnum.KETU,
)

CLASSICAL_SEVEN_GRAHAS: tuple[PlanetEnum, ...] = (
    PlanetEnum.SUN,
    PlanetEnum.MOON,
    PlanetEnum.MARS,
    PlanetEnum.MERCURY,
    PlanetEnum.JUPITER,
    PlanetEnum.VENUS,
    PlanetEnum.SATURN,
)


def _build_ayanamsha_anchors() -> dict[str, dict[str, Any]]:
    """Computes exact J2000.0 Swiss Ephemeris Ayanamsha reference anchors."""
    jd_j2000 = swe.julday(2000, 1, 1, 12.0)
    presets = (
        ("lahiri", "Lahiri / Chitrapaksha", SWE_SIDM_LAHIRI),
        ("kp", "Krishnamurti (KP)", SWE_SIDM_KRISHNAMURTI),
        ("raman", "Raman", SWE_SIDM_RAMAN),
    )
    anchors: dict[str, dict[str, Any]] = {}
    with SWE_LOCK:
        try:
            for key, label, mode in presets:
                swe.set_sid_mode(mode)
                anchors[key] = {
                    "label": label,
                    "j2000_deg": round(float(swe.get_ayanamsa_ut(jd_j2000)), 6),
                    "rate_arcsec_per_year": 50.290966,
                }
        finally:
            swe.set_sid_mode(SWE_SIDM_LAHIRI)
    return anchors


def _format_deg_min(deg: float) -> str:
    d, m, s, _ = decimal_to_dms(deg)
    if s >= 59.9:
        m += 1
        if m == 60:
            m = 0
            d += 1
    return f"{d}°{m:02d}'"


def _build_functional_by_lagna() -> dict[str, Any]:
    result: dict[str, Any] = {}
    for asc_sign_id in range(1, 13):
        sign_info = ZODIAC_SIGNS[asc_sign_id]
        modality = sign_info["modality"]
        if modality == "Movable":
            badhaka_house = 11
        elif modality == "Fixed":
            badhaka_house = 9
        else:
            badhaka_house = 7

        badhaka_sign_id = ((asc_sign_id + badhaka_house - 2) % 12) + 1
        badhaka_lord_enum = ZODIAC_SIGNS[badhaka_sign_id]["lord"]

        house_rulers: dict[PlanetEnum, list[int]] = {p: [] for p in CLASSICAL_GRAHAS}
        for house_num in range(1, 13):
            s_id = ((asc_sign_id + house_num - 2) % 12) + 1
            lord = ZODIAC_SIGNS[s_id]["lord"]
            house_rulers[lord].append(house_num)

        lagna_rules = BPHS_CH34_RULES[asc_sign_id]
        yogakarakas: list[str] = []
        marakas: list[str] = []
        profiles: dict[str, Any] = {}

        for p_enum in CLASSICAL_GRAHAS:
            prim_role, sanskrit, desc, is_yk, is_mar = lagna_rules[p_enum]
            is_badh = p_enum == badhaka_lord_enum
            owned_houses = house_rulers[p_enum]

            has_kd = False
            if p_enum in (PlanetEnum.JUPITER, PlanetEnum.VENUS, PlanetEnum.MERCURY):
                owns_kendra = any(h in (4, 7, 10) for h in owned_houses)
                owns_trikona = any(h in (1, 5, 9) for h in owned_houses)
                if owns_kendra and not owns_trikona:
                    has_kd = True

            badges: list[str] = []
            if is_yk:
                badges.append("Yogakaraka")
                yogakarakas.append(p_enum.value)
            elif prim_role == FunctionalNatureEnum.FUNCTIONAL_BENEFIC:
                badges.append("Benefic")
            elif prim_role == FunctionalNatureEnum.FUNCTIONAL_MALEFIC:
                badges.append("Malefic")

            if is_mar:
                badges.append("Maraka")
                marakas.append(p_enum.value)

            if is_badh:
                badges.append("Badhaka")

            if has_kd:
                badges.append("Kendra Dosha")

            profiles[p_enum.value] = {
                "planet": p_enum.value,
                "houses_ruled": owned_houses,
                "primary_role": prim_role.value,
                "role_sanskrit": sanskrit,
                "role_description": desc,
                "is_yogakaraka": is_yk,
                "is_maraka": is_mar,
                "is_badhaka": is_badh,
                "has_kendradhipati_dosha": has_kd,
                "badges": badges,
            }

        result[str(asc_sign_id)] = {
            "lagna_sign_id": asc_sign_id,
            "lagna_sign_name": sign_info["sanskrit_name"],
            "lagna_english_name": sign_info["english_name"],
            "lagna_modality": modality,
            "badhaka_house": badhaka_house,
            "badhaka_lord": badhaka_lord_enum.value,
            "yogakaraka_planets": yogakarakas,
            "maraka_planets": marakas,
            "profiles": profiles,
        }
    return result


def build_learn_constants_payload() -> dict[str, Any]:
    """Builds the canonical JSON-serializable payload directly from live Python engines."""
    zodiac_list: list[dict[str, Any]] = []
    for sign_id in range(1, 13):
        info = ZODIAC_SIGNS[sign_id]
        zodiac_list.append(
            {
                "id": info["id"],
                "sanskrit_name": info["sanskrit_name"],
                "english_name": info["english_name"],
                "lord": info["lord"].value,
                "element": info["element"],
                "modality": info["modality"],
                "varna": _SIGN_VARNA[sign_id][0],
                "start_deg": info["start_deg"],
                "end_deg": info["end_deg"],
            }
        )

    nakshatra_list: list[dict[str, Any]] = []
    global_pada_idx = 0
    for nak_id in range(1, 28):
        nak = NAKSHATRAS[nak_id]
        padas: list[dict[str, Any]] = []
        for pada_num in range(1, 5):
            global_pada_idx += 1
            p_start = nak["start_deg"] + (pada_num - 1) * PADA_ARC_DEG
            p_end = nak["start_deg"] + pada_num * PADA_ARC_DEG
            mid_lon = (p_start + p_end) / 2.0
            rashi_sign_id = int(mid_lon // 30.0) + 1
            intra_mid = mid_lon % 30.0
            d9_placement = VargaChartEngine.calculate_point_varga(mid_lon, VargaType.D9)
            padas.append(
                {
                    "pada": pada_num,
                    "global_pada_index": global_pada_idx,
                    "start_deg": round(p_start, 6),
                    "end_deg": round(p_end, 6),
                    "start_dms": _format_deg_min(p_start),
                    "end_dms": _format_deg_min(p_end),
                    "rashi_sign_id": rashi_sign_id,
                    "rashi_intra_start_deg": round(p_start - (rashi_sign_id - 1) * 30.0, 6),
                    "rashi_intra_end_deg": round(p_end - (rashi_sign_id - 1) * 30.0, 6),
                    "d9_sign_id": d9_placement.sign_id,
                    "d9_sign_sanskrit": d9_placement.sign_name,
                    "d9_sign_english": ZODIAC_SIGNS[d9_placement.sign_id]["english_name"],
                    "is_vargottama": bool(rashi_sign_id == d9_placement.sign_id),
                    "is_pushkara": is_pushkara_navamsha(rashi_sign_id, intra_mid),
                    "gandanta": get_gandanta_status(rashi_sign_id, intra_mid),
                }
            )
        nakshatra_list.append(
            {
                "id": nak["id"],
                "sanskrit_name": nak["sanskrit_name"],
                "lord": nak["lord"].value,
                "dasha_years": nak["dasha_years"],
                "gana": _NAKSHATRA_GANA[nak_id],
                "nadi": _NAKSHATRA_NADI[nak_id],
                "yoni": _NAKSHATRA_YONI[nak_id],
                "start_deg": round(nak["start_deg"], 6),
                "end_deg": round(nak["end_deg"], 6),
                "start_dms": _format_deg_min(nak["start_deg"]),
                "end_dms": _format_deg_min(nak["end_deg"]),
                "padas": padas,
            }
        )

    combustion_payload: dict[str, Any] = {}
    for p_enum, val in COMBUSTION_THRESHOLDS.items():
        if isinstance(val, dict):
            combustion_payload[p_enum.value] = {
                "direct": float(val["direct"]),
                "retrograde": float(val["retrograde"]),
            }
        else:
            combustion_payload[p_enum.value] = {"direct": float(val)}

    rashi_drishti_raw = JaiminiEngine.calculate_rashi_drishti().sign_aspects_map
    rashi_drishti_payload = {str(k): v for k, v in sorted(rashi_drishti_raw.items())}

    bphs_bindu_totals = {
        p_enum.value: sum(len(houses) for houses in contributors.values())
        for p_enum, contributors in BPHS_CONTRIBUTIONS.items()
    }

    return {
        "schema_version": "1.1.0",
        "graha_order": [p.value for p in CLASSICAL_GRAHAS],
        "classical_seven_grahas": [p.value for p in CLASSICAL_SEVEN_GRAHAS],
        "ayanamsha_anchors": _build_ayanamsha_anchors(),
        "planet_glyphs": {p.value: PLANET_GLYPHS[p.value] for p in CLASSICAL_GRAHAS},
        "natural_benefics": sorted(p.value for p in NATURAL_BENEFICS),
        "natural_malefics": sorted(p.value for p in NATURAL_MALEFICS),
        "zodiac_signs": zodiac_list,
        "nakshatra_arc_deg": round(NAKSHATRA_ARC_DEG, 10),
        "pada_arc_deg": round(PADA_ARC_DEG, 10),
        "nakshatras": nakshatra_list,
        "tara_cycle": [
            {"index": i, "name": name, "is_auspicious": is_ausp}
            for i, (name, is_ausp) in sorted(_TARA_NAMES.items())
        ],
        "vimshottari": {
            "order": [
                {"lord": lord.value, "years": years}
                for lord, years in VIMSHOTTARI_DASHA_ORDER
            ],
            "total_years": TOTAL_VIMSHOTTARI_YEARS,
            "days_per_solar_year": DAYS_PER_SOLAR_YEAR,
        },
        "dignity": {
            "exaltation_signs": {
                p.value: EXALTATION_SIGNS[p] for p in CLASSICAL_GRAHAS
            },
            "deep_exaltation_degrees": {
                p.value: DEEP_EXALTATION_DEGREES[p] for p in CLASSICAL_GRAHAS
            },
            "debilitation_signs": {
                p.value: DEBILITATION_SIGNS[p] for p in CLASSICAL_GRAHAS
            },
            "deep_debilitation_degrees": {
                p.value: DEEP_DEBILITATION_DEGREES[p] for p in CLASSICAL_GRAHAS
            },
            "own_signs": {p.value: list(OWN_SIGNS[p]) for p in CLASSICAL_GRAHAS},
            "moolatrikona_ranges": {
                p.value: {
                    "sign_id": sign_id,
                    "min_deg": min_deg,
                    "max_deg": max_deg,
                }
                for p, (sign_id, min_deg, max_deg) in MOOLATRIKONA_RANGES.items()
            },
        },
        "combustion_thresholds": combustion_payload,
        "friendships": {
            "naisargika_maitri": {
                p.value: {
                    "friends": [f.value for f in NAISARGIKA_MAITRI[p]["friends"]],
                    "neutrals": [n.value for n in NAISARGIKA_MAITRI[p]["neutrals"]],
                    "enemies": [e.value for e in NAISARGIKA_MAITRI[p]["enemies"]],
                }
                for p in CLASSICAL_GRAHAS
            },
            "temporal_friend_houses": sorted(TEMPORAL_FRIEND_HOUSES),
            "temporal_enemy_houses": sorted(TEMPORAL_ENEMY_HOUSES),
        },
        "aspects": {
            "parashari_full_aspects": {
                p.value: list(PARASHARI_FULL_ASPECTS[p]) for p in CLASSICAL_GRAHAS
            },
            "jaimini_rashi_drishti": rashi_drishti_payload,
        },
        "functional_by_lagna": _build_functional_by_lagna(),
        "dik_bala_peaks": {p.value: DIK_BALA_PEAKS[p] for p in CLASSICAL_GRAHAS if p in DIK_BALA_PEAKS},
        "ashtakavarga": {
            "kaksha_lords": list(KAKSHA_LORDS),
            "kaksha_lords_sanskrit": list(KAKSHA_LORDS_SANSKRIT),
            "trikonas": [list(t) for t in TRIKONAS],
            "total_sav_bindus": sum(bphs_bindu_totals.values()),
            "bphs_bindu_totals_by_planet": bphs_bindu_totals,
        },
        "gochar": {
            "phaladeepika_benefic_houses": {
                p.value: sorted(PHALADEEPIKA_BENEFIC_HOUSES[p]) for p in CLASSICAL_GRAHAS
            }
        },
        "jaimini": {
            "primary_karaka_scheme": 7,
            "karaka_roles_7": [
                {"code": "AK", "name": JaiminiKarakaRole.AK.value},
                {"code": "AmK", "name": JaiminiKarakaRole.AmK.value},
                {"code": "BK", "name": JaiminiKarakaRole.BK.value},
                {"code": "MK", "name": JaiminiKarakaRole.MK.value},
                {"code": "PK", "name": JaiminiKarakaRole.PK.value},
                {"code": "GK", "name": JaiminiKarakaRole.GK.value},
                {"code": "DK", "name": JaiminiKarakaRole.DK.value},
            ],
            "karaka_roles_8": [
                {"code": "AK", "name": JaiminiKarakaRole.AK.value},
                {"code": "AmK", "name": JaiminiKarakaRole.AmK.value},
                {"code": "BK", "name": JaiminiKarakaRole.BK.value},
                {"code": "MK", "name": JaiminiKarakaRole.MK.value},
                {"code": "PiK", "name": JaiminiKarakaRole.PiK.value},
                {"code": "PK", "name": JaiminiKarakaRole.PK.value},
                {"code": "GK", "name": JaiminiKarakaRole.GK.value},
                {"code": "DK", "name": JaiminiKarakaRole.DK.value},
            ],
            "savya_signs": sorted(JaiminiEngine.SAVYA_SIGNS),
            "apasavya_signs": sorted(JaiminiEngine.APASAVYA_SIGNS),
        },
    }


def serialize_learn_constants() -> str:
    """Returns canonical deterministic JSON string matching the exporter output."""
    payload = build_learn_constants_payload()
    return json.dumps(payload, indent=2, ensure_ascii=False, sort_keys=True) + "\n"


def export_learn_constants(output_path: Path = DEFAULT_OUTPUT_PATH) -> Path:
    """Writes canonical constants JSON to disk."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(serialize_learn_constants(), encoding="utf-8")
    return output_path


if __name__ == "__main__":
    written = export_learn_constants()
    print(f"Exported learn constants to {written}")
