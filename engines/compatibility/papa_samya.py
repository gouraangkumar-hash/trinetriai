"""Layer 1: Individual Relational Promise & Symmetric Papa Samya (Dosha Balance).

Evaluates each native's standalone marital promise across Parashara (D1 & D9),
Jaimini (Darakaraka & Upapada Lagna / 2nd-from-UL), and KP (7th CSL), followed by
classical 3-reference Papa Samya (Lagna, Moon, Venus) and Kuja/Manglik symmetry.
"""

from typing import Dict, List, Optional, Set, Tuple

from core.constants import PlanetEnum, ZODIAC_SIGNS
from engines.ashtakavarga import AshtakavargaFullReport
from engines.aspects import AspectsReport
from engines.compatibility.kp_synastry import _evaluate_kp_promise
from engines.compatibility.schemas import (
    IndividualRelationalBaseline,
    KPCuspPromiseProfile,
    PapaContributionItem,
    PapaSamyaReport,
    PartnerPapaProfile,
)
from engines.dignity import DEBILITATION_SIGNS, EXALTATION_SIGNS, OWN_SIGNS, DignityEngine
from engines.friendships import PanchaDhaMaitriReport
from engines.functional import FunctionalReport
from engines.jaimini import ArudhaPadasResult, CharaKarakaSchemeResult, JaiminiEngine, RashiDrishtiAspects
from engines.kp import KP4FoldSignificatorsMatrix, KPEngine
from engines.parashari import VargaChart, VargaChartEngine, VargaType
from engines.strength import PlanetaryStrengthReport
from engines.yogas import YogaEvaluationReport
from schemas.models import UnifiedChartData


# Classical Papa Samya malefics and sensitive relational houses
_PAPA_PLANETS: Tuple[PlanetEnum, ...] = (
    PlanetEnum.MARS,
    PlanetEnum.SATURN,
    PlanetEnum.SUN,
    PlanetEnum.RAHU,
    PlanetEnum.KETU,
)

# Classical house intensity weights (7th and 8th highest; 1, 2, 4, 12 moderate)
_PAPA_HOUSE_WEIGHTS: Dict[int, float] = {
    1: 1.0,
    2: 1.0,
    4: 1.0,
    7: 1.5,
    8: 1.5,
    12: 1.0,
}

# Planet multiplier inside Papa Samya (Mars & Saturn strongest; Sun/Nodes moderate)
_PAPA_PLANET_MULT: Dict[PlanetEnum, float] = {
    PlanetEnum.MARS: 1.25,
    PlanetEnum.SATURN: 1.0,
    PlanetEnum.RAHU: 0.9,
    PlanetEnum.KETU: 0.85,
    PlanetEnum.SUN: 0.75,
}

_NATURAL_BENEFICS: Set[PlanetEnum] = {
    PlanetEnum.JUPITER,
    PlanetEnum.VENUS,
    PlanetEnum.MERCURY,
    PlanetEnum.MOON,
}

_NATURAL_MALEFICS: Set[PlanetEnum] = {
    PlanetEnum.MARS,
    PlanetEnum.SATURN,
    PlanetEnum.SUN,
    PlanetEnum.RAHU,
    PlanetEnum.KETU,
}


def _house_offset(from_sign: int, to_sign: int) -> int:
    """1-based whole-sign house offset from reference sign."""
    return ((to_sign - from_sign) % 12) + 1


def _sign_label(sign_id: int, sign_mode: str) -> str:
    return ZODIAC_SIGNS[sign_id]["english_name"] if sign_mode == "english" else ZODIAC_SIGNS[sign_id]["sanskrit_name"]


def _simple_dignity_label(planet: PlanetEnum, sign_id: int) -> str:
    if sign_id == EXALTATION_SIGNS.get(planet):
        return "Exalted"
    if sign_id == DEBILITATION_SIGNS.get(planet):
        return "Debilitated"
    if sign_id in OWN_SIGNS.get(planet, []):
        return "Own Sign"
    return "Neutral"


def _has_jupiter_protection(chart: UnifiedChartData, target_sign_id: int) -> bool:
    """Checks if Jupiter occupies or casts Parashari Graha Drishti (5/7/9) onto target sign."""
    jup_sign = chart.planets[PlanetEnum.JUPITER].sign.id
    offset = _house_offset(jup_sign, target_sign_id)
    return offset in (1, 5, 7, 9)


