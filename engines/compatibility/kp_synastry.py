"""Layer 2 (Eye 3): KP (Krishnamurti Paddhati) Stellar & Cuspal Synastry.

Implements canonical KP marriage compatibility logic:
- 7th, 5th, and 11th Cusp Sub-Lord (CSL) evaluation using BOTH the CSL and its
  Nakshatra (Star-Lord) across 4-Fold Significators (Levels A/B primary, C/D secondary),
  with explicit untenanted-planet detection
- Cross-Chart Stellar Resonance: checking whether Partner X's key anchors (Lagna,
  Moon, Venus, 7th CSL) land in the Star-Lord / Sub-Lord of benefic union significators
  (2, 5, 7, 9, 11) vs friction significators (1, 6, 8, 10, 12) in Partner Y's KP matrix
- Strictly order-invariant aggregate scores
"""

from typing import Dict, List, Set, Tuple

from core.constants import PlanetEnum
from engines.compatibility.schemas import (
    KPCuspPromiseProfile,
    KPStellarLinkItem,
    KPSynastryReport,
)
from engines.kp import KP4FoldSignificatorsMatrix, KPEngine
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

_UNION_HOUSES: Set[int] = {2, 7, 11}
_ROMANCE_BENEFIC_HOUSES: Set[int] = {2, 5, 7, 9, 11}
_FRICTION_HOUSES: Set[int] = {1, 6, 8, 10, 12}


def _find_untenanted_planets(chart: UnifiedChartData) -> Set[PlanetEnum]:
    """Identifies KP untenanted planets (no planet placed in their Nakshatra)."""
    star_lords_tenanted: Set[PlanetEnum] = set()
    for p in _CLASSICAL_9:
        kp_p = KPEngine.resolve_kp_sub(chart.planets[p].longitude)
        star_lords_tenanted.add(kp_p.star_lord)
    return {p for p in _CLASSICAL_9 if p not in star_lords_tenanted}


def _get_planet_houses(
    kp_matrix: KP4FoldSignificatorsMatrix,
    planet: PlanetEnum,
) -> Tuple[List[int], List[int]]:
    """Returns sorted (primary_AB_houses, secondary_CD_houses) for a planet."""
    sig = kp_matrix.planets_significations.get(planet, {})
    primary = sorted(set(sig.get("A", []) + sig.get("B", [])))
    secondary = sorted(set(sig.get("C", []) + sig.get("D", [])) - set(primary))
    return primary, secondary


