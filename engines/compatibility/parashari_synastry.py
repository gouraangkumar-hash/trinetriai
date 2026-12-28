"""Layer 2 (Eye 1): Parashari D1/D9 Cross-Lock, Aspects, Cross-Ashtakavarga & Prakriti.

Computes:
- Lagna-to-Lagna axis & bidirectional Lagna-Lord Pancha-Dha Maitri
- D1-to-D9 Navamsha Cross-Lock & D9-to-D9 Lagna alignment
- Tight-orb planetary & nodal synastry contacts across 6 relationship domains
- Cross-Chart Ashtakavarga (SAV & BAV nourishment when Partner X's anchors fall in Partner Y's signs)
- Elemental & Ayurvedic Prakriti (Vata/Pitta/Kapha) temperament pairing
- Precomputed interactive hover overlay metadata for Dual Chart UI
"""

from typing import Dict, List, Optional, Tuple

from core.astro_utils import angular_distance, normalize_degrees
from core.constants import PlanetEnum, ZODIAC_SIGNS
from engines.ashtakavarga import AshtakavargaFullReport
from engines.compatibility.schemas import (
    CrossAshtakavargaEntry,
    CrossAshtakavargaSummary,
    CrossAspectItem,
    D1HouseOverlayItem,
    D9CrossOverlayItem,
    D9PlanetLinkItem,
    InteractivePlanetOverlay,
    ParashariSynastryReport,
    PrakritiComparison,
)
from engines.friendships import FriendshipEngine
from engines.functional import FunctionalNatureEnum, FunctionalReport
from engines.parashari import VargaChart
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

_PLANET_GLYPHS: Dict[str, str] = {
    "Ascendant": "✧",
    "Sun": "☉",
    "Moon": "☽",
    "Mars": "♂",
    "Mercury": "☿",
    "Jupiter": "♃",
    "Venus": "♀",
    "Saturn": "♄",
    "Rahu": "☊",
    "Ketu": "☋",
}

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
    PlanetEnum.JUPITER: {"kapha": 0.8, "vata": 0.2, "pitta": 0.0},
    PlanetEnum.VENUS: {"kapha": 0.7, "vata": 0.3, "pitta": 0.0},
    PlanetEnum.SATURN: {"vata": 1.0, "pitta": 0.0, "kapha": 0.0},
    PlanetEnum.RAHU: {"vata": 1.0, "pitta": 0.0, "kapha": 0.0},
    PlanetEnum.KETU: {"pitta": 1.0, "vata": 0.0, "kapha": 0.0},
}

_AXIS_LABELS: Dict[int, Tuple[str, str, float]] = {
    1: ("1/1 (Same Sign)", "Harmonious", 86.0),
    7: ("1/7 (Direct Polarity)", "Harmonious", 92.0),
    5: ("5/9 (Trine Resonance)", "Harmonious", 90.0),
    9: ("5/9 (Trine Resonance)", "Harmonious", 90.0),
    3: ("3/11 (Friendship & Growth)", "Harmonious", 82.0),
    11: ("3/11 (Friendship & Growth)", "Harmonious", 82.0),
    4: ("4/10 (Kendra Action Axis)", "Balanced", 72.0),
    10: ("4/10 (Kendra Action Axis)", "Balanced", 72.0),
    2: ("2/12 (Adjustment Axis)", "Challenging", 48.0),
    12: ("2/12 (Adjustment Axis)", "Challenging", 48.0),
    6: ("6/8 (Shadashtaka Friction)", "Challenging", 40.0),
    8: ("6/8 (Shadashtaka Friction)", "Challenging", 40.0),
}


def _house_offset(from_sign: int, to_sign: int) -> int:
    return ((to_sign - from_sign) % 12) + 1


def _sign_label(sign_id: int, sign_mode: str) -> str:
    return ZODIAC_SIGNS[sign_id]["english_name"] if sign_mode == "english" else ZODIAC_SIGNS[sign_id]["sanskrit_name"]


def _compute_elements_and_doshas(chart: UnifiedChartData) -> Tuple[Dict[str, int], Dict[str, int]]:
    elem_w: Dict[str, float] = {"Fire": 0.0, "Earth": 0.0, "Air": 0.0, "Water": 0.0}
    dosha_w: Dict[str, float] = {"vata": 0.0, "pitta": 0.0, "kapha": 0.0}
    tot = 0.0

    asc_sid = chart.angles.ascendant_sign.id
    elem_w[ZODIAC_SIGNS[asc_sid]["element"]] += 2.5
    for k in dosha_w:
        dosha_w[k] += 2.5 * _SIGN_DOSHA_MAP[asc_sid][k]
    tot += 2.5

    for p in _CLASSICAL_9:
        pos = chart.planets[p]
        sid = pos.sign.id
        w = 2.5 if p == PlanetEnum.MOON else (1.5 if p == PlanetEnum.SUN else (0.5 if p in (PlanetEnum.RAHU, PlanetEnum.KETU) else 1.0))
        elem_w[ZODIAC_SIGNS[sid]["element"]] += w
        for k in dosha_w:
            dosha_w[k] += w * (0.5 * _SIGN_DOSHA_MAP[sid][k] + 0.5 * _PLANET_NATURAL_DOSHA[p][k])
        tot += w

    elems = {k: round((v / (tot or 1.0)) * 100) for k, v in elem_w.items()}
    doshas = {k: round((v / (tot or 1.0)) * 100) for k, v in dosha_w.items()}
    return elems, doshas


def _evaluate_d9_cross_direction(
    source_label: str,
    src_chart: UnifiedChartData,
    tgt_d9: VargaChart,
    sign_mode: str,
) -> Tuple[List[D9CrossOverlayItem], float]:
    """Maps Source D1 key relational anchors into Target's D9 Navamsha."""
    src_asc_sid = src_chart.angles.ascendant_sign.id
    src_7th_sid = ((src_asc_sid - 1 + 6) % 12) + 1
    src_7th_lord: PlanetEnum = ZODIAC_SIGNS[src_7th_sid]["lord"]

    anchors: List[Tuple[str, int, float]] = [
        ("Lagna", src_asc_sid, 1.2),
        ("Moon", src_chart.planets[PlanetEnum.MOON].sign.id, 1.15),
        ("Venus", src_chart.planets[PlanetEnum.VENUS].sign.id, 1.05),
        (f"7th Lord ({src_7th_lord.value})", src_chart.planets[src_7th_lord].sign.id, 1.1),
        ("Jupiter", src_chart.planets[PlanetEnum.JUPITER].sign.id, 1.0),
    ]

    tgt_d9_asc = tgt_d9.ascendant.sign_id
    items: List[D9CrossOverlayItem] = []
    weighted_sum = 0.0
    total_w = 0.0

    for anchor_name, src_sid, weight in anchors:
        h_in_d9 = _house_offset(tgt_d9_asc, src_sid)
        if h_in_d9 in (1, 7, 5, 9):
            qual = "Deep Resonance"
            pts = 92.0 if h_in_d9 in (1, 7) else 86.0
            interp = f"{anchor_name} activates Partner's D9 House {h_in_d9} — hallmark soul/marital resonance."
        elif h_in_d9 in (4, 10, 11, 2):
            qual = "Supportive"
            pts = 75.0
            interp = f"{anchor_name} supports Partner's D9 House {h_in_d9} (domestic comfort, shared goals, or growth)."
        elif h_in_d9 == 3:
            qual = "Neutral"
            pts = 62.0
            interp = f"{anchor_name} falls in Partner's D9 House 3 — builds friendship through active effort."
        else:
            qual = "Friction"
            pts = 40.0
            interp = f"{anchor_name} lands in Partner's D9 House {h_in_d9} (Dusthana) — requires patience around unseen triggers."

        weighted_sum += pts * weight
        total_w += weight
        items.append(D9CrossOverlayItem(
            source_partner=source_label,  # type: ignore[arg-type]
            source_point=anchor_name,
            source_d1_sign=_sign_label(src_sid, sign_mode),
            target_d9_house=h_in_d9,
            target_d9_sign=_sign_label(src_sid, sign_mode),
            quality=qual,  # type: ignore[arg-type]
            interpretation=interp,
        ))

    return items, weighted_sum / (total_w or 1.0)