def _detect_dainya_parivartana(chart: UnifiedChartData) -> Tuple[Dict[PlanetEnum, str], List[str], Set[PlanetEnum]]:
    """Detects mutual sign exchanges (Parivartana) and flags Dainya exchanges (6th/8th/12th)."""
    asc_sid = chart.angles.ascendant_sign.id
    house_sign = {h: ((asc_sid - 1 + (h - 1)) % 12) + 1 for h in range(1, 13)}
    house_lord: Dict[int, PlanetEnum] = {h: ZODIAC_SIGNS[s]["lord"] for h, s in house_sign.items()}
    lord_house: Dict[PlanetEnum, int] = {
        p: _house_offset(asc_sid, chart.planets[p].sign.id)
        for p in (
            PlanetEnum.SUN, PlanetEnum.MOON, PlanetEnum.MARS, PlanetEnum.MERCURY,
            PlanetEnum.JUPITER, PlanetEnum.VENUS, PlanetEnum.SATURN,
        )
    }

    planet_flags: Dict[PlanetEnum, str] = {}
    notes: List[str] = []
    parivartana_planets: Set[PlanetEnum] = set()
    seen: Set[Tuple[int, int]] = set()

    for h1 in range(1, 13):
        l1 = house_lord[h1]
        h2 = lord_house[l1]
        if h2 == h1:
            continue
        l2 = house_lord[h2]
        if l2 == l1:
            continue
        if lord_house[l2] == h1:
            pair = (min(h1, h2), max(h1, h2))
            if pair in seen:
                continue
            seen.add(pair)
            parivartana_planets.add(l1)
            parivartana_planets.add(l2)
            if pair[0] in (6, 8, 12) or pair[1] in (6, 8, 12):
                tag = f"Dainya Parivartana (H{pair[0]}↔H{pair[1]})"
                planet_flags[l1] = tag
                planet_flags[l2] = tag
                notes.append(f"{l1.value}–{l2.value} {tag}")

    return planet_flags, notes, parivartana_planets


def _enrich_planet_dignity(
    planet: PlanetEnum,
    chart: UnifiedChartData,
    dig_rep,
    friendships: Optional[PanchaDhaMaitriReport],
    func_report: Optional[FunctionalReport],
    strength_report: PlanetaryStrengthReport,
    dainya_map: Dict[PlanetEnum, str],
    parivartana_planets: Optional[Set[PlanetEnum]] = None,
) -> Tuple[str, List[str], List[Tuple[str, float]]]:
    """Builds Pancha-Dha Kshetra + condition tags and rule-keyed score deltas for deduplication."""
    pos = chart.planets[planet]
    bala_prof = strength_report.profiles.get(planet.value)
    bala_val = bala_prof.total_score if bala_prof else 50.0
    conditions: List[str] = []
    rule_deltas: List[Tuple[str, float]] = []
    in_parivartana = bool(parivartana_planets and planet in parivartana_planets)

    # Replace coarse 'Neutral (Sama)' with Pancha-Dha compound Kshetra
    kshetra = ""
    if friendships is not None and planet.value in friendships.profiles:
        kshetra = friendships.profiles[planet.value].dispositor_kshetra

    dig_delta = 0.0
    if dig_rep.is_exalted or dig_rep.is_moolatrikona or dig_rep.is_own_sign or dig_rep.is_debilitated:
        base_label = dig_rep.dignity_label
        if dig_rep.is_exalted or dig_rep.is_moolatrikona:
            dig_delta = 6.0
        elif dig_rep.is_own_sign:
            dig_delta = 4.0
        elif dig_rep.is_debilitated:
            dig_delta = -6.5 * (0.5 if in_parivartana else 1.0)
    elif kshetra:
        base_label = kshetra
        if "Adhi Mitra" in kshetra:
            dig_delta = 5.0
        elif "Mitra" in kshetra:
            dig_delta = 3.0
        elif "Adhi Shatru" in kshetra:
            dig_delta = -6.5 * (0.5 if in_parivartana else 1.0)
        elif "Shatru" in kshetra:
            dig_delta = -4.0 * (0.5 if in_parivartana else 1.0)
    else:
        base_label = dig_rep.dignity_label

    conditions.append(base_label)
    if dig_delta != 0.0:
        rule_deltas.append(("dignity", dig_delta))

    if pos.is_combust:
        conditions.append("Combust")
        combust_pen = -6.5 * (0.5 if in_parivartana else 1.0)
        rule_deltas.append(("combust", combust_pen))

    if pos.is_retrograde:
        conditions.append("Retrograde")
        if dig_rep.is_debilitated or "Shatru" in kshetra or bala_val < 40.0:
            rule_deltas.append(("retrograde_afflicted", -2.0))

    if bala_val < 40.0:
        # Omit redundant inline percentage; Bala % is always shown beside the dignity label
        conditions.append("Afflicted Bala")
        rule_deltas.append(("afflicted_bala", -7.0))

    # Maraka / Badhaka are structural longevity/general tags — neutral metadata only (0 penalty)
    if func_report is not None and planet.value in func_report.profiles:
        fp = func_report.profiles[planet.value]
        if fp.is_badhaka and fp.is_maraka:
            conditions.append("Maraka/Badhaka")
        elif fp.is_badhaka:
            conditions.append("Badhaka")
        elif fp.is_maraka:
            conditions.append("Maraka")

    if planet in dainya_map:
        conditions.append(dainya_map[planet])
        rule_deltas.append(("dainya_parivartana", -7.0))

    return " • ".join(conditions), conditions, rule_deltas


