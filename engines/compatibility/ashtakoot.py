"""Expanded Classical Ashtakoot (36-Point Guna Milan) & South Indian Dashakoota Checks.

Implements canonical Muhurta Chintamani / BPHS matching rules:
- All 8 Kootas (Varna, Vashya with Dhanu/Makara degree splits, bidirectional Tara,
  complete 14x14 Yoni matrix, Graha Maitri with self-lord guard, Gana, Bhakoot, Nadi)
- Classical Dosha Cancellations (Nadi Bhanga, Bhakoot Bhanga, Gana Bhanga)
- Supporting South Indian checks (Rajju with Aroha/Avaroha, Vedha, Mahendra, Stree-Deergha)
- Strict Order-Invariance: Male-Female pairs orient canonically regardless of slot order;
  same-gender / other pairs use symmetric modern evaluation.
"""

from typing import Dict, List, Optional, Set, Tuple

from core.constants import PlanetEnum, ZODIAC_SIGNS
from engines.compatibility.schemas import (
    AshtakootReport,
    D7PartnerVitality,
    D7VitalityCrossCheck,
    KootaEvaluation,
    SouthIndianCheck,
)
from engines.dignity import DEBILITATION_SIGNS, EXALTATION_SIGNS, OWN_SIGNS, DignityEngine
from engines.friendships import FriendshipEngine
from engines.parashari import VargaChartEngine, VargaType
from schemas.models import UnifiedChartData


# --- 1. Varna (Sign-Based Spiritual Temperament) ---
# Water=Brahmin(4), Fire=Kshatriya(3), Earth=Vaishya(2), Air=Shudra(1)
_SIGN_VARNA: Dict[int, Tuple[str, int]] = {
    4: ("Brahmin", 4), 8: ("Brahmin", 4), 12: ("Brahmin", 4),
    1: ("Kshatriya", 3), 5: ("Kshatriya", 3), 9: ("Kshatriya", 3),
    2: ("Vaishya", 2), 6: ("Vaishya", 2), 10: ("Vaishya", 2),
    3: ("Shudra", 1), 7: ("Shudra", 1), 11: ("Shudra", 1),
}


# --- 2. Vashya (5-Category Control / Magnetism Matrix) ---
# Rows = Groom Vashya, Cols = Bride Vashya
_VASHYA_MATRIX: Dict[str, Dict[str, float]] = {
    "Chatushpada": {"Chatushpada": 2.0, "Manava": 1.0, "Jalachara": 1.0, "Vanachara": 0.5, "Keeta": 1.0},
    "Manava":      {"Chatushpada": 1.0, "Manava": 2.0, "Jalachara": 0.5, "Vanachara": 0.0, "Keeta": 1.0},
    "Jalachara":   {"Chatushpada": 1.0, "Manava": 0.5, "Jalachara": 2.0, "Vanachara": 1.0, "Keeta": 1.0},
    "Vanachara":   {"Chatushpada": 0.0, "Manava": 0.0, "Jalachara": 1.0, "Vanachara": 2.0, "Keeta": 0.0},
    "Keeta":       {"Chatushpada": 1.0, "Manava": 1.0, "Jalachara": 1.0, "Vanachara": 0.0, "Keeta": 2.0},
}


# --- 3. Tara (9-Star Cycle Names & Auspiciousness) ---
_TARA_NAMES: Dict[int, Tuple[str, bool]] = {
    1: ("Janma", True),
    2: ("Sampat", True),
    3: ("Vipat", False),
    4: ("Kshema", True),
    5: ("Pratyak", False),
    6: ("Sadhana", True),
    7: ("Naidhana", False),
    8: ("Mitra", True),
    9: ("Ati-Mitra", True),
}


# --- 4. Yoni (27 Nakshatras -> 14 Animal Archetypes & Canonical 14x14 Matrix) ---
_YONI_ANIMALS: Tuple[str, ...] = (
    "Ashwa", "Gaja", "Mesha", "Sarpa", "Shwana", "Marjara", "Mushaka",
    "Gau", "Mahisha", "Vyaghra", "Mriga", "Vanara", "Nakula", "Simha",
)

_NAKSHATRA_YONI: Dict[int, str] = {
    1: "Ashwa",   2: "Gaja",    3: "Mesha",   4: "Sarpa",   5: "Sarpa",
    6: "Shwana",  7: "Marjara", 8: "Mesha",   9: "Marjara", 10: "Mushaka",
    11: "Mushaka", 12: "Gau",   13: "Mahisha", 14: "Vyaghra", 15: "Mahisha",
    16: "Vyaghra", 17: "Mriga", 18: "Mriga",  19: "Shwana",  20: "Vanara",
    21: "Nakula",  22: "Vanara", 23: "Simha", 24: "Ashwa",   25: "Simha",
    26: "Gau",     27: "Gaja",
}

# Canonical symmetric 14x14 Yoni table (indices correspond to _YONI_ANIMALS)
_YONI_RAW_GRID: Tuple[Tuple[int, ...], ...] = (
    # Ash Gaj Mes Sar Shw Mar Mus Gau Mah Vya Mri Van Nak Sim
    (4,  2,  2,  3,  2,  2,  2,  1,  0,  1,  3,  3,  2,  1),  # 0 Ashwa (Horse)
    (2,  4,  3,  3,  2,  2,  2,  2,  3,  1,  2,  3,  2,  0),  # 1 Gaja (Elephant)
    (2,  3,  4,  2,  1,  2,  1,  3,  3,  1,  2,  0,  3,  1),  # 2 Mesha (Sheep)
    (3,  3,  2,  4,  2,  1,  1,  1,  1,  2,  2,  2,  0,  2),  # 3 Sarpa (Serpent)
    (2,  2,  1,  2,  4,  2,  1,  2,  2,  1,  0,  2,  1,  1),  # 4 Shwana (Dog)
    (2,  2,  2,  1,  2,  4,  0,  2,  2,  1,  3,  3,  2,  1),  # 5 Marjara (Cat)
    (2,  2,  1,  1,  1,  0,  4,  2,  2,  2,  2,  2,  1,  2),  # 6 Mushaka (Rat)
    (1,  2,  3,  1,  2,  2,  2,  4,  3,  0,  3,  2,  2,  1),  # 7 Gau (Cow)
    (0,  3,  3,  1,  2,  2,  2,  3,  4,  1,  2,  2,  2,  1),  # 8 Mahisha (Buffalo)
    (1,  1,  1,  2,  1,  1,  2,  0,  1,  4,  1,  1,  2,  1),  # 9 Vyaghra (Tiger)
    (3,  2,  2,  2,  0,  3,  2,  3,  2,  1,  4,  2,  2,  1),  # 10 Mriga (Deer)
    (3,  3,  0,  2,  2,  3,  2,  2,  2,  1,  2,  4,  3,  2),  # 11 Vanara (Monkey)
    (2,  2,  3,  0,  1,  2,  1,  2,  2,  2,  2,  3,  4,  2),  # 12 Nakula (Mongoose)
    (1,  0,  1,  2,  1,  1,  2,  1,  1,  1,  1,  2,  2,  4),  # 13 Simha (Lion)
)
_YONI_IDX: Dict[str, int] = {name: i for i, name in enumerate(_YONI_ANIMALS)}