def _ordinal(n: int) -> str:
    if n == 1:
        return "1st"
    if n == 2:
        return "2nd"
    if n == 3:
        return "3rd"
    return f"{n}th"


def _functional_friction_multiplier(
    planet: PlanetEnum,
    func_rep: Optional[FunctionalReport],
) -> Tuple[float, Optional[str]]:
    """Symmetrically scales Saturn/Mars aspect friction by natal functional role (Yogakaraka vs Malefic)."""
    if func_rep is None or planet not in (PlanetEnum.SATURN, PlanetEnum.MARS):
        return 1.0, None
    prof = func_rep.profiles.get(planet.value)
    if prof is None:
        return 1.0, None
    if prof.is_yogakaraka:
        return 0.75, planet.value
    if (
        prof.primary_role in (FunctionalNatureEnum.FUNCTIONAL_MALEFIC, FunctionalNatureEnum.MARAKA)
        or prof.is_maraka
        or prof.is_badhaka
    ):
        return 1.12, None
    return 1.0, None


def _evaluate_d1_house_overlays(
    chart_a: UnifiedChartData,
    chart_b: UnifiedChartData,
    sign_mode: str,
) -> List[D1HouseOverlayItem]:
    """Extracts high-signal bidirectional D1->D1 relational house overlays (balanced top 5 per side)."""
    key_planets = (
        PlanetEnum.VENUS,
        PlanetEnum.JUPITER,
        PlanetEnum.MOON,
        PlanetEnum.SATURN,
        PlanetEnum.MARS,
        PlanetEnum.RAHU,
        PlanetEnum.KETU,
    )
    prio = {
        "Deep Resonance": 0,
        "Friction": 1,
        "Intense / Karmic": 2,
        "Supportive": 3,
    }

    def _side(src_label: str, src_chart: UnifiedChartData, tgt_chart: UnifiedChartData) -> List[D1HouseOverlayItem]:
        tgt_asc = tgt_chart.angles.ascendant_sign.id
        found: List[D1HouseOverlayItem] = []
        for p in key_planets:
            sid = src_chart.planets[p].sign.id
            h = _house_offset(tgt_asc, sid)
            qual: Optional[str] = None
            interp = ""
            if p in (PlanetEnum.VENUS, PlanetEnum.JUPITER, PlanetEnum.MOON):
                if h in (1, 5, 7):
                    qual = "Deep Resonance"
                    interp = f"{p.value} fills Partner's D1 {_ordinal(h)} house — instinctive warmth, attraction, and protective care."
                elif h in (4, 9, 11):
                    qual = "Supportive"
                    interp = f"{p.value} uplifts Partner's D1 {_ordinal(h)} house — comfort, shared goals, and practical goodwill."
                elif h in (8, 12):
                    qual = "Intense / Karmic"
                    interp = (
                        f"{p.value} activates Partner's D1 {_ordinal(h)} house — "
                        + ("private intimacy and subtle emotional vulnerability." if h == 12 else "deep psychological transformation and trust-building.")
                    )
            elif p == PlanetEnum.SATURN:
                if h in (1, 4, 7, 8):
                    qual = "Friction"
                    interp = f"Saturn sits in Partner's D1 {_ordinal(h)} house — adds seriousness, duty, and patience tests alongside loyalty."
                elif h in (10, 11):
                    qual = "Supportive"
                    interp = f"Saturn steadies Partner's D1 {_ordinal(h)} house — durable support for long-term shared ambitions."
            elif p == PlanetEnum.MARS:
                if h == 4:
                    qual = "Friction"
                    interp = "Mars energizes Partner's D1 4th house — domestic heat and pace differences require mindful cool-downs."
                elif h in (1, 5, 7, 8, 12):
                    qual = "Intense / Karmic"
                    interp = f"Mars ignites Partner's D1 {_ordinal(h)} house — strong spark and urgency; balance desire with restraint."
            elif p in (PlanetEnum.RAHU, PlanetEnum.KETU) and h in (1, 5, 7, 8, 12):
                qual = "Intense / Karmic"
                interp = f"{p.value} crosses Partner's D1 {_ordinal(h)} house — magnetic karmic pull accelerating mutual lessons."

            if qual is not None:
                found.append(D1HouseOverlayItem(
                    source_partner=src_label,  # type: ignore[arg-type]
                    planet=p.value,
                    source_sign=_sign_label(sid, sign_mode),
                    target_house=h,
                    quality=qual,  # type: ignore[arg-type]
                    interpretation=interp,
                ))

        found.sort(key=lambda item: (prio[item.quality], item.planet, item.target_house))
        return found[:5]

    items = _side("A", chart_a, chart_b) + _side("B", chart_b, chart_a)
    items.sort(key=lambda item: (prio[item.quality], item.planet, item.target_house, item.source_partner))
    return items


