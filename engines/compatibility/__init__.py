"""Trinetri Multi-System Compatibility Engine — Public Entry Point.

Coordinates all 5 deterministic synastry layers across two UnifiedChartData models
using local pyswisseph computations only (zero third-party astrology APIs).
"""

from datetime import datetime
from typing import Any, Dict, Optional, Set
from zoneinfo import ZoneInfo

from core.constants import PlanetEnum, ZODIAC_SIGNS
from engines.ashtakavarga import AshtakavargaEngine
from engines.aspects import AspectsEngine
from engines.compatibility.ashtakoot import AshtakootEngine
from engines.compatibility.dossier import CompatibilityDossierEngine
from engines.compatibility.jaimini_synastry import JaiminiSynastryEngine
from engines.compatibility.kp_synastry import KPSynastryEngine
from engines.compatibility.papa_samya import PapaSamyaEngine
from engines.compatibility.parashari_synastry import ParashariSynastryEngine
from engines.compatibility.schemas import CompatibilityFullReport
from engines.compatibility.scoring import CompatibilityScoringEngine
from engines.compatibility.temporal_sync import TemporalSyncEngine
from engines.friendships import FriendshipEngine
from engines.functional import FunctionalNatureEngine
from engines.jaimini import JaiminiEngine
from engines.kp import KPEngine
from engines.parashari import VargaChartEngine, VargaType, VimshottariDashaEngine
from engines.strength import PlanetaryStrengthEngine
from engines.yogas import YogaDetectorEngine
from schemas.models import UnifiedChartData


def _build_partner_summary(
    chart: UnifiedChartData,
    label: str,
    sign_mode: str,
) -> Dict[str, Any]:
    asc = chart.angles.ascendant_sign
    moon = chart.planets[PlanetEnum.MOON]
    sun = chart.planets[PlanetEnum.SUN]
    asc_name = asc.english_name if sign_mode == "english" else asc.sanskrit_name
    moon_name = moon.sign.english_name if sign_mode == "english" else moon.sign.sanskrit_name
    sun_name = sun.sign.english_name if sign_mode == "english" else sun.sign.sanskrit_name
    inp = chart.input_data
    return {
        "label": label,
        "gender": inp.gender,
        "city": inp.location.city or "",
        "birth_date": f"{inp.year:04d}-{inp.month:02d}-{inp.day:02d}",
        "birth_time": f"{inp.hour:02d}:{inp.minute:02d}:{int(inp.second):02d}",
        "lagna": f"{asc_name} ({asc.dms.formatted})",
        "lagna_sign": asc_name,
        "lagna_sign_id": asc.id,
        "moon": f"{moon_name} • {moon.nakshatra.sanskrit_name} P{moon.nakshatra.pada}",
        "moon_sign": moon_name,
        "moon_sign_id": moon.sign.id,
        "sun_sign": sun_name,
    }


def _neechabhanga_from_report(rep) -> Set[str]:
    return {
        y.id.removeprefix("neechabhanga_").capitalize()
        for y in rep.yogas
        if y.id.startswith("neechabhanga_")
    }