# --- 6. Gana (Deva / Manushya / Rakshasa) ---
_NAKSHATRA_GANA: Dict[int, str] = {
    1: "Deva", 5: "Deva", 7: "Deva", 8: "Deva", 13: "Deva", 15: "Deva", 17: "Deva", 22: "Deva", 27: "Deva",
    2: "Manushya", 4: "Manushya", 6: "Manushya", 11: "Manushya", 12: "Manushya",
    20: "Manushya", 21: "Manushya", 25: "Manushya", 26: "Manushya",
    3: "Rakshasa", 9: "Rakshasa", 10: "Rakshasa", 14: "Rakshasa", 16: "Rakshasa",
    18: "Rakshasa", 19: "Rakshasa", 23: "Rakshasa", 24: "Rakshasa",
}

# Matrix indexed as [groom_gana][bride_gana] per Muhurta Chintamani
_GANA_MATRIX: Dict[str, Dict[str, float]] = {
    "Deva":     {"Deva": 6.0, "Manushya": 5.0, "Rakshasa": 1.0},
    "Manushya": {"Deva": 6.0, "Manushya": 6.0, "Rakshasa": 0.0},
    "Rakshasa": {"Deva": 0.0, "Manushya": 0.0, "Rakshasa": 6.0},
}


# --- 8. Nadi (Adi=Vata, Madhya=Pitta, Antya=Kapha) ---
_NAKSHATRA_NADI: Dict[int, str] = {
    1: "Adi (Vata)",    6: "Adi (Vata)",    7: "Adi (Vata)",    12: "Adi (Vata)",
    13: "Adi (Vata)",   18: "Adi (Vata)",   19: "Adi (Vata)",   24: "Adi (Vata)",   25: "Adi (Vata)",
    2: "Madhya (Pitta)", 5: "Madhya (Pitta)", 8: "Madhya (Pitta)", 11: "Madhya (Pitta)",
    14: "Madhya (Pitta)", 17: "Madhya (Pitta)", 20: "Madhya (Pitta)", 23: "Madhya (Pitta)", 26: "Madhya (Pitta)",
    3: "Antya (Kapha)", 4: "Antya (Kapha)", 9: "Antya (Kapha)", 10: "Antya (Kapha)",
    15: "Antya (Kapha)", 16: "Antya (Kapha)", 21: "Antya (Kapha)", 22: "Antya (Kapha)", 27: "Antya (Kapha)",
}


# --- South Indian Dashakoota Supporting Tables ---
# Rajju (Body Part, Polarity: Aroha=Ascending, Avaroha=Descending, Shiro=Apex)
_NAKSHATRA_RAJJU: Dict[int, Tuple[str, str]] = {
    1: ("Pada (Feet)", "Aroha"),   9: ("Pada (Feet)", "Avaroha"),
    10: ("Pada (Feet)", "Aroha"),  18: ("Pada (Feet)", "Avaroha"),
    19: ("Pada (Feet)", "Aroha"),  27: ("Pada (Feet)", "Avaroha"),
    2: ("Kati (Waist)", "Aroha"),  8: ("Kati (Waist)", "Avaroha"),
    11: ("Kati (Waist)", "Aroha"), 17: ("Kati (Waist)", "Avaroha"),
    20: ("Kati (Waist)", "Aroha"), 26: ("Kati (Waist)", "Avaroha"),
    3: ("Nabhi (Navel)", "Aroha"), 7: ("Nabhi (Navel)", "Avaroha"),
    12: ("Nabhi (Navel)", "Aroha"), 16: ("Nabhi (Navel)", "Avaroha"),
    21: ("Nabhi (Navel)", "Aroha"), 25: ("Nabhi (Navel)", "Avaroha"),
    4: ("Kantha (Neck)", "Aroha"), 6: ("Kantha (Neck)", "Avaroha"),
    13: ("Kantha (Neck)", "Aroha"), 15: ("Kantha (Neck)", "Avaroha"),
    22: ("Kantha (Neck)", "Aroha"), 24: ("Kantha (Neck)", "Avaroha"),
    5: ("Shiro (Head)", "Apex"),   14: ("Shiro (Head)", "Apex"),   23: ("Shiro (Head)", "Apex"),
}

# Canonical 13 Vedha obstructive Nakshatra pairs (+ Shiro triad)
_VEDHA_PAIRS: Set[Tuple[int, int]] = {
    (1, 18), (2, 17), (3, 16), (4, 15), (6, 22), (7, 21), (8, 20),
    (9, 19), (10, 27), (11, 26), (12, 25), (13, 24),
    (5, 14), (14, 23), (5, 23),
}

_MAHENDRA_DISTANCES: Set[int] = {4, 7, 10, 13, 16, 19, 22, 25}


