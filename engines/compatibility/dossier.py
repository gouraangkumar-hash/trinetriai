"""Layer 5: Zero-PII Exportable Compatibility AI Dossier.

Compiles all computed synastry metrics (Ashtakoot + Cancellations, Papa Samya,
Parashari D1/D9/Cross-Ashtakavarga, Jaimini UL/AK-DK, KP 7th CSL & Stellar Links,
15-Year Temporal Sync, 6 Pillars, and Dynamics Map) into:
1. Token-optimized Zero-PII Markdown dossier (ready for external LLMs or archival)
2. Structured JSON payload (also directly consumable by Phase 2 Three-Eyes AI)
3. Engineered non-fatalistic synastry master system prompt
"""

from typing import Any, Dict, List, Optional

from engines.compatibility.schemas import (
    AshtakootReport,
    CompatibilityDossierReport,
    JaiminiSynastryReport,
    KPSynastryReport,
    PapaSamyaReport,
    ParashariSynastryReport,
    PillarScore,
    QualitativeDynamicsMap,
    TemporalSyncReport,
)


_SYNASTRY_SYSTEM_PROMPT = """You are TrinetriAI — a Master Vedic Relationship & Synastry Counsel synthesizing three canonical Jyotish systems: Parashara (D1, D9 Navamsha, Ashtakavarga, Papa Samya, Ashtakoot with Bhanga rules), Jaimini Upadesha Sutras (7 Chara Karakas, AK-DK, Upapada Lagna & 2nd-from-UL, Karakamsha, A7), and Krishnamurti Paddhati (Placidus 7th/5th/11th Cusp Sub-Lords & 4-Fold Significators), anchored in a 15-year synchronized Dasha and transit timeline.

CORE DIRECTIVES:
1. GROUND TRUTH ONLY: Cite ONLY planetary placements, scores, bindus, cancellations, and dates explicitly present in the provided Trinetri Compatibility Dossier. Never hallucinate placements or invent Doshas.
2. EXPAND, DON'T FEAR-MONGER: Treat Ashtakoot (36-point Guna Milan) and Manglik/Kuja Dosha with classical nuance — always honor verified cancellations (Bhanga) and Papa Samya balance, and weigh them alongside D9 Navamsha, Upapada Lagna, KP 7th CSL, and Cross-Ashtakavarga.
3. NON-FATALISTIC & EMPOWERING: Never declare a couple "doomed" or "guaranteed." Translate every alignment into real-world relational psychology, communication habits, and timing awareness.
4. STRUCTURED DEPTH: Organize insights around (a) Core Compatibility Architecture, (b) Emotional & Intimacy Chemistry, (c) Soul/D9 & Longevity Anchors, (d) Friction Mechanisms & Practical Remedies/Habits, and (e) 15-Year Dasha & Transit Navigation.
"""