def _evaluate_cross_aspects(
    chart_a: UnifiedChartData,
    chart_b: UnifiedChartData,
    func_a: Optional[FunctionalReport] = None,
    func_b: Optional[FunctionalReport] = None,
) -> Tuple[List[CrossAspectItem], Dict[str, float]]:
    """Evaluates tight-orb cross-chart planetary and nodal synastry contacts (strictly symmetric)."""
    # Spec: (planet_1, planet_2, domain, conj_score, opp_score, trine_score, square_score, desc_harmonious, desc_intense)
    pair_specs: List[Tuple[PlanetEnum, PlanetEnum, str, float, float, float, float, str, str]] = [
        (PlanetEnum.VENUS, PlanetEnum.MARS, "Chemistry", 9.0, 7.5, 7.0, -3.0,
         "Magnetic Venus–Mars alignment sparking passionate attraction and romantic vitality.",
         "High-voltage Venus–Mars polarity combining strong desire with assertive pacing."),
        (PlanetEnum.VENUS, PlanetEnum.VENUS, "Chemistry", 8.0, 6.0, 7.0, -3.5,
         "Shared aesthetic language, affection rhythm, and mutual pleasure harmony.",
         "Contrasting Venusian love languages requiring appreciation of different romantic styles."),
        (PlanetEnum.SUN, PlanetEnum.VENUS, "Emotional", 7.5, 5.5, 6.5, -5.5,
         "Warm Sun–Venus alignment blending personal pride with genuine affection and admiration.",
         "Ego-vs-affection friction (Sun–Venus hard aspect): protect tenderness during prideful moments."),
        (PlanetEnum.MOON, PlanetEnum.MOON, "Emotional", 8.5, 7.0, 7.5, -5.0,
         "Deep instinctive emotional mirroring and intuitive domestic comfort.",
         "Contrasting lunar habits & emotional instincts requiring mutual patience."),
        (PlanetEnum.MOON, PlanetEnum.VENUS, "Emotional", 9.0, 7.0, 7.5, -4.5,
         "Tender Moon–Venus warmth nurturing deep affection, gentleness, and home harmony.",
         "Differing affection and emotional-security needs; ask directly for comfort rather than guessing."),
        (PlanetEnum.SUN, PlanetEnum.MOON, "Emotional", 8.5, 8.0, 7.0, -5.0,
         "Classic Sun–Moon vitality lock: one's core identity naturally illuminates the other's emotional heart.",
         "Core life-drive pulling against emotional comfort (Sun–Moon square): respect each other's recharge pace."),
        (PlanetEnum.JUPITER, PlanetEnum.MOON, "Growth & Dharma", 9.5, 7.5, 8.0, 0.0,
         "Jupiter blessing Moon brings emotional generosity, forgiveness, and enduring warmth.",
         "Protective Jupiter–Moon alignment uplifting mood and shared optimism."),
        (PlanetEnum.JUPITER, PlanetEnum.VENUS, "Growth & Dharma", 8.5, 6.5, 7.5, 0.0,
         "Dual benefic Guru–Shukra contact fostering grace, generosity, and mutual joy.",
         "Abundant warmth and shared appreciation for life's meaningful blessings."),
        (PlanetEnum.JUPITER, PlanetEnum.SUN, "Growth & Dharma", 8.5, 6.5, 7.5, 0.0,
         "Mutual respect, ethical alignment, and shared philosophical direction.",
         "Inspiring Sun–Jupiter exchange that expands both partners' confidence."),
        (PlanetEnum.SATURN, PlanetEnum.MOON, "Stability", -4.5, -5.0, 4.0, -6.0,
         "Supportive Saturn–Moon trine adding steady emotional loyalty and reliability.",
         "Heavy Saturn–Moon contact: builds enduring duty, but requires warmth to avoid emotional coldness."),
        (PlanetEnum.SATURN, PlanetEnum.VENUS, "Stability", 5.5, 3.0, 6.5, -4.5,
         "Classic commitment glue: Saturn stabilizes Venus for lasting loyalty and long-term devotion.",
         "Saturn–Venus friction testing duties against affection; schedule warmth deliberately."),
        (PlanetEnum.SATURN, PlanetEnum.SUN, "Stability", -4.0, -4.5, 4.5, -5.5,
         "Constructive Saturn–Sun trine supporting shared long-term discipline and structure.",
         "Saturn–Sun friction: mutual respect is vital so guidance never feels like criticism."),
        (PlanetEnum.MERCURY, PlanetEnum.MERCURY, "Communication", 8.0, 5.5, 7.0, -6.5,
         "Seamless Mercury–Mercury mental wavelength, witty banter, and clear problem-solving.",
         "Mercury–Mercury square: sharply differing logic/communication styles that cause talking past each other."),
        (PlanetEnum.MERCURY, PlanetEnum.MOON, "Communication", 7.5, 5.0, 6.5, -4.5,
         "Easy bridge between feelings and words, helping both partners talk through emotions.",
         "Head-vs-heart tension (Mercury–Moon square): pause to validate feelings before offering logic."),
        (PlanetEnum.MERCURY, PlanetEnum.VENUS, "Communication", 7.0, 5.0, 6.0, -3.5,
         "Gracious, diplomatic communication style that softens conflict.",
         "Subtle tone mismatches around affection and requests; keep phrasing clear and kind."),
        (PlanetEnum.MARS, PlanetEnum.MOON, "Emotional", -4.5, -5.0, 4.0, -6.0,
         "Energetic Mars–Moon trine bringing protective courage and emotional passion.",
         "Heated Mars–Moon contact: intense passion that can flash into irritability under stress."),
        (PlanetEnum.MARS, PlanetEnum.SUN, "Communication", -3.5, -4.5, 4.5, -5.5,
         "Constructive Sun–Mars drive helping the couple tackle shared goals boldly.",
         "Assertive Sun–Mars clash risk: channel competitive fire into shared projects, not ego battles."),
    ]

    # Nodal karmic contacts (Rahu / Ketu against personal planets)
    nodal_conj_targets: Tuple[PlanetEnum, ...] = (
        PlanetEnum.SUN, PlanetEnum.MOON, PlanetEnum.VENUS, PlanetEnum.JUPITER, PlanetEnum.MARS
    )
    nodal_sq_targets: Tuple[PlanetEnum, ...] = (
        PlanetEnum.MARS, PlanetEnum.SUN, PlanetEnum.MOON, PlanetEnum.VENUS, PlanetEnum.SATURN
    )

    aspects: List[CrossAspectItem] = []
    domain_deltas: Dict[str, List[float]] = {
        "Chemistry": [],
        "Emotional": [],
        "Growth & Dharma": [],
        "Stability": [],
        "Communication": [],
        "Karmic": [],
    }

    def check_pair(pa: PlanetEnum, pb: PlanetEnum, spec: Tuple[PlanetEnum, PlanetEnum, str, float, float, float, float, str, str]) -> None:
        lon_a = chart_a.planets[pa].longitude
        lon_b = chart_b.planets[pb].longitude
        dist = angular_distance(lon_a, lon_b)
        _, _, domain, conj_s, opp_s, trine_s, square_s, desc_harm, desc_int = spec

        aspect_type: Optional[str] = None
        orb = 99.0
        raw_impact = 0.0
        max_orb = 8.0

        if dist <= 8.0:
            aspect_type = "Conjunction (1/1)"
            orb = dist
            raw_impact = conj_s
            max_orb = 8.0
        elif abs(dist - 180.0) <= 8.0:
            aspect_type = "Opposition (1/7)"
            orb = abs(dist - 180.0)
            raw_impact = opp_s
            max_orb = 8.0
        elif abs(dist - 120.0) <= 6.0:
            aspect_type = "Trine (5/9)"
            orb = abs(dist - 120.0)
            raw_impact = trine_s
            max_orb = 6.0
        elif square_s != 0.0 and abs(dist - 90.0) <= 7.5:
            aspect_type = "Square (90°)"
            orb = abs(dist - 90.0)
            raw_impact = square_s
            max_orb = 7.5

        if aspect_type is None:
            return

        # Scale impact smoothly by tightness of orb (tighter orb = stronger signal)
        tightness = 0.65 + 0.35 * (1.0 - orb / max_orb)
        impact = round(raw_impact * tightness, 2)
        orb_val = round(orb, 1)
        yogakaraka_notes: List[str] = []
        if impact < 0:
            mult_a, note_a = _functional_friction_multiplier(pa, func_a)
            mult_b, note_b = _functional_friction_multiplier(pb, func_b)
            impact = round(impact * mult_a * mult_b, 2)
            if note_a:
                yogakaraka_notes.append(note_a)
            if note_b:
                yogakaraka_notes.append(note_b)

        if impact >= 4.0:
            polarity = "Harmonious"
            interp = desc_harm
        elif impact >= 0.0:
            polarity = "Intense / Karmic"
            interp = desc_int
        else:
            polarity = "Challenging"
            interp = desc_int
            if yogakaraka_notes:
                interp = f"{interp} (Softened by Yogakaraka status: {', '.join(yogakaraka_notes)}.)"

        aspects.append(CrossAspectItem(
            planet_a=pa.value,
            planet_b=pb.value,
            aspect_type=aspect_type,
            orb_degrees=orb_val,
            domain=domain,  # type: ignore[arg-type]
            polarity=polarity,  # type: ignore[arg-type]
            impact_score=impact,
            interpretation=interp,
        ))
        domain_deltas[domain].append(impact)

    for spec in pair_specs:
        p1, p2 = spec[0], spec[1]
        check_pair(p1, p2, spec)
        if p1 != p2:
            check_pair(p2, p1, spec)

    # Check Lagna-to-Jupiter/Venus/Saturn tight contacts (symmetric A-Lagna↔B-planet & B-Lagna↔A-planet)
    for p_anchor, domain, base_s, label in (
        (PlanetEnum.JUPITER, "Growth & Dharma", 8.5, "Jupiter illuminating Partner's Ascendant — rare protective grace and mutual uplift."),
        (PlanetEnum.VENUS, "Chemistry", 8.0, "Venus on Partner's Ascendant — instant charm, warmth, and aesthetic attraction."),
        (PlanetEnum.MOON, "Emotional", 8.0, "Moon on Partner's Ascendant — instinctive emotional recognition and care."),
        (PlanetEnum.SATURN, "Stability", 3.5, "Saturn on Partner's Ascendant — strong karmic anchor and long-term seriousness."),
    ):
        # A's Lagna vs B's planet
        for (lon_l, lon_p, label_a, label_b) in (
            (chart_a.angles.ascendant, chart_b.planets[p_anchor].longitude, "Ascendant", p_anchor.value),
            (chart_b.angles.ascendant, chart_a.planets[p_anchor].longitude, p_anchor.value, "Ascendant"),
        ):
            dist = angular_distance(lon_l, lon_p)
            if dist <= 8.0 or abs(dist - 180.0) <= 8.0:
                is_conj = dist <= 8.0
                orb = dist if is_conj else abs(dist - 180.0)
                orb_val = round(orb, 1)
                imp = round(base_s * (0.7 + 0.3 * (1.0 - orb / 8.0)), 2)
                aspects.append(CrossAspectItem(
                    planet_a=label_a,
                    planet_b=label_b,
                    aspect_type="Conjunction (1/1)" if is_conj else "Opposition (1/7)",
                    orb_degrees=orb_val,
                    domain=domain,  # type: ignore[arg-type]
                    polarity="Harmonious" if imp >= 4.0 else "Intense / Karmic",
                    impact_score=imp,
                    interpretation=label,
                ))
                domain_deltas[domain].append(imp)

    # Check Rahu / Ketu Nodal Axis Contacts (symmetric: <=8° conjunction, <=5.5° T-Square)
    for node in (PlanetEnum.RAHU, PlanetEnum.KETU):
        for target in nodal_conj_targets:
            for (lon_n, lon_t, pa_name, pb_name) in (
                (chart_a.planets[node].longitude, chart_b.planets[target].longitude, node.value, target.value),
                (chart_b.planets[node].longitude, chart_a.planets[target].longitude, target.value, node.value),
            ):
                dist = angular_distance(lon_n, lon_t)
                if dist <= 8.0:
                    orb_val = round(dist, 1)
                    imp = round(5.5 if node == PlanetEnum.RAHU else 4.5, 2)
                    interp = (
                        f"Rahu–{target.value} conjunction ({orb_val:.1f}°): magnetic evolutionary pull drawing both partners into shared growth."
                        if node == PlanetEnum.RAHU
                        else f"Ketu–{target.value} conjunction ({orb_val:.1f}°): deep past-familiarity bond and instant spiritual recognition."
                    )
                    aspects.append(CrossAspectItem(
                        planet_a=pa_name,
                        planet_b=pb_name,
                        aspect_type="Nodal Conjunction",
                        orb_degrees=orb_val,
                        domain="Karmic",
                        polarity="Intense / Karmic",
                        impact_score=imp,
                        interpretation=interp,
                    ))
                    domain_deltas["Karmic"].append(imp)

    # Check Nodal 90° Squares (T-Square Karmic Friction — once per axis using Rahu to avoid duplicate Rahu/Ketu hits)
    for target in nodal_sq_targets:
        for (lon_r, lon_t, pa_name, pb_name, r_sid, t_sid) in (
            (chart_a.planets[PlanetEnum.RAHU].longitude, chart_b.planets[target].longitude, "Rahu/Ketu", target.value,
             chart_a.planets[PlanetEnum.RAHU].sign.id, chart_b.planets[target].sign.id),
            (chart_b.planets[PlanetEnum.RAHU].longitude, chart_a.planets[target].longitude, target.value, "Rahu/Ketu",
             chart_b.planets[PlanetEnum.RAHU].sign.id, chart_a.planets[target].sign.id),
        ):
            sq_orb = abs(angular_distance(lon_r, lon_t) - 90.0)
            if sq_orb <= 5.5:
                orb_val = round(sq_orb, 1)
                tightness = 0.70 + 0.30 * (1.0 - sq_orb / 5.5)
                imp = round(-5.5 * tightness, 2)
                aspects.append(CrossAspectItem(
                    planet_a=pa_name,
                    planet_b=pb_name,
                    aspect_type="Nodal Square (T-Square)",
                    orb_degrees=orb_val,
                    domain="Karmic",
                    polarity="Challenging",
                    impact_score=imp,
                    interpretation=(
                        f"{target.value} squares Partner's Rahu–Ketu nodal axis ({orb_val:.1f}°): "
                        "karmic T-square tension forcing growth around impatience, boundaries, and timing."
                    ),
                ))
                domain_deltas["Karmic"].append(imp)
                mars_casts_4th_to_rahu = target == PlanetEnum.MARS and _house_offset(t_sid, r_sid) == 4
                if target == PlanetEnum.SUN or (target == PlanetEnum.MARS and not mars_casts_4th_to_rahu):
                    domain_deltas["Communication"].append(round(imp * 0.4, 2))
                elif target in (PlanetEnum.MOON, PlanetEnum.VENUS):
                    domain_deltas["Emotional"].append(round(imp * 0.35, 2))

    # Classical Vedic Vishesha Drishti (Mars 4/8, Jupiter 5/9, Saturn 3/10) — symmetric & deduplicated
    existing_trines = {
        (a.planet_a, a.planet_b) for a in aspects if a.aspect_type == "Trine (5/9)"
    }
    existing_squares = {
        (a.planet_a, a.planet_b) for a in aspects if a.aspect_type == "Square (90°)"
    }
    special_specs = (
        (PlanetEnum.JUPITER, (5, 9), ("Moon", "Venus", "Sun", "Mercury", "Jupiter", "Ascendant")),
        (PlanetEnum.MARS, (4, 8), ("Moon", "Venus", "Mars", "Mercury", "Saturn", "Rahu", "Ascendant")),
        (PlanetEnum.SATURN, (3, 10), ("Moon", "Venus", "Sun", "Mercury", "Mars", "Ascendant")),
    )

    def _get_lon_and_sign(chart: UnifiedChartData, name: str) -> Tuple[float, int]:
        if name == "Ascendant":
            return chart.angles.ascendant, chart.angles.ascendant_sign.id
        pe = PlanetEnum(name)
        return chart.planets[pe].longitude, chart.planets[pe].sign.id

    def _check_vishesha_direction(src_chart: UnifiedChartData, tgt_chart: UnifiedChartData, src_is_a: bool) -> None:
        for src_enum, offsets, target_names in special_specs:
            src_lon = src_chart.planets[src_enum].longitude
            src_sid = src_chart.planets[src_enum].sign.id
            for tgt_name in target_names:
                tgt_lon, tgt_sid = _get_lon_and_sign(tgt_chart, tgt_name)
                off = _house_offset(src_sid, tgt_sid)
                if off not in offsets:
                    continue
                pa_name = src_enum.value if src_is_a else tgt_name
                pb_name = tgt_name if src_is_a else src_enum.value
                if src_enum == PlanetEnum.JUPITER and (pa_name, pb_name) in existing_trines:
                    continue
                if ((src_enum == PlanetEnum.MARS and off == 4) or (src_enum == PlanetEnum.SATURN and off == 10)) and (pa_name, pb_name) in existing_squares:
                    continue

                ideal_lon = normalize_degrees(src_lon + (off - 1) * 30.0)
                orb = angular_distance(ideal_lon, tgt_lon)
                orb_val = round(orb, 1)
                closeness = 0.72 + 0.28 * (1.0 - min(orb, 30.0) / 30.0)
                ord_lbl = f"{off}th" if off in (4, 5, 8, 9, 10) else "3rd"
                asp_label = f"{src_enum.value} {ord_lbl} Drishti"

                if src_enum == PlanetEnum.JUPITER:
                    if tgt_name == "Mercury":
                        domain = "Communication"
                        polarity = "Harmonious"
                        imp = round(5.5 * closeness, 2)
                        interp = (
                            f"Classical Guru {ord_lbl} Vishesha Drishti onto Partner's Mercury: "
                            "wisdom-guided dialogue that softens misunderstandings and fosters constructive listening."
                        )
                    else:
                        domain = "Growth & Dharma"
                        polarity = "Harmonious"
                        imp = round(6.0 * closeness, 2)
                        interp = (
                            f"Classical Guru {ord_lbl} Vishesha Drishti onto Partner's {tgt_name}: "
                            "protective wisdom, goodwill, and emotional grace across the bond."
                        )
                elif src_enum == PlanetEnum.MARS:
                    if tgt_name in ("Venus", "Mars"):
                        domain = "Chemistry"
                        polarity = "Intense / Karmic"
                        base = 4.5 if off == 4 else 3.5
                        imp = round(base * closeness, 2)
                        interp = (
                            f"Classical Kuja {ord_lbl} Vishesha Drishti energizing Partner's {tgt_name}: "
                            "magnetic desire and dynamic spark — balance urgency with patience."
                        )
                    elif tgt_name in ("Mercury", "Rahu"):
                        domain = "Communication"
                        polarity = "Challenging"
                        base = -4.5 if off == 4 else -5.0
                        imp = round(base * closeness, 2)
                        interp = (
                            f"Classical Kuja {ord_lbl} Vishesha Drishti hitting Partner's {tgt_name}: "
                            "sharpens urgency, reactive debate, or impatience — pause before escalating."
                        )
                    elif tgt_name == "Saturn":
                        domain = "Stability"
                        polarity = "Challenging"
                        base = -4.5 if off == 4 else -5.0
                        imp = round(base * closeness, 2)
                        interp = (
                            f"Classical Kuja {ord_lbl} Vishesha Drishti locking onto Partner's Saturn: "
                            "push-pull between impulse and restraint; watch for rigid standoffs under stress."
                        )
                    else:
                        domain = "Emotional"
                        polarity = "Challenging"
                        base = -4.0 if off == 4 else -4.5
                        imp = round(base * closeness, 2)
                        interp = (
                            f"Classical Kuja {ord_lbl} Vishesha Drishti touching Partner's {tgt_name}: "
                            "can spark heat or impatience under stress; channel into shared action."
                        )
                else:  # Saturn
                    if tgt_name == "Venus":
                        domain = "Stability"
                        polarity = "Harmonious"
                        imp = round(4.5 * closeness, 2)
                        interp = (
                            f"Classical Shani {ord_lbl} Vishesha Drishti steadying Partner's Venus: "
                            "enduring devotion, loyalty, and serious commitment glue."
                        )
                    elif tgt_name == "Mercury":
                        domain = "Communication"
                        polarity = "Challenging"
                        base = -3.8 if off == 3 else -4.2
                        imp = round(base * closeness, 2)
                        interp = (
                            f"Classical Shani {ord_lbl} Vishesha Drishti on Partner's Mercury: "
                            "can feel overly critical or guarded in dialogue; pair honesty with warmth."
                        )
                    elif tgt_name == "Mars":
                        domain = "Stability"
                        polarity = "Challenging"
                        base = -4.5 if off == 3 else -5.0
                        imp = round(base * closeness, 2)
                        interp = (
                            f"Classical Shani {ord_lbl} Vishesha Drishti braking Partner's Mars: "
                            "frustration between caution and action; agree on pacing before acting."
                        )
                    else:
                        domain = "Stability"
                        polarity = "Challenging"
                        base = -3.5 if off == 3 else -4.0
                        imp = round(base * closeness, 2)
                        interp = (
                            f"Classical Shani {ord_lbl} Vishesha Drishti on Partner's {tgt_name}: "
                            "adds weight and responsibility; balance duty with explicit warmth."
                        )

                src_func = func_a if src_is_a else func_b
                if src_enum in (PlanetEnum.MARS, PlanetEnum.SATURN) and imp < 0:
                    f_mult, f_note = _functional_friction_multiplier(src_enum, src_func)
                    imp = round(imp * f_mult, 2)
                    if f_note:
                        interp = f"{interp} (Softened by Yogakaraka status: {f_note}.)"
                else:
                    f_mult = 1.0

                if src_enum == PlanetEnum.MARS and tgt_name == "Saturn":
                    domain_deltas["Communication"].append(round(-2.5 * closeness * f_mult, 2))
                elif src_enum == PlanetEnum.SATURN and tgt_name == "Mars":
                    domain_deltas["Communication"].append(round(-2.0 * closeness * f_mult, 2))

                aspects.append(CrossAspectItem(
                    planet_a=pa_name,
                    planet_b=pb_name,
                    aspect_type=asp_label,
                    orb_degrees=orb_val,
                    domain=domain,  # type: ignore[arg-type]
                    polarity=polarity,  # type: ignore[arg-type]
                    impact_score=imp,
                    interpretation=interp,
                    is_special_drishti=True,
                    caster_partner="A" if src_is_a else "B",
                    caster_planet=src_enum.value,
                    target_partner="B" if src_is_a else "A",
                    target_planet=tgt_name,
                    drishti_house=off,
                ))
                domain_deltas[domain].append(imp)

    _check_vishesha_direction(chart_a, chart_b, True)
    _check_vishesha_direction(chart_b, chart_a, False)

    # Sort aspects by absolute impact then tighter orb (deterministic & order-invariant)
    aspects.sort(key=lambda x: (-abs(x.impact_score), x.orb_degrees, min(x.planet_a, x.planet_b), max(x.planet_a, x.planet_b), x.aspect_type))

    domain_scores: Dict[str, float] = {}
    for dom, vals in domain_deltas.items():
        # Baseline 62.0; accumulate weighted positive/negative contacts cleanly (damped slightly for richer aspect set)
        raw = 62.0 + sum(vals) * 1.45
        domain_scores[dom] = round(max(25.0, min(98.0, raw)), 1)

    return aspects, domain_scores