def _evaluate_individual_baseline(
    partner_label: str,
    chart: UnifiedChartData,
    d9_chart: VargaChart,
    karakas_7: CharaKarakaSchemeResult,
    arudhas: ArudhaPadasResult,
    kp_matrix: KP4FoldSignificatorsMatrix,
    strength_report: PlanetaryStrengthReport,
    friendships: Optional[PanchaDhaMaitriReport] = None,
    func_report: Optional[FunctionalReport] = None,
    rashi_drishti: Optional[RashiDrishtiAspects] = None,
    kp_promise_profile: Optional[KPCuspPromiseProfile] = None,
    sign_mode: str = "sanskrit",
) -> IndividualRelationalBaseline:
    asc_sid = chart.angles.ascendant_sign.id
    asc_lord = chart.angles.ascendant_sign.lord
    moon_pos = chart.planets[PlanetEnum.MOON]
    venus_pos = chart.planets[PlanetEnum.VENUS]
    jupiter_pos = chart.planets[PlanetEnum.JUPITER]
    dainya_map, dainya_notes, parivartana_planets = _detect_dainya_parivartana(chart)

    seventh_sid = ((asc_sid - 1 + 6) % 12) + 1
    seventh_lord: PlanetEnum = ZODIAC_SIGNS[seventh_sid]["lord"]
    sl_pos = chart.planets[seventh_lord]
    sl_house = _house_offset(asc_sid, sl_pos.sign.id)
    sl_dig = DignityEngine.evaluate_planet_dignity(
        planet=seventh_lord,
        sign_id=sl_pos.sign.id,
        sign_name=_sign_label(sl_pos.sign.id, sign_mode),
        degree_in_sign=sl_pos.sign.intra_sign_degree,
    )
    sl_bala = strength_report.profiles.get(seventh_lord.value)
    sl_bala_score = round(sl_bala.total_score, 1) if sl_bala else 50.0
    sl_rich_label, sl_conditions, sl_rule_deltas = _enrich_planet_dignity(
        seventh_lord, chart, sl_dig, friendships, func_report, strength_report, dainya_map, parivartana_planets
    )

    seventh_occupants = [
        p.value
        for p, pos in chart.planets.items()
        if p not in (PlanetEnum.URANUS, PlanetEnum.NEPTUNE, PlanetEnum.PLUTO)
        and pos.sign.id == seventh_sid
    ]

    # Track scored (planet_name, rule_id) factors to prevent double-counting
    seen_factors: Set[Tuple[str, str]] = set()
    sl_cond_delta = 0.0
    for rule_id, val in sl_rule_deltas:
        key = (seventh_lord.value, rule_id)
        if key not in seen_factors:
            seen_factors.add(key)
            sl_cond_delta += val
    seen_factors.add((seventh_lord.value, "bala_offset"))
    seen_factors.add((seventh_lord.value, "bala"))

    # Check severe affliction on any planet occupying the 7th house (deduplicated against 7th Lord)
    occ_penalty = 0.0
    for occ_name in seventh_occupants:
        occ_enum = PlanetEnum(occ_name)
        occ_bala = strength_report.profiles.get(occ_name)
        occ_kshetra = friendships.profiles[occ_name].dispositor_kshetra if (friendships and occ_name in friendships.profiles) else ""
        if (
            occ_bala
            and occ_bala.total_score < 40.0
            and (occ_name, "afflicted_bala") not in seen_factors
            and (occ_name, "bala") not in seen_factors
        ):
            occ_penalty += 5.0
            seen_factors.add((occ_name, "afflicted_bala"))
            seen_factors.add((occ_name, "bala"))
        if "Adhi Shatru" in occ_kshetra and (occ_name, "dignity") not in seen_factors:
            occ_penalty += 3.0
            seen_factors.add((occ_name, "dignity"))
        elif occ_enum in _NATURAL_MALEFICS and occ_bala and occ_bala.total_score < 45.0 and (occ_name, "malefic_low_bala") not in seen_factors:
            occ_penalty += 3.0
            seen_factors.add((occ_name, "malefic_low_bala"))
    occ_penalty = min(10.0, occ_penalty)

    # D9 Navamsha marriage baseline
    d9_asc_sid = d9_chart.ascendant.sign_id
    d9_7th_sid = ((d9_asc_sid - 1 + 6) % 12) + 1
    d9_7th_lord: PlanetEnum = ZODIAC_SIGNS[d9_7th_sid]["lord"]
    d1_sl_in_d9 = d9_chart.planets[seventh_lord]
    d1_sl_in_d9_house = _house_offset(d9_asc_sid, d1_sl_in_d9.sign_id)
    d1_sl_in_d9_dig = _simple_dignity_label(seventh_lord, d1_sl_in_d9.sign_id)

    # Venus & Jupiter enriched baseline
    venus_house = _house_offset(asc_sid, venus_pos.sign.id)
    venus_dig = DignityEngine.evaluate_planet_dignity(
        planet=PlanetEnum.VENUS,
        sign_id=venus_pos.sign.id,
        sign_name=_sign_label(venus_pos.sign.id, sign_mode),
        degree_in_sign=venus_pos.sign.intra_sign_degree,
    )
    venus_bala = round(strength_report.profiles["Venus"].total_score, 1) if "Venus" in strength_report.profiles else 50.0
    venus_rich_label, venus_conditions, venus_rule_deltas = _enrich_planet_dignity(
        PlanetEnum.VENUS, chart, venus_dig, friendships, func_report, strength_report, dainya_map, parivartana_planets
    )

    jup_house = _house_offset(asc_sid, jupiter_pos.sign.id)
    jup_dig = DignityEngine.evaluate_planet_dignity(
        planet=PlanetEnum.JUPITER,
        sign_id=jupiter_pos.sign.id,
        sign_name=_sign_label(jupiter_pos.sign.id, sign_mode),
        degree_in_sign=jupiter_pos.sign.intra_sign_degree,
    )
    jup_bala = round(strength_report.profiles["Jupiter"].total_score, 1) if "Jupiter" in strength_report.profiles else 50.0
    jup_rich_label, jup_conditions, jup_rule_deltas = _enrich_planet_dignity(
        PlanetEnum.JUPITER, chart, jup_dig, friendships, func_report, strength_report, dainya_map, parivartana_planets
    )

    gender = (chart.input_data.gender or "other").lower()
    if gender == "male":
        primary_karaka = "Venus (Shukra)"
    elif gender == "female":
        primary_karaka = "Jupiter (Guru) & Venus"
    else:
        primary_karaka = "Venus & Jupiter (Balanced)"

    # Jaimini DK & UL (including direct natal UL occupation/Rashi Drishti + K.N. Rao single-lordship transparency)
    dk_item = karakas_7.by_role["DK"]
    ul_item = arudhas.upapada_lagna

    # K.N. Rao single-lordship transparency note when 12th house is Scorpio (8) or Aquarius (11)
    twelfth_sid = ((asc_sid - 1 + 11) % 12) + 1
    ul_resolution_note: Optional[str] = None
    if twelfth_sid in (8, 11):
        single_lord = PlanetEnum.MARS if twelfth_sid == 8 else PlanetEnum.SATURN
        co_lord = PlanetEnum.KETU if twelfth_sid == 8 else PlanetEnum.RAHU
        alt_sid_0, _, _ = JaiminiEngine.calculate_arudha_pada(
            twelfth_sid - 1, chart.planets[co_lord].sign.id - 1
        )
        alt_sid = alt_sid_0 + 1
        s_12 = _sign_label(twelfth_sid, sign_mode)
        ul_s = _sign_label(ul_item.sign_id, sign_mode)
        alt_s = _sign_label(alt_sid, sign_mode)
        if alt_sid != ul_item.sign_id:
            ul_resolution_note = (
                f"{s_12} 12th resolved via {single_lord.value} (K.N. Rao single-lordship standard) → UL {ul_s} "
                f"(Traditional/BPHS dual-lordship alternate via {co_lord.value} yields {alt_s})."
            )
        else:
            ul_resolution_note = (
                f"{s_12} 12th resolved via {single_lord.value} (K.N. Rao single-lordship standard) → UL {ul_s}."
            )

    # Audit UL itself (direct occupation + Rashi Drishti)
    ul_sid = ul_item.sign_id
    ul_occ_benefics: List[str] = []
    ul_occ_malefics: List[str] = []
    ul_asp_malefics: List[str] = []
    ul_asp_benefics: List[str] = []
    rashi_map = rashi_drishti.sign_aspects_map if rashi_drishti is not None else {}

    for p in (*_NATURAL_BENEFICS, *_NATURAL_MALEFICS):
        p_sid = chart.planets[p].sign.id
        retro_tag = " [R]" if chart.planets[p].is_retrograde else ""
        if p_sid == ul_sid:
            if p in _NATURAL_BENEFICS:
                ul_occ_benefics.append(f"{p.value}{retro_tag}")
            else:
                ul_occ_malefics.append(f"{p.value}{retro_tag}")
        elif ul_sid in rashi_map.get(p_sid, []):
            if p in _NATURAL_MALEFICS:
                ul_asp_malefics.append(p.value)
            else:
                ul_asp_benefics.append(p.value)

    ul_self_penalty = 0.0
    if ul_occ_malefics and not ul_occ_benefics:
        ul_status = f"Afflicted ({', '.join(ul_occ_malefics)} in UL"
        ul_self_penalty += 8.0 + (2.0 if any("[R]" in m for m in ul_occ_malefics) else 0.0)
        if ul_asp_malefics:
            ul_status += f"; Rashi Drishti from {', '.join(ul_asp_malefics)}"
            ul_self_penalty += min(4.0, len(ul_asp_malefics) * 1.5)
        ul_status += ")"
    elif ul_occ_benefics and not ul_occ_malefics:
        ul_status = f"Supported ({', '.join(ul_occ_benefics)} in UL)"
    elif ul_occ_malefics and ul_occ_benefics:
        ul_status = f"Mixed ({', '.join(ul_occ_benefics)} & {', '.join(ul_occ_malefics)} in UL)"
        ul_self_penalty += 3.0
    elif ul_asp_malefics and not ul_asp_benefics:
        ul_status = f"Pressured (malefic Rashi Drishti from {', '.join(ul_asp_malefics)})"
        ul_self_penalty += min(4.0, len(ul_asp_malefics) * 1.5)
    else:
        ul_status = "Clear (unoccupied)"

    second_ul_sid = (ul_item.sign_id % 12) + 1
    second_ul_benefics = [
        p.value for p in _NATURAL_BENEFICS if chart.planets[p].sign.id == second_ul_sid
    ]
    second_ul_malefics = [
        p.value for p in _NATURAL_MALEFICS if chart.planets[p].sign.id == second_ul_sid
    ]
    second_ul_lord: PlanetEnum = ZODIAC_SIGNS[second_ul_sid]["lord"]
    second_ul_lord_dig = _simple_dignity_label(second_ul_lord, chart.planets[second_ul_lord].sign.id)
    if second_ul_benefics and not second_ul_malefics:
        second_ul_status = f"Strongly Supported ({', '.join(second_ul_benefics)} in 2nd from UL)"
    elif second_ul_malefics and not second_ul_benefics:
        second_ul_status = f"Needs Conscious Care ({', '.join(second_ul_malefics)} in 2nd from UL; lord {second_ul_lord.value} is {second_ul_lord_dig})"
    elif second_ul_benefics and second_ul_malefics:
        second_ul_status = f"Mixed ({', '.join(second_ul_benefics)} stabilizing {', '.join(second_ul_malefics)})"
    else:
        second_ul_status = f"Steady (unoccupied; lord {second_ul_lord.value} is {second_ul_lord_dig})"

    # Single source of truth: reuse canonical KP 7th CSL promise evaluator from Layer 2 (kp_synastry)
    prom = kp_promise_profile if kp_promise_profile is not None else _evaluate_kp_promise(partner_label, chart, kp_matrix)
    csl_7 = PlanetEnum(prom.csl_7th)
    csl_7_star = PlanetEnum(prom.csl_7th_star_lord)
    if prom.promise_grade == "Strong Union":
        kp_promise = "Strong Union Promise (2-7-11)"
    elif prom.promise_grade == "Supportive":
        kp_promise = "Supportive Union Promise"
    elif prom.promise_grade == "Mixed / Delayed":
        kp_promise = f"Delayed / Effort-Requiring ({prom.promise_score:.0f}%)"
    else:
        kp_promise = f"Friction-Prone / Denial Emphasis ({prom.csl_7th_primary_houses})"

    # Compute standalone relational promise score (0-100) using full enriched conditions
    score = 56.0
    score += (sl_bala_score - 50.0) * 0.25
    score += max(-16.0, min(10.0, sl_cond_delta))
    score -= occ_penalty
    if sl_house in (1, 4, 5, 7, 9, 10, 11):
        score += 6.0
    elif sl_house in (6, 8, 12):
        score -= 7.0
    if d1_sl_in_d9_dig in ("Exalted", "Own Sign"):
        score += 7.5
    elif d1_sl_in_d9_dig == "Debilitated":
        score -= 7.0
    if d1_sl_in_d9_house in (1, 4, 5, 7, 9, 11):
        score += 4.5
    elif d1_sl_in_d9_house in (6, 8, 12):
        score -= 4.5

    # Deduplicated Karaka contribution (skips any (planet, rule_id) already scored via 7L or 7H occupant)
    karaka_targets: List[Tuple[PlanetEnum, float, List[Tuple[str, float]], float]] = []
    if gender == "male":
        karaka_targets.append((PlanetEnum.VENUS, venus_bala, venus_rule_deltas, 1.0))
    elif gender == "female":
        karaka_targets.append((PlanetEnum.JUPITER, jup_bala, jup_rule_deltas, 1.0))
    else:
        karaka_targets.append((PlanetEnum.VENUS, venus_bala, venus_rule_deltas, 0.5))
        karaka_targets.append((PlanetEnum.JUPITER, jup_bala, jup_rule_deltas, 0.5))

    karaka_bala_adj = 0.0
    karaka_delta_adj = 0.0
    for k_enum, k_bala, k_rules, k_wt in karaka_targets:
        raw_bala_adj = ((k_bala - 50.0) * 0.18) * k_wt
        if (k_enum.value, "bala_offset") not in seen_factors:
            seen_factors.add((k_enum.value, "bala_offset"))
            if raw_bala_adj < 0.0 and (
                (k_enum.value, "bala") in seen_factors
                or (k_enum.value, "afflicted_bala") in seen_factors
            ):
                # Already penalized for low Shadbala as 7H occupant or 7L; avoid double-deducting
                pass
            else:
                if raw_bala_adj < 0.0:
                    seen_factors.add((k_enum.value, "bala"))
                karaka_bala_adj += raw_bala_adj
        for rule_id, val in k_rules:
            key = (k_enum.value, rule_id)
            if key not in seen_factors:
                seen_factors.add(key)
                karaka_delta_adj += (val * 0.5) * k_wt

    score += karaka_bala_adj + max(-10.0, min(6.0, karaka_delta_adj))

    # Protective structural buffers
    buffer_notes: List[str] = []
    d9_lagna_strong_benefics = [
        p.value
        for p in _NATURAL_BENEFICS
        if d9_chart.planets[p].sign_id == d9_asc_sid
        and (
            d9_chart.planets[p].sign_id == EXALTATION_SIGNS.get(p)
            or d9_chart.planets[p].sign_id in OWN_SIGNS.get(p, [])
        )
    ]
    if d9_lagna_strong_benefics:
        score += 5.5
        buffer_notes.append(
            f"D9 Lagna benefic buffer: strong {', '.join(d9_lagna_strong_benefics)} in D9 H1 aspects D9 H7 (+5.5)."
        )

    jup_protects_ul = (
        _has_jupiter_protection(chart, ul_sid)
        or ul_sid in rashi_map.get(jupiter_pos.sign.id, [])
    )
    if jup_protects_ul:
        ul_self_penalty *= 0.5
        score += 4.0
        buffer_notes.append("Jupiter protects Upapada Lagna (UL) by occupation/aspect (+4.0, halves UL penalty).")

    score -= ul_self_penalty
    if "Strongly Supported" in second_ul_status:
        score += 5.5
    elif "Needs Conscious Care" in second_ul_status:
        score -= 5.0

    if "Strong Union" in kp_promise:
        score += 8.0
    elif "Supportive" in kp_promise:
        score += 4.0
    elif "Friction-Prone" in kp_promise:
        score -= 10.0
    elif "Delayed" in kp_promise:
        score -= 6.0

    score = round(max(15.0, min(98.0, score)), 1)

    notes: List[str] = [
        f"7th Lord {seventh_lord.value} sits in H{sl_house} ({sl_rich_label}, Bala {sl_bala_score:.0f}%) and moves to D9 H{d1_sl_in_d9_house} ({d1_sl_in_d9_dig}).",
        f"Jaimini DK is {dk_item.planet.value} in {_sign_label(dk_item.sign_id, sign_mode)}; UL in {_sign_label(ul_item.sign_id, sign_mode)} (H{ul_item.final_house}, {ul_status}).",
        f"KP 7th CSL is {csl_7.value} (Star Lord {csl_7_star.value}): {kp_promise}.",
    ]
    if ul_resolution_note:
        notes.append(ul_resolution_note)
    notes.extend(buffer_notes)

    return IndividualRelationalBaseline(
        partner_label=partner_label,
        gender=gender,
        lagna_sign=_sign_label(asc_sid, sign_mode),
        lagna_sign_id=asc_sid,
        lagna_lord=asc_lord.value,
        moon_sign=_sign_label(moon_pos.sign.id, sign_mode),
        moon_sign_id=moon_pos.sign.id,
        moon_nakshatra=moon_pos.nakshatra.sanskrit_name,
        moon_pada=moon_pos.nakshatra.pada,
        seventh_sign=_sign_label(seventh_sid, sign_mode),
        seventh_lord=seventh_lord.value,
        seventh_lord_house=sl_house,
        seventh_lord_dignity=sl_rich_label,
        seventh_lord_bala=sl_bala_score,
        seventh_lord_conditions=sl_conditions,
        seventh_occupants=seventh_occupants,
        d9_lagna_sign=_sign_label(d9_asc_sid, sign_mode),
        d9_lagna_sign_id=d9_asc_sid,
        d9_seventh_sign=_sign_label(d9_7th_sid, sign_mode),
        d9_seventh_lord=d9_7th_lord.value,
        d1_seventh_lord_in_d9_house=d1_sl_in_d9_house,
        d1_seventh_lord_in_d9_dignity=d1_sl_in_d9_dig,
        venus_sign=_sign_label(venus_pos.sign.id, sign_mode),
        venus_house=venus_house,
        venus_dignity=venus_rich_label,
        venus_bala=venus_bala,
        venus_conditions=venus_conditions,
        jupiter_sign=_sign_label(jupiter_pos.sign.id, sign_mode),
        jupiter_house=jup_house,
        jupiter_dignity=jup_rich_label,
        jupiter_bala=jup_bala,
        jupiter_conditions=jup_conditions,
        dainya_parivartana_notes=dainya_notes,
        primary_karaka=primary_karaka,
        darakaraka=dk_item.planet.value,
        darakaraka_sign=_sign_label(dk_item.sign_id, sign_mode),
        upapada_lagna_sign=_sign_label(ul_item.sign_id, sign_mode),
        upapada_lagna_house=ul_item.final_house,
        ul_status=ul_status,
        ul_lord_resolution_note=ul_resolution_note,
        second_from_ul_sign=_sign_label(second_ul_sid, sign_mode),
        second_from_ul_status=second_ul_status,
        kp_7th_csl=csl_7.value,
        kp_7th_csl_star_lord=csl_7_star.value,
        kp_7th_promise_status=kp_promise,
        promise_score=score,
        summary_notes=notes,
    )


