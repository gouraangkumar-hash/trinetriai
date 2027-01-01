"""Pydantic v2 data models for the Trinetri Multi-System Compatibility Engine.

Covers all five layers:
- Expanded Ashtakoot (36-point + Bhanga cancellations + South Indian checks)
- Individual Relational Promise & Symmetric Papa Samya (Manglik / Malefic Balance)
- Parashari D1/D9 Cross-Lock, Aspects, Cross-Ashtakavarga & Prakriti Pairing
- Jaimini Soul-Bond Interlock (UL, AL, AK-DK, Karakamsha, A7)
- KP Stellar & Cuspal Resonance (7th/5th/11th CSL & Cross-Significators)
- 15-Year Temporal Dasha & Transit Synchronization
- 6-Pillar Profile, Composite Harmony Index, Qualitative Dynamics Map & AI Dossier
"""

from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, ConfigDict, Field


# =============================================================================
# Request / Partner Input Schemas
# =============================================================================

class PartnerBirthInput(BaseModel):
    """Birth parameters for one partner in a compatibility calculation."""
    label: str = Field(default="Partner", max_length=64)
    year: int = Field(default=1995, ge=1, le=9999)
    month: int = Field(default=10, ge=1, le=12)
    day: int = Field(default=15, ge=1, le=31)
    hour: int = Field(default=14, ge=0, le=23)
    minute: int = Field(default=30, ge=0, le=59)
    second: float = Field(default=0.0, ge=0.0, lt=60.0)
    city: str = Field(default="Jaipur, India", max_length=160)
    latitude: float = Field(default=26.9124, ge=-90.0, le=90.0)
    longitude: float = Field(default=75.7873, ge=-180.0, le=180.0)
    timezone_str: str = Field(default="Asia/Kolkata", max_length=64)
    gender: Literal["male", "female", "other"] = Field(default="male")


class CompatibilityRequest(BaseModel):
    """Full request payload for Trinetri multi-system compatibility calculation."""
    partner_a: PartnerBirthInput
    partner_b: PartnerBirthInput
    ayanamsha: str = Field(default="Lahiri")
    node_type: str = Field(default="Mean")
    chart_style: Literal["north", "south"] = Field(default="north")
    sign_mode: Literal["sanskrit", "english"] = Field(default="sanskrit")
    theme_mode: Literal["light", "dark"] = Field(default="light")
    reference_date: Optional[str] = Field(
        default=None,
        description="Optional ISO date (YYYY-MM-DD) for 15-year Temporal Sync start",
    )


# =============================================================================
# Layer 0: Expanded Ashtakoot & South Indian Checks
# =============================================================================

class KootaEvaluation(BaseModel):
    """Detailed evaluation of a single Ashtakoot factor."""
    model_config = ConfigDict(frozen=True)

    id: str
    name: str
    sanskrit_name: str
    domain: str
    max_points: float
    raw_points: float
    effective_points: float
    partner_a_trait: str
    partner_b_trait: str
    is_dosha: bool = False
    is_cancelled: bool = False
    cancellation_rule: Optional[str] = None
    status: Literal["Excellent", "Good", "Moderate", "Cancelled Dosha", "Dosha", "Low"]
    interpretation: str


class SouthIndianCheck(BaseModel):
    """Supporting South Indian Dashakoota indicator (Rajju, Vedha, Mahendra, Stree-Deergha)."""
    model_config = ConfigDict(frozen=True)

    id: str
    name: str
    passed: bool
    severity: Literal["Auspicious", "Neutral", "Caution"]
    partner_a_value: str
    partner_b_value: str
    detail: str


class D7PartnerVitality(BaseModel):
    """D7 Saptamsha & 5th-house progeny/vitality profile for one native."""
    partner_label: str
    fifth_sign: str
    fifth_lord: str
    fifth_lord_house: int
    fifth_lord_dignity: str
    d7_lagna_sign: str
    d7_fifth_lord: str
    d7_fifth_lord_dignity: str
    jupiter_status: str
    vitality_score: float = Field(ge=0.0, le=100.0)


