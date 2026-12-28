"""AI context serialization engine (Dossier v2).

Compiles calculated astrological factors across all engines (Parashari, KP,
Jaimini, Ashtakavarga, Gochar, Divisional Vargas) into a compact, Zero-PII,
token-optimized markdown dossier and structured JSON payload for AI synthesis.
"""

from datetime import date, datetime
from typing import Any, Dict, List, Optional, Tuple

from pydantic import BaseModel

from core.astro_utils import (
    angular_distance,
    detect_graha_yuddha,
    get_baladi_avastha,
    get_gandanta_status,
    is_pushkara_navamsha,
    is_rashi_sandhi,
)
from core.constants import PlanetEnum, ZODIAC_SIGNS
from engines.ashtakavarga import AshtakavargaFullReport
from engines.aspects import AspectsReport
from engines.dignity import DignityEngine, OWN_SIGNS
from engines.friendships import PanchaDhaMaitriReport
from engines.functional import FunctionalReport
from engines.gochar import GocharReport
from engines.jaimini import (
    ArudhaPadasResult,
    CharaDashaResult,
    CharaKarakaSchemeResult,
    JaiminiEngine,
    RashiDrishtiAspects,
)
from engines.kp import KP4FoldSignificatorsMatrix, KPEngine
from engines.parashari import VargaChartEngine, VargaType, VimshottariDashaTree
from engines.strength import PlanetaryStrengthProfile, PlanetaryStrengthReport
from engines.yogas import YogaEvaluationReport
from prompts.safety import sanitize_single_line
from schemas.models import UnifiedChartData