def _evaluate_partner_papa(
    partner_label: str,
    chart: UnifiedChartData,
    yogas_report: Optional[YogaEvaluationReport] = None,
) -> PartnerPapaProfile:
    """Computes classical 3-reference Papa Samya & consumes canonical Kuja Dosha from YogaDetectorEngine."""
    asc_sid = chart.angles.ascendant_sign.id
    moon_sid = chart.planets[PlanetEnum.MOON].sign.id
    venus_sid = chart.planets[PlanetEnum.VENUS].sign.id
    mars_sid = chart.planets[PlanetEnum.MARS].sign.id

    refs: List[Tuple[str, int, float]] = [
        ("Lagna", asc_sid, 1.0),
        ("Moon", moon_sid, 0.5),
        ("Venus", venus_sid, 0.25),
    ]

    contributions: List[PapaContributionItem] = []
    totals_by_ref: Dict[str, float] = {"Lagna": 0.0, "Moon": 0.0, "Venus": 0.0}
    raw_total = 0.0
    eff_total = 0.0

    kuja_houses = {
        "Lagna": _house_offset(asc_sid, mars_sid),
        "Moon": _house_offset(moon_sid, mars_sid),
        "Venus": _house_offset(venus_sid, mars_sid),
    }

    # Single source of truth: consume Kuja Dosha directly from natal YogaDetectorEngine
    if yogas_report is not None:
        kuja_item = next((y for y in yogas_report.yogas if y.id == "kuja_dosha"), None)
        if kuja_item is None:
            kuja_present = False
            kuja_cancelled = False
            kuja_intensity = "None"
            kuja_cancel_reasons: List[str] = []
        else:
            kuja_present = True
            kuja_cancelled = kuja_item.is_cancelled
            kuja_intensity = kuja_item.intensity if kuja_item.intensity in ("Cancelled", "Moderate", "High") else "Moderate"
            kuja_cancel_reasons = (
                [r.strip() for r in kuja_item.cancellation_reason.split(";") if r.strip()]
                if kuja_item.cancellation_reason
                else []
            )
    else:
        kuja_active_refs = [r for r, h in kuja_houses.items() if h in _PAPA_HOUSE_WEIGHTS]
        kuja_present = len(kuja_active_refs) > 0
        kuja_cancel_reasons = []
        if kuja_present:
            if mars_sid in (1, 8, 10):
                kuja_cancel_reasons.append("Mars in own or exaltation sign (Mesha/Vrishchika/Makara)")
            if _has_jupiter_protection(chart, mars_sid):
                kuja_cancel_reasons.append("Mars conjunct or aspected by benefic Jupiter")
            if mars_sid == moon_sid:
                kuja_cancel_reasons.append("Mars conjunct Moon")
        kuja_cancelled = kuja_present and len(kuja_cancel_reasons) > 0
        if not kuja_present:
            kuja_intensity = "None"
        elif kuja_cancelled:
            kuja_intensity = "Cancelled"
        else:
            kuja_intensity = "High" if len(kuja_active_refs) >= 2 else "Moderate"

    for ref_name, ref_sid, ref_mult in refs:
        for p in _PAPA_PLANETS:
            p_sid = chart.planets[p].sign.id
            h_num = _house_offset(ref_sid, p_sid)
            if h_num not in _PAPA_HOUSE_WEIGHTS:
                continue

            base_w = _PAPA_HOUSE_WEIGHTS[h_num] * _PAPA_PLANET_MULT[p]
            raw_w = base_w * ref_mult
            raw_total += raw_w

            mitigated = False
            mit_reason: Optional[str] = None
            mit_factor = 1.0

            if p == PlanetEnum.MARS and kuja_cancelled:
                mitigated = True
                mit_reason = kuja_cancel_reasons[0]
                mit_factor = 0.35
            elif p_sid == EXALTATION_SIGNS.get(p) or p_sid in OWN_SIGNS.get(p, []):
                mitigated = True
                mit_reason = f"{p.value} dignified in Own/Exalted sign"
                mit_factor = 0.5
            elif _has_jupiter_protection(chart, p_sid):
                mitigated = True
                mit_reason = "Protected by Jupiter conjunction or Graha Drishti"
                mit_factor = 0.6

            eff_w = round(raw_w * mit_factor, 2)
            eff_total += eff_w
            totals_by_ref[ref_name] += eff_w

            contributions.append(PapaContributionItem(
                planet=p.value,
                reference=ref_name,  # type: ignore[arg-type]
                house_from_ref=h_num,
                base_weight=round(base_w, 2),
                ref_multiplier=ref_mult,
                effective_weight=eff_w,
                is_mitigated=mitigated,
                mitigation_reason=mit_reason,
            ))

    return PartnerPapaProfile(
        partner_label=partner_label,
        from_lagna_score=round(totals_by_ref["Lagna"], 2),
        from_moon_score=round(totals_by_ref["Moon"], 2),
        from_venus_score=round(totals_by_ref["Venus"], 2),
        raw_papa_total=round(raw_total, 2),
        effective_papa_total=round(eff_total, 2),
        kuja_dosha_present=kuja_present,
        kuja_dosha_cancelled=kuja_cancelled,
        kuja_intensity=kuja_intensity,  # type: ignore[arg-type]
        kuja_houses=kuja_houses,
        kuja_cancellation_reasons=kuja_cancel_reasons,
        contributions=contributions,
    )