class D7VitalityCrossCheck(BaseModel):
    """D7 Saptamsha & 5th-house cross-check contextualizing Nadi Koota."""
    partner_a: D7PartnerVitality
    partner_b: D7PartnerVitality
    combined_score: float = Field(ge=0.0, le=100.0)
    status: Literal["Strong Vitality", "Supportive", "Needs Care"]
    nadi_context_note: str


class AshtakootReport(BaseModel):
    """Complete 36-point Ashtakoot + Bhanga cancellations + South Indian checks + D7 vitality."""
    raw_total: float = Field(ge=0.0, le=36.0)
    effective_total: float = Field(ge=0.0, le=36.0)
    max_total: float = 36.0
    raw_percentage: float = Field(ge=0.0, le=100.0)
    effective_percentage: float = Field(ge=0.0, le=100.0)
    evaluation_mode: str = Field(
        description="Canonical Groom/Bride orientation or Symmetric Modern evaluation"
    )
    kootas: List[KootaEvaluation]
    south_indian_checks: List[SouthIndianCheck]
    active_doshas: List[str] = Field(default_factory=list)
    cancelled_doshas: List[str] = Field(default_factory=list)
    verdict_summary: str
    bhakoot_convention_note: str = ""
    d7_vitality: Optional[D7VitalityCrossCheck] = None


# =============================================================================
# Layer 1: Individual Relational Promise & Symmetric Papa Samya
# =============================================================================

class IndividualRelationalBaseline(BaseModel):
    """Standalone relationship promise profile for one native."""
    partner_label: str
    gender: str
    lagna_sign: str
    lagna_sign_id: int
    lagna_lord: str
    moon_sign: str
    moon_sign_id: int
    moon_nakshatra: str
    moon_pada: int
    seventh_sign: str
    seventh_lord: str
    seventh_lord_house: int
    seventh_lord_dignity: str
    seventh_lord_bala: float
    seventh_lord_conditions: List[str] = Field(default_factory=list)
    seventh_occupants: List[str] = Field(default_factory=list)
    d9_lagna_sign: str
    d9_lagna_sign_id: int
    d9_seventh_sign: str
    d9_seventh_lord: str
    d1_seventh_lord_in_d9_house: int
    d1_seventh_lord_in_d9_dignity: str
    venus_sign: str
    venus_house: int
    venus_dignity: str
    venus_bala: float
    venus_conditions: List[str] = Field(default_factory=list)
    jupiter_sign: str
    jupiter_house: int
    jupiter_dignity: str
    jupiter_bala: float
    jupiter_conditions: List[str] = Field(default_factory=list)
    dainya_parivartana_notes: List[str] = Field(default_factory=list)
    primary_karaka: str
    darakaraka: str
    darakaraka_sign: str
    upapada_lagna_sign: str
    upapada_lagna_house: int
    ul_status: str = ""
    ul_lord_resolution_note: Optional[str] = None
    second_from_ul_sign: str
    second_from_ul_status: str
    kp_7th_csl: str
    kp_7th_csl_star_lord: str
    kp_7th_promise_status: str
    promise_score: float = Field(ge=0.0, le=100.0)
    summary_notes: List[str] = Field(default_factory=list)


class PapaContributionItem(BaseModel):
    """Malefic house placement contributing to Papa Samya score."""
    planet: str
    reference: Literal["Lagna", "Moon", "Venus"]
    house_from_ref: int
    base_weight: float
    ref_multiplier: float
    effective_weight: float
    is_mitigated: bool = False
    mitigation_reason: Optional[str] = None


class PartnerPapaProfile(BaseModel):
    """Papa Samya and Kuja/Manglik Dosha summary for one partner."""
    partner_label: str
    from_lagna_score: float
    from_moon_score: float
    from_venus_score: float
    raw_papa_total: float
    effective_papa_total: float
    kuja_dosha_present: bool
    kuja_dosha_cancelled: bool
    kuja_intensity: Literal["None", "Cancelled", "Moderate", "High"]
    kuja_houses: Dict[str, int] = Field(
        default_factory=dict, description="Mars house from Lagna, Moon, Venus"
    )
    kuja_cancellation_reasons: List[str] = Field(default_factory=list)
    contributions: List[PapaContributionItem] = Field(default_factory=list)