def _evaluate_cross_ashtakavarga(
    chart_a: UnifiedChartData,
    chart_b: UnifiedChartData,
    av_a: AshtakavargaFullReport,
    av_b: AshtakavargaFullReport,
    sign_mode: str,
) -> CrossAshtakavargaSummary:
    """Evaluates how each partner's relational anchors activate the other's SAV & BAV bindus."""

    def build_av_maps(av: AshtakavargaFullReport) -> Tuple[Dict[int, int], Dict[str, Dict[int, int]]]:
        sav_map = {s.sign_id: s.total_bindus for s in av.sarvashtakavarga}
        bav_map: Dict[str, Dict[int, int]] = {}
        for p_name, p_rep in av.bhinna.items():
            bav_map[p_name] = {s.sign_id: s.raw_bindus for s in p_rep.signs}
        return sav_map, bav_map

    sav_a, bav_a = build_av_maps(av_a)
    sav_b, bav_b = build_av_maps(av_b)

    def eval_direction(
        src_label: str,
        src_chart: UnifiedChartData,
        tgt_chart: UnifiedChartData,
        tgt_sav: Dict[int, int],
        tgt_bav: Dict[str, Dict[int, int]],
    ) -> Tuple[List[CrossAshtakavargaEntry], float]:
        src_asc = src_chart.angles.ascendant_sign.id
        tgt_asc = tgt_chart.angles.ascendant_sign.id
        src_7th_lord: PlanetEnum = ZODIAC_SIGNS[((src_asc - 1 + 6) % 12) + 1]["lord"]

        anchors: List[Tuple[str, int, Optional[str], float]] = [
            ("Lagna", src_asc, None, 1.1),
            ("Moon", src_chart.planets[PlanetEnum.MOON].sign.id, "Moon", 1.3),
            ("Venus", src_chart.planets[PlanetEnum.VENUS].sign.id, "Venus", 1.2),
            ("Jupiter", src_chart.planets[PlanetEnum.JUPITER].sign.id, "Jupiter", 1.0),
            (f"7th Lord ({src_7th_lord.value})", src_chart.planets[src_7th_lord].sign.id, src_7th_lord.value, 1.1),
        ]

        entries: List[CrossAshtakavargaEntry] = []
        weighted = 0.0
        tot_w = 0.0

        for label, sid, bav_key, w in anchors:
            sav_val = tgt_sav.get(sid, 28)
            bav_val = tgt_bav.get(bav_key, {}).get(sid) if bav_key and bav_key in tgt_bav else None
            tgt_house = _house_offset(tgt_asc, sid)

            # Score SAV (28 average, >=30 strong, <=24 weak) + BAV (4 average, >=5 strong, <=2 weak)
            sav_score = max(20.0, min(98.0, 62.0 + (sav_val - 28.0) * 4.5))
            if bav_val is not None:
                bav_score = max(20.0, min(98.0, 62.0 + (bav_val - 4.0) * 11.0))
                combined = 0.55 * sav_score + 0.45 * bav_score
            else:
                combined = sav_score

            if sav_val >= 30 and (bav_val is None or bav_val >= 4):
                qual = "Nourishing"
                note = f"Activates high-vitality House {tgt_house} ({sav_val} SAV" + (f", {bav_val} BAV" if bav_val is not None else "") + ") — brings ease and support."
            elif sav_val <= 24 or (bav_val is not None and bav_val <= 2):
                qual = "Low-Support"
                note = f"Touches lower-bindu House {tgt_house} ({sav_val} SAV" + (f", {bav_val} BAV" if bav_val is not None else "") + ") — asks for extra patience here."
            else:
                qual = "Steady"
                note = f"Steady bindu flow in House {tgt_house} ({sav_val} SAV" + (f", {bav_val} BAV" if bav_val is not None else "") + ")."

            weighted += combined * w
            tot_w += w
            entries.append(CrossAshtakavargaEntry(
                source_partner=src_label,  # type: ignore[arg-type]
                planet=label,
                sign_name=_sign_label(sid, sign_mode),
                sign_id=sid,
                target_house=tgt_house,
                target_sav_bindus=sav_val,
                target_bav_bindus=bav_val,
                quality=qual,  # type: ignore[arg-type]
                note=note,
            ))

        return entries, round(weighted / (tot_w or 1.0), 1)

    a_to_b, score_ab = eval_direction("A", chart_a, chart_b, sav_b, bav_b)
    b_to_a, score_ba = eval_direction("B", chart_b, chart_a, sav_a, bav_a)
    mutual = round((score_ab + score_ba) / 2.0, 1)
    gap = abs(score_ab - score_ba)

    if gap <= 8.0:
        sym_note = f"Reciprocal Ashtakavarga nourishment (A→B {score_ab:.0f}%, B→A {score_ba:.0f}%) — both partners bring balanced vitality to each other."
    else:
        higher = "Partner A → B" if score_ab > score_ba else "Partner B → A"
        sym_note = f"Asymmetric bindu nourishment (A→B {score_ab:.0f}% vs B→A {score_ba:.0f}%): {higher} carries notably higher effortless vitality."

    return CrossAshtakavargaSummary(
        a_into_b=a_to_b,
        b_into_a=b_to_a,
        a_nourishes_b_score=score_ab,
        b_nourishes_a_score=score_ba,
        mutual_score=mutual,
        symmetry_note=sym_note,
    )