class CompatibilityEngine:
    """Master orchestrator for deterministic 5-layer Trinetri romantic/marriage compatibility."""

    @classmethod
    def evaluate(
        cls,
        chart_a: UnifiedChartData,
        chart_b: UnifiedChartData,
        label_a: str = "Partner A",
        label_b: str = "Partner B",
        sign_mode: str = "sanskrit",
        reference_dt: Optional[datetime] = None,
    ) -> CompatibilityFullReport:
        ref_dt = reference_dt or datetime.now(ZoneInfo("UTC"))
        if ref_dt.tzinfo is None:
            ref_dt = ref_dt.replace(tzinfo=ZoneInfo("UTC"))
        else:
            ref_dt = ref_dt.astimezone(ZoneInfo("UTC"))

        # --- Core Sub-Engine Computations for Both Charts ---
        d9_a = VargaChartEngine.generate_varga_chart(chart_a, VargaType.D9)
        d9_b = VargaChartEngine.generate_varga_chart(chart_b, VargaType.D9)

        kp_a = KPEngine.calculate_4fold_significators(chart_a)
        kp_b = KPEngine.calculate_4fold_significators(chart_b)

        karakas_a = JaiminiEngine.calculate_chara_karakas(chart_a, scheme=7)
        karakas_b = JaiminiEngine.calculate_chara_karakas(chart_b, scheme=7)
        arudhas_a = JaiminiEngine.calculate_arudha_padas(chart_a)
        arudhas_b = JaiminiEngine.calculate_arudha_padas(chart_b)
        rashi_drishti = JaiminiEngine.calculate_rashi_drishti(chart_a)

        av_a = AshtakavargaEngine.evaluate(chart_a, sign_mode=sign_mode)
        av_b = AshtakavargaEngine.evaluate(chart_b, sign_mode=sign_mode)

        asp_a = AspectsEngine.evaluate(chart_a, sign_mode=sign_mode)
        asp_b = AspectsEngine.evaluate(chart_b, sign_mode=sign_mode)
        fr_a = FriendshipEngine.evaluate(chart_a)
        fr_b = FriendshipEngine.evaluate(chart_b)
        func_a = FunctionalNatureEngine.evaluate(chart_a)
        func_b = FunctionalNatureEngine.evaluate(chart_b)

        yogas_a = YogaDetectorEngine.evaluate(chart_a, sign_mode=sign_mode)
        yogas_b = YogaDetectorEngine.evaluate(chart_b, sign_mode=sign_mode)

        str_a = PlanetaryStrengthEngine.evaluate(
            chart=chart_a,
            ashtakavarga_report=av_a,
            aspects_report=asp_a,
            friendships_report=fr_a,
            neechabhanga_planets=_neechabhanga_from_report(yogas_a),
        )
        str_b = PlanetaryStrengthEngine.evaluate(
            chart=chart_b,
            ashtakavarga_report=av_b,
            aspects_report=asp_b,
            friendships_report=fr_b,
            neechabhanga_planets=_neechabhanga_from_report(yogas_b),
        )

        dashas_a = VimshottariDashaEngine.generate_dasha_tree(
            chart_a.utc_datetime, chart_a.planets[PlanetEnum.MOON].longitude
        )
        dashas_b = VimshottariDashaEngine.generate_dasha_tree(
            chart_b.utc_datetime, chart_b.planets[PlanetEnum.MOON].longitude
        )
        chara_a = JaiminiEngine.calculate_chara_dasha(chart_a, target_date=ref_dt)
        chara_b = JaiminiEngine.calculate_chara_dasha(chart_b, target_date=ref_dt)

        # --- Layer 0: Expanded Ashtakoot + South Indian Checks + D7 Vitality ---
        ashtakoot = AshtakootEngine.evaluate(
            chart_a, chart_b, sign_mode=sign_mode, label_a=label_a, label_b=label_b
        )

        # --- Layer 2 (Eye 3): KP Stellar & Cuspal Resonance (run before Layer 1 for single-source-of-truth KP promise) ---
        kp_syn = KPSynastryEngine.evaluate(
            chart_a=chart_a,
            chart_b=chart_b,
            kp_a=kp_a,
            kp_b=kp_b,
            label_a=label_a,
            label_b=label_b,
        )

        # --- Layer 1: Individual Baselines & Symmetric Papa Samya ---
        papa_samya = PapaSamyaEngine.evaluate(
            chart_a=chart_a,
            chart_b=chart_b,
            d9_a=d9_a,
            d9_b=d9_b,
            karakas_a=karakas_a,
            karakas_b=karakas_b,
            arudhas_a=arudhas_a,
            arudhas_b=arudhas_b,
            kp_a=kp_a,
            kp_b=kp_b,
            strength_a=str_a,
            strength_b=str_b,
            yogas_a=yogas_a,
            yogas_b=yogas_b,
            friendships_a=fr_a,
            friendships_b=fr_b,
            func_a=func_a,
            func_b=func_b,
            rashi_drishti=rashi_drishti,
            kp_promise_a=kp_syn.promise_a,
            kp_promise_b=kp_syn.promise_b,
            label_a=label_a,
            label_b=label_b,
            sign_mode=sign_mode,
        )

        # --- Layer 2 (Eye 1): Parashari D1/D9, Aspects, Cross-AV, Prakriti ---
        parashari = ParashariSynastryEngine.evaluate(
            chart_a=chart_a,
            chart_b=chart_b,
            d9_a=d9_a,
            d9_b=d9_b,
            av_a=av_a,
            av_b=av_b,
            sign_mode=sign_mode,
            func_a=func_a,
            func_b=func_b,
        )

        # --- Layer 2 (Eye 2): Jaimini Soul-Bond Interlock ---
        jaimini = JaiminiSynastryEngine.evaluate(
            chart_a=chart_a,
            chart_b=chart_b,
            d9_a=d9_a,
            d9_b=d9_b,
            karakas_a=karakas_a,
            karakas_b=karakas_b,
            arudhas_a=arudhas_a,
            arudhas_b=arudhas_b,
            rashi_drishti=rashi_drishti,
            sign_mode=sign_mode,
        )

        # --- Layer 3: 15-Year Temporal Dasha & Transit Synchronization ---
        temporal = TemporalSyncEngine.evaluate(
            chart_a=chart_a,
            chart_b=chart_b,
            dashas_a=dashas_a,
            dashas_b=dashas_b,
            chara_a=chara_a,
            chara_b=chara_b,
            func_a=func_a,
            func_b=func_b,
            kp_a=kp_a,
            kp_b=kp_b,
            karakas_a=karakas_a,
            karakas_b=karakas_b,
            arudhas_a=arudhas_a,
            arudhas_b=arudhas_b,
            reference_dt=ref_dt,
            horizon_years=15,
            label_a=label_a,
            label_b=label_b,
            sign_mode=sign_mode,
        )

        # --- Layer 4: 6-Pillar Aggregation, Composite Index, Veto Caps & Dynamics Map ---
        composite, raw_composite, veto_flags, veto_cap, veto_note, tier, tier_sub, pillars, dynamics = CompatibilityScoringEngine.evaluate(
            ashtakoot=ashtakoot,
            papa_samya=papa_samya,
            parashari=parashari,
            jaimini=jaimini,
            kp=kp_syn,
            temporal=temporal,
        )

        # --- Layer 5: Zero-PII Compatibility AI Dossier ---
        dossier = CompatibilityDossierEngine.generate(
            composite_index=composite,
            harmony_tier=tier,
            pillars=pillars,
            dynamics=dynamics,
            ashtakoot=ashtakoot,
            papa_samya=papa_samya,
            parashari=parashari,
            jaimini=jaimini,
            kp=kp_syn,
            temporal=temporal,
            ayanamsha=chart_a.ayanamsha_name.value,
            node_type=chart_a.input_data.node_type.value,
            raw_composite_index=raw_composite,
            structural_veto_flags=veto_flags,
            veto_cap_note=veto_note,
            label_a=label_a,
            label_b=label_b,
        )

        return CompatibilityFullReport(
            status="success",
            partner_a_summary=_build_partner_summary(chart_a, label_a, sign_mode),
            partner_b_summary=_build_partner_summary(chart_b, label_b, sign_mode),
            composite_index=composite,
            raw_composite_index=raw_composite,
            structural_veto_flags=veto_flags,
            veto_cap_applied=veto_cap,
            veto_cap_note=veto_note,
            harmony_tier=tier,
            harmony_tier_subtitle=tier_sub,
            pillars=pillars,
            dynamics=dynamics,
            ashtakoot=ashtakoot,
            papa_samya=papa_samya,
            parashari=parashari,
            jaimini=jaimini,
            kp=kp_syn,
            temporal=temporal,
            ai_dossier=dossier,
        )


__all__ = ["CompatibilityEngine", "CompatibilityFullReport"]