class PapaSamyaReport(BaseModel):
    """Layer 1 report combining both baselines and symmetric Papa Samya balance."""
    baseline_a: IndividualRelationalBaseline
    baseline_b: IndividualRelationalBaseline
    papa_a: PartnerPapaProfile
    papa_b: PartnerPapaProfile
    papa_difference: float
    balance_ratio: float = Field(ge=0.0, le=1.0)
    balance_status: Literal[
        "Balanced & Mutually Neutralized",
        "Compatible Balance",
        "Mild Asymmetry",
        "Significant Imbalance",
    ]
    mutual_manglik_neutralized: bool = False
    papa_samya_score: float = Field(ge=0.0, le=100.0)
    verdict_summary: str


# =============================================================================
# Layer 2 (Eye 1): Parashari D1/D9 Synastry, Cross-Ashtakavarga & Prakriti
# =============================================================================

class D9CrossOverlayItem(BaseModel):
    """Where one partner's D1 anchor falls inside the other's D9 Navamsha."""
    source_partner: Literal["A", "B"]
    source_point: str
    source_d1_sign: str
    target_d9_house: int
    target_d9_sign: str
    quality: Literal["Deep Resonance", "Supportive", "Neutral", "Friction"]
    interpretation: str


class D9PlanetLinkItem(BaseModel):
    """Sign-based planetary interlock directly inside both partners' D9 Navamsha charts."""
    planet_a: str
    planet_b: str
    axis: str
    sign_a: str
    sign_b: str
    quality: Literal["Deep Resonance", "Supportive", "Friction"]
    detail: str


class CrossAspectItem(BaseModel):
    """Significant cross-chart planetary, nodal, or classical Vishesha Drishti aspect."""
    planet_a: str
    planet_b: str
    aspect_type: str  # Conjunction, Opposition (1/7), Trine (5/9), Special Drishti, Nodal Axis
    orb_degrees: float
    domain: Literal["Chemistry", "Emotional", "Growth & Dharma", "Stability", "Karmic", "Communication"]
    polarity: Literal["Harmonious", "Intense / Karmic", "Challenging"]
    impact_score: float  # -10 to +10
    interpretation: str
    is_special_drishti: bool = False
    caster_partner: Optional[Literal["A", "B"]] = None
    caster_planet: Optional[str] = None
    target_partner: Optional[Literal["A", "B"]] = None
    target_planet: Optional[str] = None
    drishti_house: Optional[int] = None


class CrossAshtakavargaEntry(BaseModel):
    """How Partner X's planet activates Partner Y's SAV & BAV bindus."""
    source_partner: Literal["A", "B"]
    planet: str
    sign_name: str
    sign_id: int
    target_house: int
    target_sav_bindus: int
    target_bav_bindus: Optional[int] = None
    quality: Literal["Nourishing", "Steady", "Low-Support"]
    note: str


class CrossAshtakavargaSummary(BaseModel):
    """Bidirectional Cross-Ashtakavarga nourishment summary."""
    a_into_b: List[CrossAshtakavargaEntry]
    b_into_a: List[CrossAshtakavargaEntry]
    a_nourishes_b_score: float = Field(ge=0.0, le=100.0)
    b_nourishes_a_score: float = Field(ge=0.0, le=100.0)
    mutual_score: float = Field(ge=0.0, le=100.0)
    symmetry_note: str


class PrakritiComparison(BaseModel):
    """Elemental and Ayurvedic Dosha (Vata/Pitta/Kapha) interplay."""
    elements_a: Dict[str, int]
    elements_b: Dict[str, int]
    doshas_a: Dict[str, int]
    doshas_b: Dict[str, int]
    dominant_element_a: str
    dominant_element_b: str
    dominant_dosha_a: str
    dominant_dosha_b: str
    lagna_element_a: str = ""
    lagna_element_b: str = ""
    moon_element_a: str = ""
    moon_element_b: str = ""
    nadi_prakriti_a: str = ""
    nadi_prakriti_b: str = ""
    weighted_anchor_label: str = "Chart-Weighted (Lagna 2.5, Moon 2.5, Sun 1.5, Planets 1.0, Nodes 0.5)"
    compatibility_score: float = Field(ge=0.0, le=100.0)
    temperament_dynamic: str
    conflict_trigger_note: str