_NAKSHATRA_NADI_LABEL: Dict[int, str] = {
    1: "Adi (Vata)",    6: "Adi (Vata)",    7: "Adi (Vata)",    12: "Adi (Vata)",
    13: "Adi (Vata)",   18: "Adi (Vata)",   19: "Adi (Vata)",   24: "Adi (Vata)",   25: "Adi (Vata)",
    2: "Madhya (Pitta)", 5: "Madhya (Pitta)", 8: "Madhya (Pitta)", 11: "Madhya (Pitta)",
    14: "Madhya (Pitta)", 17: "Madhya (Pitta)", 20: "Madhya (Pitta)", 23: "Madhya (Pitta)", 26: "Madhya (Pitta)",
    3: "Antya (Kapha)", 4: "Antya (Kapha)", 9: "Antya (Kapha)", 10: "Antya (Kapha)",
    15: "Antya (Kapha)", 16: "Antya (Kapha)", 21: "Antya (Kapha)", 22: "Antya (Kapha)", 27: "Antya (Kapha)",
}


def _evaluate_prakriti(chart_a: UnifiedChartData, chart_b: UnifiedChartData) -> PrakritiComparison:
    elem_a, dosha_a = _compute_elements_and_doshas(chart_a)
    elem_b, dosha_b = _compute_elements_and_doshas(chart_b)

    lagna_elem_a = chart_a.angles.ascendant_sign.element
    lagna_elem_b = chart_b.angles.ascendant_sign.element
    moon_elem_a = chart_a.planets[PlanetEnum.MOON].sign.element
    moon_elem_b = chart_b.planets[PlanetEnum.MOON].sign.element
    nadi_a = _NAKSHATRA_NADI_LABEL[chart_a.planets[PlanetEnum.MOON].nakshatra.id]
    nadi_b = _NAKSHATRA_NADI_LABEL[chart_b.planets[PlanetEnum.MOON].nakshatra.id]

    dom_elem_a = max(elem_a.items(), key=lambda x: x[1])[0]
    dom_elem_b = max(elem_b.items(), key=lambda x: x[1])[0]
    dom_dosha_a = max(dosha_a.items(), key=lambda x: x[1])[0].capitalize()
    dom_dosha_b = max(dosha_b.items(), key=lambda x: x[1])[0].capitalize()

    pair_elem = {dom_elem_a, dom_elem_b}
    pair_dosha = {dom_dosha_a, dom_dosha_b}

    if pair_elem in ({"Fire", "Air"}, {"Earth", "Water"}):
        e_score = 86.0
        weighted_desc = f"Complementary {dom_elem_a}–{dom_elem_b} chart-weighted peaks"
    elif dom_elem_a == dom_elem_b:
        e_score = 80.0
        weighted_desc = f"Shared {dom_elem_a} chart-weighted peak"
    elif pair_elem == {"Fire", "Water"}:
        e_score = 60.0
        weighted_desc = "Fire–Water chart-weighted polarity (passion needing cooling pauses)"
    elif pair_elem == {"Earth", "Air"}:
        e_score = 64.0
        weighted_desc = "Earth–Air chart-weighted pairing (structure meeting ideas)"
    else:
        e_score = 70.0
        weighted_desc = f"Balanced {dom_elem_a}–{dom_elem_b} chart-weighted mix"

    temp_dyn = (
        f"Lagnas: {lagna_elem_a}–{lagna_elem_b} | Moons: {moon_elem_a}–{moon_elem_b} | "
        f"Nadis: {nadi_a} vs {nadi_b} | {weighted_desc}."
    )

    if pair_dosha == {"Pitta"}:
        d_score = 56.0
        trigger = "Dual-Pitta escalation risk: both react to stress with sharp directness or urgency — agree on 20-minute cool-down pauses."
    elif pair_dosha == {"Vata"}:
        d_score = 62.0
        trigger = "Dual-Vata nervous-system loop: unpredictability can spike mutual anxiety — shared routines and tactile grounding anchor peace."
    elif pair_dosha == {"Kapha"}:
        d_score = 76.0
        trigger = "Dual-Kapha steadiness: deeply loyal and calm, watch out for silent stubbornness or postponing hard conversations."
    elif pair_dosha == {"Vata", "Kapha"}:
        d_score = 88.0
        trigger = "Vata–Kapha complementarity: Kapha's calm steadiness soothes Vata's restlessness while Vata inspires fresh momentum."
    elif pair_dosha == {"Pitta", "Kapha"}:
        d_score = 84.0
        trigger = "Pitta–Kapha balance: Kapha softens Pitta's sharp edges while Pitta brings decisive clarity to shared goals."
    else:
        d_score = 72.0
        trigger = "Vata–Pitta spark: quick-minded and lively; protect rest and clear scheduling so urgency doesn't trigger anxiety."

    score = round(0.5 * e_score + 0.5 * d_score, 1)

    return PrakritiComparison(
        elements_a=elem_a,
        elements_b=elem_b,
        doshas_a=dosha_a,
        doshas_b=dosha_b,
        dominant_element_a=dom_elem_a,
        dominant_element_b=dom_elem_b,
        dominant_dosha_a=dom_dosha_a,
        dominant_dosha_b=dom_dosha_b,
        lagna_element_a=lagna_elem_a,
        lagna_element_b=lagna_elem_b,
        moon_element_a=moon_elem_a,
        moon_element_b=moon_elem_b,
        nadi_prakriti_a=nadi_a,
        nadi_prakriti_b=nadi_b,
        compatibility_score=score,
        temperament_dynamic=temp_dyn,
        conflict_trigger_note=trigger,
    )