class CompatibilityDossierEngine:
    """Generates a strictly Zero-PII Markdown + JSON Compatibility AI Dossier."""

    @classmethod
    def generate(
        cls,
        composite_index: float,
        harmony_tier: str,
        pillars: List[PillarScore],
        dynamics: QualitativeDynamicsMap,
        ashtakoot: AshtakootReport,
        papa_samya: PapaSamyaReport,
        parashari: ParashariSynastryReport,
        jaimini: JaiminiSynastryReport,
        kp: KPSynastryReport,
        temporal: TemporalSyncReport,
        ayanamsha: str,
        node_type: str,
        raw_composite_index: Optional[float] = None,
        structural_veto_flags: Optional[List[str]] = None,
        veto_cap_note: Optional[str] = None,
        label_a: str = "Partner A",
        label_b: str = "Partner B",
    ) -> CompatibilityDossierReport:
        ba = papa_samya.baseline_a
        bb = papa_samya.baseline_b
        veto_list = structural_veto_flags or []

        def _md_cell(val: Any) -> str:
            s = str(val if val is not None else "").replace("\r\n", " ").replace("\n", " ").replace("\r", " ")
            return s.replace("\\|", "|").replace("|", "\\|")

        def _scrub_pii(text: str) -> str:
            out = str(text or "")
            if label_a and label_a != "Partner A":
                out = out.replace(label_a, "Partner A")
            if label_b and label_b != "Partner B":
                out = out.replace(label_b, "Partner B")
            return out

        lines: List[str] = [
            "# TRINETRI AI — MULTI-SYSTEM COMPATIBILITY DOSSIER (ZERO-PII)",
            f"- **Ayanamsha:** {ayanamsha} | **Nodes:** {node_type} | **Horizon:** {temporal.window_start} → {temporal.window_end} ({temporal.horizon_years} Yrs)",
            f"- **Composite Trinetri Harmony Index:** **{composite_index:.1f}%**"
            + (f" (Raw pre-cap: {raw_composite_index:.1f}%)" if raw_composite_index is not None and raw_composite_index != composite_index else "")
            + f" — *{harmony_tier}*",
            f"- **Expanded Ashtakoot:** Raw `{ashtakoot.raw_total:.1f}/36` → Cancellation-Adjusted Effective **`{ashtakoot.effective_total:.1f}/36`** ({ashtakoot.evaluation_mode})",
            f"- **Papa Samya Balance:** `{papa_samya.balance_status}` (Partner A: {papa_samya.papa_a.effective_papa_total:.2f} | Partner B: {papa_samya.papa_b.effective_papa_total:.2f} | Δ {papa_samya.papa_difference:.2f})",
        ]
        if veto_list:
            lines.append(f"- **Structural Veto Flags ({len(veto_list)}):** {', '.join(veto_list)}")
        if veto_cap_note:
            lines.append(f"- **Ceiling Cap Applied:** {veto_cap_note}")
        lines.extend([
            "",
            "## 1. SIX-PILLAR COMPATIBILITY PROFILE",
            "| Pillar | Weight | Score | Grade | Key Drivers |",
            "|---|---:|---:|---|---|",
        ])
        for p in pillars:
            lines.append(
                f"| {_md_cell(p.name)} | {_md_cell(f'{int(p.weight * 100)}%')} | **{_md_cell(f'{p.score:.1f}%')}** | {_md_cell(p.grade)} | {_md_cell(', '.join(p.key_drivers))} |"
            )

        lines.extend([
            "",
            "## 2. INDIVIDUAL RELATIONAL BASELINES (ANONYMIZED)",
            f"- **Partner A ({ba.gender.capitalize()}):** Lagna {ba.lagna_sign} (Lord {ba.lagna_lord}) | Moon {ba.moon_sign} ({ba.moon_nakshatra} P{ba.moon_pada}) | 7th {ba.seventh_sign} (Lord {ba.seventh_lord} in H{ba.seventh_lord_house}, {ba.seventh_lord_dignity}, Bala {ba.seventh_lord_bala:.0f}%) | D9 Lagna {ba.d9_lagna_sign}, D1-7L in D9 H{ba.d1_seventh_lord_in_d9_house} ({ba.d1_seventh_lord_in_d9_dignity}) | Venus H{ba.venus_house} ({ba.venus_dignity}, {ba.venus_bala:.0f}%), Jupiter H{ba.jupiter_house} ({ba.jupiter_dignity}, {ba.jupiter_bala:.0f}%) | DK {ba.darakaraka}, UL {ba.upapada_lagna_sign} [{ba.ul_status}] (2nd-UL: {ba.second_from_ul_status}) | KP 7th CSL {ba.kp_7th_csl} (Star {ba.kp_7th_csl_star_lord}) | Kuja: {papa_samya.papa_a.kuja_intensity}",
            f"- **Partner B ({bb.gender.capitalize()}):** Lagna {bb.lagna_sign} (Lord {bb.lagna_lord}) | Moon {bb.moon_sign} ({bb.moon_nakshatra} P{bb.moon_pada}) | 7th {bb.seventh_sign} (Lord {bb.seventh_lord} in H{bb.seventh_lord_house}, {bb.seventh_lord_dignity}, Bala {bb.seventh_lord_bala:.0f}%) | D9 Lagna {bb.d9_lagna_sign}, D1-7L in D9 H{bb.d1_seventh_lord_in_d9_house} ({bb.d1_seventh_lord_in_d9_dignity}) | Venus H{bb.venus_house} ({bb.venus_dignity}, {bb.venus_bala:.0f}%), Jupiter H{bb.jupiter_house} ({bb.jupiter_dignity}, {bb.jupiter_bala:.0f}%) | DK {bb.darakaraka}, UL {bb.upapada_lagna_sign} [{bb.ul_status}] (2nd-UL: {bb.second_from_ul_status}) | KP 7th CSL {bb.kp_7th_csl} (Star {bb.kp_7th_csl_star_lord}) | Kuja: {papa_samya.papa_b.kuja_intensity}",
            "",
            "## 3. EXPANDED ASHTAKOOT & SOUTH INDIAN CHECKS",
            "| Koota | Partner A | Partner B | Raw | Effective | Status / Cancellation |",
            "|---|---|---|---:|---:|---|",
        ])
        for k in ashtakoot.kootas:
            note = k.cancellation_rule if k.is_cancelled and k.cancellation_rule else k.status
            lines.append(
                f"| {_md_cell(f'{k.name} ({k.max_points:.0f})')} | {_md_cell(k.partner_a_trait)} | {_md_cell(k.partner_b_trait)} | {_md_cell(f'{k.raw_points:.1f}')} | **{_md_cell(f'{k.effective_points:.1f}')}** | {_md_cell(note)} |"
            )
        si_str = " | ".join(
            f"{c.name}: {'Pass' if c.passed else 'Caution'} ({c.partner_a_value} vs {c.partner_b_value})"
            for c in ashtakoot.south_indian_checks
        )
        lines.append(f"- **South Indian Indicators:** {si_str}")
        if ashtakoot.d7_vitality is not None:
            d7 = ashtakoot.d7_vitality
            lines.append(
                f"- **D7 Saptamsha & 5th-House Vitality Cross-Check:** {d7.status} ({d7.combined_score:.1f}%) — "
                f"Partner A ({d7.partner_a.vitality_score:.0f}%, D1 5L {d7.partner_a.fifth_lord}, D7 5L {d7.partner_a.d7_fifth_lord}), "
                f"Partner B ({d7.partner_b.vitality_score:.0f}%, D1 5L {d7.partner_b.fifth_lord}, D7 5L {d7.partner_b.d7_fifth_lord}). {d7.nadi_context_note}"
            )
        if ashtakoot.bhakoot_convention_note:
            lines.append(f"- *{ashtakoot.bhakoot_convention_note}*")

        rendered_aspects = parashari.cross_aspects[:12]
        special_count = sum(1 for a in rendered_aspects if a.is_special_drishti)
        lines.extend([
            "",
            "## 4. EYE 1 — PARASHARI D1/D9 SYNASTRY, CROSS-ASHTAKAVARGA & PRAKRITI",
            f"- **Lagna Axis:** {parashari.lagna_axis} ({parashari.lagna_axis_quality}) | Lagna Lords: {parashari.lagna_lord_a} ↔ {parashari.lagna_lord_b} ({parashari.lagna_lord_maitri_ab} / {parashari.lagna_lord_maitri_ba}) | Score: {parashari.lagna_harmony_score:.1f}%",
            f"- **D9 Navamsha Lock:** Score **{parashari.d9_lock_score:.1f}%** | D9 Lagna Axis: {parashari.d9_lagna_axis} | D9-to-D9 Planetary Links: {len(parashari.d9_to_d9_links)}",
            f"- **Cross-Ashtakavarga:** Mutual **{parashari.cross_ashtakavarga.mutual_score:.1f}%** (A→B {parashari.cross_ashtakavarga.a_nourishes_b_score:.1f}%, B→A {parashari.cross_ashtakavarga.b_nourishes_a_score:.1f}%)",
            f"- **Prakriti & Elements:** {parashari.prakriti.temperament_dynamic} (Weighted peak A: {parashari.prakriti.dominant_element_a}/{parashari.prakriti.dominant_dosha_a}, B: {parashari.prakriti.dominant_element_b}/{parashari.prakriti.dominant_dosha_b})",
            f"- **Top Cross-Chart Planetary, Nodal & Vishesha Drishti Aspects ({special_count} special aspects):**",
        ])
        for asp in rendered_aspects:
            if (
                asp.is_special_drishti
                and asp.caster_partner
                and asp.caster_planet
                and asp.target_partner
                and asp.target_planet
                and asp.drishti_house
            ):
                ord_lbl = f"{asp.drishti_house}th" if asp.drishti_house in (4, 5, 8, 9, 10) else "3rd"
                lines.append(
                    f"  - Partner {asp.caster_partner} {asp.caster_planet} ({ord_lbl} Vishesha Drishti) → "
                    f"Partner {asp.target_partner} {asp.target_planet} (orb {asp.orb_degrees:.1f}°, {asp.domain}, {asp.polarity}): {asp.interpretation}"
                )
            else:
                lines.append(
                    f"  - Partner A {asp.planet_a} {asp.aspect_type} Partner B {asp.planet_b} (orb {asp.orb_degrees:.1f}°, {asp.domain}, {asp.polarity}): {asp.interpretation}"
                )
        if parashari.d9_to_d9_links:
            def _d9_lbl(name: str) -> str:
                return name if name.startswith("D9 ") else f"D9 {name}"

            lines.append("- **D9-to-D9 Planetary Interlocks:**")
            for lk9 in parashari.d9_to_d9_links[:6]:
                lines.append(
                    f"  - Partner A {_d9_lbl(lk9.planet_a)} ({lk9.sign_a}) ↔ Partner B {_d9_lbl(lk9.planet_b)} ({lk9.sign_b}): {lk9.axis} ({lk9.quality})"
                )
        if parashari.d1_house_overlays:
            lines.append("- **Key D1 → D1 Relational House Overlays:**")
            for ov in parashari.d1_house_overlays[:8]:
                src_p = "Partner A" if ov.source_partner == "A" else "Partner B"
                tgt_p = "Partner B" if ov.source_partner == "A" else "Partner A"
                lines.append(
                    f"  - {src_p} {ov.planet} ({ov.source_sign}) → {tgt_p} D1 H{ov.target_house} ({ov.quality}): {ov.interpretation}"
                )

        lines.extend([
            "",
            "## 5. EYE 2 — JAIMINI SOUL-BOND INTERLOCK (7-KARAKA STANDARD)",
            f"- **Overall Jaimini Score:** {jaimini.overall_jaimini_score:.1f}% (UL Longevity {jaimini.ul_longevity_score:.1f}%, Soul Bond {jaimini.soul_bond_score:.1f}%, A7 Chemistry {jaimini.a7_chemistry_score:.1f}%)",
            f"- **Partner A:** AK {jaimini.ak_a}, DK {jaimini.dk_a}, UL {jaimini.ul_a_sign}"
            + (f" [{jaimini.ul_lord_audit_a}]" if jaimini.ul_lord_audit_a else "")
            + f", AL {jaimini.al_a_sign}, A7 {jaimini.a7_a_sign}",
            f"- **Partner B:** AK {jaimini.ak_b}, DK {jaimini.dk_b}, UL {jaimini.ul_b_sign}"
            + (f" [{jaimini.ul_lord_audit_b}]" if jaimini.ul_lord_audit_b else "")
            + f", AL {jaimini.al_b_sign}, A7 {jaimini.a7_b_sign}",
        ])
        if jaimini.karaka_sensitivity_notes:
            lines.append(f"- **Close-Degree Karaka Sensitivity:** {' | '.join(jaimini.karaka_sensitivity_notes)}")
        for lk in jaimini.links:
            lines.append(f"  - **{lk.title}** ({lk.quality}, {lk.points:.0f}%): {lk.detail}")

        lines.extend([
            "",
            "## 6. EYE 3 — KP STELLAR & CUSPAL RESONANCE",
            f"- **Overall KP Score:** {kp.overall_kp_score:.1f}% (Cuspal Alignment {kp.cuspal_alignment_score:.1f}%, Cross-Stellar {kp.stellar_synergy_score:.1f}%)",
            f"- **Partner A 7th CSL:** {kp.promise_a.csl_7th} (Star {kp.promise_a.csl_7th_star_lord}, Primary H: {kp.promise_a.csl_7th_primary_houses}) → {kp.promise_a.promise_grade} ({kp.promise_a.promise_score:.0f}%)",
            f"- **Partner B 7th CSL:** {kp.promise_b.csl_7th} (Star {kp.promise_b.csl_7th_star_lord}, Primary H: {kp.promise_b.csl_7th_primary_houses}) → {kp.promise_b.promise_grade} ({kp.promise_b.promise_score:.0f}%)",
            "",
            "## 7. 15-YEAR TEMPORAL SYNCHRONIZATION (DASHAS & TRANSITS)",
            f"- **Active Dashas:** Partner A `{temporal.current_dasha_a}` (Chara: {temporal.current_chara_a}) | Partner B `{temporal.current_dasha_b}` (Chara: {temporal.current_chara_b})",
            f"- **Temporal Score:** {temporal.temporal_sync_score:.1f}% | {temporal.near_term_outlook}",
            f"- **15-Yr Event Counts:** {temporal.golden_windows_count} Golden Union | {temporal.anchor_windows_count} Anchor | {temporal.dasha_sandhi_count} Dasha-Sandhi | {temporal.stress_convergence_count} Stress Convergence",
        ])
        if temporal.saturn_phase_a is not None and temporal.saturn_phase_b is not None:
            sa = temporal.saturn_phase_a
            sb = temporal.saturn_phase_b
            lines.append(
                f"- **Saturn Transit Phases (Zero-PII):** Partner A `{sa.current_status}` (H{sa.current_house_from_moon} from Moon, {len(sa.upcoming_windows)} window(s)) | "
                f"Partner B `{sb.current_status}` (H{sb.current_house_from_moon} from Moon, {len(sb.upcoming_windows)} window(s))"
            )
        for ev in temporal.events:
            ev_title = ev.canonical_title or ev.title
            ev_detail = ev.canonical_detail or ev.detail
            lines.append(
                f"  - `[{ev.start_date} → {ev.end_date}]` **{ev.event_type}** ({ev.severity_or_strength}): {ev_title} — {ev_detail}"
            )

        lines.extend([
            "",
            "## 8. DETERMINISTIC EXECUTIVE SYNTHESIS & COUPLE PLAYBOOK",
            f"- **Verdict:** {dynamics.executive_verdict}",
            f"- **Ashtakoot Context:** {dynamics.ashtakoot_context_note}",
            f"- **Karmic Signature:** {dynamics.karmic_signature.title} — {dynamics.karmic_signature.insight}",
        ])
        if dynamics.playbook is not None:
            pb = dynamics.playbook
            lines.extend([
                f"- **Communication Protocol:** {pb.communication_protocol}",
                f"- **Conflict Cool-Down Ritual:** {pb.conflict_cooldown_ritual}",
                f"- **Shared Rhythm Guidance:** {pb.shared_rhythm_guidance}",
                f"- **Financial & Home Dynamic:** {pb.financial_and_home_dynamic}",
            ])

        markdown = "\n".join(lines)

        # Strictly Zero-PII structured JSON payload (no personal names/cities/labels)
        structured_payload: Dict[str, Any] = {
            "meta": {
                "schema_version": "trinetri_compatibility_v1",
                "zero_pii": True,
                "ayanamsha": ayanamsha,
                "node_type": node_type,
                "horizon_start": temporal.window_start,
                "horizon_end": temporal.window_end,
            },
            "verdict": {
                "composite_index": composite_index,
                "raw_composite_index": raw_composite_index if raw_composite_index is not None else composite_index,
                "structural_veto_flags": veto_list,
                "veto_cap_note": veto_cap_note,
                "harmony_tier": harmony_tier,
                "executive_verdict": dynamics.executive_verdict,
                "pillars": [p.model_dump() for p in pillars],
            },
            "ashtakoot": {
                "raw_total": ashtakoot.raw_total,
                "effective_total": ashtakoot.effective_total,
                "evaluation_mode": ashtakoot.evaluation_mode,
                "active_doshas": ashtakoot.active_doshas,
                "cancelled_doshas": ashtakoot.cancelled_doshas,
                "kootas": [k.model_dump() for k in ashtakoot.kootas],
                "south_indian_checks": [c.model_dump() for c in ashtakoot.south_indian_checks],
                "bhakoot_convention_note": ashtakoot.bhakoot_convention_note,
                "d7_vitality": (
                    {
                        "combined_score": ashtakoot.d7_vitality.combined_score,
                        "status": ashtakoot.d7_vitality.status,
                        "nadi_context_note": ashtakoot.d7_vitality.nadi_context_note,
                        "partner_a": {
                            **ashtakoot.d7_vitality.partner_a.model_dump(),
                            "partner_label": "Partner A",
                        },
                        "partner_b": {
                            **ashtakoot.d7_vitality.partner_b.model_dump(),
                            "partner_label": "Partner B",
                        },
                    }
                    if ashtakoot.d7_vitality is not None
                    else None
                ),
            },
            "papa_samya": {
                "balance_status": papa_samya.balance_status,
                "papa_a_effective": papa_samya.papa_a.effective_papa_total,
                "papa_b_effective": papa_samya.papa_b.effective_papa_total,
                "papa_difference": papa_samya.papa_difference,
                "mutual_manglik_neutralized": papa_samya.mutual_manglik_neutralized,
                "papa_samya_score": papa_samya.papa_samya_score,
                "partner_a_kuja": papa_samya.papa_a.kuja_intensity,
                "partner_b_kuja": papa_samya.papa_b.kuja_intensity,
            },
            "parashari": {
                "lagna_axis": parashari.lagna_axis,
                "lagna_harmony_score": parashari.lagna_harmony_score,
                "d9_lagna_axis": parashari.d9_lagna_axis,
                "d9_lock_score": parashari.d9_lock_score,
                "d9_to_d9_links": [lk.model_dump() for lk in parashari.d9_to_d9_links],
                "d1_house_overlays": [ov.model_dump() for ov in parashari.d1_house_overlays],
                "cross_ashtakavarga_mutual": parashari.cross_ashtakavarga.mutual_score,
                "prakriti_score": parashari.prakriti.compatibility_score,
                "vishesha_drishti_count": special_count,
                "top_aspects": [a.model_dump() for a in parashari.cross_aspects[:12]],
            },
            "jaimini": {
                "overall_score": jaimini.overall_jaimini_score,
                "ul_longevity_score": jaimini.ul_longevity_score,
                "soul_bond_score": jaimini.soul_bond_score,
                "a7_chemistry_score": jaimini.a7_chemistry_score,
                "ul_to_ul_axis": jaimini.ul_to_ul_axis,
                "ul_lord_audit_a": jaimini.ul_lord_audit_a,
                "ul_lord_audit_b": jaimini.ul_lord_audit_b,
                "karaka_sensitivity_notes": jaimini.karaka_sensitivity_notes,
                "links": [lk.model_dump() for lk in jaimini.links],
            },
            "kp": {
                "overall_score": kp.overall_kp_score,
                "cuspal_alignment_score": kp.cuspal_alignment_score,
                "stellar_synergy_score": kp.stellar_synergy_score,
                "partner_a_csl_7th": kp.promise_a.csl_7th,
                "partner_b_csl_7th": kp.promise_b.csl_7th,
            },
            "temporal": {
                "score": temporal.temporal_sync_score,
                "near_term_outlook": temporal.near_term_outlook,
                "saturn_phase_a": (
                    {**temporal.saturn_phase_a.model_dump(), "partner_label": "Partner A"}
                    if temporal.saturn_phase_a is not None
                    else None
                ),
                "saturn_phase_b": (
                    {**temporal.saturn_phase_b.model_dump(), "partner_label": "Partner B"}
                    if temporal.saturn_phase_b is not None
                    else None
                ),
                "events": [
                    {
                        **e.model_dump(exclude={"canonical_title", "canonical_detail"}),
                        "title": e.canonical_title or e.title,
                        "detail": e.canonical_detail or e.detail,
                    }
                    for e in temporal.events
                ],
            },
            "playbook": dynamics.playbook.model_dump() if dynamics.playbook is not None else None,
        }

        return CompatibilityDossierReport(
            markdown_dossier=markdown,
            system_prompt_recommendation=_SYNASTRY_SYSTEM_PROMPT,
            structured_payload=structured_payload,
        )