def _evaluate_kp_promise(
    partner_label: str,
    chart: UnifiedChartData,
    kp_matrix: KP4FoldSignificatorsMatrix,
) -> KPCuspPromiseProfile:
    """Evaluates canonical KP 7th CSL + Star-Lord marriage promise."""
    cusps_by_num = {c.house_number: c for c in chart.placidus_houses}
    c7 = KPEngine.resolve_kp_sub(cusps_by_num[7].cusp_longitude)
    c5 = KPEngine.resolve_kp_sub(cusps_by_num[5].cusp_longitude)
    c11 = KPEngine.resolve_kp_sub(cusps_by_num[11].cusp_longitude)

    csl_7 = c7.sub_lord
    csl_7_pos_kp = KPEngine.resolve_kp_sub(chart.planets[csl_7].longitude)
    csl_7_star = csl_7_pos_kp.star_lord
    csl_7_sub = csl_7_pos_kp.sub_lord

    untenanted = _find_untenanted_planets(chart)
    is_untenanted = csl_7 in untenanted

    # Canonical KP rule: Star-Lord delivers the result; CSL itself is strongest when untenanted
    star_ab, star_cd = _get_planet_houses(kp_matrix, csl_7_star)
    self_ab, self_cd = _get_planet_houses(kp_matrix, csl_7)
    sub_ab, sub_cd = _get_planet_houses(kp_matrix, csl_7_sub)

    primary_combined = sorted(set(star_ab + (self_ab if is_untenanted else [])))
    secondary_combined = sorted(
        (set(star_cd) | set(self_ab) | set(self_cd) | set(sub_ab)) - set(primary_combined)
    )

    primary_has_union = bool(set(primary_combined).intersection(_UNION_HOUSES))
    primary_only_friction = bool(primary_combined) and set(primary_combined).issubset(_FRICTION_HOUSES)

    if not primary_has_union and primary_only_friction:
        # Canonical KP denial / obstruction emphasis: cap cleanly at <= 38%
        d_hits = len(set(primary_combined).intersection({6, 8, 12}))
        a_hits = len(set(primary_combined).intersection({1, 10}))
        base = max(22.0, 42.0 - d_hits * 5.0 - a_hits * 3.0)
        aux_bonus = 0.0
        if set(secondary_combined).intersection(_UNION_HOUSES):
            aux_bonus += 2.0
        for aux_csl in (c5.sub_lord, c11.sub_lord):
            aux_star = KPEngine.resolve_kp_sub(chart.planets[aux_csl].longitude).star_lord
            aux_ab, aux_cd = _get_planet_houses(kp_matrix, aux_star)
            if set(aux_ab + aux_cd).intersection(_UNION_HOUSES):
                aux_bonus += 1.0
        score = round(min(38.0, base + min(4.0, aux_bonus)), 1)
    else:
        score = 62.0
        # Primary (Star-Lord / untenanted CSL A&B) carries double weight
        for h in primary_combined:
            if h in _UNION_HOUSES:
                score += 11.0
            elif h in (5, 9):
                score += 6.0
            elif h in (6, 8, 12):
                score -= 7.5
            elif h in (1, 10):
                score -= 4.0

        for h in secondary_combined:
            if h in _UNION_HOUSES:
                score += 5.5
            elif h in (5, 9):
                score += 3.0
            elif h in (6, 8, 12):
                score -= 3.5

        # Check 5th & 11th CSL supporting fulfillment
        for aux_csl in (c5.sub_lord, c11.sub_lord):
            aux_star = KPEngine.resolve_kp_sub(chart.planets[aux_csl].longitude).star_lord
            aux_ab, aux_cd = _get_planet_houses(kp_matrix, aux_star)
            if set(aux_ab + aux_cd).intersection(_UNION_HOUSES):
                score += 3.5

        score = round(max(22.0, min(96.0, score)), 1)

    if score >= 78.0:
        grade = "Strong Union"
        interp = (
            f"7th CSL {csl_7.value} (in Star of {csl_7_star.value}) strongly connects to union houses "
            f"(2/7/11), indicating clear promise of enduring partnership."
        )
    elif score >= 63.0:
        grade = "Supportive"
        interp = (
            f"7th CSL {csl_7.value} (Star Lord {csl_7_star.value}) offers constructive marital promise "
            "with balanced harmony and realistic adjustments."
        )
    elif score >= 48.0:
        grade = "Mixed / Delayed"
        interp = (
            f"7th CSL {csl_7.value} (Star Lord {csl_7_star.value}) blends union indicators with autonomy/delay "
            "houses — thrives on patience and clear expectations."
        )
    else:
        grade = "Friction-Prone"
        interp = (
            f"7th CSL {csl_7.value} (Star Lord {csl_7_star.value}) emphasizes 1/6/10/12 detachment/friction houses — "
            "deliberate commitment and strong D9/UL anchors are essential."
        )

    return KPCuspPromiseProfile(
        partner_label=partner_label,
        csl_7th=csl_7.value,
        csl_7th_star_lord=csl_7_star.value,
        csl_7th_sub_lord=csl_7_sub.value,
        csl_7th_primary_houses=primary_combined,
        csl_7th_secondary_houses=secondary_combined,
        csl_7th_is_untenanted=is_untenanted,
        csl_5th=c5.sub_lord.value,
        csl_11th=c11.sub_lord.value,
        promise_grade=grade,  # type: ignore[arg-type]
        promise_score=score,
        interpretation=interp,
    )