def _build_interactive_overlays(
    src_chart: UnifiedChartData,
    src_d9: VargaChart,
    tgt_chart: UnifiedChartData,
    tgt_d9: VargaChart,
    tgt_av: AshtakavargaFullReport,
    cross_aspects: List[CrossAspectItem],
    src_is_a: bool,
    sign_mode: str,
) -> List[InteractivePlanetOverlay]:
    """Precomputes hover/click interactive cross-chart data for every classical planet + Lagna."""
    src_asc = src_chart.angles.ascendant_sign.id
    src_d9_asc = src_d9.ascendant.sign_id
    tgt_asc = tgt_chart.angles.ascendant_sign.id
    tgt_d9_asc = tgt_d9.ascendant.sign_id

    sav_map = {s.sign_id: s.total_bindus for s in tgt_av.sarvashtakavarga}
    bav_map = {
        p_name: {s.sign_id: s.raw_bindus for s in p_rep.signs}
        for p_name, p_rep in tgt_av.bhinna.items()
    }

    overlays: List[InteractivePlanetOverlay] = []

    # Include Ascendant first
    asc_d9_sid = src_d9.ascendant.sign_id
    asc_notes = [
        f"{a.aspect_type} with Partner's {a.planet_b if src_is_a else a.planet_a} ({a.orb_degrees:.1f}°)"
        for a in cross_aspects
        if (a.planet_a == "Ascendant" if src_is_a else a.planet_b == "Ascendant")
    ][:3]
    overlays.append(InteractivePlanetOverlay(
        planet="Ascendant",
        glyph=_PLANET_GLYPHS["Ascendant"],
        own_d1_sign=_sign_label(src_asc, sign_mode),
        own_d1_sign_id=src_asc,
        own_d1_house=1,
        own_d9_sign=_sign_label(asc_d9_sid, sign_mode),
        own_d9_sign_id=asc_d9_sid,
        own_d9_house=1,
        partner_d1_house=_house_offset(tgt_asc, src_asc),
        partner_d9_house=_house_offset(tgt_d9_asc, src_asc),
        partner_sav_bindus=sav_map.get(src_asc, 28),
        partner_bav_bindus=None,
        key_synastry_notes=asc_notes,
    ))

    for p in _CLASSICAL_9:
        pos = src_chart.planets[p]
        d9_pos = src_d9.planets[p]
        sid = pos.sign.id
        d9_sid = d9_pos.sign_id
        p_name = p.value

        notes = [
            f"{a.aspect_type} with Partner's {a.planet_b if src_is_a else a.planet_a} ({a.orb_degrees:.1f}°)"
            for a in cross_aspects
            if (a.planet_a == p_name if src_is_a else a.planet_b == p_name)
        ][:3]

        overlays.append(InteractivePlanetOverlay(
            planet=p_name,
            glyph=_PLANET_GLYPHS[p_name],
            own_d1_sign=_sign_label(sid, sign_mode),
            own_d1_sign_id=sid,
            own_d1_house=_house_offset(src_asc, sid),
            own_d9_sign=_sign_label(d9_sid, sign_mode),
            own_d9_sign_id=d9_sid,
            own_d9_house=_house_offset(src_d9_asc, d9_sid),
            partner_d1_house=_house_offset(tgt_asc, sid),
            partner_d9_house=_house_offset(tgt_d9_asc, sid),
            partner_sav_bindus=sav_map.get(sid, 28),
            partner_bav_bindus=bav_map.get(p_name, {}).get(sid),
            key_synastry_notes=notes,
        ))

    return overlays


