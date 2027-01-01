"""Layer 3: 15-Year Temporal Dasha & Slow-Transit Synchronization Engine.

Evaluates couple compatibility dynamically over a 15-year forward horizon:
- Parallel Vimshottari Mahadasha + Antardasha ribbons for Partner A and Partner B
- Jaimini Chara Dasha active sign overlays
- Fast monthly (180-point) direct pyswisseph slow-transit sampling (Jupiter, Saturn,
  Rahu, Ketu) for Sade Sati, Ashtama Shani, and Jupiter-Saturn double transits (< 10 ms)
- Automated detection of Dasha-Sandhi Alerts, Stress Convergence, Anchor Windows,
  and Golden Union / Milestone Windows
- Strictly order-invariant aggregate score with fair Dasha-Sandhi moderation
"""

from datetime import datetime, timedelta
from typing import Dict, List, Optional, Set, Tuple
from zoneinfo import ZoneInfo

import swisseph as swe

from core.astro_utils import normalize_degrees
from core.ephemeris import SWE_LOCK
from core.constants import (
    AyanamshaType,
    NodeType,
    PlanetEnum,
    SWE_FLG_SIDEREAL,
    SWE_FLG_SWIEPH,
    SWE_JUPITER,
    SWE_MEAN_NODE,
    SWE_SATURN,
    SWE_SIDM_FAGAN_BRADLEY,
    SWE_SIDM_KRISHNAMURTI,
    SWE_SIDM_LAHIRI,
    SWE_SIDM_RAMAN,
    SWE_SIDM_YUKTESHWAR,
    SWE_TRUE_NODE,
    ZODIAC_SIGNS,
)
from engines.compatibility.schemas import (
    DashaRibbonSegment,
    PartnerSaturnPhaseProfile,
    SaturnPhaseWindow,
    TemporalEventItem,
    TemporalSyncReport,
)
from engines.functional import FunctionalNatureEnum, FunctionalReport
from engines.jaimini import ArudhaPadasResult, CharaDashaResult, CharaKarakaSchemeResult
from engines.kp import KP4FoldSignificatorsMatrix
from engines.parashari import VimshottariDashaTree
from schemas.models import UnifiedChartData


_AYANAMSHA_TO_SWE: Dict[AyanamshaType, int] = {
    AyanamshaType.LAHIRI: SWE_SIDM_LAHIRI,
    AyanamshaType.KRISHNAMURTI: SWE_SIDM_KRISHNAMURTI,
    AyanamshaType.RAMAN: SWE_SIDM_RAMAN,
    AyanamshaType.YUKTESHWAR: SWE_SIDM_YUKTESHWAR,
    AyanamshaType.FAGAN_BRADLEY: SWE_SIDM_FAGAN_BRADLEY,
}


def _house_offset(from_sign: int, to_sign: int) -> int:
    return ((to_sign - from_sign) % 12) + 1


def _julian_day_utc(dt: datetime) -> float:
    utc_dt = dt.astimezone(ZoneInfo("UTC")) if dt.tzinfo else dt.replace(tzinfo=ZoneInfo("UTC"))
    dec_hour = utc_dt.hour + utc_dt.minute / 60.0 + utc_dt.second / 3600.0
    return float(swe.julday(utc_dt.year, utc_dt.month, utc_dt.day, dec_hour))