def _get_vashya_class(sign_id: int, intra_deg: float) -> str:
    """Resolves canonical Vashya category including Dhanu/Makara 15-degree splits."""
    if sign_id in (1, 2):
        return "Chatushpada"
    if sign_id in (3, 6, 7, 11):
        return "Manava"
    if sign_id in (4, 12):
        return "Jalachara"
    if sign_id == 5:
        return "Vanachara"
    if sign_id == 8:
        return "Keeta"
    if sign_id == 9:
        return "Manava" if intra_deg < 15.0 else "Chatushpada"
    if sign_id == 10:
        return "Chatushpada" if intra_deg < 15.0 else "Jalachara"
    return "Manava"


def _compute_graha_maitri_points(lord_a: PlanetEnum, lord_b: PlanetEnum) -> Tuple[float, str]:
    """Computes canonical 5-point Graha Maitri with explicit self-lord guard."""
    if lord_a == lord_b:
        return 5.0, "Same Moon Sign Lord (Adhi-Maitri)"

    rel_ab, _ = FriendshipEngine.get_natural_relationship(lord_a, lord_b)
    rel_ba, _ = FriendshipEngine.get_natural_relationship(lord_b, lord_a)
    pair = {rel_ab, rel_ba}

    if rel_ab == "Friend" and rel_ba == "Friend":
        return 5.0, "Mutual Natural Friends"
    if pair == {"Friend", "Neutral"}:
        return 4.0, "Friend & Neutral"
    if rel_ab == "Neutral" and rel_ba == "Neutral":
        return 3.0, "Mutual Neutrals"
    if pair == {"Friend", "Enemy"}:
        return 1.0, "Friend & Enemy (Mixed)"
    if pair == {"Neutral", "Enemy"}:
        return 0.5, "Neutral & Enemy"
    return 0.0, "Mutual Natural Enemies"


def _are_d9_moon_lords_friendly(chart_a: UnifiedChartData, chart_b: UnifiedChartData) -> bool:
    """Checks whether Navamsha (D9) Moon sign lords are same or mutual friends."""
    d9_a = VargaChartEngine.calculate_point_varga(
        chart_a.planets[PlanetEnum.MOON].longitude,
        VargaType.D9,
        planet=PlanetEnum.MOON,
    )
    d9_b = VargaChartEngine.calculate_point_varga(
        chart_b.planets[PlanetEnum.MOON].longitude,
        VargaType.D9,
        planet=PlanetEnum.MOON,
    )
    pts, _ = _compute_graha_maitri_points(d9_a.sign_lord, d9_b.sign_lord)
    return pts >= 4.0


_NATURAL_BENEFICS_D7: Set[PlanetEnum] = {
    PlanetEnum.JUPITER, PlanetEnum.VENUS, PlanetEnum.MERCURY, PlanetEnum.MOON
}
_NATURAL_MALEFICS_D7: Set[PlanetEnum] = {
    PlanetEnum.SATURN, PlanetEnum.MARS, PlanetEnum.RAHU, PlanetEnum.KETU, PlanetEnum.SUN
}


def _d7_simple_dignity(planet: PlanetEnum, sign_id: int) -> str:
    if sign_id == EXALTATION_SIGNS.get(planet):
        return "Exalted"
    if sign_id == DEBILITATION_SIGNS.get(planet):
        return "Debilitated"
    if sign_id in OWN_SIGNS.get(planet, []):
        return "Own Sign"
    return "Neutral"


def _evaluate_d7_partner_vitality(
    label: str,
    chart: UnifiedChartData,
    sign_mode: str,
) -> D7PartnerVitality:
    """Computes D7 Saptamsha & D1 5th-house progeny/vitality profile for one native."""
    asc_sid = chart.angles.ascendant_sign.id
    fifth_sid = ((asc_sid - 1 + 4) % 12) + 1
    fifth_lord: PlanetEnum = ZODIAC_SIGNS[fifth_sid]["lord"]
    fl_pos = chart.planets[fifth_lord]
    fl_house = ((fl_pos.sign.id - asc_sid) % 12) + 1
    fl_dig = DignityEngine.evaluate_planet_dignity(
        planet=fifth_lord,
        sign_id=fl_pos.sign.id,
        sign_name=ZODIAC_SIGNS[fl_pos.sign.id]["english_name"] if sign_mode == "english" else ZODIAC_SIGNS[fl_pos.sign.id]["sanskrit_name"],
        degree_in_sign=fl_pos.sign.intra_sign_degree,
    )

    d7_chart = VargaChartEngine.generate_varga_chart(chart, VargaType.D7)
    d7_asc_sid = d7_chart.ascendant.sign_id
    d7_fifth_sid = ((d7_asc_sid - 1 + 4) % 12) + 1
    d7_fifth_lord: PlanetEnum = ZODIAC_SIGNS[d7_fifth_sid]["lord"]
    d7_fl_sid = d7_chart.planets[d7_fifth_lord].sign_id
    d7_fl_dig = _d7_simple_dignity(d7_fifth_lord, d7_fl_sid)
    d7_lagna_lord: PlanetEnum = ZODIAC_SIGNS[d7_asc_sid]["lord"]
    d7_ll_dig = _d7_simple_dignity(d7_lagna_lord, d7_chart.planets[d7_lagna_lord].sign_id)

    jup_pos = chart.planets[PlanetEnum.JUPITER]
    jup_house = ((jup_pos.sign.id - asc_sid) % 12) + 1
    jup_dig = _d7_simple_dignity(PlanetEnum.JUPITER, jup_pos.sign.id)

    score = 62.0
    if fl_dig.is_exalted or fl_dig.is_own_sign or fl_dig.is_moolatrikona:
        score += 11.0
    elif fl_dig.is_debilitated:
        score -= 10.0

    if fl_house in (1, 4, 5, 7, 9, 10, 11):
        score += 7.0
    elif fl_house in (6, 8, 12):
        score -= 8.0

    # D1 5th-house occupancy balance
    occ_b = sum(1 for p in _NATURAL_BENEFICS_D7 if chart.planets[p].sign.id == fifth_sid)
    occ_m = sum(1 for p in _NATURAL_MALEFICS_D7 if chart.planets[p].sign.id == fifth_sid)
    score += occ_b * 4.5 - occ_m * 3.5

    # D7 5th-lord and Lagna-lord dignity
    if d7_fl_dig in ("Exalted", "Own Sign"):
        score += 8.5
    elif d7_fl_dig == "Debilitated":
        score -= 8.0
    if d7_ll_dig in ("Exalted", "Own Sign"):
        score += 5.0
    elif d7_ll_dig == "Debilitated":
        score -= 4.0

    # Jupiter (Putrakaraka) status
    if jup_dig in ("Exalted", "Own Sign"):
        score += 7.5
    elif jup_dig == "Debilitated":
        score -= 6.5
    if jup_house in (1, 5, 9, 4, 7, 10, 11):
        score += 3.5

    score = round(max(25.0, min(96.0, score)), 1)

    s_name = (lambda sid: ZODIAC_SIGNS[sid]["english_name"] if sign_mode == "english" else ZODIAC_SIGNS[sid]["sanskrit_name"])
    return D7PartnerVitality(
        partner_label=label,
        fifth_sign=s_name(fifth_sid),
        fifth_lord=fifth_lord.value,
        fifth_lord_house=fl_house,
        fifth_lord_dignity=fl_dig.dignity_label,
        d7_lagna_sign=s_name(d7_asc_sid),
        d7_fifth_lord=d7_fifth_lord.value,
        d7_fifth_lord_dignity=d7_fl_dig,
        jupiter_status=f"H{jup_house} ({jup_dig})",
        vitality_score=score,
    )