class InteractivePlanetOverlay(BaseModel):
    """Precomputed interactive hover payload for Dual Chart Cross-Highlight UI."""
    planet: str
    glyph: str
    own_d1_sign: str
    own_d1_sign_id: int
    own_d1_house: int
    own_d9_sign: str
    own_d9_sign_id: int
    own_d9_house: int
    partner_d1_house: int
    partner_d9_house: int
    partner_sav_bindus: int
    partner_bav_bindus: Optional[int] = None
    key_synastry_notes: List[str] = Field(default_factory=list)


class D1HouseOverlayItem(BaseModel):
    """Where one partner's key D1 planet lands in the other partner's natal D1 house."""
    source_partner: Literal["A", "B"]
    planet: str
    source_sign: str
    target_house: int
    quality: Literal["Deep Resonance", "Supportive", "Intense / Karmic", "Friction"]
    interpretation: str


class ParashariSynastryReport(BaseModel):
    """Complete Eye 1 Parashari Synastry report."""
    lagna_axis: str
    lagna_axis_quality: Literal["Harmonious", "Balanced", "Challenging"]
    lagna_lord_a: str
    lagna_lord_b: str
    lagna_lord_maitri_ab: str
    lagna_lord_maitri_ba: str
    lagna_harmony_score: float = Field(ge=0.0, le=100.0)
    d9_lagna_axis: str
    d9_cross_overlays: List[D9CrossOverlayItem]
    d9_to_d9_links: List[D9PlanetLinkItem] = Field(default_factory=list)
    d1_house_overlays: List[D1HouseOverlayItem] = Field(default_factory=list)
    d9_lock_score: float = Field(ge=0.0, le=100.0)
    cross_aspects: List[CrossAspectItem]
    chemistry_aspect_score: float = Field(ge=0.0, le=100.0)
    emotional_aspect_score: float = Field(ge=0.0, le=100.0)
    dharmic_aspect_score: float = Field(ge=0.0, le=100.0)
    stability_aspect_score: float = Field(ge=0.0, le=100.0)
    communication_aspect_score: float = Field(ge=0.0, le=100.0)
    nodal_karmic_links: List[CrossAspectItem] = Field(default_factory=list)
    cross_ashtakavarga: CrossAshtakavargaSummary
    prakriti: PrakritiComparison
    interactive_overlays_a_to_b: List[InteractivePlanetOverlay]
    interactive_overlays_b_to_a: List[InteractivePlanetOverlay]


# =============================================================================
# Layer 2 (Eye 2): Jaimini Soul-Bond Interlock (7-Karaka Standard)
# =============================================================================

class JaiminiLinkItem(BaseModel):
    """Single evaluated Jaimini cross-chart interlock."""
    category: Literal["Upapada Axis", "UL Support", "AK-DK Soul Bond", "Karakamsha", "A7 Darapada"]
    title: str
    quality: Literal["Strong Resonance", "Supportive", "Neutral", "Friction"]
    points: float
    detail: str


class JaiminiSynastryReport(BaseModel):
    """Complete Eye 2 Jaimini Synastry report (7-Chara-Karaka standard)."""
    scheme_note: str = "7-Chara-Karaka Scheme (K.N. Rao / Trinetri Standard)"
    ak_a: str
    dk_a: str
    ul_a_sign: str
    al_a_sign: str
    a7_a_sign: str
    ak_b: str
    dk_b: str
    ul_b_sign: str
    al_b_sign: str
    a7_b_sign: str
    ul_to_ul_axis: str
    ul_a_to_lagna_b_axis: str
    ul_b_to_lagna_a_axis: str
    links: List[JaiminiLinkItem]
    ul_lord_audit_a: str = ""
    ul_lord_audit_b: str = ""
    karaka_sensitivity_notes: List[str] = Field(default_factory=list)
    soul_bond_score: float = Field(ge=0.0, le=100.0)
    ul_longevity_score: float = Field(ge=0.0, le=100.0)
    a7_chemistry_score: float = Field(ge=0.0, le=100.0)
    overall_jaimini_score: float = Field(ge=0.0, le=100.0)