def _sample_slow_transits(
    start_dt: datetime,
    months: int,
    ayanamsha: AyanamshaType,
    node_type: NodeType,
) -> List[Tuple[datetime, Dict[str, int]]]:
    """Samples monthly sidereal signs for Jupiter, Saturn, Rahu, and Ketu via C-bindings."""
    is_tropical = ayanamsha == AyanamshaType.TROPICAL
    flags = SWE_FLG_SWIEPH if is_tropical else (SWE_FLG_SWIEPH | SWE_FLG_SIDEREAL)
    node_id = SWE_TRUE_NODE if node_type == NodeType.TRUE else SWE_MEAN_NODE
    checkpoints: List[Tuple[datetime, Dict[str, int]]] = []

    with SWE_LOCK:
        if not is_tropical:
            swe.set_sid_mode(_AYANAMSHA_TO_SWE.get(ayanamsha, SWE_SIDM_LAHIRI))

        for m_idx in range(months):
            dt = start_dt + timedelta(days=int(round(m_idx * 30.4375)))
            jd = _julian_day_utc(dt)

            jup_lon = normalize_degrees(swe.calc_ut(jd, SWE_JUPITER, flags)[0][0])
            sat_lon = normalize_degrees(swe.calc_ut(jd, SWE_SATURN, flags)[0][0])
            rahu_lon = normalize_degrees(swe.calc_ut(jd, node_id, flags)[0][0])
            ketu_lon = normalize_degrees(rahu_lon + 180.0)

            checkpoints.append((
                dt,
                {
                    "Jupiter": int(jup_lon // 30.0) + 1,
                    "Saturn": int(sat_lon // 30.0) + 1,
                    "Rahu": int(rahu_lon // 30.0) + 1,
                    "Ketu": int(ketu_lon // 30.0) + 1,
                },
            ))

    return checkpoints


def _find_vimshottari_at(
    dashas: VimshottariDashaTree,
    dt: datetime,
) -> Tuple[Optional[PlanetEnum], Optional[PlanetEnum]]:
    last_md = dashas.mahadashas[-1] if dashas.mahadashas else None
    for md in dashas.mahadashas:
        is_last_md = (md is last_md)
        if md.start_date <= dt < md.end_date or (is_last_md and dt == md.end_date):
            last_ad = md.antardashas[-1] if md.antardashas else None
            for ad in md.antardashas:
                is_last_ad = (ad is last_ad)
                if ad.start_date <= dt < ad.end_date or (is_last_ad and dt == ad.end_date):
                    return md.lord, ad.lord
            return md.lord, None
    return None, None


def _find_chara_md_at(chara: CharaDashaResult, dt: datetime) -> Tuple[Optional[int], str]:
    last_md = chara.mahadashas[-1] if chara.mahadashas else None
    for md in chara.mahadashas:
        if md.start_date <= dt < md.end_date or (md is last_md and dt == md.end_date):
            return md.sign_id, md.sign_name
    return None, ""


def _find_chara_ad_at(chara: CharaDashaResult, dt: datetime) -> Optional[int]:
    last_md = chara.mahadashas[-1] if chara.mahadashas else None
    for md in chara.mahadashas:
        if md.start_date <= dt < md.end_date or (md is last_md and dt == md.end_date):
            last_ad = md.antardashas[-1] if md.antardashas else None
            for ad in md.antardashas:
                if ad.start_date <= dt < ad.end_date or (ad is last_ad and dt == ad.end_date):
                    return ad.sign_id
            return md.sign_id
    return None


def _evaluate_planet_tone(
    planet: Optional[PlanetEnum],
    func_report: FunctionalReport,
    kp_matrix: KP4FoldSignificatorsMatrix,
) -> int:
    """Returns +1 (Benefic), 0 (Neutral), or -1 (Challenging) for an active Dasha lord."""
    if planet is None:
        return 0
    prof = func_report.profiles.get(planet.value)
    score = 0
    if prof:
        if prof.is_yogakaraka or prof.primary_role == FunctionalNatureEnum.FUNCTIONAL_BENEFIC:
            score += 2
        elif prof.primary_role == FunctionalNatureEnum.FUNCTIONAL_MALEFIC:
            score -= 2
        elif prof.primary_role == FunctionalNatureEnum.MARAKA:
            score -= 1

    sig = kp_matrix.planets_significations.get(planet, {})
    houses: Set[int] = set()
    for lvl in ("A", "B", "C", "D"):
        houses.update(sig.get(lvl, []))
    if houses.intersection({2, 5, 7, 9, 11}):
        score += 1
    if houses.intersection({6, 8, 12}) and not houses.intersection({2, 7, 11}):
        score -= 2

    if score >= 1:
        return 1
    if score <= -2:
        return -1
    return 0


def _is_sade_sati_or_ashtama(moon_sign_id: int, saturn_sign_id: int) -> bool:
    off = _house_offset(moon_sign_id, saturn_sign_id)
    return off in (12, 1, 2, 8)


def _is_double_transit_union(
    chart: UnifiedChartData,
    ul_sign_id: int,
    jup_sign: int,
    sat_sign: int,
) -> bool:
    """Checks Jupiter + Saturn double transit onto 7th house, 7th lord sign, or UL."""
    asc_sid = chart.angles.ascendant_sign.id
    seventh_sid = ((asc_sid - 1 + 6) % 12) + 1
    seventh_lord = ZODIAC_SIGNS[seventh_sid]["lord"]
    sl_sid = chart.planets[seventh_lord].sign.id
    targets = {seventh_sid, sl_sid, ul_sign_id}

    jup_aspects = {((jup_sign - 1 + off) % 12) + 1 for off in (0, 4, 6, 8)}
    sat_aspects = {((sat_sign - 1 + off) % 12) + 1 for off in (0, 2, 6, 9)}
    return bool(targets.intersection(jup_aspects)) and bool(targets.intersection(sat_aspects))


def _is_md_union_background(
    md: Optional[PlanetEnum],
    chara_md_sid: Optional[int],
    chart: UnifiedChartData,
    ul_sign_id: int,
    dk_sign_id: int,
    kp_matrix: KP4FoldSignificatorsMatrix,
) -> bool:
    """True when the multi-year Mahadasha carries background union potential (non-actionable alone)."""
    asc_sid = chart.angles.ascendant_sign.id
    seventh_sid = ((asc_sid - 1 + 6) % 12) + 1
    kp_ok = False
    if md is not None:
        sig = kp_matrix.planets_significations.get(md, {})
        all_h = set(sig.get("A", []) + sig.get("B", []) + sig.get("C", []) + sig.get("D", []))
        kp_ok = len(all_h.intersection({2, 7, 11})) >= 2
    chara_ok = chara_md_sid in (seventh_sid, ul_sign_id, dk_sign_id) if chara_md_sid else False
    return kp_ok or chara_ok


def _is_ad_union_trigger(
    ad: Optional[PlanetEnum],
    chara_ad_sid: Optional[int],
    chart: UnifiedChartData,
    ul_sign_id: int,
    dk_sign_id: int,
    kp_matrix: KP4FoldSignificatorsMatrix,
) -> bool:
    """Actionable union trigger strictly at Antardasha granularity (KP 2-7-11 AD or Chara AD)."""
    asc_sid = chart.angles.ascendant_sign.id
    seventh_sid = ((asc_sid - 1 + 6) % 12) + 1
    kp_union = False
    if ad is not None:
        sig = kp_matrix.planets_significations.get(ad, {})
        all_h = set(sig.get("A", []) + sig.get("B", []) + sig.get("C", []) + sig.get("D", []))
        kp_union = len(all_h.intersection({2, 7, 11})) >= 2
    chara_union = chara_ad_sid in (seventh_sid, ul_sign_id, dk_sign_id) if chara_ad_sid else False
    return kp_union or chara_union


def _build_ribbon_segments(
    checkpoints: List[Tuple[datetime, Dict[str, int]]],
    dashas: VimshottariDashaTree,
    chara: CharaDashaResult,
    chart: UnifiedChartData,
    func_report: FunctionalReport,
    kp_matrix: KP4FoldSignificatorsMatrix,
    window_start: datetime,
    window_end: datetime,
    sign_mode: str = "sanskrit",
) -> Tuple[List[DashaRibbonSegment], List[int], List[bool]]:
    """Builds compact visual ribbon segments & monthly tone/sade-sati arrays."""
    total_days = max((window_end - window_start).days, 1)
    moon_sid = chart.planets[PlanetEnum.MOON].sign.id

    monthly_tones: List[int] = []
    monthly_sade: List[bool] = []
    raw_blocks: List[Dict] = []

    for dt, trans in checkpoints:
        md, ad = _find_vimshottari_at(dashas, dt)
        c_sid, c_name = _find_chara_md_at(chara, dt)
        c_label = _sign_label_t(c_sid, sign_mode) if c_sid else c_name
        md_tone = _evaluate_planet_tone(md, func_report, kp_matrix)
        ad_tone = _evaluate_planet_tone(ad, func_report, kp_matrix)
        sade = _is_sade_sati_or_ashtama(moon_sid, trans["Saturn"])

        combined = md_tone + ad_tone - (1 if sade else 0)
        if combined >= 1:
            tone_int = 1
            tone_label = "Benefic"
        elif combined <= -2:
            tone_int = -1
            tone_label = "Challenging"
        else:
            tone_int = 0
            tone_label = "Neutral"

        monthly_tones.append(tone_int)
        monthly_sade.append(sade)

        md_str = md.value if md else "-"
        ad_str = ad.value if ad else "-"
        if raw_blocks and raw_blocks[-1]["lord"] == md_str and raw_blocks[-1]["sub_lord"] == ad_str:
            raw_blocks[-1]["end_dt"] = dt + timedelta(days=30)
            raw_blocks[-1]["sade"] = raw_blocks[-1]["sade"] or sade
        else:
            raw_blocks.append({
                "lord": md_str,
                "sub_lord": ad_str,
                "start_dt": dt,
                "end_dt": dt + timedelta(days=30),
                "tone": tone_label,
                "chara_md": c_label,
                "sade": sade,
            })

    segments: List[DashaRibbonSegment] = []
    for blk in raw_blocks:
        s_dt = max(window_start, blk["start_dt"])
        e_dt = min(window_end, blk["end_dt"])
        start_pct = round(max(0.0, min(100.0, ((s_dt - window_start).days / total_days) * 100.0)), 2)
        width_pct = round(max(0.5, min(100.0 - start_pct, ((e_dt - s_dt).days / total_days) * 100.0)), 2)
        segments.append(DashaRibbonSegment(
            lord=blk["lord"],
            sub_lord=blk["sub_lord"],
            start_date=s_dt.strftime("%Y-%m-%d"),
            end_date=e_dt.strftime("%Y-%m-%d"),
            start_pct=start_pct,
            width_pct=width_pct,
            tone=blk["tone"],
            chara_md=blk["chara_md"],
            sade_sati_active=blk["sade"],
        ))

    return segments, monthly_tones, monthly_sade


def _extract_contiguous_index_runs(
    flags: List[bool],
    min_months: int = 3,
) -> List[Tuple[int, int]]:
    """Extracts inclusive (start_idx, end_idx) runs of True flags lasting at least `min_months`."""
    runs: List[Tuple[int, int]] = []
    start_idx: Optional[int] = None
    for i, val in enumerate(flags):
        if val and start_idx is None:
            start_idx = i
        elif not val and start_idx is not None:
            if (i - start_idx) >= min_months:
                runs.append((start_idx, i - 1))
            start_idx = None
    if start_idx is not None and (len(flags) - start_idx) >= min_months:
        runs.append((start_idx, len(flags) - 1))
    return runs


def _extract_contiguous_runs(
    flags: List[bool],
    checkpoints: List[Tuple[datetime, Dict[str, int]]],
    min_months: int = 3,
) -> List[Tuple[datetime, datetime, int]]:
    """Extracts contiguous runs of True flags lasting at least `min_months`."""
    return [
        (checkpoints[s_i][0], checkpoints[e_i][0] + timedelta(days=30), e_i - s_i + 1)
        for s_i, e_i in _extract_contiguous_index_runs(flags, min_months=min_months)
    ]


def _format_partner_stress_tags(
    run_indices: List[int],
    checkpoints: List[Tuple[datetime, Dict[str, int]]],
    tags_at: List[List[str]],
) -> List[str]:
    """Formats distinct stressor tags across a run, date-scoping any partial-span tag."""
    total = len(run_indices)
    seen: Dict[str, List[int]] = {}
    for pos, idx in enumerate(run_indices):
        for tag in tags_at[idx]:
            seen.setdefault(tag, []).append(pos)

    out: List[str] = []
    for tag, positions in seen.items():
        if len(positions) >= total - 1:
            out.append(tag)
        else:
            first_ym = checkpoints[run_indices[positions[0]]][0].strftime("%Y-%m")
            last_ym = checkpoints[run_indices[positions[-1]]][0].strftime("%Y-%m")
            out.append(f"{tag} ({first_ym}→{last_ym})")
    return out


def _format_stress_drivers(
    start_idx: int,
    end_idx: int,
    checkpoints: List[Tuple[datetime, Dict[str, int]]],
    stress_tags_a_at: List[List[str]],
    stress_tags_b_at: List[List[str]],
    stress_dual_dasha_at: List[bool],
) -> str:
    """Produces a date-scoped description of all stressors active within a Stress Convergence run."""
    run_indices = list(range(start_idx, end_idx + 1))
    total = len(run_indices)
    parts: List[str] = []

    a_active = _format_partner_stress_tags(run_indices, checkpoints, stress_tags_a_at)
    b_active = _format_partner_stress_tags(run_indices, checkpoints, stress_tags_b_at)
    has_dual_lunar = any(bool(stress_tags_a_at[i]) and bool(stress_tags_b_at[i]) for i in run_indices)

    if has_dual_lunar:
        parts.append(f"A: {', '.join(a_active)} & B: {', '.join(b_active)}")
    else:
        if any(len(stress_tags_a_at[i]) >= 2 for i in run_indices):
            parts.append(f"Stacked lunar pressure on A ({', '.join(a_active)})")
        if any(len(stress_tags_b_at[i]) >= 2 for i in run_indices):
            parts.append(f"Stacked lunar pressure on B ({', '.join(b_active)})")

    dasha_pos = [pos for pos, idx in enumerate(run_indices) if stress_dual_dasha_at[idx]]
    if dasha_pos:
        if len(dasha_pos) >= total - 1:
            parts.append("concurrent demanding 6/8/12 Dashas")
        else:
            first_ym = checkpoints[run_indices[dasha_pos[0]]][0].strftime("%Y-%m")
            last_ym = checkpoints[run_indices[dasha_pos[-1]]][0].strftime("%Y-%m")
            parts.append(f"concurrent demanding 6/8/12 Dashas ({first_ym}→{last_ym})")

    return "; ".join(parts) or "concurrent demanding Dashas or lunar transits"


_SATURN_PHASE_MAP: Dict[int, str] = {
    12: "Sade Sati — Rising (12th)",
    1: "Sade Sati — Peak (1st)",
    2: "Sade Sati — Setting (2nd)",
    4: "Kantak Shani (4th)",
    8: "Ashtama Shani (8th)",
}


def _sign_label_t(sign_id: int, sign_mode: str) -> str:
    return ZODIAC_SIGNS[sign_id]["english_name"] if sign_mode == "english" else ZODIAC_SIGNS[sign_id]["sanskrit_name"]


def _build_saturn_phase_profile(
    partner_label: str,
    chart: UnifiedChartData,
    checkpoints: List[Tuple[datetime, Dict[str, int]]],
    sign_mode: str,
) -> PartnerSaturnPhaseProfile:
    """Extracts current & upcoming Sade Sati / Ashtama Shani phase windows from monthly checkpoints."""
    moon_sid = chart.planets[PlanetEnum.MOON].sign.id
    cur_sat_sid = checkpoints[0][1]["Saturn"]
    cur_off = _house_offset(moon_sid, cur_sat_sid)
    cur_status = _SATURN_PHASE_MAP.get(cur_off, "Clear")

    windows: List[SaturnPhaseWindow] = []
    cur_phase: Optional[str] = None
    start_idx = 0

    for i, (dt, trans) in enumerate(checkpoints):
        off = _house_offset(moon_sid, trans["Saturn"])
        ph = _SATURN_PHASE_MAP.get(off, "Clear")
        if ph != cur_phase:
            if cur_phase is not None and cur_phase != "Clear":
                length = i - start_idx
                if length >= 2:
                    windows.append(SaturnPhaseWindow(
                        phase=cur_phase,  # type: ignore[arg-type]
                        start_date=checkpoints[start_idx][0].strftime("%Y-%m-%d"),
                        end_date=(checkpoints[i - 1][0] + timedelta(days=30)).strftime("%Y-%m-%d"),
                        months=length,
                        is_active_now=(start_idx == 0),
                    ))
            cur_phase = ph
            start_idx = i

    if cur_phase is not None and cur_phase != "Clear":
        length = len(checkpoints) - start_idx
        if length >= 2:
            windows.append(SaturnPhaseWindow(
                phase=cur_phase,  # type: ignore[arg-type]
                start_date=checkpoints[start_idx][0].strftime("%Y-%m-%d"),
                end_date=(checkpoints[-1][0] + timedelta(days=30)).strftime("%Y-%m-%d"),
                months=length,
                is_active_now=(start_idx == 0),
            ))

    return PartnerSaturnPhaseProfile(
        partner_label=partner_label,
        moon_sign=_sign_label_t(moon_sid, sign_mode),
        current_saturn_sign=_sign_label_t(cur_sat_sid, sign_mode),
        current_house_from_moon=cur_off,
        current_status=cur_status,  # type: ignore[arg-type]
        upcoming_windows=windows,
    )


class TemporalSyncEngine:
    """Computes Layer 3: 15-Year Synchronized Dasha & Slow-Transit Timeline."""

    @classmethod
    def evaluate(
        cls,
        chart_a: UnifiedChartData,
        chart_b: UnifiedChartData,
        dashas_a: VimshottariDashaTree,
        dashas_b: VimshottariDashaTree,
        chara_a: CharaDashaResult,
        chara_b: CharaDashaResult,
        func_a: FunctionalReport,
        func_b: FunctionalReport,
        kp_a: KP4FoldSignificatorsMatrix,
        kp_b: KP4FoldSignificatorsMatrix,
        karakas_a: CharaKarakaSchemeResult,
        karakas_b: CharaKarakaSchemeResult,
        arudhas_a: ArudhaPadasResult,
        arudhas_b: ArudhaPadasResult,
        reference_dt: Optional[datetime] = None,
        horizon_years: int = 15,
        label_a: str = "Partner A",
        label_b: str = "Partner B",
        sign_mode: str = "sanskrit",
    ) -> TemporalSyncReport:
        now_utc = reference_dt or datetime.now(ZoneInfo("UTC"))
        if now_utc.tzinfo is None:
            now_utc = now_utc.replace(tzinfo=ZoneInfo("UTC"))
        else:
            now_utc = now_utc.astimezone(ZoneInfo("UTC"))

        window_start = now_utc
        window_end = window_start + timedelta(days=int(round(horizon_years * 365.2425)))
        total_months = horizon_years * 12

        checkpoints = _sample_slow_transits(
            start_dt=window_start,
            months=total_months,
            ayanamsha=chart_a.ayanamsha_name,
            node_type=chart_a.input_data.node_type,
        )

        ribbon_a, tones_a, sade_a = _build_ribbon_segments(
            checkpoints, dashas_a, chara_a, chart_a, func_a, kp_a, window_start, window_end, sign_mode=sign_mode
        )
        ribbon_b, tones_b, sade_b = _build_ribbon_segments(
            checkpoints, dashas_b, chara_b, chart_b, func_b, kp_b, window_start, window_end, sign_mode=sign_mode
        )

        # Current active periods snapshot
        cur_md_a, cur_ad_a = _find_vimshottari_at(dashas_a, window_start)
        cur_md_b, cur_ad_b = _find_vimshottari_at(dashas_b, window_start)
        cur_c_sid_a, cur_chara_a_raw = _find_chara_md_at(chara_a, window_start)
        cur_c_sid_b, cur_chara_b_raw = _find_chara_md_at(chara_b, window_start)
        cur_chara_a = _sign_label_t(cur_c_sid_a, sign_mode) if cur_c_sid_a else cur_chara_a_raw
        cur_chara_b = _sign_label_t(cur_c_sid_b, sign_mode) if cur_c_sid_b else cur_chara_b_raw

        current_dasha_a = f"{cur_md_a.value if cur_md_a else '-'} → {cur_ad_a.value if cur_ad_a else '-'}"
        current_dasha_b = f"{cur_md_b.value if cur_md_b else '-'} → {cur_ad_b.value if cur_ad_b else '-'}"

        events: List[TemporalEventItem] = []

        # ------------------------------------------------------------------
        # 1. Dasha-Sandhi Alerts (Joint <=365d + Individual ±180d buffer)
        # ------------------------------------------------------------------
        _VIMSHOTTARI_CYCLE: Tuple[str, ...] = (
            "Ketu", "Venus", "Sun", "Moon", "Mars", "Rahu", "Jupiter", "Saturn", "Mercury"
        )

        def _next_vimshottari_lord(lord_name: str) -> str:
            if lord_name in _VIMSHOTTARI_CYCLE:
                return _VIMSHOTTARI_CYCLE[(_VIMSHOTTARI_CYCLE.index(lord_name) + 1) % 9]
            return "-"

        def _collect_md_switches(
            dashas: VimshottariDashaTree,
            chara: CharaDashaResult,
        ) -> List[Dict]:
            lo = window_start - timedelta(days=180)
            hi = window_end + timedelta(days=180)
            chara_ends = [m.end_date for m in chara.mahadashas]
            out: List[Dict] = []
            for idx_m, md in enumerate(dashas.mahadashas):
                if lo <= md.end_date <= hi:
                    next_lord = (
                        dashas.mahadashas[idx_m + 1].lord.value
                        if idx_m + 1 < len(dashas.mahadashas)
                        else _next_vimshottari_lord(md.lord.value)
                    )
                    near_chara = any(abs((ce - md.end_date).days) <= 180 for ce in chara_ends)
                    out.append({
                        "dt": md.end_date,
                        "old_lord": md.lord.value,
                        "new_lord": next_lord,
                        "near_chara": near_chara,
                        "paired": False,
                    })
            return out

        _MAJOR_SANDHI_PAIRS = {
            ("Rahu", "Jupiter"), ("Saturn", "Mercury"), ("Ketu", "Venus"), ("Venus", "Sun")
        }

        switches_a = _collect_md_switches(dashas_a, chara_a)
        switches_b = _collect_md_switches(dashas_b, chara_b)
        sandhi_penalty = 0.0

        # Optimally & order-invariantly pair overlapping joint MD transitions within 365 days
        cand_pairs: List[Tuple[int, datetime, datetime, int, int]] = []
        for ia, sa in enumerate(switches_a):
            for ib, sb in enumerate(switches_b):
                gap_days = abs((sa["dt"] - sb["dt"]).days)
                if gap_days <= 365:
                    cand_pairs.append((gap_days, min(sa["dt"], sb["dt"]), max(sa["dt"], sb["dt"]), ia, ib))
        cand_pairs.sort(key=lambda item: (item[0], item[1], item[2]))

        for gap_days, _, _, ia, ib in cand_pairs:
            sa = switches_a[ia]
            sb = switches_b[ib]
            if sa["paired"] or sb["paired"]:
                continue
            sa["paired"] = True
            sb["paired"] = True
            s_start = max(window_start, min(sa["dt"], sb["dt"]) - timedelta(days=180))
            s_end = min(window_end, max(sa["dt"], sb["dt"]) + timedelta(days=180))
            if s_start <= s_end:
                t_a = f"{sa['old_lord']}→{sa['new_lord']}"
                t_b = f"{sb['old_lord']}→{sb['new_lord']}"
                pair_lbl = " & ".join(sorted([t_a, t_b]))
                j_detail = (
                    f"Both partners cross major Mahadasha transitions within {gap_days} days "
                    f"({pair_lbl}) — a pivotal joint life-chapter reset."
                )
                events.append(TemporalEventItem(
                    event_type="Dasha-Sandhi Alert",
                    start_date=s_start.strftime("%Y-%m-%d"),
                    end_date=s_end.strftime("%Y-%m-%d"),
                    severity_or_strength="High",
                    title="Joint Synchronized Mahadasha Sandhi",
                    detail=j_detail,
                    canonical_title="Joint Synchronized Mahadasha Sandhi",
                    canonical_detail=j_detail,
                    guidance=(
                        "Avoid impulsive permanent decisions during ±180-day transition bands; "
                        "treat this as a deliberate re-alignment chapter together."
                    ),
                ))
                sandhi_penalty += 6.0

        # Emit remaining solo partner MD Sandhi transitions (±180-day buffer) with Zero-PII canonical labels
        for p_lbl, p_canon, sw_list in ((label_a, "Partner A", switches_a), (label_b, "Partner B", switches_b)):
            for sw in sw_list:
                if sw["paired"]:
                    continue
                s_start = max(window_start, sw["dt"] - timedelta(days=180))
                s_end = min(window_end, sw["dt"] + timedelta(days=180))
                if s_start > s_end:
                    continue
                is_major = (sw["old_lord"], sw["new_lord"]) in _MAJOR_SANDHI_PAIRS or sw["near_chara"]
                sev = "High" if is_major else "Moderate"
                chara_note = " coinciding with a Chara Mahadasha shift" if sw["near_chara"] else ""
                events.append(TemporalEventItem(
                    event_type="Dasha-Sandhi Alert",
                    start_date=s_start.strftime("%Y-%m-%d"),
                    end_date=s_end.strftime("%Y-%m-%d"),
                    severity_or_strength=sev,
                    title=f"{p_lbl} Mahadasha Sandhi ({sw['old_lord']} → {sw['new_lord']})",
                    detail=(
                        f"{p_lbl} crosses a major {sw['old_lord']}→{sw['new_lord']} Mahadasha boundary "
                        f"around {sw['dt'].strftime('%Y-%m-%d')}{chara_note} (±180-day adjustment zone)."
                    ),
                    canonical_title=f"{p_canon} Mahadasha Sandhi ({sw['old_lord']} → {sw['new_lord']})",
                    canonical_detail=(
                        f"{p_canon} crosses a major {sw['old_lord']}→{sw['new_lord']} Mahadasha boundary "
                        f"around {sw['dt'].strftime('%Y-%m-%d')}{chara_note} (±180-day adjustment zone)."
                    ),
                    guidance=(
                        "Support extra stability and avoid unnecessary friction while priorities recalibrate "
                        "across this Dasha boundary."
                    ),
                ))
                sandhi_penalty += 4.0 if is_major else 2.5

        sandhi_penalty = min(16.0, sandhi_penalty)

        # ------------------------------------------------------------------
        # 2. Monthly Couple State Detection (AD-Gated Golden, Anchor, Lunar Stress)
        # ------------------------------------------------------------------
        ul_a_sid = arudhas_a.upapada_lagna.sign_id
        ul_b_sid = arudhas_b.upapada_lagna.sign_id
        dk_a_sid = karakas_a.by_role["DK"].sign_id
        dk_b_sid = karakas_b.by_role["DK"].sign_id
        moon_a_sid = chart_a.planets[PlanetEnum.MOON].sign.id
        moon_b_sid = chart_b.planets[PlanetEnum.MOON].sign.id

        golden_flags: List[bool] = []
        bg_md_flags: List[bool] = []
        anchor_flags: List[bool] = []
        stress_flags: List[bool] = []
        stress_tags_a_at: List[List[str]] = []
        stress_tags_b_at: List[List[str]] = []
        stress_dual_dasha_at: List[bool] = []
        golden_quality_at: List[float] = []

        sandhi_ranges: List[Tuple[str, str]] = [
            (e.start_date, e.end_date) for e in events if e.event_type == "Dasha-Sandhi Alert"
        ]

        def _lunar_stress_tags(moon_sid: int, trans: Dict[str, int]) -> List[str]:
            tags: List[str] = []
            sat_off = _house_offset(moon_sid, trans["Saturn"])
            if sat_off in _SATURN_PHASE_MAP:
                tags.append(_SATURN_PHASE_MAP[sat_off])
            rahu_off = _house_offset(moon_sid, trans["Rahu"])
            if rahu_off == 1:
                tags.append("Janma Rahu (1st)")
            elif rahu_off == 8:
                tags.append("Ashtama Rahu (8th)")
            return tags

        for idx, (dt, trans) in enumerate(checkpoints):
            md_a, ad_a = _find_vimshottari_at(dashas_a, dt)
            md_b, ad_b = _find_vimshottari_at(dashas_b, dt)
            c_md_a, _ = _find_chara_md_at(chara_a, dt)
            c_md_b, _ = _find_chara_md_at(chara_b, dt)
            c_ad_a = _find_chara_ad_at(chara_a, dt)
            c_ad_b = _find_chara_ad_at(chara_b, dt)

            dt_union_a = _is_double_transit_union(chart_a, ul_a_sid, trans["Jupiter"], trans["Saturn"])
            dt_union_b = _is_double_transit_union(chart_b, ul_b_sid, trans["Jupiter"], trans["Saturn"])

            # Actionable Golden Windows strictly require Antardasha-level trigger + Double Transit
            ad_union_a = _is_ad_union_trigger(ad_a, c_ad_a, chart_a, ul_a_sid, dk_a_sid, kp_a)
            ad_union_b = _is_ad_union_trigger(ad_b, c_ad_b, chart_b, ul_b_sid, dk_b_sid, kp_b)
            is_golden = ((ad_union_a and ad_union_b) and (dt_union_a or dt_union_b)) or (
                (dt_union_a and dt_union_b) and (ad_union_a or ad_union_b)
            )

            bg_a = _is_md_union_background(md_a, c_md_a, chart_a, ul_a_sid, dk_a_sid, kp_a)
            bg_b = _is_md_union_background(md_b, c_md_b, chart_b, ul_b_sid, dk_b_sid, kp_b)
            bg_md_flags.append(bg_a and bg_b)

            # Full Lunar Transit Stress: Saturn (12/1/2/4/8) + Rahu (1/8) from Moon
            tags_a = _lunar_stress_tags(moon_a_sid, trans)
            tags_b = _lunar_stress_tags(moon_b_sid, trans)
            sat_a_hit = any("Sade Sati" in t or "Kantak" in t or "Ashtama Shani" in t for t in tags_a)
            sat_b_hit = any("Sade Sati" in t or "Kantak" in t or "Ashtama Shani" in t for t in tags_b)
            rahu_a_hit = any("Rahu" in t for t in tags_a)
            rahu_b_hit = any("Rahu" in t for t in tags_b)

            stacked_self_a = sat_a_hit and rahu_a_hit and tones_a[idx] <= 0
            stacked_self_b = sat_b_hit and rahu_b_hit and tones_b[idx] <= 0
            dual_lunar = bool(tags_a) and bool(tags_b)
            dual_dasha = tones_a[idx] == -1 and tones_b[idx] == -1

            is_stress = dual_dasha or dual_lunar or stacked_self_a or stacked_self_b
            dt_str = dt.strftime("%Y-%m-%d")
            in_sandhi = any(r_s <= dt_str <= r_e for r_s, r_e in sandhi_ranges)
            g_qual = (
                (2.0 if (dt_union_a and dt_union_b) else 0.0)
                + (1.0 if (ad_union_a and ad_union_b) else 0.0)
                - (2.5 if is_stress else 0.0)
                - (2.0 if in_sandhi else 0.0)
            )

            stress_tags_a_at.append(tags_a)
            stress_tags_b_at.append(tags_b)
            stress_dual_dasha_at.append(dual_dasha)
            golden_quality_at.append(g_qual)

            is_anchor = (
                (tones_a[idx] == 1 and tones_b[idx] == -1)
                or (tones_b[idx] == 1 and tones_a[idx] == -1)
            ) and not is_stress

            golden_flags.append(is_golden)
            stress_flags.append(is_stress)
            anchor_flags.append(is_anchor)

        # Emit Stress Convergence FIRST so Golden Windows can detect & downgrade overlaps
        stress_idx_runs = _extract_contiguous_index_runs(stress_flags, min_months=3)
        for s_i, e_i in stress_idx_runs[:4]:
            s_dt = checkpoints[s_i][0]
            e_dt = checkpoints[e_i][0] + timedelta(days=30)
            months_len = e_i - s_i + 1
            driver_text = _format_stress_drivers(
                s_i, e_i, checkpoints, stress_tags_a_at, stress_tags_b_at, stress_dual_dasha_at
            )
            events.append(TemporalEventItem(
                event_type="Stress Convergence",
                start_date=s_dt.strftime("%Y-%m-%d"),
                end_date=e_dt.strftime("%Y-%m-%d"),
                severity_or_strength="High" if months_len >= 9 else "Moderate",
                title=f"Concurrent Pressure Window ({months_len} mo)",
                detail=f"Overlapping Saturn/Rahu lunar transit or Dasha pressure ({driver_text}).",
                guidance="Simplify external commitments, protect rest and finances, and unite against external stressors rather than each other.",
            ))

        stress_ranges: List[Tuple[str, str]] = [
            (e.start_date, e.end_date) for e in events if e.event_type == "Stress Convergence"
        ]

        # Select 1 single peak <=18-mo window per contiguous Golden run (no artificial back-to-back slicing)
        golden_selected: List[Tuple[datetime, datetime, int, bool]] = []
        for g_s, g_e in _extract_contiguous_index_runs(golden_flags, min_months=3):
            g_len = g_e - g_s + 1
            if g_len <= 18:
                golden_selected.append((checkpoints[g_s][0], checkpoints[g_e][0] + timedelta(days=30), g_len, False))
            else:
                best_w = g_s
                best_score = sum(golden_quality_at[g_s:g_s + 18])
                for w in range(g_s + 1, g_e - 17 + 1):
                    w_score = sum(golden_quality_at[w:w + 18])
                    if w_score > best_score:
                        best_score = w_score
                        best_w = w
                golden_selected.append((
                    checkpoints[best_w][0],
                    checkpoints[best_w + 17][0] + timedelta(days=30),
                    18,
                    True,
                ))
                for i in range(g_s, g_e + 1):
                    if not (best_w <= i <= best_w + 17):
                        bg_md_flags[i] = True

        golden_bonus = 0.0
        for s_dt, e_dt, months_len, overflow_trimmed in golden_selected[:4]:
            s_str = s_dt.strftime("%Y-%m-%d")
            e_str = e_dt.strftime("%Y-%m-%d")
            overlaps_pressure = any(r_s <= e_str and r_e >= s_str for r_s, r_e in (sandhi_ranges + stress_ranges))
            if overlaps_pressure:
                sev = "Moderate"
                title = f"Transitional Union Window ({months_len} mo — overlaps Sandhi/Stress)"
                golden_bonus += 1.25
            else:
                sev = "High" if months_len >= 8 else "Moderate"
                title = f"Actionable Union / Milestone Window ({months_len} mo)"
                golden_bonus += 2.5

            detail = (
                "Antardasha-level KP 2-7-11 / Chara AD trigger aligns directly with Jupiter–Saturn "
                "double transit convergence across relationship houses (capped ≤ 18 mo)."
            )
            if overflow_trimmed:
                detail += " Peak 18-month focus window selected from a longer supportive span; overflow listed under Background Supportive Period."
            if overlaps_pressure:
                detail += " Overlaps concurrent Dasha-Sandhi or lunar transit pressure; treat as transitional rather than frictionless."

            events.append(TemporalEventItem(
                event_type="Golden Union Window",
                start_date=s_str,
                end_date=e_str,
                severity_or_strength=sev,
                title=title,
                detail=detail,
                guidance="Ideal window for commitment milestones, marriage, shared home investments, or deepening partnership goals.",
            ))

        # Emit at most 1 non-scoring Background Supportive Period for multi-year MD / trimmed Golden overlaps
        bg_runs = _extract_contiguous_runs(bg_md_flags, checkpoints, min_months=24)
        if bg_runs:
            bs_dt, be_dt, b_len = max(bg_runs, key=lambda x: x[2])
            events.append(TemporalEventItem(
                event_type="Background Supportive Period",
                start_date=bs_dt.strftime("%Y-%m-%d"),
                end_date=be_dt.strftime("%Y-%m-%d"),
                severity_or_strength="Moderate",
                title=f"Long-Arc Union Mahadasha Backdrop ({b_len} mo)",
                detail=(
                    "Both charts overlap in union-capable Mahadashas across this multi-year span. "
                    "Treated strictly as supportive background context — milestone timing depends on Antardasha triggers above."
                ),
                guidance="Use this steady multi-year backdrop to plan deliberately while respecting Sandhi and lunar pressure bands.",
            ))

        for s_dt, e_dt, months_len in _extract_contiguous_runs(anchor_flags, checkpoints, min_months=4)[:4]:
            events.append(TemporalEventItem(
                event_type="Anchor Window",
                start_date=s_dt.strftime("%Y-%m-%d"),
                end_date=e_dt.strftime("%Y-%m-%d"),
                severity_or_strength="High" if months_len >= 12 else "Moderate",
                title=f"Complementary Stabilizer Phase ({months_len} mo)",
                detail=(
                    "One partner runs a supportive benefic Dasha while the other navigates heavier transits/periods — "
                    "a healthy natural counterbalance."
                ),
                guidance="Lean consciously on the partner in the stronger cycle to steady household morale and practical load.",
            ))

        # Sort events chronologically (deterministic & order-invariant)
        events.sort(key=lambda e: (e.start_date, e.event_type, e.title))

        golden_cnt = sum(1 for e in events if e.event_type == "Golden Union Window")
        anchor_cnt = sum(1 for e in events if e.event_type == "Anchor Window")
        sandhi_cnt = sum(1 for e in events if e.event_type == "Dasha-Sandhi Alert")
        stress_cnt = sum(1 for e in events if e.event_type == "Stress Convergence")

        # Temporal Sync Score (0-100): balanced bonuses, real Sandhi & lunar stress deductions
        benefic_both_months = sum(1 for i in range(total_months) if tones_a[i] >= 0 and tones_b[i] >= 0)
        stress_months = sum(1 for f in stress_flags if f)
        anchor_months = sum(1 for f in anchor_flags if f)

        base_ratio_score = 54.0 + (benefic_both_months / total_months) * 20.0
        base_ratio_score += min(8.0, golden_bonus)
        base_ratio_score += min(8.0, (anchor_months / total_months) * 20.0)
        base_ratio_score -= min(22.0, (stress_months / total_months) * 48.0)
        base_ratio_score -= sandhi_penalty

        temporal_score = round(max(26.0, min(94.0, base_ratio_score)), 1)

        # Near-term 3-year outlook summary with strict Sandhi/Stress guard
        near_months = min(36, total_months)
        near_end_str = (window_start + timedelta(days=int(round(3 * 365.2425)))).strftime("%Y-%m-%d")
        near_golden = sum(1 for f in golden_flags[:near_months] if f)
        near_stress = sum(1 for f in stress_flags[:near_months] if f)
        near_sandhi = any(
            e.event_type == "Dasha-Sandhi Alert" and e.start_date <= near_end_str
            for e in events
        )

        if near_sandhi and near_stress >= 3:
            outlook = (
                "Transitional & High-Awareness 3-Year Horizon — near-term Dasha-Sandhi overlaps with "
                "concurrent lunar transit pressure; prioritize patience and deliberate pacing."
            )
        elif near_sandhi:
            outlook = (
                "Pivotal Transition 3-Year Horizon — upcoming Mahadasha Sandhi invites intentional "
                "re-alignment before major commitments."
            )
        elif near_stress >= 4:
            outlook = (
                "Character-Building 3-Year Horizon — concurrent lunar/Dasha pressure periods "
                "reward proactive teamwork."
            )
        elif near_golden >= 3 and near_stress <= 2:
            outlook = "Favorable 3-Year Horizon — active milestone alignment with low concurrent pressure."
        elif sum(1 for f in anchor_flags[:near_months] if f) >= 6:
            outlook = "Balanced Anchor Horizon — complementary cycles allow each partner to steady the other."
        else:
            outlook = "Steady 3-Year Progression — normal planetary ebb and flow with manageable transitions."

        saturn_phase_a = _build_saturn_phase_profile(label_a, chart_a, checkpoints, sign_mode)
        saturn_phase_b = _build_saturn_phase_profile(label_b, chart_b, checkpoints, sign_mode)

        return TemporalSyncReport(
            window_start=window_start.strftime("%Y-%m-%d"),
            window_end=window_end.strftime("%Y-%m-%d"),
            horizon_years=horizon_years,
            current_dasha_a=current_dasha_a,
            current_dasha_b=current_dasha_b,
            current_chara_a=cur_chara_a or "-",
            current_chara_b=cur_chara_b or "-",
            ribbon_a=ribbon_a,
            ribbon_b=ribbon_b,
            events=events,
            golden_windows_count=golden_cnt,
            anchor_windows_count=anchor_cnt,
            dasha_sandhi_count=sandhi_cnt,
            stress_convergence_count=stress_cnt,
            near_term_outlook=outlook,
            temporal_sync_score=temporal_score,
            saturn_phase_a=saturn_phase_a,
            saturn_phase_b=saturn_phase_b,
        )