def _evaluate_cross_stellar_direction(
    source_partner: str,
    src_chart: UnifiedChartData,
    tgt_kp: KP4FoldSignificatorsMatrix,
) -> Tuple[List[KPStellarLinkItem], float]:
    """Checks how Source's key anchors' Star-Lord & Sub-Lord signify houses in Target's KP matrix."""
    cusp_7 = next(c for c in src_chart.placidus_houses if c.house_number == 7)
    anchors: List[Tuple[str, float, float]] = [
        ("Lagna", src_chart.angles.ascendant, 1.15),
        ("Moon", src_chart.planets[PlanetEnum.MOON].longitude, 1.25),
        ("Venus", src_chart.planets[PlanetEnum.VENUS].longitude, 1.10),
        ("7th Cusp", cusp_7.cusp_longitude, 1.20),
    ]

    links: List[KPStellarLinkItem] = []
    weighted = 0.0
    tot_w = 0.0

    for anchor_name, lon, w in anchors:
        kp_res = KPEngine.resolve_kp_sub(lon)
        star_ab, star_cd = _get_planet_houses(tgt_kp, kp_res.star_lord)
        sub_ab, sub_cd = _get_planet_houses(tgt_kp, kp_res.sub_lord)

        star_all = sorted(set(star_ab + star_cd))
        sub_all = sorted(set(sub_ab + sub_cd))

        union_hits = len(set(star_all).intersection(_ROMANCE_BENEFIC_HOUSES)) * 1.2 + len(set(sub_all).intersection(_ROMANCE_BENEFIC_HOUSES)) * 1.0
        friction_hits = len(set(star_all).intersection({6, 8, 12})) * 1.1 + len(set(sub_all).intersection({6, 8, 12})) * 0.9

        pts = max(25.0, min(96.0, 62.0 + union_hits * 7.5 - friction_hits * 6.5))
        weighted += pts * w
        tot_w += w

        if pts >= 78.0:
            qual = "High Synergy"
            detail = f"{anchor_name} (Star {kp_res.star_lord.value} / Sub {kp_res.sub_lord.value}) strongly triggers Partner's union & fulfillment houses."
        elif pts >= 62.0:
            qual = "Supportive"
            detail = f"{anchor_name} connects constructively with Partner's KP significators."
        elif pts >= 48.0:
            qual = "Neutral"
            detail = f"{anchor_name} triggers mixed partnership and worldly effort houses in Partner's KP matrix."
        else:
            qual = "Friction"
            detail = f"{anchor_name} activates Partner's 6/8/12 friction significators — watch for misunderstandings around this theme."

        links.append(KPStellarLinkItem(
            source_partner=source_partner,  # type: ignore[arg-type]
            anchor_point=anchor_name,
            star_lord=kp_res.star_lord.value,
            sub_lord=kp_res.sub_lord.value,
            target_signified_houses_star=star_all,
            target_signified_houses_sub=sub_all,
            quality=qual,  # type: ignore[arg-type]
            detail=detail,
        ))

    return links, weighted / (tot_w or 1.0)


class KPSynastryEngine:
    """Computes Eye 3: KP 7th CSL Promise Alignment & Cross-Chart Stellar Resonance."""

    @classmethod
    def evaluate(
        cls,
        chart_a: UnifiedChartData,
        chart_b: UnifiedChartData,
        kp_a: KP4FoldSignificatorsMatrix,
        kp_b: KP4FoldSignificatorsMatrix,
        label_a: str = "Partner A",
        label_b: str = "Partner B",
    ) -> KPSynastryReport:
        prom_a = _evaluate_kp_promise(label_a, chart_a, kp_a)
        prom_b = _evaluate_kp_promise(label_b, chart_b, kp_b)

        # Order-invariant cuspal alignment (reward both strong + harmonious symmetry)
        avg_promise = (prom_a.promise_score + prom_b.promise_score) / 2.0
        gap_penalty = abs(prom_a.promise_score - prom_b.promise_score) * 0.15
        cuspal_alignment = round(max(24.0, min(96.0, avg_promise - gap_penalty)), 1)

        links_ab, score_ab = _evaluate_cross_stellar_direction("A", chart_a, kp_b)
        links_ba, score_ba = _evaluate_cross_stellar_direction("B", chart_b, kp_a)
        stellar_synergy = round((score_ab + score_ba) / 2.0, 1)

        overall = round(0.48 * cuspal_alignment + 0.52 * stellar_synergy, 1)

        return KPSynastryReport(
            promise_a=prom_a,
            promise_b=prom_b,
            stellar_links=links_ab + links_ba,
            cuspal_alignment_score=cuspal_alignment,
            stellar_synergy_score=stellar_synergy,
            overall_kp_score=overall,
        )