# =============================================================================
# Layer 2 (Eye 3): KP Stellar & Cuspal Resonance
# =============================================================================

class KPCuspPromiseProfile(BaseModel):
    """KP marriage/romance promise profile for one partner."""
    partner_label: str
    csl_7th: str
    csl_7th_star_lord: str
    csl_7th_sub_lord: str
    csl_7th_primary_houses: List[int] = Field(default_factory=list)
    csl_7th_secondary_houses: List[int] = Field(default_factory=list)
    csl_7th_is_untenanted: bool = False
    csl_5th: str
    csl_11th: str
    promise_grade: Literal["Strong Union", "Supportive", "Mixed / Delayed", "Friction-Prone"]
    promise_score: float = Field(ge=0.0, le=100.0)
    interpretation: str


class KPStellarLinkItem(BaseModel):
    """How Partner X's anchor Star/Sub-Lord resonates in Partner Y's KP matrix."""
    source_partner: Literal["A", "B"]
    anchor_point: str
    star_lord: str
    sub_lord: str
    target_signified_houses_star: List[int]
    target_signified_houses_sub: List[int]
    quality: Literal["High Synergy", "Supportive", "Neutral", "Friction"]
    detail: str


class KPSynastryReport(BaseModel):
    """Complete Eye 3 KP Synastry report."""
    promise_a: KPCuspPromiseProfile
    promise_b: KPCuspPromiseProfile
    stellar_links: List[KPStellarLinkItem]
    cuspal_alignment_score: float = Field(ge=0.0, le=100.0)
    stellar_synergy_score: float = Field(ge=0.0, le=100.0)
    overall_kp_score: float = Field(ge=0.0, le=100.0)


# =============================================================================
# Layer 3: 15-Year Temporal Dasha & Transit Synchronization
# =============================================================================

class DashaRibbonSegment(BaseModel):
    """A timeline segment for parallel visual ribbon rendering."""
    lord: str
    sub_lord: str
    start_date: str  # YYYY-MM-DD
    end_date: str    # YYYY-MM-DD
    start_pct: float = Field(ge=0.0, le=100.0)
    width_pct: float = Field(ge=0.0, le=100.0)
    tone: Literal["Benefic", "Neutral", "Challenging"]
    chara_md: str = ""
    sade_sati_active: bool = False


class TemporalEventItem(BaseModel):
    """Detected couple-level temporal milestone or alert within the 15-year window."""
    event_type: Literal[
        "Golden Union Window",
        "Anchor Window",
        "Dasha-Sandhi Alert",
        "Stress Convergence",
        "Background Supportive Period",
    ]
    start_date: str
    end_date: str
    severity_or_strength: Literal["High", "Moderate"]
    title: str
    detail: str
    guidance: str
    canonical_title: Optional[str] = None
    canonical_detail: Optional[str] = None


class SaturnPhaseWindow(BaseModel):
    """Single contiguous Sade Sati, Kantak Shani, or Ashtama Shani transit phase within the 15-year window."""
    phase: Literal[
        "Sade Sati — Rising (12th)",
        "Sade Sati — Peak (1st)",
        "Sade Sati — Setting (2nd)",
        "Kantak Shani (4th)",
        "Ashtama Shani (8th)",
    ]
    start_date: str
    end_date: str
    months: int
    is_active_now: bool = False


class PartnerSaturnPhaseProfile(BaseModel):
    """Explicit Sade Sati / Kantak / Ashtama Shani status and upcoming windows for one partner."""
    partner_label: str
    moon_sign: str
    current_saturn_sign: str
    current_house_from_moon: int
    current_status: Literal[
        "Clear",
        "Sade Sati — Rising (12th)",
        "Sade Sati — Peak (1st)",
        "Sade Sati — Setting (2nd)",
        "Kantak Shani (4th)",
        "Ashtama Shani (8th)",
    ]
    upcoming_windows: List[SaturnPhaseWindow] = Field(default_factory=list)