class PapaSamyaEngine:
    """Computes Layer 1: Individual Relational Baselines and Symmetric Papa Samya."""

    @classmethod
    def evaluate(
        cls,
        chart_a: UnifiedChartData,
        chart_b: UnifiedChartData,
        d9_a: VargaChart,
        d9_b: VargaChart,
        karakas_a: CharaKarakaSchemeResult,
        karakas_b: CharaKarakaSchemeResult,
        arudhas_a: ArudhaPadasResult,
        arudhas_b: ArudhaPadasResult,
        kp_a: KP4FoldSignificatorsMatrix,
        kp_b: KP4FoldSignificatorsMatrix,
        strength_a: PlanetaryStrengthReport,
        strength_b: PlanetaryStrengthReport,
        yogas_a: Optional[YogaEvaluationReport] = None,
        yogas_b: Optional[YogaEvaluationReport] = None,
        friendships_a: Optional[PanchaDhaMaitriReport] = None,
        friendships_b: Optional[PanchaDhaMaitriReport] = None,
        func_a: Optional[FunctionalReport] = None,
        func_b: Optional[FunctionalReport] = None,
        rashi_drishti: Optional[RashiDrishtiAspects] = None,
        kp_promise_a: Optional[KPCuspPromiseProfile] = None,
        kp_promise_b: Optional[KPCuspPromiseProfile] = None,
        label_a: str = "Partner A",
        label_b: str = "Partner B",
        sign_mode: str = "sanskrit",
    ) -> PapaSamyaReport:
        baseline_a = _evaluate_individual_baseline(
            partner_label=label_a,
            chart=chart_a,
            d9_chart=d9_a,
            karakas_7=karakas_a,
            arudhas=arudhas_a,
            kp_matrix=kp_a,
            strength_report=strength_a,
            friendships=friendships_a,
            func_report=func_a,
            rashi_drishti=rashi_drishti,
            kp_promise_profile=kp_promise_a,
            sign_mode=sign_mode,
        )
        baseline_b = _evaluate_individual_baseline(
            partner_label=label_b,
            chart=chart_b,
            d9_chart=d9_b,
            karakas_7=karakas_b,
            arudhas=arudhas_b,
            kp_matrix=kp_b,
            strength_report=strength_b,
            friendships=friendships_b,
            func_report=func_b,
            rashi_drishti=rashi_drishti,
            kp_promise_profile=kp_promise_b,
            sign_mode=sign_mode,
        )

        papa_a = _evaluate_partner_papa(label_a, chart_a, yogas_a)
        papa_b = _evaluate_partner_papa(label_b, chart_b, yogas_b)

        diff = round(abs(papa_a.effective_papa_total - papa_b.effective_papa_total), 2)
        raw_max_papa = max(papa_a.effective_papa_total, papa_b.effective_papa_total)
        ratio = 1.0 if raw_max_papa == 0.0 else round(
            min(papa_a.effective_papa_total, papa_b.effective_papa_total) / raw_max_papa, 3
        )

        # Mutual Manglik check (strictly symmetric)
        both_active_kuja = (
            papa_a.kuja_dosha_present and not papa_a.kuja_dosha_cancelled
            and papa_b.kuja_dosha_present and not papa_b.kuja_dosha_cancelled
        )
        one_active_kuja = (
            (papa_a.kuja_dosha_present and not papa_a.kuja_dosha_cancelled)
            != (papa_b.kuja_dosha_present and not papa_b.kuja_dosha_cancelled)
        )

        # Symmetric Papa Samya scoring (order-invariant)
        if diff <= 1.25 or (papa_a.effective_papa_total <= 2.5 and papa_b.effective_papa_total <= 2.5):
            status = "Balanced & Mutually Neutralized"
            score = 92.0 - min(diff * 4.0, 8.0)
        elif diff <= 2.5 or ratio >= 0.65:
            status = "Compatible Balance"
            score = 80.0 - min(diff * 3.0, 10.0)
        elif diff <= 4.0 or ratio >= 0.45:
            status = "Mild Asymmetry"
            score = 64.0 - min((diff - 2.0) * 3.5, 12.0)
        else:
            status = "Significant Imbalance"
            score = max(32.0, 52.0 - (diff - 4.0) * 4.0)

        if both_active_kuja:
            score = min(96.0, score + 6.0)
        elif one_active_kuja and diff > 1.75:
            score = max(28.0, score - 8.0)

        score = round(max(20.0, min(98.0, score)), 1)

        if both_active_kuja:
            verdict = (
                f"Mutual Manglik energy is symmetrically balanced (Papa A: {papa_a.effective_papa_total:.2f}, "
                f"Papa B: {papa_b.effective_papa_total:.2f}; Δ {diff:.2f}) — matching intensity neutralizes Kuja friction."
            )
        elif status == "Balanced & Mutually Neutralized":
            verdict = (
                f"Well-matched malefic load across Lagna, Moon, and Venus (Papa A: {papa_a.effective_papa_total:.2f}, "
                f"Papa B: {papa_b.effective_papa_total:.2f}; Δ {diff:.2f})."
            )
        elif status == "Compatible Balance":
            verdict = (
                f"Compatible Papa Samya balance (Papa A: {papa_a.effective_papa_total:.2f} vs "
                f"Papa B: {papa_b.effective_papa_total:.2f}); minor differences are easily harmonized."
            )
        elif status == "Mild Asymmetry":
            verdict = (
                f"Mild malefic asymmetry (Δ {diff:.2f}); partner with higher Mars/Saturn intensity benefits from "
                f"conscious pacing and patience."
            )
        else:
            verdict = (
                f"Notable Papa Samya gap (Papa A: {papa_a.effective_papa_total:.2f} vs "
                f"Papa B: {papa_b.effective_papa_total:.2f}; Δ {diff:.2f}); check Jupiter overlays, D9 Navamsha, and UL for stabilizing grace."
            )

        return PapaSamyaReport(
            baseline_a=baseline_a,
            baseline_b=baseline_b,
            papa_a=papa_a,
            papa_b=papa_b,
            papa_difference=diff,
            balance_ratio=ratio,
            balance_status=status,  # type: ignore[arg-type]
            mutual_manglik_neutralized=both_active_kuja,
            papa_samya_score=score,
            verdict_summary=verdict,
        )