class AshtakootEngine:
    """Computes full 36-point Ashtakoot with classical Bhanga cancellations and South Indian checks."""

    @classmethod
    def evaluate(
        cls,
        chart_a: UnifiedChartData,
        chart_b: UnifiedChartData,
        sign_mode: str = "sanskrit",
        label_a: str = "Partner A",
        label_b: str = "Partner B",
    ) -> AshtakootReport:
        moon_a = chart_a.planets[PlanetEnum.MOON]
        moon_b = chart_b.planets[PlanetEnum.MOON]

        gender_a = (chart_a.input_data.gender or "other").lower()
        gender_b = (chart_b.input_data.gender or "other").lower()

        # Order-invariant gender orientation
        is_canonical_mf = (
            (gender_a == "male" and gender_b == "female")
            or (gender_a == "female" and gender_b == "male")
        )
        if is_canonical_mf:
            groom_moon = moon_a if gender_a == "male" else moon_b
            bride_moon = moon_b if gender_a == "male" else moon_a
            eval_mode = "Canonical Groom/Bride Orientation (Order-Invariant)"
        else:
            groom_moon = moon_a
            bride_moon = moon_b
            eval_mode = "Symmetric Modern Evaluation (Order-Invariant)"

        sign_name_a = moon_a.sign.english_name if sign_mode == "english" else moon_a.sign.sanskrit_name
        sign_name_b = moon_b.sign.english_name if sign_mode == "english" else moon_b.sign.sanskrit_name

        # Shared foundational metrics needed for cancellations
        gm_pts, gm_label = _compute_graha_maitri_points(moon_a.sign.lord, moon_b.sign.lord)
        d9_friendly = _are_d9_moon_lords_friendly(chart_a, chart_b)

        kootas: List[KootaEvaluation] = []
        active_doshas: List[str] = []
        cancelled_doshas: List[str] = []

        # ------------------------------------------------------------------
        # 1. VARNA (Max 1.0)
        # ------------------------------------------------------------------
        varna_a_name, varna_a_rank = _SIGN_VARNA[moon_a.sign.id]
        varna_b_name, varna_b_rank = _SIGN_VARNA[moon_b.sign.id]
        if is_canonical_mf:
            g_rank = _SIGN_VARNA[groom_moon.sign.id][1]
            b_rank = _SIGN_VARNA[bride_moon.sign.id][1]
            varna_raw = 1.0 if g_rank >= b_rank else 0.0
            varna_note = (
                "Harmonious spiritual/ego temperament alignment."
                if varna_raw == 1.0
                else "Different innate temperamental orientations; benefits from mutual respect for distinct work/life rhythms."
            )
        else:
            varna_raw = 1.0 if abs(varna_a_rank - varna_b_rank) <= 1 else 0.5
            varna_note = "Symmetric modern Varna assessment measuring ego and work-ethic alignment."

        kootas.append(KootaEvaluation(
            id="varna",
            name="Varna",
            sanskrit_name="वर्ण",
            domain="Ego & Temperament",
            max_points=1.0,
            raw_points=varna_raw,
            effective_points=varna_raw,
            partner_a_trait=f"{varna_a_name} ({sign_name_a})",
            partner_b_trait=f"{varna_b_name} ({sign_name_b})",
            status="Excellent" if varna_raw >= 1.0 else "Moderate",
            interpretation=varna_note,
        ))

        # ------------------------------------------------------------------
        # 2. VASHYA (Max 2.0)
        # ------------------------------------------------------------------
        vashya_a = _get_vashya_class(moon_a.sign.id, moon_a.sign.intra_sign_degree)
        vashya_b = _get_vashya_class(moon_b.sign.id, moon_b.sign.intra_sign_degree)
        if is_canonical_mf:
            gv = _get_vashya_class(groom_moon.sign.id, groom_moon.sign.intra_sign_degree)
            bv = _get_vashya_class(bride_moon.sign.id, bride_moon.sign.intra_sign_degree)
            vashya_raw = _VASHYA_MATRIX[gv][bv]
        else:
            vashya_raw = max(_VASHYA_MATRIX[vashya_a][vashya_b], _VASHYA_MATRIX[vashya_b][vashya_a])

        kootas.append(KootaEvaluation(
            id="vashya",
            name="Vashya",
            sanskrit_name="वश्य",
            domain="Mutual Influence & Magnetism",
            max_points=2.0,
            raw_points=vashya_raw,
            effective_points=vashya_raw,
            partner_a_trait=vashya_a,
            partner_b_trait=vashya_b,
            status="Excellent" if vashya_raw >= 2.0 else ("Good" if vashya_raw >= 1.0 else "Low"),
            interpretation=(
                "Strong natural magnetism and effortless responsiveness between partners."
                if vashya_raw >= 1.5
                else ("Balanced mutual influence with occasional push-pull dynamics." if vashya_raw >= 1.0 else "Distinct emotional wills; requires conscious compromise rather than power struggles.")
            ),
        ))

        # ------------------------------------------------------------------
        # 3. TARA / DINA (Max 3.0) — Strictly Bidirectional
        # ------------------------------------------------------------------
        nak_a = moon_a.nakshatra.id
        nak_b = moon_b.nakshatra.id
        tara_ab_idx = (((nak_b - nak_a) % 27) % 9) + 1
        tara_ba_idx = (((nak_a - nak_b) % 27) % 9) + 1
        tara_ab_name, tara_ab_good = _TARA_NAMES[tara_ab_idx]
        tara_ba_name, tara_ba_good = _TARA_NAMES[tara_ba_idx]

        if tara_ab_good and tara_ba_good:
            tara_raw = 3.0
            tara_status = "Excellent"
            tara_desc = f"Both directional Taras ({tara_ab_name} & {tara_ba_name}) are auspicious, supporting mutual well-being and smooth fortune."
        elif tara_ab_good or tara_ba_good:
            tara_raw = 1.5
            tara_status = "Moderate"
            tara_desc = f"Asymmetric Tara flow ({tara_ab_name} vs {tara_ba_name}); one partner naturally buffers stress while the other brings growth lessons."
        else:
            tara_raw = 0.0
            tara_status = "Low"
            tara_desc = f"Both directions fall in challenging Taras ({tara_ab_name} & {tara_ba_name}); benefits from patience during turbulent transits."

        kootas.append(KootaEvaluation(
            id="tara",
            name="Tara (Dina)",
            sanskrit_name="तारा",
            domain="Well-Being & Destiny Flow",
            max_points=3.0,
            raw_points=tara_raw,
            effective_points=tara_raw,
            partner_a_trait=f"{moon_a.nakshatra.sanskrit_name} → {tara_ab_name}",
            partner_b_trait=f"{moon_b.nakshatra.sanskrit_name} → {tara_ba_name}",
            status=tara_status,
            interpretation=tara_desc,
        ))

        # ------------------------------------------------------------------
        # 4. YONI (Max 4.0) — Strictly Symmetric 14x14 Matrix
        # ------------------------------------------------------------------
        yoni_a = _NAKSHATRA_YONI[nak_a]
        yoni_b = _NAKSHATRA_YONI[nak_b]
        yoni_raw = float(_YONI_RAW_GRID[_YONI_IDX[yoni_a]][_YONI_IDX[yoni_b]])
        yoni_is_enemy = yoni_raw == 0.0
        kootas.append(KootaEvaluation(
            id="yoni",
            name="Yoni",
            sanskrit_name="योनि",
            domain="Intimacy & Instinctive Chemistry",
            max_points=4.0,
            raw_points=yoni_raw,
            effective_points=yoni_raw,
            partner_a_trait=yoni_a,
            partner_b_trait=yoni_b,
            is_dosha=yoni_is_enemy,
            status="Excellent" if yoni_raw >= 3.0 else ("Good" if yoni_raw >= 2.0 else ("Dosha" if yoni_is_enemy else "Low")),
            interpretation=(
                "High instinctive affinity and natural physical/sensual attunement."
                if yoni_raw >= 3.0
                else ("Workable physical and temperamental chemistry." if yoni_raw >= 2.0 else (
                    "Vairi Yoni (contrasting instinctive rhythms); evaluate Venus-Mars synastry and A7 Darapada for fuller intimacy context."
                    if yoni_is_enemy
                    else "Different instinctive pacing; clear communication around affection helps bridge the gap."
                ))
            ),
        ))
        if yoni_is_enemy:
            active_doshas.append("Vairi Yoni (Contrasting Instinctive Rhythm)")

        # ------------------------------------------------------------------
        # 5. GRAHA MAITRI (Max 5.0) — With Self-Lord Guard
        # ------------------------------------------------------------------
        kootas.append(KootaEvaluation(
            id="graha_maitri",
            name="Graha Maitri",
            sanskrit_name="ग्रह मैत्री",
            domain="Mental Friendship & Psychological Rapport",
            max_points=5.0,
            raw_points=gm_pts,
            effective_points=gm_pts,
            partner_a_trait=f"{moon_a.sign.lord.value} ({sign_name_a})",
            partner_b_trait=f"{moon_b.sign.lord.value} ({sign_name_b})",
            status="Excellent" if gm_pts >= 4.0 else ("Good" if gm_pts >= 3.0 else "Low"),
            interpretation=(
                f"{gm_label}: Natural mental wavelength, shared humor, and strong psychological friendship."
                if gm_pts >= 4.0
                else (f"{gm_label}: Functional mental understanding with distinct perspectives." if gm_pts >= 3.0 else f"{gm_label}: Moon lords hold differing priorities; Lagna-Lord Maitri and Mercury aspects become key bridges.")
            ),
        ))

        # ------------------------------------------------------------------
        # 6. GANA (Max 6.0) + Classical Gana Dosha Bhanga
        # ------------------------------------------------------------------
        gana_a = _NAKSHATRA_GANA[nak_a]
        gana_b = _NAKSHATRA_GANA[nak_b]
        if is_canonical_mf:
            gg = _NAKSHATRA_GANA[groom_moon.nakshatra.id]
            bg = _NAKSHATRA_GANA[bride_moon.nakshatra.id]
            gana_raw = _GANA_MATRIX[gg][bg]
        else:
            gana_raw = max(_GANA_MATRIX[gana_a][gana_b], _GANA_MATRIX[gana_b][gana_a])

        gana_is_dosha = gana_raw <= 1.0
        gana_cancelled = False
        gana_cancel_rule: Optional[str] = None
        gana_eff = gana_raw

        if gana_is_dosha:
            if gm_pts >= 4.0:
                gana_cancelled = True
                gana_cancel_rule = "Cancelled via Graha Maitri (Moon sign lords are natural friends / same lord)"
                gana_eff = 4.0
                cancelled_doshas.append("Gana Dosha (Cancelled by Graha Maitri)")
            elif d9_friendly:
                gana_cancelled = True
                gana_cancel_rule = "Mitigated via Navamsha (D9 Moon sign lords are friendly)"
                gana_eff = 3.5
                cancelled_doshas.append("Gana Dosha (Mitigated by D9 Moon Friendship)")
            else:
                active_doshas.append(f"Gana Dosha ({gana_a}–{gana_b} Temperament Clash)")

        kootas.append(KootaEvaluation(
            id="gana",
            name="Gana",
            sanskrit_name="गण",
            domain="Behavioral Nature & Conflict Style",
            max_points=6.0,
            raw_points=gana_raw,
            effective_points=gana_eff,
            partner_a_trait=gana_a,
            partner_b_trait=gana_b,
            is_dosha=gana_is_dosha,
            is_cancelled=gana_cancelled,
            cancellation_rule=gana_cancel_rule,
            status=(
                "Excellent" if gana_raw >= 5.0
                else ("Cancelled Dosha" if gana_cancelled else "Dosha")
            ),
            interpretation=(
                f"Harmonious {gana_a}–{gana_b} core temperament and lifestyle cadence."
                if not gana_is_dosha
                else (
                    f"Raw {gana_a}–{gana_b} Gana friction is classically offset: {gana_cancel_rule}."
                    if gana_cancelled
                    else f"{gana_a}–{gana_b} pairing indicates sharply different reactions under stress; deliberate conflict rules are essential."
                )
            ),
        ))

        # ------------------------------------------------------------------
        # 7. BHAKOOT (Max 7.0) + Classical Bhakoot Dosha Bhanga
        # ------------------------------------------------------------------
        axis_dist = ((moon_b.sign.id - moon_a.sign.id) % 12) + 1
        axis_pair_map = {
            1: "1/1 (Same Rashi)",
            2: "2/12 (Dwidwadasha)",
            3: "3/11 (Tritiya-Ekadasha)",
            4: "4/10 (Chaturtha-Dashama)",
            5: "5/9 (Navapanchama)",
            6: "6/8 (Shadashtaka)",
            7: "1/7 (Sama-Saptaka)",
            8: "6/8 (Shadashtaka)",
            9: "5/9 (Navapanchama)",
            10: "4/10 (Chaturtha-Dashama)",
            11: "3/11 (Tritiya-Ekadasha)",
            12: "2/12 (Dwidwadasha)",
        }
        bhakoot_axis_label = axis_pair_map[axis_dist]
        bhakoot_is_dosha = axis_dist in (2, 12, 5, 9, 6, 8)
        bhakoot_raw = 0.0 if bhakoot_is_dosha else 7.0
        bhakoot_eff = bhakoot_raw
        bhakoot_cancelled = False
        bhakoot_cancel_rule: Optional[str] = None

        if bhakoot_is_dosha:
            if moon_a.sign.lord == moon_b.sign.lord:
                bhakoot_cancelled = True
                bhakoot_cancel_rule = (
                    f"Cancelled: Both Moon signs are ruled by {moon_a.sign.lord.value} (Ekadhipati Bhanga)"
                )
                bhakoot_eff = 7.0
                cancelled_doshas.append(f"Bhakoot {bhakoot_axis_label} (Cancelled — Same Moon Lord)")
            elif gm_pts >= 4.0:
                bhakoot_cancelled = True
                bhakoot_cancel_rule = (
                    f"Cancelled: Moon lords ({moon_a.sign.lord.value} & {moon_b.sign.lord.value}) hold strong Graha Maitri ({gm_pts:.1f}/5)"
                )
                bhakoot_eff = 7.0
                cancelled_doshas.append(f"Bhakoot {bhakoot_axis_label} (Cancelled — Graha Maitri)")
            elif d9_friendly:
                bhakoot_cancelled = True
                bhakoot_cancel_rule = "Partially mitigated via friendly Navamsha (D9) Moon lords"
                bhakoot_eff = 4.5
                cancelled_doshas.append(f"Bhakoot {bhakoot_axis_label} (Mitigated via D9 Moon)")
            else:
                active_doshas.append(f"Bhakoot Dosha ({bhakoot_axis_label})")

        kootas.append(KootaEvaluation(
            id="bhakoot",
            name="Bhakoot (Rashi)",
            sanskrit_name="भकूट",
            domain="Emotional Prosperity & Family Flow",
            max_points=7.0,
            raw_points=bhakoot_raw,
            effective_points=bhakoot_eff,
            partner_a_trait=sign_name_a,
            partner_b_trait=f"{sign_name_b} ({bhakoot_axis_label})",
            is_dosha=bhakoot_is_dosha,
            is_cancelled=bhakoot_cancelled,
            cancellation_rule=bhakoot_cancel_rule,
            status=(
                "Excellent" if not bhakoot_is_dosha
                else ("Cancelled Dosha" if bhakoot_cancelled else "Dosha")
            ),
            interpretation=(
                f"Auspicious {bhakoot_axis_label} lunar axis supporting domestic ease, shared prosperity, and emotional rhythm."
                if not bhakoot_is_dosha
                else (
                    f"{bhakoot_axis_label} Bhakoot Dosha is classically neutralized: {bhakoot_cancel_rule}."
                    if bhakoot_cancelled
                    else f"Active {bhakoot_axis_label} lunar axis; emotional priorities and financial rhythms require deliberate alignment."
                )
            ),
        ))

        # ------------------------------------------------------------------
        # 8. NADI (Max 8.0) + Classical Muhurta Chintamani Nadi Bhanga
        # ------------------------------------------------------------------
        nadi_a = _NAKSHATRA_NADI[nak_a]
        nadi_b = _NAKSHATRA_NADI[nak_b]
        nadi_is_dosha = nadi_a == nadi_b
        nadi_raw = 0.0 if nadi_is_dosha else 8.0
        nadi_eff = nadi_raw
        nadi_cancelled = False
        nadi_cancel_rule: Optional[str] = None

        if nadi_is_dosha:
            if moon_a.sign.id == moon_b.sign.id and nak_a != nak_b:
                nadi_cancelled = True
                nadi_cancel_rule = "Cancelled (Muhurta Chintamani): Same Moon Rashi but different Nakshatras"
                nadi_eff = 8.0
                cancelled_doshas.append("Nadi Dosha (Cancelled — Same Rashi, Different Nakshatra)")
            elif nak_a == nak_b and moon_a.sign.id != moon_b.sign.id:
                nadi_cancelled = True
                nadi_cancel_rule = "Cancelled (Muhurta Chintamani): Same Nakshatra spanning different Moon Rashis"
                nadi_eff = 8.0
                cancelled_doshas.append("Nadi Dosha (Cancelled — Same Nakshatra, Different Rashi)")
            elif nak_a == nak_b and moon_a.nakshatra.pada != moon_b.nakshatra.pada:
                pada_pair = {moon_a.nakshatra.pada, moon_b.nakshatra.pada}
                if pada_pair in ({1, 4}, {2, 3}):
                    nadi_cancelled = True
                    nadi_cancel_rule = (
                        f"Partial Mitigation: Same Nakshatra with different Padas (P{moon_a.nakshatra.pada}/P{moon_b.nakshatra.pada} Padavedha nuance noted)"
                    )
                    nadi_eff = 5.0
                    cancelled_doshas.append("Nadi Dosha (Partially Mitigated — Different Pada)")
                else:
                    nadi_cancelled = True
                    nadi_cancel_rule = (
                        f"Cancelled (Muhurta Chintamani): Same Nakshatra in distinct non-conflicting Padas (P{moon_a.nakshatra.pada} & P{moon_b.nakshatra.pada})"
                    )
                    nadi_eff = 7.0
                    cancelled_doshas.append("Nadi Dosha (Cancelled — Different Pada)")
            else:
                active_doshas.append(f"Nadi Dosha (Shared {nadi_a})")

        kootas.append(KootaEvaluation(
            id="nadi",
            name="Nadi",
            sanskrit_name="नाड़ी",
            domain="Constitutional Polarity & Vitality",
            max_points=8.0,
            raw_points=nadi_raw,
            effective_points=nadi_eff,
            partner_a_trait=f"{nadi_a} (P{moon_a.nakshatra.pada})",
            partner_b_trait=f"{nadi_b} (P{moon_b.nakshatra.pada})",
            is_dosha=nadi_is_dosha,
            is_cancelled=nadi_cancelled,
            cancellation_rule=nadi_cancel_rule,
            status=(
                "Excellent" if not nadi_is_dosha
                else ("Cancelled Dosha" if nadi_cancelled else "Dosha")
            ),
            interpretation=(
                f"Complementary constitutional polarities ({nadi_a} & {nadi_b}), supporting strong biological vitality and balanced energy."
                if not nadi_is_dosha
                else (
                    f"Shared {nadi_a} Nadi is classically offset: {nadi_cancel_rule}."
                    if nadi_cancelled
                    else f"Shared {nadi_a} without classical cancellation; check Cross-Ashtakavarga, Prakriti balance, and Jupiter/D9 strength for deeper constitutional context."
                )
            ),
        ))

        # ------------------------------------------------------------------
        # Supporting South Indian Dashakoota Checks
        # ------------------------------------------------------------------
        south_checks: List[SouthIndianCheck] = []

        # 1. Rajju
        rajju_a_part, rajju_a_pol = _NAKSHATRA_RAJJU[nak_a]
        rajju_b_part, rajju_b_pol = _NAKSHATRA_RAJJU[nak_b]
        same_rajju = rajju_a_part == rajju_b_part
        if not same_rajju:
            south_checks.append(SouthIndianCheck(
                id="rajju",
                name="Rajju Koota",
                passed=True,
                severity="Auspicious",
                partner_a_value=f"{rajju_a_part} ({rajju_a_pol})",
                partner_b_value=f"{rajju_b_part} ({rajju_b_pol})",
                detail="Different Rajju groups — auspicious for marital longevity and stability.",
            ))
        else:
            opposite_pol = rajju_a_pol != rajju_b_pol and "Apex" not in (rajju_a_pol, rajju_b_pol)
            south_checks.append(SouthIndianCheck(
                id="rajju",
                name="Rajju Koota",
                passed=opposite_pol,
                severity="Neutral" if opposite_pol else "Caution",
                partner_a_value=f"{rajju_a_part} ({rajju_a_pol})",
                partner_b_value=f"{rajju_b_part} ({rajju_b_pol})",
                detail=(
                    f"Same {rajju_a_part} Rajju but opposite Aroha/Avaroha direction (significantly reduced concern)."
                    if opposite_pol
                    else f"Same {rajju_a_part} Rajju ({rajju_a_pol}); verify D9 Navamsha, Upapada Lagna, and 8th-house longevity anchors."
                ),
            ))

        # 2. Vedha
        pair_key = (min(nak_a, nak_b), max(nak_a, nak_b))
        has_vedha = pair_key in _VEDHA_PAIRS
        south_checks.append(SouthIndianCheck(
            id="vedha",
            name="Vedha Koota",
            passed=not has_vedha,
            severity="Caution" if has_vedha else "Auspicious",
            partner_a_value=moon_a.nakshatra.sanskrit_name,
            partner_b_value=moon_b.nakshatra.sanskrit_name,
            detail=(
                "Classical Nakshatra Vedha (obstructive pairing) detected; check benefic Jupiter/D9 protection."
                if has_vedha
                else "No Nakshatra Vedha obstruction detected between lunar stars."
            ),
        ))

        # 3. Mahendra
        if is_canonical_mf:
            dist_b_to_g = ((groom_moon.nakshatra.id - bride_moon.nakshatra.id) % 27) + 1
            mahendra_pass = dist_b_to_g in _MAHENDRA_DISTANCES
            mahendra_val_a = f"Offset {dist_b_to_g}"
            mahendra_val_b = "Target: 4,7,10,13,16,19,22,25"
        else:
            d_ab = ((nak_b - nak_a) % 27) + 1
            d_ba = ((nak_a - nak_b) % 27) + 1
            mahendra_pass = (d_ab in _MAHENDRA_DISTANCES) or (d_ba in _MAHENDRA_DISTANCES)
            mahendra_val_a = f"A→B: {d_ab}"
            mahendra_val_b = f"B→A: {d_ba}"

        south_checks.append(SouthIndianCheck(
            id="mahendra",
            name="Mahendra",
            passed=mahendra_pass,
            severity="Auspicious" if mahendra_pass else "Neutral",
            partner_a_value=mahendra_val_a,
            partner_b_value=mahendra_val_b,
            detail=(
                "Mahendra Porutham present — classically supports lasting attachment and family prosperity."
                if mahendra_pass
                else "Mahendra absent (optional bonus indicator; not a dosha)."
            ),
        ))

        # 4. Stree-Deergha
        if is_canonical_mf:
            sd_dist = ((groom_moon.nakshatra.id - bride_moon.nakshatra.id) % 27) + 1
            sd_pass = sd_dist > 13
            sd_a = f"Bride→Groom: {sd_dist} stars"
            sd_b = "Target: > 13"
        else:
            d_ab = ((nak_b - nak_a) % 27) + 1
            d_ba = ((nak_a - nak_b) % 27) + 1
            sd_dist = max(d_ab, d_ba)
            sd_pass = sd_dist > 13
            sd_a = f"Max span: {sd_dist} stars"
            sd_b = "Symmetric > 13"

        south_checks.append(SouthIndianCheck(
            id="stree_deergha",
            name="Stree-Deergha",
            passed=sd_pass,
            severity="Auspicious" if sd_pass else "Neutral",
            partner_a_value=sd_a,
            partner_b_value=sd_b,
            detail=(
                "Favorable lunar arc supporting sustained domestic well-being."
                if sd_pass
                else "Shorter lunar arc (supporting indicator; weigh alongside Bhakoot and D9)."
            ),
        ))

        raw_total = round(sum(k.raw_points for k in kootas), 2)
        eff_total = round(sum(k.effective_points for k in kootas), 2)
        raw_pct = round((raw_total / 36.0) * 100.0, 1)
        eff_pct = round((eff_total / 36.0) * 100.0, 1)

        if eff_total >= 26.0:
            v_str = f"Strong Ashtakoot foundation ({eff_total:.1f}/36 effective; {raw_total:.1f}/36 raw)."
        elif eff_total >= 18.0:
            v_str = f"Solid workable Ashtakoot score ({eff_total:.1f}/36 effective; {raw_total:.1f}/36 raw) — deeper D9, UL, and KP layers refine the full picture."
        else:
            v_str = f"Challenging Moon-Nakshatra Ashtakoot ({eff_total:.1f}/36 effective; {raw_total:.1f}/36 raw) — closely inspect D9 Navamsha, Lagna Maitri, and Upapada Lagna for overriding harmony."

        if cancelled_doshas:
            v_str += f" Classical cancellations applied: {', '.join(cancelled_doshas)}."

        # D7 Saptamsha & 5th-House Vitality Cross-Check (contextualizes Nadi Koota)
        d7_a = _evaluate_d7_partner_vitality(label_a, chart_a, sign_mode)
        d7_b = _evaluate_d7_partner_vitality(label_b, chart_b, sign_mode)
        d7_combined = round((d7_a.vitality_score + d7_b.vitality_score) / 2.0, 1)
        if d7_combined >= 74.0:
            d7_status = "Strong Vitality"
        elif d7_combined >= 56.0:
            d7_status = "Supportive"
        else:
            d7_status = "Needs Care"

        if nadi_is_dosha and not nadi_cancelled:
            if d7_combined >= 70.0:
                nadi_ctx = (
                    f"Although raw Nadi Dosha is active ({nadi_a}), strong D7 Saptamsha & 5th-house vitality "
                    f"({d7_combined:.0f}% — {d7_status}) significantly offsets classical progeny and health concerns."
                )
            elif d7_combined >= 56.0:
                nadi_ctx = (
                    f"Active Nadi Dosha ({nadi_a}) is paired with supportive D7/5th-house vitality ({d7_combined:.0f}%); "
                    "weigh alongside Jupiter protection, Cross-Ashtakavarga, and modern health planning."
                )
            else:
                nadi_ctx = (
                    f"Active Nadi Dosha ({nadi_a}) coincides with lower D7/5th-house vitality ({d7_combined:.0f}%) — "
                    "conscious health habits and proactive medical/family planning are sensible."
                )
        elif nadi_is_dosha and nadi_cancelled:
            nadi_ctx = (
                f"Nadi Dosha carries classical Bhanga cancellation, reinforced by {d7_status.lower()} "
                f"D7 Saptamsha & 5th-house vitality ({d7_combined:.0f}%)."
            )
        else:
            nadi_ctx = (
                f"Complementary Nadi (8/8) aligns cleanly with {d7_status} across D7 Saptamsha & 5th house "
                f"({d7_combined:.0f}%)."
            )

        d7_vitality = D7VitalityCrossCheck(
            partner_a=d7_a,
            partner_b=d7_b,
            combined_score=d7_combined,
            status=d7_status,  # type: ignore[arg-type]
            nadi_context_note=nadi_ctx,
        )

        bhakoot_note = (
            "Note on 5/9 (Navapanchama) Bhakoot: Follows strict North Indian Muhurta Chintamani scoring "
            "(Raw 0, automatically restored to 7.0 when Moon sign lords share Graha Maitri ≥ 4 or identical lordship), "
            "whereas several South Indian traditions score 5/9 directly as 7."
        )

        return AshtakootReport(
            raw_total=raw_total,
            effective_total=eff_total,
            max_total=36.0,
            raw_percentage=raw_pct,
            effective_percentage=eff_pct,
            evaluation_mode=eval_mode,
            kootas=kootas,
            south_indian_checks=south_checks,
            active_doshas=active_doshas,
            cancelled_doshas=cancelled_doshas,
            verdict_summary=v_str,
            bhakoot_convention_note=bhakoot_note,
            d7_vitality=d7_vitality,
        )
