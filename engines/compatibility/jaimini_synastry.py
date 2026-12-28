"""Layer 2 (Eye 2): Jaimini Soul-Bond Interlock (7-Chara-Karaka Standard).

Implements classical Jaimini Upadesha Sutras compatibility checks:
- Upapada Lagna (UL) to UL, Lagna, and Arudha Lagna (AL) relative axes
- Benefic/malefic planetary occupation & Rashi Drishti onto UL and 2nd-from-UL
- Atmakaraka (AK) <-> Darakaraka (DK) & Karakamsha (AK in D9) soul resonance
- A7 (Darapada) cross-chart romantic/partnership alignment
- Strictly order-invariant aggregate scores
"""

from typing import Dict, List, Set, Tuple

from core.constants import PlanetEnum, ZODIAC_SIGNS
from engines.compatibility.schemas import JaiminiLinkItem, JaiminiSynastryReport
from engines.dignity import DEBILITATION_SIGNS, EXALTATION_SIGNS, OWN_SIGNS
from engines.jaimini import ArudhaPadasResult, CharaKarakaSchemeResult, RashiDrishtiAspects
from engines.parashari import VargaChart
from schemas.models import UnifiedChartData


_BENEFICS: Set[PlanetEnum] = {PlanetEnum.JUPITER, PlanetEnum.VENUS, PlanetEnum.MOON, PlanetEnum.MERCURY}
_MALEFICS: Set[PlanetEnum] = {PlanetEnum.SATURN, PlanetEnum.MARS, PlanetEnum.RAHU, PlanetEnum.KETU, PlanetEnum.SUN}

_AXIS_SCORE_MAP: Dict[int, Tuple[str, str, float]] = {
    1: ("1/1 (Conjunct)", "Strong Resonance", 92.0),
    5: ("5/9 (Trine)", "Strong Resonance", 90.0),
    9: ("5/9 (Trine)", "Strong Resonance", 90.0),
    7: ("1/7 (Sama-Saptaka)", "Strong Resonance", 88.0),
    3: ("3/11 (Upachaya Growth)", "Supportive", 76.0),
    11: ("3/11 (Upachaya Growth)", "Supportive", 76.0),
    4: ("4/10 (Kendra)", "Supportive", 72.0),
    10: ("4/10 (Kendra)", "Supportive", 72.0),
    2: ("2/12 (Adjustment)", "Friction", 44.0),
    12: ("2/12 (Adjustment)", "Friction", 44.0),
    6: ("6/8 (Shadashtaka)", "Friction", 38.0),
    8: ("6/8 (Shadashtaka)", "Friction", 38.0),
}


def _house_offset(from_sign: int, to_sign: int) -> int:
    return ((to_sign - from_sign) % 12) + 1


def _sign_label(sign_id: int, sign_mode: str) -> str:
    return ZODIAC_SIGNS[sign_id]["english_name"] if sign_mode == "english" else ZODIAC_SIGNS[sign_id]["sanskrit_name"]


def _has_rashi_drishti_or_conj(src_sign: int, tgt_sign: int, rashi_map: Dict[int, List[int]]) -> bool:
    return src_sign == tgt_sign or tgt_sign in rashi_map.get(src_sign, [])