class TemporalSyncReport(BaseModel):
    """15-year parallel Dasha & slow-transit synchronization report."""
    window_start: str
    window_end: str
    horizon_years: int = 15
    current_dasha_a: str
    current_dasha_b: str
    current_chara_a: str
    current_chara_b: str
    ribbon_a: List[DashaRibbonSegment]
    ribbon_b: List[DashaRibbonSegment]
    events: List[TemporalEventItem]
    golden_windows_count: int
    anchor_windows_count: int
    dasha_sandhi_count: int
    stress_convergence_count: int
    near_term_outlook: str
    temporal_sync_score: float = Field(ge=0.0, le=100.0)
    saturn_phase_a: Optional[PartnerSaturnPhaseProfile] = None
    saturn_phase_b: Optional[PartnerSaturnPhaseProfile] = None


# =============================================================================
# Layer 4: 6-Pillar Profile, Composite Index & Qualitative Dynamics Map
# =============================================================================

class PillarScore(BaseModel):
    """Single pillar score in the 6-dimensional compatibility profile."""
    id: str
    name: str
    short_label: str
    weight: float = Field(gt=0.0, le=1.0)
    score: float = Field(ge=0.0, le=100.0)
    weighted_contribution: float
    grade: Literal["Exceptional", "Strong", "Balanced", "Complex", "Challenging"]
    target_tab: str
    key_drivers: List[str] = Field(default_factory=list)
    summary: str


class DynamicsCard(BaseModel):
    """Citation-backed strength, watch-point, or karmic dynamic."""
    title: str
    tag: str
    astrological_basis: str
    insight: str
    actionable_guidance: Optional[str] = None


class CouplePlaybook(BaseModel):
    """Deterministic practical playbook distilled from computed synastry metrics."""
    communication_protocol: str
    conflict_cooldown_ritual: str
    shared_rhythm_guidance: str
    financial_and_home_dynamic: str


class QualitativeDynamicsMap(BaseModel):
    """Deterministic qualitative synthesis derived strictly from computed math."""
    executive_verdict: str
    strengths: List[DynamicsCard]
    watch_points: List[DynamicsCard]
    karmic_signature: DynamicsCard
    ashtakoot_context_note: str
    playbook: Optional[CouplePlaybook] = None


# =============================================================================
# Layer 5: Zero-PII Exportable AI Dossier & Master Response
# =============================================================================

class CompatibilityDossierReport(BaseModel):
    """Exportable Zero-PII Compatibility AI Dossier."""
    markdown_dossier: str
    system_prompt_recommendation: str
    structured_payload: Dict[str, Any]


class CompatibilityFullReport(BaseModel):
    """Complete deterministic Trinetri compatibility calculation response."""
    status: str = "success"
    partner_a_summary: Dict[str, Any]
    partner_b_summary: Dict[str, Any]
    composite_index: float = Field(ge=0.0, le=100.0)
    raw_composite_index: float = Field(default=0.0, ge=0.0, le=100.0)
    structural_veto_flags: List[str] = Field(default_factory=list)
    veto_cap_applied: Optional[float] = None
    veto_cap_note: Optional[str] = None
    harmony_tier: str
    harmony_tier_subtitle: str
    pillars: List[PillarScore]
    dynamics: QualitativeDynamicsMap
    ashtakoot: AshtakootReport
    papa_samya: PapaSamyaReport
    parashari: ParashariSynastryReport
    jaimini: JaiminiSynastryReport
    kp: KPSynastryReport
    temporal: TemporalSyncReport
    partner_a_d1_svg: str = ""
    partner_b_d1_svg: str = ""
    partner_a_d9_svg: str = ""
    partner_b_d9_svg: str = ""
    radar_svg: str = ""
    ai_dossier: CompatibilityDossierReport
