"""Layer 4: 6-Pillar Aggregation, Composite Trinetri Harmony Index & Qualitative Dynamics Map.

Combines all five astrological layers into:
- Six transparent, weighted relational pillars (weights sum strictly to 1.0)
- Composite Trinetri Harmony Index (0-100%) with Ashtakoot contributing ~25% effective weight
- Constructive, non-fatalistic Harmony Tiers
- Deterministic, citation-backed Qualitative Dynamics Map (Strengths, Watch-Points, Karmic Signature)
"""

from typing import Dict, List, Optional, Tuple

from engines.compatibility.schemas import (
    AshtakootReport,
    CouplePlaybook,
    DynamicsCard,
    JaiminiSynastryReport,
    KPSynastryReport,
    PapaSamyaReport,
    ParashariSynastryReport,
    PillarScore,
    QualitativeDynamicsMap,
    TemporalSyncReport,
)


def _pillar_grade(score: float) -> str:
    if score >= 82.0:
        return "Exceptional"
    if score >= 70.0:
        return "Strong"
    if score >= 56.0:
        return "Balanced"
    if score >= 44.0:
        return "Complex"
    return "Challenging"


def _harmony_tier(composite: float) -> Tuple[str, str]:
    if composite >= 80.0:
        return (
            "Deep Harmonic Resonance",
            "Rare multi-system alignment across emotional, dharmic, and temporal layers.",
        )
    if composite >= 68.0:
        return (
            "Strong & Sustainable Alignment",
            "Solid long-term marital foundation with clear complementary strengths.",
        )
    if composite >= 55.0:
        return (
            "Balanced with Conscious Growth Areas",
            "Meaningful connection that flourishes when key friction dynamics are navigated intentionally.",
        )
    if composite >= 42.0:
        return (
            "Karmic & Complex Alignment",
            "Notable attraction or karmic lessons paired with structural differences requiring deliberate teamwork.",
        )
    return (
        "High-Friction Structural Mismatch",
        "Significant cross-system divergence; calls for high maturity and clear-eyed communication.",
    )


def _koota_pct(ashtakoot: AshtakootReport, ids: Tuple[str, ...]) -> float:
    k_map = {k.id: k for k in ashtakoot.kootas}
    eff = sum(k_map[i].effective_points for i in ids if i in k_map)
    mx = sum(k_map[i].max_points for i in ids if i in k_map)
    return round((eff / mx) * 100.0, 1) if mx > 0 else 60.0