def _evaluate_d9_to_d9_links(
    d9_a: VargaChart,
    d9_b: VargaChart,
    sign_mode: str,
) -> Tuple[List[D9PlanetLinkItem], float]:
    """Evaluates symmetric sign-based planetary interlocks directly inside both D9 Navamshas."""
    d9_7l_a: PlanetEnum = ZODIAC_SIGNS[((d9_a.ascendant.sign_id - 1 + 6) % 12) + 1]["lord"]
    d9_7l_b: PlanetEnum = ZODIAC_SIGNS[((d9_b.ascendant.sign_id - 1 + 6) % 12) + 1]["lord"]

    def _d9_sid(d9: VargaChart, token: str) -> int:
        if token == "D9 Lagna":
            return d9.ascendant.sign_id
        if token == "D9 7th Lord":
            lord = ZODIAC_SIGNS[((d9.ascendant.sign_id - 1 + 6) % 12) + 1]["lord"]
            return d9.planets[lord].sign_id
        return d9.planets[PlanetEnum(token)].sign_id

    def _d9_name(token: str, is_a: bool) -> str:
        if token == "D9 7th Lord":
            return f"D9 7th Lord ({(d9_7l_a if is_a else d9_7l_b).value})"
        return token

    pair_defs: List[Tuple[str, str, bool]] = [
        ("Venus", "Venus", True),
        ("Venus", "Mars", False),
        ("Mars", "Venus", False),
        ("Jupiter", "Venus", False),
        ("Venus", "Jupiter", False),
        ("Jupiter", "Moon", False),
        ("Moon", "Jupiter", False),
        ("Moon", "Moon", True),
        ("D9 7th Lord", "D9 Lagna", False),
        ("D9 Lagna", "D9 7th Lord", False),
        ("D9 7th Lord", "D9 7th Lord", False),
    ]

    axis_info: Dict[int, Tuple[str, str, float]] = {
        1: ("1/1 (Conjunct in D9)", "Deep Resonance", 10.0),
        7: ("1/7 (Opposite in D9)", "Deep Resonance", 8.5),
        5: ("5/9 (Trine in D9)", "Supportive", 7.0),
        9: ("5/9 (Trine in D9)", "Supportive", 7.0),
    }

    links: List[D9PlanetLinkItem] = []
    score = 62.0

    for tok_a, tok_b, check_68 in pair_defs:
        sa = _d9_sid(d9_a, tok_a)
        sb = _d9_sid(d9_b, tok_b)
        off = _house_offset(sa, sb)
        label_a = _d9_name(tok_a, True)
        label_b = _d9_name(tok_b, False)

        if off in axis_info:
            ax_str, qual, delta = axis_info[off]
            score += delta
            links.append(D9PlanetLinkItem(
                planet_a=label_a,
                planet_b=label_b,
                axis=ax_str,
                sign_a=_sign_label(sa, sign_mode),
                sign_b=_sign_label(sb, sign_mode),
                quality=qual,  # type: ignore[arg-type]
                detail=f"In Navamsha (D9), {label_a} and {label_b} align via {ax_str} — reinforces inner marital harmony.",
            ))
        elif check_68 and off in (6, 8):
            score -= 6.5
            links.append(D9PlanetLinkItem(
                planet_a=label_a,
                planet_b=label_b,
                axis="6/8 (Shadashtaka in D9)",
                sign_a=_sign_label(sa, sign_mode),
                sign_b=_sign_label(sb, sign_mode),
                quality="Friction",
                detail=f"In Navamsha (D9), both {tok_a} placements stand in 6/8 — differing deeper emotional/affection expectations.",
            ))

    links.sort(key=lambda l: (l.quality != "Deep Resonance", l.quality != "Supportive", min(l.planet_a, l.planet_b), max(l.planet_a, l.planet_b)))
    return links, round(max(30.0, min(96.0, score)), 1)