class JaiminiSynastryEngine:
    """Computes Eye 2: Jaimini Soul-Bond Interlock using the 7-Chara-Karaka standard."""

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
        rashi_drishti: RashiDrishtiAspects,
        sign_mode: str = "sanskrit",
    ) -> JaiminiSynastryReport:
        rashi_map = rashi_drishti.sign_aspects_map

        ak_a = karakas_a.by_role["AK"]
        dk_a = karakas_a.by_role["DK"]
        ak_b = karakas_b.by_role["AK"]
        dk_b = karakas_b.by_role["DK"]

        ul_a = arudhas_a.upapada_lagna
        al_a = arudhas_a.arudha_lagna
        a7_a = arudhas_a.by_house[7]

        ul_b = arudhas_b.upapada_lagna
        al_b = arudhas_b.arudha_lagna
        a7_b = arudhas_b.by_house[7]

        asc_a_sid = chart_a.angles.ascendant_sign.id
        asc_b_sid = chart_b.angles.ascendant_sign.id

        links: List[JaiminiLinkItem] = []

        # ------------------------------------------------------------------
        # 1. Upapada Lagna (UL) Relative Axes (UL-UL, UL-Lagna, UL-AL)
        # ------------------------------------------------------------------
        ul_ul_off = _house_offset(ul_a.sign_id, ul_b.sign_id)
        ul_ul_axis, ul_ul_qual, ul_ul_pts = _AXIS_SCORE_MAP[ul_ul_off]
        links.append(JaiminiLinkItem(
            category="Upapada Axis",
            title=f"Upapada-to-Upapada Axis: {ul_ul_axis}",
            quality=ul_ul_qual,  # type: ignore[arg-type]
            points=ul_ul_pts,
            detail=(
                f"Partner A UL ({_sign_label(ul_a.sign_id, sign_mode)}) and Partner B UL "
                f"({_sign_label(ul_b.sign_id, sign_mode)}) stand in {ul_ul_axis}, reflecting shared marital manifestation."
            ),
        ))

        ul_a_to_lagna_b_off = _house_offset(ul_a.sign_id, asc_b_sid)
        ul_a_lagna_b_axis, qual_ab, pts_ab = _AXIS_SCORE_MAP[ul_a_to_lagna_b_off]

        ul_b_to_lagna_a_off = _house_offset(ul_b.sign_id, asc_a_sid)
        ul_b_lagna_a_axis, qual_ba, pts_ba = _AXIS_SCORE_MAP[ul_b_to_lagna_a_off]

        # Order-invariant UL-to-Lagna average
        ul_lagna_avg = (pts_ab + pts_ba) / 2.0
        links.append(JaiminiLinkItem(
            category="Upapada Axis",
            title="UL ↔ Partner Lagna Manifestation Lock",
            quality=(
                "Strong Resonance" if ul_lagna_avg >= 82.0
                else ("Supportive" if ul_lagna_avg >= 66.0 else "Friction")
            ),
            points=round(ul_lagna_avg, 1),
            detail=(
                f"A's UL to B's Lagna is {ul_a_lagna_b_axis}; B's UL to A's Lagna is {ul_b_lagna_a_axis}. "
                "Trines (1/5/9) or 1/7 signify effortless recognition of the partner as a spouse."
            ),
        ))

        # UL-to-AL check (public harmony of marriage)
        ul_a_al_b_pts = _AXIS_SCORE_MAP[_house_offset(ul_a.sign_id, al_b.sign_id)][2]
        ul_b_al_a_pts = _AXIS_SCORE_MAP[_house_offset(ul_b.sign_id, al_a.sign_id)][2]
        ul_al_avg = (ul_a_al_b_pts + ul_b_al_a_pts) / 2.0

        # ------------------------------------------------------------------
        # 2. Cross-Chart Support to UL & 2nd-from-UL (Marital Sustenance)
        # ------------------------------------------------------------------
        def eval_ul_support(src_chart: UnifiedChartData, tgt_ul_sid: int) -> Tuple[float, str]:
            second_ul = (tgt_ul_sid % 12) + 1
            benefic_hits: List[str] = []
            malefic_hits: List[str] = []
            for p in _BENEFICS:
                p_sid = src_chart.planets[p].sign.id
                if _has_rashi_drishti_or_conj(p_sid, tgt_ul_sid, rashi_map) or _has_rashi_drishti_or_conj(p_sid, second_ul, rashi_map):
                    benefic_hits.append(p.value)
            for p in _MALEFICS:
                p_sid = src_chart.planets[p].sign.id
                if p_sid in (tgt_ul_sid, second_ul):
                    malefic_hits.append(p.value)
            score = 62.0 + len(benefic_hits) * 8.5 - len(malefic_hits) * 7.5
            score = max(30.0, min(96.0, score))
            summary = (
                f"Benefics ({', '.join(benefic_hits) or 'None'}) support UL/2nd-UL"
                + (f"; direct malefic touch from {', '.join(malefic_hits)}" if malefic_hits else "; no direct malefic disruption")
            )
            return score, summary

        sup_a_to_b, desc_sup_ab = eval_ul_support(chart_a, ul_b.sign_id)
        sup_b_to_a, desc_sup_ba = eval_ul_support(chart_b, ul_a.sign_id)
        ul_support_avg = (sup_a_to_b + sup_b_to_a) / 2.0

        # Direct natal UL occupation, Rashi Drishti & UL-Lord placement audit (Issue 9b + Bundle B)
        def eval_natal_ul_condition(chart: UnifiedChartData, ul_sid: int) -> Tuple[float, str, str]:
            occ_b = [p.value for p in _BENEFICS if chart.planets[p].sign.id == ul_sid]
            occ_m = [
                f"{p.value}{' [R]' if chart.planets[p].is_retrograde else ''}"
                for p in _MALEFICS
                if chart.planets[p].sign.id == ul_sid
            ]
            asp_m = [
                p.value
                for p in _MALEFICS
                if chart.planets[p].sign.id != ul_sid and ul_sid in rashi_map.get(chart.planets[p].sign.id, [])
            ]
            asp_b = [
                p.value
                for p in _BENEFICS
                if chart.planets[p].sign.id != ul_sid and ul_sid in rashi_map.get(chart.planets[p].sign.id, [])
            ]
            n_score = 68.0 + len(occ_b) * 10.0 + len(asp_b) * 4.0 - len(occ_m) * 14.0 - len(asp_m) * 5.0
            if any("[R]" in m for m in occ_m):
                n_score -= 5.0

            # UL-Lord dignity & placement modifier (-8 to +8)
            ul_lord: PlanetEnum = ZODIAC_SIGNS[ul_sid]["lord"]
            ul_lord_pos = chart.planets[ul_lord]
            l_sid = ul_lord_pos.sign.id
            h_from_lagna = _house_offset(chart.angles.ascendant_sign.id, l_sid)
            h_from_ul = _house_offset(ul_sid, l_sid)
            lord_mod = 0.0
            lord_tags: List[str] = []
            if h_from_lagna in (1, 4, 5, 7, 9, 10, 11) or h_from_ul in (1, 4, 5, 7, 9, 11):
                lord_mod += 6.0
            if h_from_lagna in (6, 8, 12) or h_from_ul in (6, 8, 12):
                lord_mod -= 6.0
            if l_sid == EXALTATION_SIGNS.get(ul_lord):
                lord_mod += 4.0
                lord_tags.append("Exalted")
            elif l_sid in OWN_SIGNS.get(ul_lord, []):
                lord_mod += 4.0
                lord_tags.append("Own")
            elif l_sid == DEBILITATION_SIGNS.get(ul_lord):
                lord_mod -= 5.0
                lord_tags.append("Debilitated")
            if ul_lord_pos.is_combust:
                lord_mod -= 5.0
                lord_tags.append("Combust")
            if ul_lord_pos.is_retrograde:
                lord_tags.append("Retrograde")

            lord_mod = max(-8.0, min(8.0, lord_mod))
            n_score = max(22.0, min(95.0, n_score + lord_mod))
            tag_str = f"{', '.join(lord_tags)}, " if lord_tags else ""
            lord_audit = f"UL Lord {ul_lord.value} in H{h_from_lagna}; {tag_str}H{h_from_ul} from UL"

            parts: List[str] = []
            if occ_m:
                parts.append(f"malefics in UL: {', '.join(occ_m)}")
            if occ_b:
                parts.append(f"benefics in UL: {', '.join(occ_b)}")
            if asp_m:
                parts.append(f"malefic Rashi Drishti: {', '.join(asp_m)}")
            if not parts:
                parts.append("clean / unoccupied")
            parts.append(lord_audit)
            return n_score, "; ".join(parts), lord_audit

        natal_ul_a, desc_ul_a, ul_lord_audit_a = eval_natal_ul_condition(chart_a, ul_a.sign_id)
        natal_ul_b, desc_ul_b, ul_lord_audit_b = eval_natal_ul_condition(chart_b, ul_b.sign_id)
        natal_ul_avg = (natal_ul_a + natal_ul_b) / 2.0

        # Close-Degree Chara Karaka Sensitivity (< 1.0° involving AK or DK — Zero-PII)
        karaka_sensitivity_notes: List[str] = []
        for p_lbl, k_res in (("Partner A", karakas_a), ("Partner B", karakas_b)):
            sorted_ks = sorted(k_res.karakas, key=lambda x: -x.effective_ranking_degree)
            for k1, k2 in zip(sorted_ks, sorted_ks[1:]):
                if k1.role_code in ("AK", "DK") or k2.role_code in ("AK", "DK"):
                    gap = abs(k1.intra_sign_degree - k2.intra_sign_degree)
                    if gap < 1.0:
                        karaka_sensitivity_notes.append(
                            f"{p_lbl}: {k1.role_code} ({k1.planet.value}) & {k2.role_code} ({k2.planet.value}) "
                            f"are within {gap:.2f}° — Jaimini Karaka roles are birth-time sensitive."
                        )

        links.append(JaiminiLinkItem(
            category="UL Support",
            title="Cross-Chart & Natal Upapada (UL) Health Audit",
            quality=(
                "Strong Resonance" if (ul_support_avg + natal_ul_avg) / 2.0 >= 76.0
                else ("Supportive" if (ul_support_avg + natal_ul_avg) / 2.0 >= 60.0 else "Friction")
            ),
            points=round((ul_support_avg + natal_ul_avg) / 2.0, 1),
            detail=(
                f"Cross A→B: {desc_sup_ab}. B→A: {desc_sup_ba}. "
                f"Natal UL A ({natal_ul_a:.0f}%): {desc_ul_a}. "
                f"Natal UL B ({natal_ul_b:.0f}%): {desc_ul_b}."
            ),
        ))

        ul_longevity_score = round(
            0.28 * ul_ul_pts + 0.24 * ul_lagna_avg + 0.10 * ul_al_avg + 0.16 * ul_support_avg + 0.22 * natal_ul_avg,
            1,
        )

        # ------------------------------------------------------------------
        # 3. AK <-> DK Soul-Bond Resonance
        # ------------------------------------------------------------------
        ak_dk_score = 56.0
        ak_dk_notes: List[str] = []

        # Direct planet match: A's AK == B's DK or B's AK == A's DK
        if ak_a.planet == dk_b.planet:
            ak_dk_score += 18.0
            ak_dk_notes.append(f"Partner A's Atmakaraka ({ak_a.planet.value}) matches Partner B's Darakaraka.")
        if ak_b.planet == dk_a.planet:
            ak_dk_score += 18.0
            ak_dk_notes.append(f"Partner B's Atmakaraka ({ak_b.planet.value}) matches Partner A's Darakaraka.")

        # Partner's Lagna/Moon sign matches other's DK sign or trine/Rashi Drishti
        for label_pair, p_lagna, p_moon, other_dk in (
            ("A↔B", asc_a_sid, chart_a.planets[PlanetEnum.MOON].sign.id, dk_b),
            ("B↔A", asc_b_sid, chart_b.planets[PlanetEnum.MOON].sign.id, dk_a),
        ):
            dk_off_lagna = _house_offset(other_dk.sign_id, p_lagna)
            dk_off_moon = _house_offset(other_dk.sign_id, p_moon)
            if dk_off_lagna in (1, 5, 7, 9):
                ak_dk_score += 8.5
                ak_dk_notes.append(f"{label_pair}: Lagna aligns with Partner's DK ({other_dk.planet.value}) via 1/5/7/9 axis.")
            elif _has_rashi_drishti_or_conj(p_lagna, other_dk.sign_id, rashi_map):
                ak_dk_score += 4.5
            if dk_off_moon in (1, 5, 7, 9):
                ak_dk_score += 7.0
                ak_dk_notes.append(f"{label_pair}: Moon resonates with Partner's DK sign ({_sign_label(other_dk.sign_id, sign_mode)}).")

        # AK-to-AK harmony (shared soul evolution)
        ak_ak_off = _house_offset(ak_a.sign_id, ak_b.sign_id)
        if ak_ak_off in (1, 5, 7, 9):
            ak_dk_score += 7.0
            ak_dk_notes.append(f"Both Atmakarakas ({ak_a.planet.value} & {ak_b.planet.value}) stand in harmonious {_AXIS_SCORE_MAP[ak_ak_off][0]}.")

        ak_dk_score = round(max(30.0, min(98.0, ak_dk_score)), 1)
        links.append(JaiminiLinkItem(
            category="AK-DK Soul Bond",
            title=f"Atmakaraka ({ak_a.planet.value}/{ak_b.planet.value}) ↔ Darakaraka ({dk_a.planet.value}/{dk_b.planet.value})",
            quality=(
                "Strong Resonance" if ak_dk_score >= 78.0
                else ("Supportive" if ak_dk_score >= 62.0 else "Neutral")
            ),
            points=ak_dk_score,
            detail=" ".join(ak_dk_notes) if ak_dk_notes else "Independent AK–DK signatures; bond grows through conscious shared dharma rather than automatic mirroring.",
        ))

        # ------------------------------------------------------------------
        # 4. Karakamsha (AK in D9) Cross-Alignment
        # ------------------------------------------------------------------
        kl_a = d9_a.planets[ak_a.planet].sign_id
        kl_b = d9_b.planets[ak_b.planet].sign_id
        kl_off = _house_offset(kl_a, kl_b)
        kl_axis, kl_qual, kl_pts = _AXIS_SCORE_MAP[kl_off]

        # Check if Karakamsha connects to partner's D9 Lagna or D9 DK
        kl_bonus = 0.0
        if _house_offset(kl_a, d9_b.ascendant.sign_id) in (1, 5, 7, 9):
            kl_bonus += 6.0
        if _house_offset(kl_b, d9_a.ascendant.sign_id) in (1, 5, 7, 9):
            kl_bonus += 6.0
        karakamsha_score = round(min(98.0, kl_pts + kl_bonus), 1)

        links.append(JaiminiLinkItem(
            category="Karakamsha",
            title=f"Karakamsha (Swamsha) Axis: {kl_axis}",
            quality=kl_qual if karakamsha_score < 82 else "Strong Resonance",  # type: ignore[arg-type]
            points=karakamsha_score,
            detail=(
                f"Partner A Karakamsha ({_sign_label(kl_a, sign_mode)}) and Partner B Karakamsha "
                f"({_sign_label(kl_b, sign_mode)}) form {kl_axis}, measuring deep spiritual & life-values alignment."
            ),
        ))

        soul_bond_score = round(0.55 * ak_dk_score + 0.45 * karakamsha_score, 1)

        # ------------------------------------------------------------------
        # 5. A7 (Darapada) Cross-Links (Romantic & Worldly Partnership)
        # ------------------------------------------------------------------
        a7_off = _house_offset(a7_a.sign_id, a7_b.sign_id)
        a7_axis, a7_qual, a7_base = _AXIS_SCORE_MAP[a7_off]
        a7_bonus = 0.0
        if _has_rashi_drishti_or_conj(chart_a.planets[PlanetEnum.VENUS].sign.id, a7_b.sign_id, rashi_map):
            a7_bonus += 6.5
        if _has_rashi_drishti_or_conj(chart_b.planets[PlanetEnum.VENUS].sign.id, a7_a.sign_id, rashi_map):
            a7_bonus += 6.5
        a7_score = round(min(98.0, a7_base + a7_bonus), 1)

        links.append(JaiminiLinkItem(
            category="A7 Darapada",
            title=f"Darapada (A7) Partnership Axis: {a7_axis}",
            quality=a7_qual if a7_score < 82 else "Strong Resonance",  # type: ignore[arg-type]
            points=a7_score,
            detail=(
                f"Partner A A7 ({_sign_label(a7_a.sign_id, sign_mode)}) and Partner B A7 "
                f"({_sign_label(a7_b.sign_id, sign_mode)}) stand in {a7_axis}"
                + (" with mutual Venus Rashi Drishti support." if a7_bonus >= 10 else ".")
            ),
        ))

        overall = round(0.42 * ul_longevity_score + 0.38 * soul_bond_score + 0.20 * a7_score, 1)

        return JaiminiSynastryReport(
            ak_a=ak_a.planet.value,
            dk_a=dk_a.planet.value,
            ul_a_sign=_sign_label(ul_a.sign_id, sign_mode),
            al_a_sign=_sign_label(al_a.sign_id, sign_mode),
            a7_a_sign=_sign_label(a7_a.sign_id, sign_mode),
            ak_b=ak_b.planet.value,
            dk_b=dk_b.planet.value,
            ul_b_sign=_sign_label(ul_b.sign_id, sign_mode),
            al_b_sign=_sign_label(al_b.sign_id, sign_mode),
            a7_b_sign=_sign_label(a7_b.sign_id, sign_mode),
            ul_to_ul_axis=ul_ul_axis,
            ul_a_to_lagna_b_axis=ul_a_lagna_b_axis,
            ul_b_to_lagna_a_axis=ul_b_lagna_a_axis,
            links=links,
            ul_lord_audit_a=ul_lord_audit_a,
            ul_lord_audit_b=ul_lord_audit_b,
            karaka_sensitivity_notes=karaka_sensitivity_notes,
            soul_bond_score=soul_bond_score,
            ul_longevity_score=ul_longevity_score,
            a7_chemistry_score=a7_score,
            overall_jaimini_score=overall,
        )