class CompatibilityScoringEngine:
    """Aggregates multi-system outputs into 6 Pillars, Composite Index, and Dynamics Map."""

    @classmethod
    def evaluate(
        cls,
        ashtakoot: AshtakootReport,
        papa_samya: PapaSamyaReport,
        parashari: ParashariSynastryReport,
        jaimini: JaiminiSynastryReport,
        kp: KPSynastryReport,
        temporal: TemporalSyncReport,
    ) -> Tuple[float, float, List[str], Optional[float], Optional[str], str, str, List[PillarScore], QualitativeDynamicsMap]:
        # Sub-percentages from Ashtakoot (effective cancellation-adjusted)
        ak_emotional = _koota_pct(ashtakoot, ("graha_maitri", "tara", "nadi"))
        ak_chemistry = _koota_pct(ashtakoot, ("yoni", "vashya"))
        ak_stability = _koota_pct(ashtakoot, ("bhakoot", "gana", "varna"))
        ak_comm = _koota_pct(ashtakoot, ("graha_maitri", "gana"))

        # Gentle South Indian Rajju/Vedha modifier on stability (+/- 3 pts max)
        si_map = {c.id: c for c in ashtakoot.south_indian_checks}
        si_mod = 0.0
        if "rajju" in si_map:
            si_mod += 2.0 if si_map["rajju"].passed else -3.0
        if "vedha" in si_map:
            si_mod += 1.0 if si_map["vedha"].passed else -2.5

        # ------------------------------------------------------------------
        # 1. Emotional & Mental Resonance (Weight: 0.20)
        # ------------------------------------------------------------------
        p1_score = round(
            max(15.0, min(98.0,
                0.45 * ak_emotional
                + 0.20 * parashari.cross_ashtakavarga.mutual_score
                + 0.20 * parashari.emotional_aspect_score
                + 0.15 * parashari.prakriti.compatibility_score
            )),
            1,
        )

        # ------------------------------------------------------------------
        # 2. Attraction, Romance & Chemistry (Weight: 0.15)
        # ------------------------------------------------------------------
        p2_score = round(
            max(15.0, min(98.0,
                0.45 * ak_chemistry
                + 0.35 * parashari.chemistry_aspect_score
                + 0.20 * jaimini.a7_chemistry_score
            )),
            1,
        )

        # ------------------------------------------------------------------
        # 3. Soul, Values & Dharmic Alignment (Weight: 0.20)
        # ------------------------------------------------------------------
        p3_score = round(
            max(15.0, min(98.0,
                0.35 * parashari.d9_lock_score
                + 0.30 * jaimini.soul_bond_score
                + 0.20 * parashari.lagna_harmony_score
                + 0.15 * parashari.dharmic_aspect_score
            )),
            1,
        )

        # ------------------------------------------------------------------
        # 4. Longevity, Commitment & Stability (Weight: 0.20)
        # ------------------------------------------------------------------
        avg_baseline = (papa_samya.baseline_a.promise_score + papa_samya.baseline_b.promise_score) / 2.0
        min_baseline = min(papa_samya.baseline_a.promise_score, papa_samya.baseline_b.promise_score)
        baseline_penalty = 6.0 if min_baseline <= 40.0 else (3.0 if min_baseline <= 48.0 else 0.0)
        p4_raw = (
            0.22 * ak_stability
            + 0.20 * jaimini.ul_longevity_score
            + 0.20 * papa_samya.papa_samya_score
            + 0.18 * kp.cuspal_alignment_score
            + 0.12 * avg_baseline
            + 0.08 * parashari.stability_aspect_score
            + si_mod
            - baseline_penalty
        )
        p4_score = round(max(15.0, min(98.0, p4_raw)), 1)

        # ------------------------------------------------------------------
        # 5. Communication & Conflict Dynamics (Weight: 0.10)
        # ------------------------------------------------------------------
        p5_score = round(
            max(15.0, min(98.0,
                0.20 * ak_comm
                + 0.30 * parashari.communication_aspect_score
                + 0.25 * parashari.lagna_harmony_score
                + 0.25 * kp.stellar_synergy_score
            )),
            1,
        )

        # ------------------------------------------------------------------
        # 6. Timeline & Life-Phase Synchronization (Weight: 0.15)
        # ------------------------------------------------------------------
        p6_score = round(max(15.0, min(98.0, temporal.temporal_sync_score)), 1)

        k_map = {k.id: k for k in ashtakoot.kootas}
        nadi_k = k_map.get("nadi")
        nadi_uncancelled = bool(nadi_k is not None and nadi_k.is_dosha and not nadi_k.is_cancelled)
        pk = parashari.prakriti
        if nadi_uncancelled:
            p1_prakriti_driver = (
                f"Nadi: {pk.nadi_prakriti_a}–{pk.nadi_prakriti_b} (Same-Nadi Dosha); "
                f"Weighted: {pk.dominant_dosha_a}–{pk.dominant_dosha_b}"
            )
        else:
            p1_prakriti_driver = (
                f"Nadi: {pk.nadi_prakriti_a}–{pk.nadi_prakriti_b}; "
                f"Weighted: {pk.dominant_dosha_a}–{pk.dominant_dosha_b}"
            )

        pillars: List[PillarScore] = [
            PillarScore(
                id="emotional",
                name="Emotional & Mental Resonance",
                short_label="Emotional",
                weight=0.20,
                score=p1_score,
                weighted_contribution=round(p1_score * 0.20, 2),
                grade=_pillar_grade(p1_score),  # type: ignore[arg-type]
                target_tab="ashtakoot",
                key_drivers=[
                    f"Ashtakoot Emotional ({ak_emotional:.0f}%)",
                    f"Cross-Ashtakavarga ({parashari.cross_ashtakavarga.mutual_score:.0f}%)",
                    p1_prakriti_driver,
                ],
                summary="Measures everyday emotional safety, lunar rapport, constitutional ease, and mental warmth.",
            ),
            PillarScore(
                id="chemistry",
                name="Attraction, Romance & Chemistry",
                short_label="Chemistry",
                weight=0.15,
                score=p2_score,
                weighted_contribution=round(p2_score * 0.15, 2),
                grade=_pillar_grade(p2_score),  # type: ignore[arg-type]
                target_tab="parashari",
                key_drivers=[
                    f"Yoni & Vashya ({ak_chemistry:.0f}%)",
                    f"Venus–Mars Synastry ({parashari.chemistry_aspect_score:.0f}%)",
                    f"Jaimini A7 Darapada ({jaimini.a7_chemistry_score:.0f}%)",
                ],
                summary="Evaluates romantic magnetism, sensual attunement, and instinctive physical spark.",
            ),
            PillarScore(
                id="dharma",
                name="Soul, Values & Dharmic Alignment",
                short_label="Soul & D9",
                weight=0.20,
                score=p3_score,
                weighted_contribution=round(p3_score * 0.20, 2),
                grade=_pillar_grade(p3_score),  # type: ignore[arg-type]
                target_tab="parashari",
                key_drivers=[
                    f"D9 Navamsha Lock ({parashari.d9_lock_score:.0f}%)",
                    f"Jaimini AK↔DK & Karakamsha ({jaimini.soul_bond_score:.0f}%)",
                    f"Lagna Axis ({parashari.lagna_axis})",
                ],
                summary="Captures shared worldview, Navamsha destiny resonance, and spiritual values.",
            ),
            PillarScore(
                id="longevity",
                name="Longevity, Commitment & Stability",
                short_label="Longevity",
                weight=0.20,
                score=p4_score,
                weighted_contribution=round(p4_score * 0.20, 2),
                grade=_pillar_grade(p4_score),  # type: ignore[arg-type]
                target_tab="jaimini-kp",
                key_drivers=[
                    f"Upapada Longevity ({jaimini.ul_longevity_score:.0f}%)",
                    f"Papa Samya ({papa_samya.balance_status})",
                    f"KP 7th CSL ({kp.cuspal_alignment_score:.0f}%)",
                ],
                summary="Assesses marital durability, balanced malefic intensity, and long-term holding power.",
            ),
            PillarScore(
                id="communication",
                name="Communication & Conflict Dynamics",
                short_label="Dialogue",
                weight=0.10,
                score=p5_score,
                weighted_contribution=round(p5_score * 0.10, 2),
                grade=_pillar_grade(p5_score),  # type: ignore[arg-type]
                target_tab="jaimini-kp",
                key_drivers=[
                    f"Mercury & Dialogue ({parashari.communication_aspect_score:.0f}%)",
                    f"KP Stellar Synergy ({kp.stellar_synergy_score:.0f}%)",
                    f"Lagna-Lord Maitri ({parashari.lagna_lord_a}–{parashari.lagna_lord_b})",
                ],
                summary="Tracks intellectual rapport, decision-making harmony, and how disagreements resolve.",
            ),
            PillarScore(
                id="temporal",
                name="Timeline & Life-Phase Sync",
                short_label="15-Yr Sync",
                weight=0.15,
                score=p6_score,
                weighted_contribution=round(p6_score * 0.15, 2),
                grade=_pillar_grade(p6_score),  # type: ignore[arg-type]
                target_tab="timeline",
                key_drivers=[
                    f"{temporal.golden_windows_count} Golden Union Window(s)",
                    f"{temporal.anchor_windows_count} Anchor Window(s)",
                    f"{temporal.dasha_sandhi_count} Dasha-Sandhi Alert(s)",
                ],
                summary="Maps 15-year Vimshottari, Chara Dasha, and slow-transit convergence over time.",
            ),
        ]

        raw_composite = round(max(0.0, min(100.0, sum(p.weighted_contribution for p in pillars))), 1)

        # Deterministic, strictly order-invariant Major Structural Veto Flags (Issue 8)
        veto_flags: List[str] = []
        d7_score = ashtakoot.d7_vitality.combined_score if ashtakoot.d7_vitality is not None else 50.0
        if nadi_uncancelled and d7_score < 78.0:
            veto_flags.append("Uncancelled Nadi Dosha (0/8)")

        rajju_c = si_map.get("rajju")
        if rajju_c is not None and not rajju_c.passed and any(
            part in rajju_c.partner_a_value for part in ("Shiro", "Kantha", "Nabhi")
        ):
            veto_flags.append(f"Same-Rajju Affliction ({rajju_c.partner_a_value.split(' ')[0]})")

        vedha_c = si_map.get("vedha")
        if vedha_c is not None and not vedha_c.passed:
            veto_flags.append("Active Nakshatra Vedha")

        if papa_samya.papa_difference > 3.0 and not papa_samya.mutual_manglik_neutralized:
            veto_flags.append(f"Papa Samya Significant Imbalance (Δ {papa_samya.papa_difference:.2f})")

        if jaimini.ul_longevity_score < 52.0:
            veto_flags.append(f"Upapada (UL) Structural Friction ({jaimini.ul_longevity_score:.0f}%)")

        if min(kp.promise_a.promise_score, kp.promise_b.promise_score) <= 38.0 or min_baseline <= 42.0:
            veto_flags.append("Severe 7th-House / KP 7th-CSL Obstruction")

        veto_cap: Optional[float] = None
        veto_note: Optional[str] = None
        if len(veto_flags) >= 4:
            veto_cap = 52.0
            composite = round(max(15.0, min(veto_cap, raw_composite - 12.0)), 1)
            veto_note = (
                f"Composite adjusted from {raw_composite:.1f}% to {composite:.1f}% (ceiling ≤ {veto_cap:.0f}%) "
                f"due to {len(veto_flags)} stacked structural veto flags: {', '.join(veto_flags)}."
            )
        elif len(veto_flags) == 3:
            veto_cap = 58.0
            composite = round(max(15.0, min(veto_cap, raw_composite - 8.0)), 1)
            veto_note = (
                f"Composite adjusted from {raw_composite:.1f}% to {composite:.1f}% (ceiling ≤ {veto_cap:.0f}%) "
                f"due to 3 stacked structural veto flags: {', '.join(veto_flags)}."
            )
        elif len(veto_flags) == 2:
            veto_cap = 67.0
            composite = round(max(15.0, min(veto_cap, raw_composite - 4.0)), 1)
            veto_note = (
                f"Composite adjusted from {raw_composite:.1f}% to {composite:.1f}% (ceiling ≤ {veto_cap:.0f}%) "
                f"due to 2 structural flags: {', '.join(veto_flags)}."
            )
        else:
            composite = raw_composite

        # Split Verdict Tier when attraction is high while stability/structure is severely strained
        if p2_score >= 65.0 and (p4_score <= 55.0 or len(veto_flags) >= 3):
            tier = "High Chemistry / High Structural Friction"
            tier_sub = (
                "Strong romantic magnetism paired with stacked structural flags — thrives only with "
                "high maturity, explicit boundaries, and conscious long-term work."
            )
        else:
            tier, tier_sub = _harmony_tier(composite)

        # ------------------------------------------------------------------
        # Deterministic Qualitative Dynamics Map (Strictly Grounded in Math)
        # ------------------------------------------------------------------
        strengths: List[DynamicsCard] = []
        watch_points: List[DynamicsCard] = []

        # Collect candidate strengths sorted by mathematical weight
        cand_strengths: List[Tuple[float, DynamicsCard]] = []

        if parashari.d9_lock_score >= 72.0:
            deep_d9 = [o for o in parashari.d9_cross_overlays if o.quality == "Deep Resonance"]
            basis = f"D9 Lock {parashari.d9_lock_score:.0f}% • D9 Lagna Axis {parashari.d9_lagna_axis}"
            if deep_d9:
                basis += f" • {deep_d9[0].source_point} → D9 H{deep_d9[0].target_d9_house}"
            cand_strengths.append((parashari.d9_lock_score, DynamicsCard(
                title="Deep Navamsha (D9) Soul Lock",
                tag="Parashari D9",
                astrological_basis=basis,
                insight="Both charts interlock strongly inside the D9 marriage chart, supporting lasting inner devotion beyond surface infatuation.",
            )))

        if parashari.cross_ashtakavarga.mutual_score >= 70.0:
            cand_strengths.append((parashari.cross_ashtakavarga.mutual_score, DynamicsCard(
                title="High Cross-Ashtakavarga Vitality",
                tag="Ashtakavarga",
                astrological_basis=f"A→B {parashari.cross_ashtakavarga.a_nourishes_b_score:.0f}% • B→A {parashari.cross_ashtakavarga.b_nourishes_a_score:.0f}%",
                insight="Each partner's key planets activate high-bindu signs in the other's chart, bringing natural ease, mutual uplift, and practical luck.",
            )))

        if jaimini.ul_longevity_score >= 72.0:
            cand_strengths.append((jaimini.ul_longevity_score, DynamicsCard(
                title="Strong Upapada Lagna (UL) Durability",
                tag="Jaimini UL",
                astrological_basis=f"UL–UL {jaimini.ul_to_ul_axis} • UL Longevity {jaimini.ul_longevity_score:.0f}%",
                insight="Jaimini Upapada placements favor smooth institutional recognition and durable day-to-day marital holding power.",
            )))

        if jaimini.soul_bond_score >= 72.0:
            cand_strengths.append((jaimini.soul_bond_score, DynamicsCard(
                title="AK ↔ DK & Karakamsha Resonance",
                tag="Jaimini Soul Bond",
                astrological_basis=f"AK ({jaimini.ak_a}/{jaimini.ak_b}) ↔ DK ({jaimini.dk_a}/{jaimini.dk_b}) • {jaimini.soul_bond_score:.0f}%",
                insight="Soul indicators align constructively, helping both partners share deeper values and evolve in a common direction.",
            )))

        if papa_samya.papa_samya_score >= 78.0:
            cand_strengths.append((papa_samya.papa_samya_score, DynamicsCard(
                title="Symmetrically Balanced Papa Samya",
                tag="Dosha Balance",
                astrological_basis=f"{papa_samya.balance_status} (Δ {papa_samya.papa_difference:.2f})",
                insight=papa_samya.verdict_summary,
            )))

        if kp.overall_kp_score >= 72.0:
            cand_strengths.append((kp.overall_kp_score, DynamicsCard(
                title="Supportive KP Cuspal & Stellar Alignment",
                tag="KP System",
                astrological_basis=f"7th CSLs {kp.promise_a.csl_7th}/{kp.promise_b.csl_7th} • Stellar {kp.stellar_synergy_score:.0f}%",
                insight="Krishnamurti Paddhati sub-lords and star-lord links reinforce mutual fulfillment (2-7-11) rather than cross-purposes.",
            )))

        if ashtakoot.effective_total >= 24.0:
            cand_strengths.append((ashtakoot.effective_percentage, DynamicsCard(
                title=f"Strong Ashtakoot Harmony ({ashtakoot.effective_total:.1f}/36)",
                tag="Ashtakoot",
                astrological_basis=f"Raw {ashtakoot.raw_total:.1f}/36 → Effective {ashtakoot.effective_total:.1f}/36",
                insight=ashtakoot.verdict_summary,
            )))

        # Top harmonious planetary aspect if present
        harm_aspects = [a for a in parashari.cross_aspects if a.polarity == "Harmonious"]
        if harm_aspects:
            top_a = harm_aspects[0]
            cand_strengths.append((85.0 + top_a.impact_score, DynamicsCard(
                title=f"Magnetic {top_a.planet_a}–{top_a.planet_b} {top_a.aspect_type}",
                tag=top_a.domain,
                astrological_basis=f"Orb {top_a.orb_degrees:.1f}° • Impact +{top_a.impact_score:.1f}",
                insight=top_a.interpretation,
            )))

        cand_strengths.sort(key=lambda x: -x[0])
        strengths = [card for _, card in cand_strengths[:4]]
        if not strengths:
            top_pillar = max(pillars, key=lambda p: p.score)
            strengths.append(DynamicsCard(
                title=f"Primary Anchor: {top_pillar.name}",
                tag="Core Anchor",
                astrological_basis=f"Pillar Score {top_pillar.score:.1f}%",
                insight=f"Your strongest shared asset lies in {top_pillar.name.lower()}, providing the foundation to build on.",
            ))

        # Collect candidate watch-points sorted by severity (lowest score first)
        cand_watch: List[Tuple[float, DynamicsCard]] = []

        if ashtakoot.active_doshas:
            cand_watch.append((ashtakoot.effective_percentage, DynamicsCard(
                title="Active Ashtakoot Dosha(s) to Navigate",
                tag="Ashtakoot",
                astrological_basis=", ".join(ashtakoot.active_doshas),
                insight="Uncancelled Moon-Nakshatra friction signals contrasting emotional instincts or biological pacing.",
                actionable_guidance="Rely on your D9/Lagna strengths, avoid assumptions about unspoken feelings, and establish explicit check-in habits.",
            )))

        if papa_samya.papa_samya_score < 65.0:
            cand_watch.append((papa_samya.papa_samya_score, DynamicsCard(
                title=f"Papa Samya Asymmetry ({papa_samya.balance_status})",
                tag="Dosha Balance",
                astrological_basis=f"Papa A {papa_samya.papa_a.effective_papa_total:.2f} vs B {papa_samya.papa_b.effective_papa_total:.2f}",
                insight="One partner carries sharper Mars/Saturn relational intensity than the other, which can feel overwhelming during conflicts.",
                actionable_guidance="Channel intensity into shared physical goals or enterprise; practice de-escalation rituals before tough conversations.",
            )))

        if parashari.lagna_axis_quality == "Challenging":
            cand_watch.append((parashari.lagna_harmony_score, DynamicsCard(
                title=f"Challenging Lagna Axis ({parashari.lagna_axis})",
                tag="Parashari D1",
                astrological_basis=f"Lagna Lords {parashari.lagna_lord_a} & {parashari.lagna_lord_b} ({parashari.lagna_lord_maitri_ab}/{parashari.lagna_lord_maitri_ba})",
                insight="Natural day-to-day lifestyle rhythms and outer instincts pull in different directions.",
                actionable_guidance="Design clear division of daily roles and respect each partner's independent recharge space.",
            )))

        if parashari.prakriti.compatibility_score < 68.0:
            cand_watch.append((parashari.prakriti.compatibility_score, DynamicsCard(
                title=f"Constitutional Stress Pairing ({parashari.prakriti.dominant_dosha_a}–{parashari.prakriti.dominant_dosha_b})",
                tag="Prakriti",
                astrological_basis=f"Elements {parashari.prakriti.dominant_element_a} & {parashari.prakriti.dominant_element_b}",
                insight=parashari.prakriti.conflict_trigger_note,
                actionable_guidance="Recognize nervous-system fatigue early — never debate major relationship topics when hungry, rushed, or overstimulated.",
            )))

        if temporal.dasha_sandhi_count > 0 or temporal.stress_convergence_count > 0:
            cand_watch.append((temporal.temporal_sync_score, DynamicsCard(
                title="Upcoming Temporal Transition Windows",
                tag="15-Yr Timeline",
                astrological_basis=f"{temporal.dasha_sandhi_count} Dasha-Sandhi • {temporal.stress_convergence_count} Stress Convergence",
                insight="Synchronized planetary shifts ahead will test adaptability and external bandwidth.",
                actionable_guidance="Check Tab 5 (15-Year Timeline) for exact dates so you can build financial and emotional buffers ahead of busy cycles.",
            )))

        chal_aspects = [a for a in parashari.cross_aspects if a.polarity == "Challenging"]
        if chal_aspects:
            c0 = chal_aspects[0]
            cand_watch.append((55.0 + c0.impact_score, DynamicsCard(
                title=f"Sensitive {c0.planet_a}–{c0.planet_b} {c0.aspect_type}",
                tag=c0.domain,
                astrological_basis=f"Orb {c0.orb_degrees:.1f}° • Impact {c0.impact_score:.1f}",
                insight=c0.interpretation,
                actionable_guidance="Name this trigger openly as a shared pattern rather than a personal fault.",
            )))

        cand_watch.sort(key=lambda x: x[0])
        watch_points = [card for _, card in cand_watch[:3]]
        if not watch_points:
            lowest_pillar = min(pillars, key=lambda p: p.score)
            watch_points.append(DynamicsCard(
                title=f"Mindful Growth Edge: {lowest_pillar.name}",
                tag="Growth Edge",
                astrological_basis=f"Pillar Score {lowest_pillar.score:.1f}%",
                insight=f"While overall alignment is smooth, {lowest_pillar.name.lower()} is the relative area that benefits most from ongoing care.",
                actionable_guidance="Schedule periodic check-ins to keep expectations aligned as life chapters evolve.",
            ))

        # Karmic & Soul Signature Card
        if parashari.nodal_karmic_links:
            top_node = parashari.nodal_karmic_links[0]
            karmic_card = DynamicsCard(
                title="Active Nodal (Rahu–Ketu) Karmic Axis",
                tag="Karmic Signature",
                astrological_basis=(
                    f"{len(parashari.nodal_karmic_links)} tight nodal contact(s), led by "
                    f"{top_node.planet_a}–{top_node.planet_b} ({top_node.orb_degrees:.1f}°) • "
                    f"AK ({jaimini.ak_a}/{jaimini.ak_b}) ↔ DK ({jaimini.dk_a}/{jaimini.dk_b})"
                ),
                insight=top_node.interpretation + " Nodal synastry feels unmistakably fateful and accelerates mutual growth.",
                actionable_guidance="Anchor intense magnetic pull with steady daily honesty and grounded shared routines.",
            )
        else:
            karmic_card = DynamicsCard(
                title="Dharmic & Soul-Evolution Signature",
                tag="Soul Signature",
                astrological_basis=(
                    f"AK ({jaimini.ak_a}/{jaimini.ak_b}) • DK ({jaimini.dk_a}/{jaimini.dk_b}) • "
                    f"D9 Lock {parashari.d9_lock_score:.0f}%"
                ),
                insight=(
                    "Without destabilizing Rahu–Ketu nodal knots, this bond grows organically through conscious choice, "
                    f"shared Navamsha dharma (D9 {parashari.d9_lagna_axis}), and steady companionship."
                ),
                actionable_guidance="Cultivate shared higher purpose—travel, study, or creative projects together deepen the D9 bond.",
            )

        # Ashtakoot Context Note (Explaining Expanded Multi-System Lens)
        ak_diff = round(ashtakoot.effective_total - ashtakoot.raw_total, 1)
        if ak_diff > 0:
            ak_ctx = (
                f"Classical Ashtakoot scores {ashtakoot.raw_total:.1f}/36 raw and rises to {ashtakoot.effective_total:.1f}/36 "
                f"after verified classical cancellations ({', '.join(ashtakoot.cancelled_doshas)}). "
                f"Expanded across D9 Navamsha, Upapada Lagna, KP 7th CSL, Papa Samya, Cross-Ashtakavarga, and 15-year Dashas, "
                f"the composite Trinetri Harmony Index settles at {composite:.1f}% ({tier})."
            )
        else:
            ak_ctx = (
                f"Classical Ashtakoot registers {ashtakoot.effective_total:.1f}/36 ({ashtakoot.effective_percentage:.0f}%). "
                f"Expanding beyond Moon-only Gunas to include D9 Navamsha ({parashari.d9_lock_score:.0f}%), "
                f"Jaimini UL/AK–DK ({jaimini.overall_jaimini_score:.0f}%), KP ({kp.overall_kp_score:.0f}%), "
                f"Papa Samya ({papa_samya.balance_status}), and 15-Year Temporal Sync ({temporal.temporal_sync_score:.0f}%) "
                f"yields a Composite Trinetri Harmony Index of {composite:.1f}% ({tier})."
            )

        if veto_note:
            ak_ctx = f"{ak_ctx} {veto_note}"

        top_p = max(pillars, key=lambda p: p.score)
        low_p = min(pillars, key=lambda p: p.score)
        exec_verdict = (
            f"Trinetri Multi-System Harmony Index: {composite:.1f}% ({tier}). "
            f"Expanded Ashtakoot stands at {ashtakoot.effective_total:.1f}/36 effective ({ashtakoot.raw_total:.1f}/36 raw) "
            f"with {papa_samya.balance_status.lower()} Papa Samya"
            + (f" and {len(veto_flags)} structural veto flag(s)." if len(veto_flags) >= 2 else ".")
            + f" Your strongest pillar is {top_p.name} ({top_p.score:.0f}%), while {low_p.name} ({low_p.score:.0f}%) "
            f"represents your main area for conscious care. {temporal.near_term_outlook}"
        )

        # Build Deterministic Order-Invariant Couple Playbook
        merc_dial_score = parashari.communication_aspect_score
        hard_merc_aspect = next(
            (
                a for a in parashari.cross_aspects
                if a.planet_a == "Mercury"
                and a.planet_b == "Mercury"
                and (a.aspect_type.startswith("Square") or a.aspect_type.startswith("Opposition"))
            ),
            None,
        )
        comm_metric_summary = (
            f"Communication {p5_score:.0f}% (Mercury Dialogue {merc_dial_score:.0f}%, "
            f"Lagna Lords {parashari.lagna_lord_a}/{parashari.lagna_lord_b})"
        )
        if hard_merc_aspect is not None or merc_dial_score < 60.0:
            friction_cause = (
                f"the Mercury–Mercury {hard_merc_aspect.aspect_type} (orb {hard_merc_aspect.orb_degrees:.1f}°)"
                if hard_merc_aspect is not None
                else "divergent Mercury dialogue mechanics"
            )
            if p5_score >= 70.0:
                comm_proto = (
                    f"Strong macro alignment with nuanced dialogue friction ({comm_metric_summary}, "
                    f"KP Stellar {kp.stellar_synergy_score:.0f}%). Despite strong big-picture alignment, "
                    f"{friction_cause} can cause talking past each other in tense moments — slow down, "
                    "confirm definitions explicitly, and separate tone from intent."
                )
            else:
                comm_proto = (
                    f"Distinct communication styles ({comm_metric_summary}, KP Stellar {kp.stellar_synergy_score:.0f}%). "
                    f"Watch for {friction_cause} sparking mismatched pacing — use written summaries for logistics, "
                    "repeat back what you heard before replying, and separate tone from intent."
                )
        elif p5_score >= 74.0:
            comm_proto = (
                f"Strong mental bridge ({comm_metric_summary}). "
                "Lean into direct, collaborative problem-solving and weekly check-ins to share ideas before tensions pile up."
            )
        elif p5_score >= 58.0:
            comm_proto = (
                f"Balanced communication ({comm_metric_summary}). Pair clear spoken expectations with brief pauses "
                "during high-stakes decisions so neither partner misreads tone or pacing."
            )
        else:
            comm_proto = (
                f"Distinct communication styles ({comm_metric_summary}, KP Stellar {kp.stellar_synergy_score:.0f}%). "
                "Use written summaries for logistics, repeat back what you heard before replying, and separate tone from intent."
            )

        dom_doshas = sorted([pk.dominant_dosha_a, pk.dominant_dosha_b])
        if nadi_uncancelled:
            nadi_type = pk.nadi_prakriti_a or "Shared"
            if nadi_type == "Pitta":
                nadi_tip = "pause for 20 minutes with cool water and silence before returning to solve the single core issue — avoid heat escalation."
            elif nadi_type == "Vata":
                nadi_tip = "avoid late-night or rushed debates; slow your breathing and write down 2 concrete action items instead of spiraling."
            elif nadi_type == "Kapha":
                nadi_tip = "resist silent withdrawal or postponing hard talks; schedule a gentle 24-hour check-in so feelings are voiced early."
            else:
                nadi_tip = "take a deliberate 20-minute reset before resolving the single core issue with calm pacing."
            cooldown = (
                f"Shared {nadi_type} Cool-Down Protocol (Uncancelled Same-Nadi Dosha; chart-weighted balance: "
                f"{dom_doshas[0]}–{dom_doshas[1]}): {nadi_tip}"
            )
        elif dom_doshas == ["Pitta", "Pitta"]:
            cooldown = (
                "Dual-Pitta Cool-Down Protocol: When voices heat up, pause for 20 minutes with cool water and silence "
                "before returning to solve the single core issue — skip scoring points."
            )
        elif dom_doshas == ["Vata", "Vata"]:
            cooldown = (
                "Dual-Vata Grounding Protocol: Avoid late-night or rushed debates. Sit together calmly, slow your breathing, "
                "and write down the top 2 concrete action items instead of spiraling."
            )
        elif dom_doshas == ["Kapha", "Kapha"]:
            cooldown = (
                "Dual-Kapha Unblocking Protocol: Resist silent withdrawal or postponing hard talks. Agree on a gentle "
                "24-hour check-in window so hurt feelings are voiced while small."
            )
        else:
            cooldown = (
                f"{dom_doshas[0]}–{dom_doshas[1]} Reset Ritual: {pk.conflict_trigger_note} "
                "Honor the calmer partner's pacing while giving the faster partner a clear time to revisit the topic."
            )

        lagna_elems = sorted([pk.lagna_element_a, pk.lagna_element_b])
        moon_elems = sorted([pk.moon_element_a, pk.moon_element_b])
        elem_tag = f"Lagnas: {lagna_elems[0]}–{lagna_elems[1]}, Moons: {moon_elems[0]}–{moon_elems[1]}"
        if parashari.lagna_axis_quality == "Harmonious":
            rhythm = (
                f"Naturally aligned lifestyle cadence ({parashari.lagna_axis} Lagna axis; {elem_tag}). "
                "Build shared weekly rituals for travel, learning, or creative rest to keep momentum vibrant."
            )
        elif parashari.lagna_axis_quality == "Balanced":
            rhythm = (
                f"Kendra-driven action rhythm ({parashari.lagna_axis} Lagna axis; {elem_tag}). "
                "Divide ownership clearly across home and ambition so both energies build rather than compete."
            )
        else:
            rhythm = (
                f"Complementary-stretch daily rhythm ({parashari.lagna_axis} Lagna axis; {elem_tag}). "
                "Protect dedicated solo recharge time each week alongside planned quality time together."
            )

        cav = parashari.cross_ashtakavarga
        bhakoot_k = next((k for k in ashtakoot.kootas if k.id == "bhakoot"), None)
        bhakoot_ok = bhakoot_k is None or bhakoot_k.effective_points >= 4.5
        av_gap = abs(cav.a_nourishes_b_score - cav.b_nourishes_a_score)
        ba, bb = papa_samya.baseline_a, papa_samya.baseline_b
        has_dainya = bool(ba.dainya_parivartana_notes or bb.dainya_parivartana_notes)
        has_ul_affliction = ("Afflicted" in ba.ul_status) or ("Afflicted" in bb.ul_status)

        if len(veto_flags) >= 3 or p4_score <= 55.0 or (has_dainya and has_ul_affliction):
            risk_factors = [f"Stability {p4_score:.0f}%"]
            if len(veto_flags) >= 2:
                risk_factors.append(f"{len(veto_flags)} structural veto flag(s)")
            if has_dainya:
                risk_factors.append("Dainya Parivartana pressure")
            if has_ul_affliction:
                risk_factors.append("Upapada (UL) affliction")
            fin_home = (
                f"Structured Resource & Boundary Protocol ({', '.join(risk_factors)}): "
                "Maintain transparent written agreements on budgets, keep separate emergency reserves, "
                "and formalize expectations around shared assets before making major joint commitments."
            )
        elif cav.mutual_score >= 70.0 and bhakoot_ok and jaimini.ul_longevity_score >= 68.0 and not has_dainya and not has_ul_affliction:
            fin_home = (
                f"Strong domestic and financial synergy (Cross-AV {cav.mutual_score:.0f}%, UL Longevity {jaimini.ul_longevity_score:.0f}%). "
                "Joint long-term investments, property, and household planning tend to flow with solid mutual support."
            )
        elif av_gap > 10.0:
            fin_home = (
                f"Asymmetric Cross-Ashtakavarga vitality (Δ {av_gap:.0f}%). Define transparent shared budgets and "
                "explicit household responsibilities so giving feels reciprocal rather than lopsided."
            )
        else:
            fin_home = (
                f"Steady home & resource framework (Cross-AV {cav.mutual_score:.0f}%, UL {jaimini.ul_longevity_score:.0f}%). "
                "Keep aligned quarterly goals for savings and lifestyle spending to buffer shifting Dasha cycles."
            )

        playbook = CouplePlaybook(
            communication_protocol=comm_proto,
            conflict_cooldown_ritual=cooldown,
            shared_rhythm_guidance=rhythm,
            financial_and_home_dynamic=fin_home,
        )

        dynamics = QualitativeDynamicsMap(
            executive_verdict=exec_verdict,
            strengths=strengths,
            watch_points=watch_points,
            karmic_signature=karmic_card,
            ashtakoot_context_note=ak_ctx,
            playbook=playbook,
        )

        return composite, raw_composite, veto_flags, veto_cap, veto_note, tier, tier_sub, pillars, dynamics