_CLASSICAL_9: Tuple[PlanetEnum, ...] = (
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

_CLASSICAL_7: Tuple[PlanetEnum, ...] = (
    PlanetEnum.SUN,
    PlanetEnum.MOON,
    PlanetEnum.MARS,
    PlanetEnum.MERCURY,
    PlanetEnum.JUPITER,
    PlanetEnum.VENUS,
    PlanetEnum.SATURN,
)

# Canonical Dosha weight tables (aligned with TrinetriOrchestrator)
_SIGN_DOSHA_MAP: Dict[int, Dict[str, float]] = {
    1: {"pitta": 1.0, "vata": 0.0, "kapha": 0.0},
    2: {"kapha": 0.8, "vata": 0.2, "pitta": 0.0},
    3: {"vata": 0.8, "pitta": 0.2, "kapha": 0.0},
    4: {"kapha": 1.0, "pitta": 0.0, "vata": 0.0},
    5: {"pitta": 1.0, "vata": 0.0, "kapha": 0.0},
    6: {"vata": 0.6, "pitta": 0.4, "kapha": 0.0},
    7: {"vata": 0.7, "kapha": 0.3, "pitta": 0.0},
    8: {"pitta": 0.7, "kapha": 0.3, "vata": 0.0},
    9: {"pitta": 0.7, "vata": 0.3, "kapha": 0.0},
    10: {"vata": 0.6, "kapha": 0.4, "pitta": 0.0},
    11: {"vata": 0.9, "pitta": 0.1, "kapha": 0.0},
    12: {"kapha": 0.8, "vata": 0.2, "pitta": 0.0},
}

_PLANET_NATURAL_DOSHA: Dict[PlanetEnum, Dict[str, float]] = {
    PlanetEnum.SUN: {"pitta": 1.0, "vata": 0.0, "kapha": 0.0},
    PlanetEnum.MOON: {"kapha": 0.75, "vata": 0.25, "pitta": 0.0},
    PlanetEnum.MARS: {"pitta": 1.0, "vata": 0.0, "kapha": 0.0},
    PlanetEnum.MERCURY: {"vata": 0.6, "pitta": 0.4, "kapha": 0.0},
    PlanetEnum.JUPITER: {"kapha": 0.8, "pitta": 0.2, "vata": 0.0},
    PlanetEnum.VENUS: {"kapha": 0.7, "vata": 0.3, "pitta": 0.0},
    PlanetEnum.SATURN: {"vata": 1.0, "pitta": 0.0, "kapha": 0.0},
    PlanetEnum.RAHU: {"vata": 1.0, "pitta": 0.0, "kapha": 0.0},
    PlanetEnum.KETU: {"pitta": 1.0, "vata": 0.0, "kapha": 0.0},
}

_PLANET_BY_NAME: Dict[str, PlanetEnum] = {p.value: p for p in _CLASSICAL_9}


class AIDossierReport(BaseModel):
    """Serialized context payload and recommended system prompt."""
    markdown_dossier: str
    system_prompt_recommendation: str
    structured_payload: Dict[str, Any]


class AIContextEngine:
    """Builds structured Markdown and JSON summaries for LLM consumption."""

    @classmethod
    def _compute_elemental_and_dosha(
        cls,
        chart: UnifiedChartData,
    ) -> Tuple[Dict[str, int], Dict[str, int]]:
        """Computes weighted Elemental (Fire/Earth/Air/Water) and Dosha (Vata/Pitta/Kapha) %."""
        elem_weights: Dict[str, float] = {"Fire": 0.0, "Earth": 0.0, "Air": 0.0, "Water": 0.0}
        dosha_weights: Dict[str, float] = {"vata": 0.0, "pitta": 0.0, "kapha": 0.0}
        total_w = 0.0

        asc_sid = chart.angles.ascendant_sign.id
        elem_weights[ZODIAC_SIGNS[asc_sid]["element"]] += 2.5
        for k in dosha_weights:
            dosha_weights[k] += 2.5 * _SIGN_DOSHA_MAP[asc_sid][k]
        total_w += 2.5

        for p_enum in _CLASSICAL_9:
            if p_enum not in chart.planets:
                continue
            s_id = chart.planets[p_enum].sign.id
            if p_enum == PlanetEnum.MOON:
                w = 2.5
            elif p_enum == PlanetEnum.SUN:
                w = 1.5
            elif p_enum in (PlanetEnum.RAHU, PlanetEnum.KETU):
                w = 0.5
            else:
                w = 1.0
            elem_weights[ZODIAC_SIGNS[s_id]["element"]] += w
            s_d = _SIGN_DOSHA_MAP[s_id]
            p_d = _PLANET_NATURAL_DOSHA[p_enum]
            for k in dosha_weights:
                dosha_weights[k] += w * (0.5 * s_d[k] + 0.5 * p_d[k])
            total_w += w

        denom = total_w or 1.0
        elem_pcts = {k: round((v / denom) * 100) for k, v in elem_weights.items()}
        dosha_pcts = {k.capitalize(): round((v / denom) * 100) for k, v in dosha_weights.items()}
        return elem_pcts, dosha_pcts

    @classmethod
    def _compute_placidus_house_map(cls, chart: UnifiedChartData) -> Dict[PlanetEnum, int]:
        """Maps each classical graha to its Placidus house (1-12) using cuspal spans."""
        cusps = chart.placidus_houses
        result: Dict[PlanetEnum, int] = {}
        for p_enum in _CLASSICAL_9:
            if p_enum not in chart.planets:
                continue
            p_lon = chart.planets[p_enum].longitude
            assigned = 12
            for h in range(1, 13):
                h_start = cusps[h - 1].cusp_longitude
                h_end = cusps[h % 12].cusp_longitude
                if h_start < h_end:
                    if h_start <= p_lon < h_end:
                        assigned = h
                        break
                else:
                    if p_lon >= h_start or p_lon < h_end:
                        assigned = h
                        break
            result[p_enum] = assigned
        return result

    @classmethod
    def _detect_parivartana_yogas(
        cls,
        chart: UnifiedChartData,
        asc_sign_id: int,
    ) -> List[Dict[str, Any]]:
        """Detects mutual sign exchanges (Parivartana Yogas) among Sun-Saturn."""
        present = [p for p in _CLASSICAL_7 if p in chart.planets]
        exchanges: List[Dict[str, Any]] = []
        for i in range(len(present)):
            for j in range(i + 1, len(present)):
                p1, p2 = present[i], present[j]
                s1 = chart.planets[p1].sign.id
                s2 = chart.planets[p2].sign.id
                if s1 in OWN_SIGNS.get(p1, []) or s2 in OWN_SIGNS.get(p2, []):
                    continue
                if s1 in OWN_SIGNS.get(p2, []) and s2 in OWN_SIGNS.get(p1, []):
                    h1 = ((s1 - asc_sign_id) % 12) + 1
                    h2 = ((s2 - asc_sign_id) % 12) + 1
                    if h1 in (6, 8, 12) or h2 in (6, 8, 12):
                        p_type = "Dainya Parivartana"
                    elif h1 == 3 or h2 == 3:
                        p_type = "Khala Parivartana"
                    else:
                        p_type = "Maha Parivartana"
                    exchanges.append({
                        "planet1": p1.value,
                        "house1": h1,
                        "sign1": ZODIAC_SIGNS[s1]["sanskrit_name"],
                        "planet2": p2.value,
                        "house2": h2,
                        "sign2": ZODIAC_SIGNS[s2]["sanskrit_name"],
                        "type": p_type,
                    })
        return exchanges

    @classmethod
    def _build_dispositor_summary(cls, chart: UnifiedChartData) -> Dict[str, Any]:
        """Computes final (self-disposited) planets and Lagna Lord / Moon dispositor chains."""
        final_dispositors: List[str] = []
        for p_enum in _CLASSICAL_7:
            if p_enum not in chart.planets:
                continue
            s_id = chart.planets[p_enum].sign.id
            if ZODIAC_SIGNS[s_id]["lord"] == p_enum:
                final_dispositors.append(p_enum.value)

        def _trace_chain(start_planet: PlanetEnum) -> List[str]:
            chain: List[str] = []
            seen: set[PlanetEnum] = set()
            curr = start_planet
            for _ in range(8):
                if curr not in chart.planets:
                    break
                chain.append(curr.value)
                if curr in seen:
                    break
                seen.add(curr)
                nxt = ZODIAC_SIGNS[chart.planets[curr].sign.id]["lord"]
                if nxt == curr:
                    break
                curr = nxt
            return chain

        lagna_lord = chart.angles.ascendant_sign.lord
        moon_chain = _trace_chain(PlanetEnum.MOON) if PlanetEnum.MOON in chart.planets else []
        lagna_chain = _trace_chain(lagna_lord)
        return {
            "final_dispositors": final_dispositors,
            "lagna_lord_chain": lagna_chain,
            "moon_chain": moon_chain,
        }

    @classmethod
    def _build_strength_drivers(
        cls,
        planet_enum: PlanetEnum,
        strength_prof: Optional[PlanetaryStrengthProfile],
        is_vargottama: bool,
        is_pushkara: bool,
        is_combust: bool,
        combustion_orb: Optional[float],
        has_neechabhanga: bool,
    ) -> List[str]:
        """Produces concise driver tags explaining a planet's composite Bala score."""
        drivers: List[str] = []
        is_node = planet_enum in (PlanetEnum.RAHU, PlanetEnum.KETU)
        if strength_prof is not None:
            bd = strength_prof.breakdown
            if not is_node:
                if bd.dik_score >= 20.0:
                    drivers.append("Dig Bala Peak")
                elif bd.dik_score <= 5.0:
                    drivers.append("Low Dik Bala")
            if bd.bav_score >= 18.75:
                drivers.append("High BAV")
            elif bd.bav_score <= 9.5:
                drivers.append("Low BAV")
            if bd.drishti_score >= 12.0:
                drivers.append("Benefic Drishti")
            elif bd.drishti_score <= 4.0:
                drivers.append("Malefic Drishti")
        if is_vargottama:
            drivers.append("Vargottama")
        if is_pushkara:
            drivers.append("Pushkara")
        if has_neechabhanga:
            drivers.append("Neechabhanga")
        if is_combust and combustion_orb is not None:
            drivers.append("Cazimi" if combustion_orb <= 1.0 else "Deep Combust" if combustion_orb <= 5.0 else "Combust")
        return drivers

    @classmethod
    def _get_varga_dignity_tag(cls, planet: PlanetEnum, sign_id: int) -> str:
        """Evaluates sign dignity in a divisional chart consistently via DignityEngine."""
        rep = DignityEngine.evaluate_planet_dignity(
            planet=planet,
            sign_id=sign_id,
            sign_name=ZODIAC_SIGNS[sign_id]["sanskrit_name"],
            degree_in_sign=None,
        )
        if rep.is_exalted:
            return "Exalted"
        if rep.is_debilitated:
            return "Debilitated"
        if rep.is_own_sign:
            return "Own Sign"
        return "Neutral"

    @staticmethod
    def _ordered_kp_houses(signifs: Dict[str, List[int]]) -> List[int]:
        """Returns deduplicated houses signified by a planet ordered by strength A -> B -> C -> D."""
        ordered: List[int] = []
        for level in ("A", "B", "C", "D"):
            for h in signifs.get(level, []):
                if h not in ordered:
                    ordered.append(h)
        return ordered

    @classmethod
    def generate(
        cls,
        chart: UnifiedChartData,
        yogas_report: YogaEvaluationReport,
        ashtakavarga_report: AshtakavargaFullReport,
        dashas: VimshottariDashaTree,
        gochar_report: GocharReport,
        aspects_report: AspectsReport,
        friendships_report: PanchaDhaMaitriReport,
        functional_report: FunctionalReport,
        strength_report: PlanetaryStrengthReport,
        dasha_summary: Dict[str, Any],
        birth_city: str = "Jaipur, India",
        effective_time_str: str = "14:30:00",
        effective_date_str: str = "1995-10-15",
        chara_dasha: Optional[CharaDashaResult] = None,
        gender: str = "male",
        chara_karakas_7: Optional[CharaKarakaSchemeResult] = None,
        chara_karakas_8: Optional[CharaKarakaSchemeResult] = None,
        arudhas: Optional[ArudhaPadasResult] = None,
        rashi_drishti: Optional[RashiDrishtiAspects] = None,
        kp_matrix: Optional[KP4FoldSignificatorsMatrix] = None,
        reference_dt: Optional[datetime] = None,
    ) -> AIDossierReport:
        # Sanitize input kept for API compatibility; Zero-PII: never emitted into dossier or payload
        _ = sanitize_single_line(birth_city)

        # Lazy fallbacks for optional precomputed structures
        if chara_karakas_7 is None:
            chara_karakas_7 = JaiminiEngine.calculate_chara_karakas(chart, scheme=7)
        if chara_karakas_8 is None:
            chara_karakas_8 = JaiminiEngine.calculate_chara_karakas(chart, scheme=8)
        if arudhas is None:
            arudhas = JaiminiEngine.calculate_arudha_padas(chart)
        if rashi_drishti is None:
            rashi_drishti = JaiminiEngine.calculate_rashi_drishti(chart)
        if chara_dasha is None:
            chara_dasha = JaiminiEngine.calculate_chara_dasha(chart, target_date=reference_dt)
        if kp_matrix is None:
            kp_matrix = KPEngine.calculate_4fold_significators(chart)

        asc = chart.angles.ascendant_sign
        asc_nak = chart.angles.ascendant_nakshatra
        asc_sign_id = asc.id
        gender = getattr(chart.input_data, "gender", gender) or "male"
        g_low = gender.lower()
        rel_karaka = (
            "Venus (Kalatrakaraka - Wife/Partner)"
            if g_low == "male"
            else (
                "Jupiter (Patikaraka - Husband/Partner, with Mars for attraction)"
                if g_low == "female"
                else "Venus & Jupiter (Primary Relationship Significators)"
            )
        )

        # Date / age anchor: honor reference_dt when provided so target_date queries are consistent
        ref_date = reference_dt.date() if reference_dt is not None else date.today()
        birth_year = getattr(chart.input_data, "year", None)
        birth_month = getattr(chart.input_data, "month", 1)
        birth_day = getattr(chart.input_data, "day", 1)
        if birth_year is None:
            try:
                parts = effective_date_str.split("-")
                birth_year = int(parts[0])
                birth_month = int(parts[1])
                birth_day = int(parts[2])
            except Exception:
                birth_year, birth_month, birth_day = 1995, 10, 15

        age = max(0, ref_date.year - birth_year - ((ref_date.month, ref_date.day) < (birth_month, birth_day)))
        operating_cycle = ref_date.year

        # Precompute shared maps
        neechabhanga_planets = {
            y.id.removeprefix("neechabhanga_").capitalize()
            for y in yogas_report.yogas
            if y.id.startswith("neechabhanga_")
        }
        placidus_house_map = cls._compute_placidus_house_map(chart)
        elem_pcts, dosha_pcts = cls._compute_elemental_and_dosha(chart)
        sun_lon = chart.planets[PlanetEnum.SUN].longitude if PlanetEnum.SUN in chart.planets else None

        # Precompute D1 house occupants & lord rulership map
        house_occupants: Dict[int, List[str]] = {h: [] for h in range(1, 13)}
        house_occupants_enum: Dict[int, List[PlanetEnum]] = {h: [] for h in range(1, 13)}
        house_lords: Dict[int, PlanetEnum] = {}
        planet_ruled_houses: Dict[PlanetEnum, List[int]] = {p: [] for p in _CLASSICAL_9}
        for h in range(1, 13):
            s_id = ((asc_sign_id + h - 2) % 12) + 1
            lord_enum = ZODIAC_SIGNS[s_id]["lord"]
            house_lords[h] = lord_enum
            planet_ruled_houses[lord_enum].append(h)

        for p_enum in _CLASSICAL_9:
            if p_enum in chart.planets:
                h = ((chart.planets[p_enum].sign.id - asc_sign_id) % 12) + 1
                house_occupants[h].append(p_enum.value)
                house_occupants_enum[h].append(p_enum)

        # D9 & D10 Lagna anchors
        d9_asc = VargaChartEngine.calculate_point_varga(chart.angles.ascendant, VargaType.D9, is_ascendant=True)
        d9_asc_sign_id = d9_asc.sign_id
        d9_asc_sign_name = d9_asc.sign_name
        d9_7th_sign_id = ((d9_asc_sign_id - 1 + 6) % 12) + 1
        d9_7th_info = ZODIAC_SIGNS[d9_7th_sign_id]
        d9_7th_sign_name = d9_7th_info["sanskrit_name"]
        d9_7th_lord = d9_7th_info["lord"].value

        d10_asc = VargaChartEngine.calculate_point_varga(chart.angles.ascendant, VargaType.D10, is_ascendant=True)
        d10_asc_sign_id = d10_asc.sign_id
        d10_asc_sign_name = d10_asc.sign_name

        # Lagna special flags
        lagna_flags: List[str] = []
        if asc_sign_id == d9_asc_sign_id:
            lagna_flags.append("[Vargottama]")
        if is_pushkara_navamsha(asc_sign_id, asc.intra_sign_degree):
            lagna_flags.append("[Pushkara]")
        lagna_gandanta = get_gandanta_status(asc_sign_id, asc.intra_sign_degree)
        if lagna_gandanta:
            lagna_flags.append(f"[{lagna_gandanta}]")
        if is_rashi_sandhi(asc.intra_sign_degree):
            lagna_flags.append("[Sandhi]")
        lagna_flag_str = (" " + " ".join(lagna_flags)) if lagna_flags else ""

        # =====================================================================
        # SECTION 1: NATAL BASELINE & ASTRONOMICAL ANCHORS
        # =====================================================================
        lines: List[str] = []
        lines.append("# TRINETRIAI VEDIC ASTROLOGICAL DOSSIER")
        lines.append("")
        lines.append("## 1. NATAL BASELINE & ASTRONOMICAL ANCHORS")
        lines.append(f"- **Native Age**: ~{age} years (Operating Cycle: {operating_cycle})")
        lines.append(f"- **Native Gender**: {gender.capitalize()}")
        lines.append(f"- **Primary Natural Relationship Karaka**: {rel_karaka}")
        lines.append(f"- **Ayanamsha**: {chart.ayanamsha_name.value} ({chart.ayanamsha_dms.formatted})")
        lines.append(
            f"- **Lagna (Ascendant)**: {asc.sanskrit_name} ({asc.english_name}) at {asc.dms.formatted}"
            f"{lagna_flag_str} | Nakshatra: {asc_nak.sanskrit_name} Pada {asc_nak.pada} (Lord: {asc_nak.lord.value})"
        )
        lines.append(
            f"- **D9 Navamsha Lagna (Soul & Relational Ascendant)**: {d9_asc_sign_name} "
            f"({ZODIAC_SIGNS[d9_asc_sign_id]['english_name']}) at {d9_asc.dms.formatted} "
            f"(Lord: {d9_asc.sign_lord.value}) | **D9 7th House**: {d9_7th_sign_name} "
            f"({d9_7th_info['english_name']}) (Lord: {d9_7th_lord})"
        )
        lines.append(
            f"- **D10 Dashamsha Lagna (Career Ascendant)**: {d10_asc_sign_name} "
            f"({ZODIAC_SIGNS[d10_asc_sign_id]['english_name']}) at {d10_asc.dms.formatted} "
            f"(Lord: {d10_asc.sign_lord.value})"
        )
        lines.append(f"- **MC (Midheaven / 10th Cusp)**: {chart.angles.mc_sign.sanskrit_name} at {chart.angles.mc_dms.formatted}")
        lines.append(
            f"- **Lagna Modality**: {functional_report.lagna_modality} | "
            f"**Badhaka House**: House {functional_report.badhaka_house} (Lord: {functional_report.badhaka_lord})"
        )
        yk_str = ", ".join(functional_report.yogakaraka_planets) if functional_report.yogakaraka_planets else "None"
        mar_str = ", ".join(functional_report.maraka_planets) if functional_report.maraka_planets else "None"
        lines.append(f"- **Yogakaraka Graha(s)**: {yk_str} | **Maraka Graha(s)**: {mar_str}")

        # Chandra Lagna (Moon Anchor)
        chandra_anchor: Dict[str, Any] = {}
        if PlanetEnum.MOON in chart.planets:
            moon_p = chart.planets[PlanetEnum.MOON]
            m_sid = moon_p.sign.id
            m_h_lagna = ((m_sid - asc_sign_id) % 12) + 1
            m_7_sid = ((m_sid - 1 + 6) % 12) + 1
            m_10_sid = ((m_sid - 1 + 9) % 12) + 1
            dusthana_from_moon: Dict[str, List[str]] = {"6th": [], "8th": [], "12th": []}
            for p_e in _CLASSICAL_9:
                if p_e == PlanetEnum.MOON or p_e not in chart.planets:
                    continue
                off = ((chart.planets[p_e].sign.id - m_sid) % 12) + 1
                if off == 6:
                    dusthana_from_moon["6th"].append(p_e.value)
                elif off == 8:
                    dusthana_from_moon["8th"].append(p_e.value)
                elif off == 12:
                    dusthana_from_moon["12th"].append(p_e.value)
            d_parts = [f"{k}: {', '.join(v)}" for k, v in dusthana_from_moon.items() if v]
            d_str = "; ".join(d_parts) if d_parts else "None"
            m_flags: List[str] = []
            mg = get_gandanta_status(m_sid, moon_p.sign.intra_sign_degree)
            if mg:
                m_flags.append(f"[{mg}]")
            if is_rashi_sandhi(moon_p.sign.intra_sign_degree):
                m_flags.append("[Sandhi]")
            mf_str = (" " + " ".join(m_flags)) if m_flags else ""
            lines.append(
                f"- **Chandra Lagna (Moon Anchor)**: {moon_p.sign.sanskrit_name} {moon_p.sign.dms.formatted}{mf_str} "
                f"(H{m_h_lagna} from Lagna, {moon_p.nakshatra.sanskrit_name} P{moon_p.nakshatra.pada}) | "
                f"7th: {ZODIAC_SIGNS[m_7_sid]['sanskrit_name']} ({ZODIAC_SIGNS[m_7_sid]['lord'].value}) | "
                f"10th: {ZODIAC_SIGNS[m_10_sid]['sanskrit_name']} ({ZODIAC_SIGNS[m_10_sid]['lord'].value}) | "
                f"6/8/12 from Moon: {d_str}"
            )
            chandra_anchor = {
                "sign": moon_p.sign.sanskrit_name,
                "degree": moon_p.sign.dms.formatted,
                "house_from_lagna": m_h_lagna,
                "nakshatra": f"{moon_p.nakshatra.sanskrit_name} P{moon_p.nakshatra.pada}",
                "seventh_sign": ZODIAC_SIGNS[m_7_sid]["sanskrit_name"],
                "seventh_lord": ZODIAC_SIGNS[m_7_sid]["lord"].value,
                "tenth_sign": ZODIAC_SIGNS[m_10_sid]["sanskrit_name"],
                "tenth_lord": ZODIAC_SIGNS[m_10_sid]["lord"].value,
                "dusthana_occupants": dusthana_from_moon,
                "flags": [f.strip("[]") for f in m_flags],
            }

        # Elemental & Ayurvedic Prakriti (compact math only)
        lines.append(
            f"- **Elemental Balance**: Fire {elem_pcts['Fire']}% | Earth {elem_pcts['Earth']}% | "
            f"Air {elem_pcts['Air']}% | Water {elem_pcts['Water']}%"
        )
        lines.append(
            f"- **Ayurvedic Prakriti**: Vata {dosha_pcts['Vata']}% | Pitta {dosha_pcts['Pitta']}% | "
            f"Kapha {dosha_pcts['Kapha']}%"
        )

        # Lagna Kaksha
        lk = ashtakavarga_report.lagna_kaksha
        lines.append(
            f"- **Lagna Kaksha**: #{lk.active_kaksha_number} ({lk.active_kaksha_lord}, {lk.active_kaksha_range}) | "
            f"Bindus: {lk.active_kaksha_bindus}/8"
        )
        lines.append("")

        # =====================================================================
        # SECTION 2: PLANETARY PLACEMENTS & VEDIC STRENGTH MATRIX
        # =====================================================================
        lines.append("## 2. PLANETARY PLACEMENTS & VEDIC STRENGTH MATRIX")
        lines.append(
            "| Graha | Sign | Degree | House | D9 Navamsha | D10 Dashamsha | Nakshatra | "
            "Motion | Avastha | Dignity | Pancha-Dha Kshetra | Functional Role | Bala (%) | Grade |"
        )
        lines.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")

        structured_planets: List[Dict[str, Any]] = []
        planet_quick_lookup: Dict[PlanetEnum, Dict[str, Any]] = {}
        d9_house_occ: Dict[int, List[str]] = {h: [] for h in range(1, 13)}
        d10_house_occ: Dict[int, List[str]] = {h: [] for h in range(1, 13)}
        gandanta_list: List[str] = []
        sandhi_list: List[str] = []
        combust_list: List[str] = []
        drivers_summary_parts: List[str] = []

        if lagna_gandanta:
            gandanta_list.append(f"Lagna ({asc.sanskrit_name} {asc.dms.formatted})")
        if is_rashi_sandhi(asc.intra_sign_degree):
            sandhi_list.append(f"Lagna ({asc.sanskrit_name} {asc.dms.formatted})")

        for p_enum in _CLASSICAL_9:
            if p_enum not in chart.planets:
                continue
            p = chart.planets[p_enum]
            h_num = ((p.sign.id - asc_sign_id) % 12) + 1
            placidus_h = placidus_house_map.get(p_enum, h_num)
            intra_deg = p.sign.intra_sign_degree

            # Motion & exact combustion orb
            mot = "Retrograde" if p.is_retrograde else "Direct"
            combust_orb: Optional[float] = None
            is_cazimi = False
            if p.is_combust and sun_lon is not None and p_enum != PlanetEnum.SUN:
                combust_orb = round(angular_distance(p.longitude, sun_lon), 1)
                is_cazimi = combust_orb <= 1.0
                tag = f"Cazimi {combust_orb:.1f}°" if is_cazimi else f"Combust {combust_orb:.1f}°"
                mot_display = f"{mot} [{tag}]"
                combust_list.append(f"{p_enum.value} ({tag})")
            else:
                mot_display = mot

            # Condition flags
            g_status = get_gandanta_status(p.sign.id, intra_deg)
            is_sandhi = is_rashi_sandhi(intra_deg)
            deg_flags: List[str] = []
            if g_status:
                deg_flags.append("[Gandanta]")
                gandanta_list.append(f"{p_enum.value} ({p.sign.sanskrit_name} {p.sign.dms.formatted})")
            if is_sandhi:
                deg_flags.append("[Sandhi]")
                sandhi_list.append(f"{p_enum.value} ({p.sign.sanskrit_name} {p.sign.dms.formatted})")
            deg_display = p.sign.dms.formatted + ((" " + " ".join(deg_flags)) if deg_flags else "")

            # Baladi Avastha (Sun-Saturn only)
            avastha = get_baladi_avastha(p.sign.id, intra_deg) if p_enum in _CLASSICAL_7 else "-"

            # D9 Navamsha
            d9_plc = VargaChartEngine.calculate_point_varga(p.longitude, VargaType.D9, planet=p_enum)
            d9_sign = d9_plc.sign_name
            d9_h_num = ((d9_plc.sign_id - d9_asc_sign_id) % 12) + 1
            d9_house_occ[d9_h_num].append(p_enum.value)
            d9_dig = cls._get_varga_dignity_tag(p_enum, d9_plc.sign_id)
            is_vargottama = p.sign.id == d9_plc.sign_id
            is_pushkara = is_pushkara_navamsha(p.sign.id, intra_deg)
            d9_tags = []
            if is_vargottama:
                d9_tags.append("[Vargottama]")
            if d9_dig != "Neutral":
                d9_tags.append(f"[{d9_dig}]")
            if is_pushkara:
                d9_tags.append("[Pushkara]")
            d9_str = f"{d9_sign} (H{d9_h_num})" + ((" " + " ".join(d9_tags)) if d9_tags else "")

            # D10 Dashamsha
            d10_plc = VargaChartEngine.calculate_point_varga(p.longitude, VargaType.D10, planet=p_enum)
            d10_sign = d10_plc.sign_name
            d10_h_num = ((d10_plc.sign_id - d10_asc_sign_id) % 12) + 1
            d10_house_occ[d10_h_num].append(p_enum.value)
            d10_dig = cls._get_varga_dignity_tag(p_enum, d10_plc.sign_id)
            d10_str = f"{d10_sign} (H{d10_h_num})" + (f" [{d10_dig}]" if d10_dig != "Neutral" else "")

            # Dignity via DignityEngine
            dignity_rep = DignityEngine.evaluate_planet_dignity(
                planet=p_enum,
                sign_id=p.sign.id,
                sign_name=p.sign.sanskrit_name,
                degree_in_sign=intra_deg,
                neechabhanga_planets=neechabhanga_planets,
            )
            if dignity_rep.is_exalted:
                dignity_str = "Exalted (Uccha)"
            elif dignity_rep.is_debilitated:
                dignity_str = "Debilitated (Neecha) [Cancelled]" if dignity_rep.has_neechabhanga else "Debilitated (Neecha)"
            elif dignity_rep.is_moolatrikona:
                dignity_str = "Moolatrikona"
            elif dignity_rep.is_own_sign:
                dignity_str = "Own Sign"
            else:
                dignity_str = "Neutral"

            maitri = friendships_report.profiles.get(p_enum.value)
            kshetra = maitri.dispositor_kshetra if maitri else "-"

            func = functional_report.profiles.get(p_enum.value)
            func_role = func.primary_role.value if func else "Neutral"
            if func and func.is_yogakaraka:
                func_role = "Yogakaraka"
            elif func and func.is_badhaka:
                func_role += " (Badhaka)"

            str_prof = strength_report.profiles.get(p_enum.value)
            bala_pct = str_prof.percentage_str if str_prof else "-"
            bala_grade = str_prof.grade if str_prof else "-"

            drivers = cls._build_strength_drivers(
                planet_enum=p_enum,
                strength_prof=str_prof,
                is_vargottama=is_vargottama,
                is_pushkara=is_pushkara,
                is_combust=p.is_combust,
                combustion_orb=combust_orb,
                has_neechabhanga=dignity_rep.has_neechabhanga,
            )
            if drivers:
                drivers_summary_parts.append(f"{p_enum.value}: {', '.join(drivers)}")

            lines.append(
                f"| **{p_enum.value}** | {p.sign.sanskrit_name} | {deg_display} | House {h_num} | "
                f"{d9_str} | {d10_str} | {p.nakshatra.sanskrit_name} P{p.nakshatra.pada} | "
                f"{mot_display} | {avastha} | {dignity_str} | {kshetra} | {func_role} | {bala_pct} | {bala_grade} |"
            )

            p_record = {
                "planet": p_enum.value,
                "sign": p.sign.sanskrit_name,
                "sign_id": p.sign.id,
                "degree": p.sign.dms.formatted,
                "house": h_num,
                "placidus_house": placidus_h,
                "d9_sign": d9_sign,
                "d9_sign_id": d9_plc.sign_id,
                "d9_house": d9_h_num,
                "d9_dignity": d9_dig,
                "is_vargottama": is_vargottama,
                "is_pushkara_navamsha": is_pushkara,
                "d10_sign": d10_sign,
                "d10_sign_id": d10_plc.sign_id,
                "d10_house": d10_h_num,
                "d10_dignity": d10_dig,
                "nakshatra": f"{p.nakshatra.sanskrit_name} P{p.nakshatra.pada}",
                "nakshatra_lord": p.nakshatra.lord.value,
                "is_retrograde": p.is_retrograde,
                "is_combust": p.is_combust,
                "combustion_orb_deg": combust_orb,
                "is_cazimi": is_cazimi,
                "baladi_avastha": avastha if avastha != "-" else None,
                "gandanta": g_status,
                "is_rashi_sandhi": is_sandhi,
                "dignity": dignity_str,
                "dignity_label": dignity_rep.dignity_label,
                "is_exalted": dignity_rep.is_exalted,
                "is_debilitated": dignity_rep.is_debilitated,
                "is_own_sign": dignity_rep.is_own_sign,
                "is_moolatrikona": dignity_rep.is_moolatrikona,
                "has_neechabhanga": dignity_rep.has_neechabhanga,
                "functional_nature": func_role,
                "dispositor_kshetra": kshetra,
                "strength_score": str_prof.total_score if str_prof else 0.0,
                "strength_grade": bala_grade,
                "strength_drivers": drivers,
                "houses_ruled": planet_ruled_houses.get(p_enum, []),
            }
            structured_planets.append(p_record)
            planet_quick_lookup[p_enum] = p_record

        # Special conditions & lordship subsection
        graha_yuddha = detect_graha_yuddha(chart.planets)
        parivartanas = cls._detect_parivartana_yogas(chart, asc_sign_id)
        dispositor_info = cls._build_dispositor_summary(chart)

        lines.append("")
        lines.append("### Planetary Condition, Strength Drivers & Lordship Map")
        drivers_str = " | ".join(drivers_summary_parts) if drivers_summary_parts else "Balanced"
        lines.append(
            f"- **Strongest / Weakest Graha**: **{strength_report.strongest_planet or '-'}** / "
            f"**{strength_report.weakest_planet or '-'}** | **Key Drivers**: {drivers_str}"
        )
        special_parts: List[str] = []
        if graha_yuddha:
            w_strs = [f"{w['winner']} defeats {w['loser']} ({w['orb_deg']:.2f}° in {w['sign']})" for w in graha_yuddha]
            special_parts.append(f"Graha Yuddha: {'; '.join(w_strs)}")
        if gandanta_list:
            special_parts.append(f"Gandanta: {', '.join(gandanta_list)}")
        if sandhi_list:
            special_parts.append(f"Sandhi: {', '.join(sandhi_list)}")
        if combust_list:
            special_parts.append(f"Solar Orb: {', '.join(combust_list)}")
        if special_parts:
            lines.append(f"- **Special Conditions**: {' | '.join(special_parts)}")

        if parivartanas:
            pv_str = "; ".join(
                f"{pv['type']}: {pv['planet1']} (H{pv['house1']}) ↔ {pv['planet2']} (H{pv['house2']})"
                for pv in parivartanas
            )
        else:
            pv_str = "None"
        lines.append(f"- **Parivartana Yogas**: {pv_str}")

        hl_parts = []
        house_lord_map_struct: Dict[str, Dict[str, Any]] = {}
        for h in range(1, 13):
            lord_e = house_lords[h]
            placed_h = planet_quick_lookup[lord_e]["house"] if lord_e in planet_quick_lookup else 0
            hl_parts.append(f"H{h} {lord_e.value}→H{placed_h}")
            house_lord_map_struct[f"H{h}"] = {"lord": lord_e.value, "placed_house": placed_h}
        lines.append(f"- **House-Lord Placement Map**: {' | '.join(hl_parts)}")

        fd_str = ", ".join(dispositor_info["final_dispositors"]) or "None"
        lc_str = " → ".join(dispositor_info["lagna_lord_chain"]) or "-"
        mc_str = " → ".join(dispositor_info["moon_chain"]) or "-"
        lines.append(f"- **Dispositor Anchors**: Final: {fd_str} | Lagna Lord Chain: {lc_str} | Moon Chain: {mc_str}")
        lines.append("")

        # =====================================================================
        # SECTION 3: ACTIVE CLASSICAL YOGAS & DOSHAS
        # =====================================================================
        lines.append("## 3. ACTIVE CLASSICAL YOGAS & DOSHAS")
        lines.append(f"- **Total Yogas Identified**: {yogas_report.summary.total_yogas}")
        lines.append(f"- **Raja Yogas**: {yogas_report.summary.raja_count} | **Dhana Yogas**: {yogas_report.summary.dhana_count}")
        lines.append(f"- **Shani Sade Sati (Live Transit)**: {gochar_report.summary.sade_sati_phase}")
        lines.append(f"- **Kuja Dosha (Manglik)**: {yogas_report.summary.kuja_dosha_status}")
        lines.append("")
        lines.append("### Key Active Yogas:")
        for y in yogas_report.yogas:
            if y.is_active:
                lines.append(f"- **{y.name}** ({y.category}): {y.description} *(Planets: {', '.join(y.planets_involved)})*")
        lines.append("")

        # =====================================================================
        # SECTION 4: 12 BHAVAS (HOUSES) ASHTAKAVARGA & ENERGETIC MATRIX
        # =====================================================================
        lines.append("## 4. 12 BHAVAS (HOUSES) ASHTAKAVARGA & ENERGETIC MATRIX")
        lines.append("| House | Sign | Lord | SAV Bindus | Strength Status | Occupants | Aspecting Grahas |")
        lines.append("|---|---|---|---|---|---|---|")

        sav_by_house: Dict[int, int] = {s.house_from_lagna: s.total_bindus for s in ashtakavarga_report.sarvashtakavarga}
        bhava_aspects_by_house = {b.house_number: b for b in aspects_report.bhava_aspects}
        houses_matrix_struct: List[Dict[str, Any]] = []

        for h in range(1, 13):
            s_id = ((asc_sign_id + h - 2) % 12) + 1
            s_info = ZODIAC_SIGNS[s_id]
            s_lord = s_info["lord"].value
            bindus = sav_by_house.get(h, 28)
            status = "Strong (≥30)" if bindus >= 30 else ("Challenging (<26)" if bindus < 26 else "Average (26-29)")
            occ = ", ".join(house_occupants[h]) or "Vacant"
            b_asp = bhava_aspects_by_house.get(h)
            aspecting = (b_asp.benefics_aspecting + b_asp.malefics_aspecting) if b_asp else []
            asp_str = ", ".join(aspecting) or "None"
            lines.append(f"| House {h} | {s_info['sanskrit_name']} | {s_lord} | **{bindus}** | {status} | {occ} | {asp_str} |")
            houses_matrix_struct.append({
                "house": h,
                "sign": s_info["sanskrit_name"],
                "lord": s_lord,
                "sav_bindus": bindus,
                "occupants": list(house_occupants[h]),
                "aspecting_grahas": list(aspecting),
            })

        # Aspects, Mutual Aspects & Conjunctions with Exact Orb
        lines.append("")
        lines.append("### Planetary Aspects (Graha Drishti), Mutual Aspects & Conjunctions")
        aspects_struct: Dict[str, List[str]] = {}
        for p_enum in _CLASSICAL_9:
            p_asp = aspects_report.planets_aspects.get(p_enum.value)
            if not p_asp or not p_asp.aspects_cast:
                continue
            cast_strs: List[str] = []
            for c in p_asp.aspects_cast:
                tag = c.aspect_type.split(" ")[0]
                hits = f" [hits {', '.join(c.aspected_planets)}]" if c.aspected_planets else ""
                cast_strs.append(f"H{c.target_house} ({tag}){hits}")
            lines.append(f"- **{p_enum.value}** (H{p_asp.natal_house}): {', '.join(cast_strs)}")
            aspects_struct[p_enum.value] = cast_strs

        if aspects_report.mutual_aspects:
            m_strs = [f"{m.planet1}↔{m.planet2} ({m.relation})" for m in aspects_report.mutual_aspects]
            lines.append(f"- **Mutual Aspects (Paraspara Drishti)**: {'; '.join(m_strs)}")
        else:
            lines.append("- **Mutual Aspects (Paraspara Drishti)**: None")

        conj_strs: List[str] = []
        conj_struct: List[Dict[str, Any]] = []
        for h in range(1, 13):
            occ_e = house_occupants_enum[h]
            if len(occ_e) < 2:
                continue
            pair_parts: List[str] = []
            pairs_data: List[Dict[str, Any]] = []
            for i in range(len(occ_e)):
                for j in range(i + 1, len(occ_e)):
                    p1, p2 = occ_e[i], occ_e[j]
                    orb = round(angular_distance(chart.planets[p1].longitude, chart.planets[p2].longitude), 1)
                    closeness = "tight" if orb <= 5.0 else ("moderate" if orb <= 10.0 else "wide")
                    pair_parts.append(f"{p1.value}–{p2.value} {orb:.1f}° ({closeness})")
                    pairs_data.append({"planet1": p1.value, "planet2": p2.value, "orb_deg": orb, "closeness": closeness})
            conj_strs.append(f"H{h}: {', '.join(pair_parts)}")
            conj_struct.append({"house": h, "pairs": pairs_data})
        lines.append(f"- **Conjunctions (Yuti with Orb)**: {' | '.join(conj_strs) if conj_strs else 'None'}")

        # Ashtakavarga Summary & Shodya Pinda
        av_sum = ashtakavarga_report.summary
        lines.append("")
        lines.append("### Ashtakavarga Summary & Shodya Pinda")
        lines.append(
            f"- **Peak / Weakest**: Strongest H{av_sum.strongest_house} ({av_sum.strongest_sign}: "
            f"{av_sum.strongest_house_bindus}) | Weakest H{av_sum.weakest_house} ({av_sum.weakest_sign}: "
            f"{av_sum.weakest_house_bindus}) | Total: {av_sum.total_bindus}"
        )
        shodya_parts: List[str] = []
        shodya_struct: Dict[str, Dict[str, int]] = {}
        for p_enum in _CLASSICAL_7:
            bav = ashtakavarga_report.bhinna.get(p_enum.value)
            if bav:
                shodya_parts.append(f"{p_enum.value}: {bav.yoga_pinda} (red:{bav.total_ekadhipatya_reduced})")
                shodya_struct[p_enum.value] = {
                    "yoga_pinda": bav.yoga_pinda,
                    "rashi_pinda": bav.rashi_pinda,
                    "graha_pinda": bav.graha_pinda,
                    "ekadhipatya_reduced": bav.total_ekadhipatya_reduced,
                }
        lines.append(f"- **Shodya Pinda (Yoga / Reduced)**: {' | '.join(shodya_parts)}")

        # D9 & D10 House Occupants
        lines.append("")
        lines.append("### D9 Navamsha & D10 Dashamsha House Occupants")
        d9_ll_info = planet_quick_lookup.get(d9_asc.sign_lord)
        d10_ll_info = planet_quick_lookup.get(d10_asc.sign_lord)
        d9_ll_str = f"{d9_asc.sign_lord.value}→H{d9_ll_info['d9_house']} ({d9_ll_info['d9_sign']})" if d9_ll_info else d9_asc.sign_lord.value
        d10_ll_str = f"{d10_asc.sign_lord.value}→H{d10_ll_info['d10_house']} ({d10_ll_info['d10_sign']})" if d10_ll_info else d10_asc.sign_lord.value
        d9_occ_str = " | ".join(f"H{h}:{','.join(d9_house_occ[h])}" for h in range(1, 13) if d9_house_occ[h])
        d10_occ_str = " | ".join(f"H{h}:{','.join(d10_house_occ[h])}" for h in range(1, 13) if d10_house_occ[h])
        lines.append(f"- **D9 Navamsha**: Lagna Lord {d9_ll_str} | {d9_occ_str}")
        lines.append(f"- **D10 Dashamsha**: Lagna Lord {d10_ll_str} | {d10_occ_str}")
        lines.append("")

        # =====================================================================
        # SECTION 5: VIMSHOTTARI DASHA CHRONOLOGY & RUNNING PERIOD
        # =====================================================================
        lines.append("## 5. VIMSHOTTARI DASHA CHRONOLOGY & RUNNING PERIOD")
        lines.append(f"- **Current Mahadasha (MD)**: {dasha_summary.get('md', '-')} ({dasha_summary.get('md_range', '-')})")
        lines.append(f"- **Current Antardasha (AD)**: {dasha_summary.get('ad', '-')} ({dasha_summary.get('ad_range', '-')})")
        lines.append(f"- **Current Pratyantardasha (PD)**: {dasha_summary.get('pd', '-')} ({dasha_summary.get('pd_range', '-')})")

        # 5.1 Macro Mahadasha Eras
        active_md_lord = dasha_summary.get("md")
        active_md_idx = next((i for i, m in enumerate(dashas.mahadashas) if m.lord.value == active_md_lord), None)
        if active_md_idx is not None and dashas.mahadashas:
            lines.append("\n### Macro Era Horizon (Mahadasha Eras):")
            if active_md_idx > 0:
                pm = dashas.mahadashas[active_md_idx - 1]
                lines.append(f"- **Previous Era (Concluded)**: {pm.lord.value} ({pm.start_date.strftime('%b %Y')} → {pm.end_date.strftime('%b %Y')})")
            cm = dashas.mahadashas[active_md_idx]
            lines.append(f"- **Current Operating Era (ACTIVE)**: {cm.lord.value} ({cm.start_date.strftime('%b %Y')} → {cm.end_date.strftime('%b %Y')})")
            if active_md_idx + 1 < len(dashas.mahadashas):
                nm = dashas.mahadashas[active_md_idx + 1]
                lines.append(f"- **Next Horizon Era (Upcoming)**: {nm.lord.value} ({nm.start_date.strftime('%b %Y')} → {nm.end_date.strftime('%b %Y')})")

        # 5.2 Antardashas timeline (Past 2 + Active + Next 4)
        all_ads: List[Dict[str, Any]] = []
        active_ad_node = None
        for md in dashas.mahadashas:
            for ad in md.antardashas:
                is_active = md.lord.value == dasha_summary.get("md") and ad.lord.value == dasha_summary.get("ad")
                if is_active:
                    active_ad_node = ad
                ad_months = ad.duration_days / 30.4375
                dur_str = f"{ad_months:.1f}m" if ad_months >= 1 else f"{int(ad.duration_days)}d"
                all_ads.append({
                    "period": f"{md.lord.value}-{ad.lord.value}",
                    "md_lord": md.lord.value,
                    "ad_lord": ad.lord.value,
                    "start": ad.start_date.strftime("%d %b %Y"),
                    "end": ad.end_date.strftime("%d %b %Y"),
                    "duration": dur_str,
                    "is_active": is_active,
                })

        active_ad_idx = next((i for i, a in enumerate(all_ads) if a["is_active"]), None)
        if active_ad_idx is not None:
            lines.append("\n### Seasonal Strategic Timeline: Antardashas (Recent Past → Current → Upcoming):")
            lines.append("| Period (MD-AD) | Start Date | End Date | Duration | Operational Status |")
            lines.append("|---|---|---|---|---|")
            start_ad = max(0, active_ad_idx - 2)
            end_ad = min(len(all_ads), active_ad_idx + 5)
            for idx in range(start_ad, end_ad):
                a_item = all_ads[idx]
                if a_item["is_active"]:
                    st = "**CURRENT ACTIVE**"
                elif idx < active_ad_idx:
                    st = "Recently Concluded" if idx == active_ad_idx - 1 else "Concluded"
                else:
                    st = "Upcoming (Next Chapter)" if idx == active_ad_idx + 1 else "Upcoming"
                lines.append(f"| **{a_item['period']}** | {a_item['start']} | {a_item['end']} | {a_item['duration']} | {st} |")

        # 5.3 Tactical Micro-Dial: Pratyantardashas (PD)
        if active_ad_node and active_ad_node.pratyantardashas:
            active_pd_lord = dasha_summary.get("pd")
            pds = active_ad_node.pratyantardashas
            active_pd_idx = next((i for i, p in enumerate(pds) if p.lord.value == active_pd_lord), None)
            if active_pd_idx is not None:
                md_name = dasha_summary.get("md")
                ad_name = dasha_summary.get("ad")
                lines.append("\n### Tactical Micro-Dial: Pratyantardasha (PD) Timeline (Immediate 3–6 Months):")
                lines.append(f"*Active tactical sub-cycles within Mahadasha {md_name} → Antardasha {ad_name}:*")
                lines.append("| Level (MD-AD-PD) | Start Date | End Date | Duration | Tactical Timing |")
                lines.append("|---|---|---|---|---|")
                start_pd = max(0, active_pd_idx - 1)
                end_pd = min(len(pds), active_pd_idx + 4)
                for p_idx in range(start_pd, end_pd):
                    pd_item = pds[p_idx]
                    dur_days = pd_item.duration_days
                    dur_str = f"{dur_days:.0f}d" if dur_days >= 1 else f"{dur_days * 24:.0f}h"
                    if p_idx == active_pd_idx:
                        pst = "**CURRENT ACTIVE**"
                    elif p_idx < active_pd_idx:
                        pst = "Recently Concluded"
                    elif p_idx == active_pd_idx + 1:
                        pst = "Upcoming (Next 30–60d)"
                    else:
                        pst = "Upcoming"
                    lines.append(
                        f"| **{md_name}-{ad_name}-{pd_item.lord.value}** | {pd_item.start_date.strftime('%d %b %Y')} | "
                        f"{pd_item.end_date.strftime('%d %b %Y')} | {dur_str} | {pst} |"
                    )

        # 5.4 Active Dasha-Lord Activation Strip (MD / AD / PD)
        lines.append("\n### Active Dasha-Lord Activation Strip (MD / AD / PD)")
        active_dasha_struct: Dict[str, Dict[str, Any]] = {}
        for level_lbl in ("md", "ad", "pd"):
            lord_name = dasha_summary.get(level_lbl, "-")
            p_enum = _PLANET_BY_NAME.get(lord_name)
            if p_enum is None or p_enum not in planet_quick_lookup:
                continue
            info = planet_quick_lookup[p_enum]
            ruled_str = ",".join(f"H{h}" for h in info["houses_ruled"]) or "Node"
            kp_sig_houses = cls._ordered_kp_houses(kp_matrix.planets_significations.get(p_enum, {}))
            kp_sig_str = ",".join(str(h) for h in kp_sig_houses) or "-"
            str_prof = strength_report.profiles.get(p_enum.value)
            bala_str = str_prof.percentage_str if str_prof else "-"
            lines.append(
                f"- **{level_lbl.upper()} ({lord_name})**: Rules [{ruled_str}] | "
                f"D1 H{info['house']} {info['sign']} ({info['dignity_label']}, {bala_str}) | "
                f"D9 {info['d9_sign']} H{info['d9_house']} ({info['d9_dignity']}) | "
                f"D10 {info['d10_sign']} H{info['d10_house']} | KP Signifies: [{kp_sig_str}]"
            )
            active_dasha_struct[level_lbl] = {
                "planet": lord_name,
                "houses_ruled": list(info["houses_ruled"]),
                "d1_house": info["house"],
                "d1_sign": info["sign"],
                "dignity": info["dignity_label"],
                "bala_pct": bala_str,
                "d9_sign": info["d9_sign"],
                "d9_house": info["d9_house"],
                "d10_sign": info["d10_sign"],
                "d10_house": info["d10_house"],
                "kp_signified_houses": kp_sig_houses,
            }
        lines.append("")

        # =====================================================================
        # SECTION 6: ACTIVE REAL-TIME TRANSITS (GOCHAR)
        # =====================================================================
        lines.append("## 6. ACTIVE REAL-TIME TRANSITS (GOCHAR)")
        g_sum = gochar_report.summary
        lines.append(f"- **Transit Ephemeris Reference**: {g_sum.transit_date_formatted}")
        lines.append(f"- **Live Shani Sade Sati / Dhaiya Status**: {g_sum.sade_sati_phase}")
        lines.append(
            f"- **Chandrashtama**: {'ACTIVE' if g_sum.is_chandrashtama else 'Inactive'} | "
            f"**Guru Gochar**: {g_sum.guru_gochar_summary} | **Rahu–Ketu**: {g_sum.rahu_ketu_summary}"
        )
        for t in gochar_report.transits:
            r_tag = " (R)" if t.is_retrograde else ""
            bav_part = f" | Own BAV: {t.bav_bindus}/8" if t.planet not in ("Rahu", "Ketu") else ""
            alert_part = f" | Alert: {t.alert_message}" if t.alert_message else ""
            lines.append(
                f"- **Transit {t.planet}{r_tag}**: {t.sign_name} ({t.degree_formatted}) -> "
                f"H{t.house_from_lagna} Lagna, H{t.house_from_moon} Moon | "
                f"SAV: {t.sav_bindus}{bav_part} | Kaksha: {t.kaksha_lord} ({t.classical_status}){alert_part}"
            )
        lines.append("")

        # =====================================================================
        # SECTION 7: JAIMINI SUTRAS, KARAKAS, ARUDHAS & CHARA DASHA
        # =====================================================================
        lines.append("## 7. JAIMINI SUTRAS, KARAKAS, ARUDHAS & CHARA DASHA")
        lines.append("### 7 Chara Karakas (with Karakamsha D9 & D10)")
        lines.append("| Role | Graha | D1 Sign & House | Degree | D9 Navamsha | D10 Dashamsha |")
        lines.append("|---|---|---|---|---|---|")

        ak_d9_sign_id: Optional[int] = None
        ak_d9_sign_name = "-"
        karakas_struct: List[Dict[str, Any]] = []
        for k in chara_karakas_7.karakas:
            info = planet_quick_lookup.get(k.planet, {})
            d1_h = info.get("house", "-")
            d9_s = info.get("d9_sign", "-")
            d9_h = info.get("d9_house", "-")
            d10_s = info.get("d10_sign", "-")
            d10_h = info.get("d10_house", "-")
            k_tag = " [Karakamsha]" if k.role_code == "AK" else ""
            if k.role_code == "AK":
                ak_d9_sign_id = info.get("d9_sign_id")
                ak_d9_sign_name = d9_s
            lines.append(
                f"| **{k.role_code}** ({k.role_name.value}) | {k.planet.value} | "
                f"{k.sign_name} H{d1_h} | {k.dms.formatted} | {d9_s} H{d9_h}{k_tag} | {d10_s} H{d10_h} |"
            )
            karakas_struct.append({
                "role_code": k.role_code,
                "role_name": k.role_name.value,
                "planet": k.planet.value,
                "d1_sign": k.sign_name,
                "d1_house": d1_h,
                "degree": k.dms.formatted,
                "d9_sign": d9_s,
                "d9_house": d9_h,
                "d10_sign": d10_s,
                "d10_house": d10_h,
            })

        rahu_8k = chara_karakas_8.by_planet.get(PlanetEnum.RAHU)
        if rahu_8k:
            lines.append(
                f"- **8-Karaka Note**: Rahu acts as **{rahu_8k.role_code} ({rahu_8k.role_name.value})** "
                f"at effective inverted degree {rahu_8k.effective_ranking_degree:.2f}°"
            )

        # 12 Arudha Padas & Key Axes
        lines.append("\n### 12 Arudha Padas & Key Axes")
        p_row1 = [f"{ap.pada_name}: {ap.sign_name}(H{ap.final_house})" for ap in arudhas.padas[:6]]
        p_row2 = [f"{ap.pada_name}: {ap.sign_name}(H{ap.final_house})" for ap in arudhas.padas[6:]]
        lines.append(f"- **A1–A6**: {' | '.join(p_row1)}")
        lines.append(f"- **A7–A12**: {' | '.join(p_row2)}")

        al_ap = arudhas.arudha_lagna
        ul_ap = arudhas.upapada_lagna
        a7_ap = arudhas.by_house.get(7)
        a10_ap = arudhas.by_house.get(10)
        a11_ap = arudhas.by_house.get(11)
        sec_ul_sid = ((ul_ap.sign_id) % 12) + 1
        sec_ul_info = ZODIAC_SIGNS[sec_ul_sid]
        sec_ul_occ = [p.value for p in _CLASSICAL_9 if p in chart.planets and chart.planets[p].sign.id == sec_ul_sid]
        al_ul_dist = ((ul_ap.final_house - al_ap.final_house) % 12) + 1
        al_ul_type = (
            "Harmonious (Kendra/Trikona/3/11)"
            if al_ul_dist in (1, 3, 4, 5, 7, 9, 10, 11)
            else "Adjustment Axis (2/12 or 6/8)"
        )
        lines.append(
            f"- **Upapada Lagna (UL)**: {ul_ap.sign_name} H{ul_ap.final_house} (Lord: {ul_ap.sign_lord.value}) | "
            f"**2nd from UL**: {sec_ul_info['sanskrit_name']} (Lord: {sec_ul_info['lord'].value}, "
            f"Occ: {', '.join(sec_ul_occ) or 'Vacant'}) | **AL–UL Axis**: {al_ul_dist} ({al_ul_type})"
        )
        lines.append(
            f"- **Key Padas**: **A7 (Darapada)**: {a7_ap.sign_name if a7_ap else '-'} H{a7_ap.final_house if a7_ap else '-'} | "
            f"**A10 (Rajyapada)**: {a10_ap.sign_name if a10_ap else '-'} H{a10_ap.final_house if a10_ap else '-'} | "
            f"**A11 (Labhapada)**: {a11_ap.sign_name if a11_ap else '-'} H{a11_ap.final_house if a11_ap else '-'}"
        )

        # Key Jaimini Rashi Drishti (Sign Aspects)
        lines.append("\n### Key Jaimini Rashi Drishti (Sign Aspects)")
        h7_sid = ((asc_sign_id + 5) % 12) + 1
        h10_sid = ((asc_sign_id + 8) % 12) + 1
        rd_targets: List[Tuple[str, Optional[int]]] = [
            (f"Lagna ({asc.sanskrit_name})", asc_sign_id),
            (f"AK/Karakamsha ({ak_d9_sign_name})", ak_d9_sign_id),
            (f"AL ({al_ap.sign_name})", al_ap.sign_id),
            (f"UL ({ul_ap.sign_name})", ul_ap.sign_id),
            (f"H7 ({ZODIAC_SIGNS[h7_sid]['sanskrit_name']})", h7_sid),
            (f"H10 ({ZODIAC_SIGNS[h10_sid]['sanskrit_name']})", h10_sid),
        ]
        rd_struct: Dict[str, List[str]] = {}
        rd_parts: List[str] = []
        for label, tgt_sid in rd_targets:
            if tgt_sid is None:
                continue
            asps = [
                p.value
                for p, s_list in rashi_drishti.planets_aspecting_signs.items()
                if p in _CLASSICAL_9 and tgt_sid in s_list
            ]
            rd_parts.append(f"**{label}**: {', '.join(asps) or 'None'}")
            rd_struct[label] = asps
        lines.append("- " + " | ".join(rd_parts[:3]))
        lines.append("- " + " | ".join(rd_parts[3:]))

        # Jaimini Chara Dasha Chronology (K.N. Rao System)
        lines.append("\n### Jaimini Chara Dasha Chronology (K.N. Rao System)")
        order_str = "Direct (Savya)" if chara_dasha.is_direct_order else "Reverse (Apasavya)"
        active_md_str = (
            f"{chara_dasha.active_mahadasha.sign_name} ({chara_dasha.active_mahadasha.sign_english}) "
            f"[Lord: {chara_dasha.active_mahadasha.sign_lord}] "
            f"from {chara_dasha.active_mahadasha.start_date.strftime('%b %Y')} to {chara_dasha.active_mahadasha.end_date.strftime('%b %Y')}"
            if chara_dasha.active_mahadasha else "N/A"
        )
        active_ad_str = (
            f"{chara_dasha.active_antardasha.sign_name} ({chara_dasha.active_antardasha.sign_english}) "
            f"[Lord: {chara_dasha.active_antardasha.sign_lord}] "
            f"from {chara_dasha.active_antardasha.start_date.strftime('%d %b %Y')} to {chara_dasha.active_antardasha.end_date.strftime('%d %b %Y')}"
            if chara_dasha.active_antardasha else "N/A"
        )
        lines.append(
            f"- **Lagna Rashi**: {chara_dasha.lagna_sign_name} ({chara_dasha.lagna_sign_english}) | "
            f"**9th Rashi**: {chara_dasha.ninth_sign_name} ({chara_dasha.ninth_sign_english}) | **Order**: {order_str}"
        )
        lines.append(f"- **Active Chara Mahadasha**: {active_md_str}")
        lines.append(f"- **Active Chara Antardasha**: {active_ad_str}")

        chara_md_idx = next((i for i, m in enumerate(chara_dasha.mahadashas) if m.is_active), None)
        upcoming_chara_mds: List[Dict[str, str]] = []
        upcoming_chara_ads: List[Dict[str, str]] = []
        if chara_md_idx is not None:
            start_cm = max(0, chara_md_idx - 1)
            end_cm = min(len(chara_dasha.mahadashas), chara_md_idx + 3)
            cm_parts: List[str] = []
            for idx in range(start_cm, end_cm):
                cm_item = chara_dasha.mahadashas[idx]
                tag = "*" if idx == chara_md_idx else ""
                cm_parts.append(
                    f"{tag}{cm_item.sign_name}[{cm_item.sign_lord}]{tag} "
                    f"({cm_item.start_date.strftime('%b %y')}→{cm_item.end_date.strftime('%b %y')})"
                )
                upcoming_chara_mds.append({
                    "sign": cm_item.sign_name,
                    "lord": cm_item.sign_lord,
                    "start": cm_item.start_date.strftime("%Y-%m-%d"),
                    "end": cm_item.end_date.strftime("%Y-%m-%d"),
                    "is_active": str(cm_item.is_active),
                })
            lines.append(f"- **Chara MD Window** (*=active): {' | '.join(cm_parts)}")

            cm_active = chara_dasha.mahadashas[chara_md_idx]
            ca_idx = next((i for i, a in enumerate(cm_active.antardashas) if a.is_active), None)
            if ca_idx is not None:
                end_ca = min(len(cm_active.antardashas), ca_idx + 4)
                ca_parts: List[str] = []
                for idx in range(ca_idx, end_ca):
                    ca_item = cm_active.antardashas[idx]
                    tag = "*" if idx == ca_idx else ""
                    ca_parts.append(
                        f"{tag}{ca_item.sign_name}[{ca_item.sign_lord}]{tag} "
                        f"({ca_item.start_date.strftime('%b %y')}→{ca_item.end_date.strftime('%b %y')})"
                    )
                    upcoming_chara_ads.append({
                        "sign": ca_item.sign_name,
                        "lord": ca_item.sign_lord,
                        "start": ca_item.start_date.strftime("%Y-%m-%d"),
                        "end": ca_item.end_date.strftime("%Y-%m-%d"),
                        "is_active": str(ca_item.is_active),
                    })
                lines.append(f"- **Chara AD Window** (*=active): {' | '.join(ca_parts)}")
        lines.append("")

        # =====================================================================
        # SECTION 8: KP 12 PLACIDUS HOUSE CUSPS, BHAVA CHALIT & PROMISE MATRIX
        # =====================================================================
        lines.append("## 8. KP 12 PLACIDUS HOUSE CUSPS, BHAVA CHALIT & PROMISE MATRIX")
        shifts: List[Dict[str, Any]] = []
        for p_enum in _CLASSICAL_9:
            if p_enum not in planet_quick_lookup:
                continue
            ws_h = planet_quick_lookup[p_enum]["house"]
            pl_h = planet_quick_lookup[p_enum]["placidus_house"]
            if ws_h != pl_h:
                shifts.append({"planet": p_enum.value, "whole_sign_house": ws_h, "placidus_house": pl_h})
        lines.append("### Placidus Bhava Chalit Shifts (Whole Sign vs. Placidus)")
        if shifts:
            lines.append("- " + " | ".join(f"**{s['planet']}**: D1 H{s['whole_sign_house']} → Placidus H{s['placidus_house']}" for s in shifts))
        else:
            lines.append("- All 9 classical grahas align between Whole Sign and Placidus houses.")

        lines.append("\n### 12 Placidus House Cusps & Pre-Resolved CSL Promise (1–249)")
        lines.append("| Cusp | Sign | Degree | Star Lord | Sub-Lord (CSL) | Sub-Sub-Lord | CSL Promise (Star Lord → Self) |")
        lines.append("|---|---|---|---|---|---|---|")
        kp_cusps_struct: List[Dict[str, Any]] = []
        for cusp in chart.placidus_houses:
            kp_res = KPEngine.resolve_kp_sub(cusp.cusp_longitude)
            csl = kp_res.sub_lord
            csl_sl = chart.planets[csl].nakshatra.lord if csl in chart.planets else None
            csl_sl_houses = cls._ordered_kp_houses(kp_matrix.planets_significations.get(csl_sl, {})) if csl_sl else []
            csl_self_houses = cls._ordered_kp_houses(kp_matrix.planets_significations.get(csl, {}))
            promise_str = (
                f"SL({csl_sl.value if csl_sl else '-'}):[{','.join(map(str, csl_sl_houses)) or '-'}]; "
                f"Self:[{','.join(map(str, csl_self_houses)) or '-'}]"
            )
            lines.append(
                f"| House {cusp.house_number:02d} | {cusp.sign.sanskrit_name} | {cusp.dms.formatted} | "
                f"{kp_res.star_lord.value} | **{csl.value}** | {kp_res.sub_sub_lord.value} | {promise_str} |"
            )
            kp_cusps_struct.append({
                "cusp": cusp.house_number,
                "sign": cusp.sign.sanskrit_name,
                "degree": cusp.dms.formatted,
                "star_lord": kp_res.star_lord.value,
                "sub_lord": csl.value,
                "sub_sub_lord": kp_res.sub_sub_lord.value,
                "csl_star_lord": csl_sl.value if csl_sl else None,
                "csl_star_lord_houses": csl_sl_houses,
                "csl_self_houses": csl_self_houses,
            })

        lines.append("\n### KP 4-Fold Planetary Significators (Levels A, B, C, D):")
        lines.append("| Graha | Star Lord | Sub-Lord (CSL) | Level A (In Star of Occupant) | Level B (Occupant) | Level C (In Star of Lord) | Level D (House Lord) |")
        lines.append("|---|---|---|---|---|---|---|")
        kp_planet_sigs_struct: Dict[str, Dict[str, List[int]]] = {}
        for p_enum in _CLASSICAL_9:
            if p_enum not in chart.planets:
                continue
            p = chart.planets[p_enum]
            kp_res = KPEngine.resolve_kp_sub(p.longitude)
            signifs = kp_matrix.planets_significations.get(p_enum, {})
            sig_a = ", ".join(map(str, signifs.get("A", []))) or "-"
            sig_b = ", ".join(map(str, signifs.get("B", []))) or "-"
            sig_c = ", ".join(map(str, signifs.get("C", []))) or "-"
            sig_d = ", ".join(map(str, signifs.get("D", []))) or "-"
            lines.append(
                f"| **{p_enum.value}** | {kp_res.star_lord.value} | **{kp_res.sub_lord.value}** | "
                f"{sig_a} | {sig_b} | {sig_c} | {sig_d} |"
            )
            kp_planet_sigs_struct[p_enum.value] = {
                "A": list(signifs.get("A", [])),
                "B": list(signifs.get("B", [])),
                "C": list(signifs.get("C", [])),
                "D": list(signifs.get("D", [])),
            }

        lines.append("\n### KP House-Centric Significators (Strong A/B vs Support C/D)")
        kp_house_sigs_struct: Dict[str, Dict[str, List[str]]] = {}
        for h in range(1, 13):
            hs = kp_matrix.houses[h]
            strong_list = [p.value for p in hs.level_a] + [p.value for p in hs.level_b if p not in hs.level_a]
            support_list = [p.value for p in hs.level_c if p.value not in strong_list]
            for p in hs.level_d:
                if p.value not in strong_list and p.value not in support_list:
                    support_list.append(p.value)
            lines.append(
                f"- **H{h:02d}**: Strong(A/B): {', '.join(strong_list) or '-'} | "
                f"Support(C/D): {', '.join(support_list) or '-'}"
            )
            kp_house_sigs_struct[f"H{h:02d}"] = {"strong_ab": strong_list, "support_cd": support_list}
        lines.append("")

        # =====================================================================
        # SECTION 9: TARGETED DIVISIONAL HIGHLIGHTS (D2, D3, D7, D12, D60)
        # =====================================================================
        lines.append("## 9. TARGETED DIVISIONAL HIGHLIGHTS (D2, D3, D7, D12, D60)")
        ak_enum = chara_karakas_7.by_role["AK"].planet if "AK" in chara_karakas_7.by_role else PlanetEnum.SUN

        def _fmt_varga_pt(vc: Any, p_e: PlanetEnum, include_dig: bool = False) -> str:
            if p_e not in vc.planets:
                return "-"
            vp = vc.planets[p_e]
            vh = ((vp.sign_id - vc.ascendant.sign_id) % 12) + 1
            dig_s = ""
            if include_dig:
                dig = cls._get_varga_dignity_tag(p_e, vp.sign_id)
                dig_s = f"[{dig}]" if dig != "Neutral" else ""
            return f"{p_e.value}:{vp.sign_name}(H{vh}){dig_s}"

        vc_d2 = VargaChartEngine.generate_varga_chart(chart, VargaType.D2)
        vc_d3 = VargaChartEngine.generate_varga_chart(chart, VargaType.D3)
        vc_d7 = VargaChartEngine.generate_varga_chart(chart, VargaType.D7)
        vc_d12 = VargaChartEngine.generate_varga_chart(chart, VargaType.D12)
        vc_d60 = VargaChartEngine.generate_varga_chart(chart, VargaType.D60)

        sun_hora_count = sum(1 for p_e in _CLASSICAL_7 if p_e in vc_d2.planets and vc_d2.planets[p_e].sign_id == 5)
        moon_hora_count = sum(1 for p_e in _CLASSICAL_7 if p_e in vc_d2.planets and vc_d2.planets[p_e].sign_id == 4)
        l2, l11 = house_lords[2], house_lords[11]
        l3, l4, l5, l9, l1 = house_lords[3], house_lords[4], house_lords[5], house_lords[9], house_lords[1]

        d2_line = (
            f"Lagna {vc_d2.ascendant.sign_name} | Hora Balance(7): Sun {sun_hora_count} / Moon {moon_hora_count} | "
            f"{_fmt_varga_pt(vc_d2, PlanetEnum.JUPITER)}, {_fmt_varga_pt(vc_d2, PlanetEnum.VENUS)}, "
            f"L2 {_fmt_varga_pt(vc_d2, l2)}, L11 {_fmt_varga_pt(vc_d2, l11)}"
        )
        d3_line = (
            f"Lagna {vc_d3.ascendant.sign_name} | LL {_fmt_varga_pt(vc_d3, vc_d3.ascendant.sign_lord)} | "
            f"{_fmt_varga_pt(vc_d3, PlanetEnum.MARS)} | D1-L3 {_fmt_varga_pt(vc_d3, l3)}"
        )
        d7_line = (
            f"Lagna {vc_d7.ascendant.sign_name} | LL {_fmt_varga_pt(vc_d7, vc_d7.ascendant.sign_lord)} | "
            f"{_fmt_varga_pt(vc_d7, PlanetEnum.JUPITER)} | D1-L5 {_fmt_varga_pt(vc_d7, l5)}"
        )
        d12_line = (
            f"Lagna {vc_d12.ascendant.sign_name} | LL {_fmt_varga_pt(vc_d12, vc_d12.ascendant.sign_lord)} | "
            f"{_fmt_varga_pt(vc_d12, PlanetEnum.SUN)}, {_fmt_varga_pt(vc_d12, PlanetEnum.MOON)} | "
            f"D1-L4 {_fmt_varga_pt(vc_d12, l4)}, D1-L9 {_fmt_varga_pt(vc_d12, l9)}"
        )
        d60_line = (
            f"Lagna {vc_d60.ascendant.sign_name} | LL {_fmt_varga_pt(vc_d60, vc_d60.ascendant.sign_lord, True)} | "
            f"D1-LL {_fmt_varga_pt(vc_d60, l1, True)}, AK {_fmt_varga_pt(vc_d60, ak_enum, True)}, "
            f"D1-L9 {_fmt_varga_pt(vc_d60, l9, True)}"
        )
        lines.append(f"- **D2 Hora (Wealth)**: {d2_line}")
        lines.append(f"- **D3 Drekkana (Courage/Siblings)**: {d3_line}")
        lines.append(f"- **D7 Saptamsha (Children/Creativity)**: {d7_line}")
        lines.append(f"- **D12 Dvadashamsha (Parents/Lineage)**: {d12_line}")
        lines.append(f"- **D60 Shashtyamsha (Deep Karma)**: {d60_line}")
        lines.append("")

        markdown_dossier = "\n".join(lines)

        # =====================================================================
        # SYSTEM PROMPT RECOMMENDATION (All Three Eyes)
        # =====================================================================
        system_prompt = (
            "You are an expert, highly authoritative Vedic Astrologer (Jyotishi) trained in Brihat Parashara Hora Shastra "
            "(BPHS), Krishnamurti Paddhati (KP 1–249 Sub-Lords & 4-Fold Significators), and Jaimini Upadesha Sutras.\n"
            "Below is the verified astronomical and astrological ground-truth fact sheet for a client's natal chart.\n"
            "CRITICAL INSTRUCTIONS:\n"
            "1. Adhere STRICTLY to the planetary signs, houses, Placidus Bhava Chalit shifts, nakshatras, dignities, "
            "yogas, Karakas, Arudha Padas, and dasha periods specified in the dossier. "
            "DO NOT hallucinate or alter any planetary coordinates, house lordships, or dates.\n"
            "2. Analyze planetary actions through their Lagna-specific FUNCTIONAL NATURE (Yogakaraka, Maraka, Badhaka), "
            "Parivartana exchanges, dispositor chains, Baladi Avastha, and special condition flags "
            "(Gandanta, Rashi Sandhi, Graha Yuddha, exact Combustion/Cazimi orb).\n"
            "3. Synthesize timing across all three systems: Active Vimshottari MD/AD/PD Activation Strip, "
            "Jaimini Chara Dasha window, pre-resolved KP CSL Promise chains (Star Lord → Self), "
            "and live Gochar transits validated by SAV and Own-BAV bindus.\n"
            "4. Provide grounded, spiritually sound, and psychologically empowering counseling with authentic "
            "classical remedies (Upayas) when afflicted periods are detected."
        )

        # =====================================================================
        # STRUCTURED PAYLOAD (Full Parity + Zero-PII)
        # =====================================================================
        structured_payload: Dict[str, Any] = {
            "baseline": {
                "age": age,
                "gender": gender,
                "operating_cycle": operating_cycle,
                "ayanamsha": chart.ayanamsha_name.value,
                "lagna": asc.sanskrit_name,
                "lagna_degree": asc.dms.formatted,
                "lagna_nakshatra": f"{asc_nak.sanskrit_name} P{asc_nak.pada}",
                "lagna_flags": [f.strip("[]") for f in lagna_flags],
                "d9_lagna": d9_asc_sign_name,
                "d9_lagna_english": ZODIAC_SIGNS[d9_asc_sign_id]["english_name"],
                "d9_lagna_lord": d9_asc.sign_lord.value,
                "d9_7th_sign": d9_7th_sign_name,
                "d9_7th_sign_english": d9_7th_info["english_name"],
                "d9_7th_lord": d9_7th_lord,
                "d10_lagna": d10_asc_sign_name,
                "d10_lagna_english": ZODIAC_SIGNS[d10_asc_sign_id]["english_name"],
                "d10_lagna_lord": d10_asc.sign_lord.value,
                "badhaka_house": functional_report.badhaka_house,
                "badhaka_lord": functional_report.badhaka_lord,
                "yogakarakas": functional_report.yogakaraka_planets,
                "marakas": functional_report.maraka_planets,
                "chandra_lagna": chandra_anchor,
                "elemental_balance_pct": elem_pcts,
                "dosha_balance_pct": dosha_pcts,
                "lagna_kaksha": {
                    "number": lk.active_kaksha_number,
                    "lord": lk.active_kaksha_lord,
                    "range": lk.active_kaksha_range,
                    "bindus": lk.active_kaksha_bindus,
                },
            },
            "planets": structured_planets,
            "planetary_conditions": {
                "strongest_planet": strength_report.strongest_planet,
                "weakest_planet": strength_report.weakest_planet,
                "graha_yuddha": graha_yuddha,
                "gandanta": gandanta_list,
                "sandhi": sandhi_list,
                "combustion": combust_list,
                "parivartanas": parivartanas,
                "dispositors": dispositor_info,
                "house_lord_map": house_lord_map_struct,
            },
            "yogas": [y.model_dump() for y in yogas_report.yogas if y.is_active],
            "houses_matrix": houses_matrix_struct,
            "aspects_and_conjunctions": {
                "graha_drishti": aspects_struct,
                "mutual_aspects": [m.model_dump() for m in aspects_report.mutual_aspects],
                "conjunctions_with_orb": conj_struct,
            },
            "d9_d10_occupants": {
                "d9_lagna_lord": d9_asc.sign_lord.value,
                "d9_houses": {f"H{h}": v for h, v in d9_house_occ.items() if v},
                "d10_lagna_lord": d10_asc.sign_lord.value,
                "d10_houses": {f"H{h}": v for h, v in d10_house_occ.items() if v},
            },
            "dasha_summary": dasha_summary,
            "active_dasha_activation": active_dasha_struct,
            "ashtakavarga_summary": av_sum.model_dump(),
            "shodya_pinda": shodya_struct,
            "gochar_summary": g_sum.model_dump(),
            "gochar_transits": [t.model_dump() for t in gochar_report.transits],
            "jaimini": {
                "chara_karakas_7": karakas_struct,
                "rahu_8_karaka_role": rahu_8k.role_code if rahu_8k else None,
                "arudha_padas": [
                    {"pada": ap.pada_name, "sign": ap.sign_name, "house": ap.final_house, "lord": ap.sign_lord.value}
                    for ap in arudhas.padas
                ],
                "upapada_analysis": {
                    "ul_sign": ul_ap.sign_name,
                    "ul_house": ul_ap.final_house,
                    "ul_lord": ul_ap.sign_lord.value,
                    "second_from_ul_sign": sec_ul_info["sanskrit_name"],
                    "second_from_ul_lord": sec_ul_info["lord"].value,
                    "second_from_ul_occupants": sec_ul_occ,
                    "al_ul_axis": al_ul_dist,
                    "al_ul_type": al_ul_type,
                },
                "rashi_drishti_key": rd_struct,
            },
            "jaimini_chara_dasha": {
                "lagna_sign": chara_dasha.lagna_sign_english,
                "ninth_sign": chara_dasha.ninth_sign_english,
                "is_direct": chara_dasha.is_direct_order,
                "active_mahadasha": chara_dasha.active_mahadasha.sign_english if chara_dasha.active_mahadasha else None,
                "active_mahadasha_lord": chara_dasha.active_mahadasha.sign_lord if chara_dasha.active_mahadasha else None,
                "active_antardasha": chara_dasha.active_antardasha.sign_english if chara_dasha.active_antardasha else None,
                "active_antardasha_lord": chara_dasha.active_antardasha.sign_lord if chara_dasha.active_antardasha else None,
                "upcoming_mahadashas": upcoming_chara_mds,
                "upcoming_antardashas": upcoming_chara_ads,
            },
            "kp": {
                "bhava_chalit_shifts": shifts,
                "cusps": kp_cusps_struct,
                "planetary_significators": kp_planet_sigs_struct,
                "house_significators": kp_house_sigs_struct,
            },
            "divisional_highlights": {
                "D2": d2_line,
                "D3": d3_line,
                "D7": d7_line,
                "D12": d12_line,
                "D60": d60_line,
            },
        }

        return AIDossierReport(
            markdown_dossier=markdown_dossier,
            system_prompt_recommendation=system_prompt,
            structured_payload=structured_payload,
        )