class ParashariSynastryEngine:
    """Computes Eye 1: Parashari D1/D9 Cross-Lock, Aspects, Cross-Ashtakavarga, and Prakriti."""

    @classmethod
    def evaluate(
        cls,
        chart_a: UnifiedChartData,
        chart_b: UnifiedChartData,
        d9_a: VargaChart,
        d9_b: VargaChart,
        av_a: AshtakavargaFullReport,
        av_b: AshtakavargaFullReport,
        sign_mode: str = "sanskrit",
        func_a: Optional[FunctionalReport] = None,
        func_b: Optional[FunctionalReport] = None,
    ) -> ParashariSynastryReport:
        asc_a = chart_a.angles.ascendant_sign
        asc_b = chart_b.angles.ascendant_sign
        lagna_offset = _house_offset(asc_a.id, asc_b.id)
        lagna_axis, lagna_qual, lagna_axis_score = _AXIS_LABELS[lagna_offset]

        # Bidirectional natural friendship of Lagna Lords (order-invariant)
        ll_a = asc_a.lord
        ll_b = asc_b.lord
        if ll_a == ll_b:
            rel_ab = "Same Lord"
            rel_ba = "Same Lord"
            ll_maitri_score = 94.0
        else:
            rel_ab, s_ab = FriendshipEngine.get_natural_relationship(ll_a, ll_b)
            rel_ba, s_ba = FriendshipEngine.get_natural_relationship(ll_b, ll_a)
            ll_maitri_score = 68.0 + (s_ab + s_ba) * 12.0  # -2 -> 44, 0 -> 68, +2 -> 92

        lagna_harmony = round(0.55 * lagna_axis_score + 0.45 * ll_maitri_score, 1)

        # D9 Lagna axis + Bidirectional D1->D9 Cross-Locks + D9-to-D9 Planetary Links
        d9_offset = _house_offset(d9_a.ascendant.sign_id, d9_b.ascendant.sign_id)
        d9_axis_label, _, d9_axis_score = _AXIS_LABELS[d9_offset]
        d9_ab_items, d9_ab_score = _evaluate_d9_cross_direction("A", chart_a, d9_b, sign_mode)
        d9_ba_items, d9_ba_score = _evaluate_d9_cross_direction("B", chart_b, d9_a, sign_mode)
        d9_to_d9_links, d9_planet_score = _evaluate_d9_to_d9_links(d9_a, d9_b, sign_mode)
        d9_lock_score = round(
            0.25 * d9_axis_score + 0.275 * d9_ab_score + 0.275 * d9_ba_score + 0.20 * d9_planet_score,
            1,
        )

        # Cross-chart planetary & nodal aspects (with functional Yogakaraka weighting)
        cross_aspects, dom_scores = _evaluate_cross_aspects(chart_a, chart_b, func_a=func_a, func_b=func_b)
        nodal_links = [a for a in cross_aspects if a.domain == "Karmic"]

        # D1 -> D1 Relational House Overlays summary (Bundle B)
        d1_overlays = _evaluate_d1_house_overlays(chart_a, chart_b, sign_mode)

        # Cross-Ashtakavarga nourishment
        cross_av = _evaluate_cross_ashtakavarga(chart_a, chart_b, av_a, av_b, sign_mode)

        # Constitutional & Prakriti comparison
        prakriti = _evaluate_prakriti(chart_a, chart_b)

        # Interactive hover overlays for both charts
        ov_ab = _build_interactive_overlays(chart_a, d9_a, chart_b, d9_b, av_b, cross_aspects, True, sign_mode)
        ov_ba = _build_interactive_overlays(chart_b, d9_b, chart_a, d9_a, av_a, cross_aspects, False, sign_mode)

        return ParashariSynastryReport(
            lagna_axis=lagna_axis,
            lagna_axis_quality=lagna_qual,  # type: ignore[arg-type]
            lagna_lord_a=ll_a.value,
            lagna_lord_b=ll_b.value,
            lagna_lord_maitri_ab=rel_ab,
            lagna_lord_maitri_ba=rel_ba,
            lagna_harmony_score=lagna_harmony,
            d9_lagna_axis=d9_axis_label,
            d9_cross_overlays=d9_ab_items + d9_ba_items,
            d9_to_d9_links=d9_to_d9_links,
            d1_house_overlays=d1_overlays,
            d9_lock_score=d9_lock_score,
            cross_aspects=cross_aspects,
            chemistry_aspect_score=dom_scores["Chemistry"],
            emotional_aspect_score=dom_scores["Emotional"],
            dharmic_aspect_score=dom_scores["Growth & Dharma"],
            stability_aspect_score=dom_scores["Stability"],
            communication_aspect_score=dom_scores["Communication"],
            nodal_karmic_links=nodal_links,
            cross_ashtakavarga=cross_av,
            prakriti=prakriti,
            interactive_overlays_a_to_b=ov_ab,
            interactive_overlays_b_to_a=ov_ba,
        )
