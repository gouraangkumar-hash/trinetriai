"""Trinetri Multi-Agent Astrological Orchestration Engine.

Orchestrates the Three Eyes (Parashara, KP, Jaimini) concurrent evaluations
via asyncio.gather and streams the synthesized consensus to the client via SSE.
"""

import asyncio
import hashlib
import json
import logging
import re
from typing import Any, AsyncIterator, Dict, List, Optional, Tuple

from core.constants import PLANET_NATURAL_DOSHA_WEIGHTS, SIGN_DOSHA_WEIGHTS, ZODIAC_SIGNS, PlanetEnum
from prompts.parashari_prompt import (
    EYE_1_PARASHARI_SYSTEM_PROMPT,
    EYE_1_PARASHARI_WWH_SYSTEM_PROMPT,
    EYE_1_PARASHARI_CAREER_SYSTEM_PROMPT,
    EYE_1_PARASHARI_RELATIONSHIPS_SYSTEM_PROMPT,
    EYE_1_PARASHARI_DASHA_SYSTEM_PROMPT,
    build_parashari_prompt,
)
from prompts.kp_prompt import (
    EYE_2_KP_SYSTEM_PROMPT,
    EYE_2_KP_WWH_SYSTEM_PROMPT,
    EYE_2_KP_CAREER_SYSTEM_PROMPT,
    EYE_2_KP_RELATIONSHIPS_SYSTEM_PROMPT,
    EYE_2_KP_DASHA_SYSTEM_PROMPT,
    build_kp_prompt,
)
from prompts.jaimini_prompt import (
    EYE_3_JAIMINI_SYSTEM_PROMPT,
    EYE_3_JAIMINI_WWH_SYSTEM_PROMPT,
    EYE_3_JAIMINI_CAREER_SYSTEM_PROMPT,
    EYE_3_JAIMINI_RELATIONSHIPS_SYSTEM_PROMPT,
    EYE_3_JAIMINI_DASHA_SYSTEM_PROMPT,
    build_jaimini_prompt,
)
from prompts.synthesizer_prompt import (
    MAHA_SYNTHESIZER_SYSTEM_PROMPT,
    WHAT_WHY_HOW_SYSTEM_PROMPT,
    CRAFT_WEALTH_CALLING_SYSTEM_PROMPT,
    LOVE_PARTNERSHIP_SYSTEM_PROMPT,
    DASHA_TIMING_SYSTEM_PROMPT,
    build_synthesizer_prompt,
)
from prompts.chat_prompt import build_chat_system_instruction
from prompts.safety import MAX_CHAT_MESSAGE_CHARS, sanitize_evidence, sanitize_user_text
from services.llm import gemini_service

logger = logging.getLogger("trinetri.orchestrator")

# In-memory LRU cache for Three Eyes macro evaluations per chart fingerprint
# Key: f"{chart_fingerprint}_{pillar}_{clean_query}"
_THREE_EYES_CACHE: Dict[str, Dict[str, str]] = {}
_MAX_CACHE_ENTRIES = 64
_EYES_SEMAPHORE = asyncio.Semaphore(2)


PILLAR_TITLES = {
    "comprehensive": "1. What, Why and How You Are",
    "career": "2. Craft, Wealth & Public Calling (10th/2nd/11th Cusps, D10 & AmK)",
    "relationships": "3. Relationships, Marriage & Soul Compatibility (7th Cusp, D9 & Darakaraka)",
    "dasha": "4. Current Dasha & Timing of Upcoming Shifts (Vimshottari, Chara & Transits)",
    "custom": "Custom Consultation Query",
}

HOUSE_PORTFOLIOS: Dict[int, str] = {
    1: "Self, Vitality, Dharma, Physical Body, Head",
    2: "Wealth, Family, Speech, Liquid Assets, Food",
    3: "Courage, Siblings, Communication, Short Travel, Initiative",
    4: "Mother, Home, Conveyances, Emotional Peace, Fixed Assets",
    5: "Intellect, Purva Punya, Children, Creativity, Discernment",
    6: "Obstacles, Debts, Disease, Enemies, Daily Service, Digestion",
    7: "Marriage, Spouse, Long-Term Partnerships, Contracts, Public Realm",
    8: "Longevity, Transformation, Occult/Secrets, Sudden Shifts, Joint Assets",
    9: "Dharma, Father, Guru, Higher Wisdom, Luck, Fortune, Long Journeys",
    10: "Karma, Career, Public Status, Authority, Ambition, Leadership",
    11: "Gains (Labha), Networks, Elder Siblings, Aspirations, Fulfillment",
    12: "Moksha, Expenditure (Vyaya), Solitude, Foreign Residence, Subconscious",
}

ELEMENT_MAP: Dict[int, str] = {
    1: "Fire", 2: "Earth", 3: "Air", 4: "Water",
    5: "Fire", 6: "Earth", 7: "Air", 8: "Water",
    9: "Fire", 10: "Earth", 11: "Air", 12: "Water",
}

SIGN_DOSHA_MAP: Dict[int, Dict[str, float]] = SIGN_DOSHA_WEIGHTS
PLANET_NATURAL_DOSHA: Dict[str, Dict[str, float]] = PLANET_NATURAL_DOSHA_WEIGHTS

KARMIC_COMFORT_MAP: Dict[int, str] = {
    1: "Defaulting to solo isolation and resisting constructive collaboration.",
    2: "Hoarding familiar material security, predictable comfort, and family dogma.",
    3: "Reactive tactical hustle and getting lost in busywork micro-details.",
    4: "Retreating into emotional insularity, private domestic comfort, and familiar security.",
    5: "Solitary creative projects and demanding individual ego validation.",
    6: "Micromanaging everyday friction, chronic anxiety, and constant battle readiness.",
    7: "Over-adapting to partner expectations and hiding within committee consensus.",
    8: "Extreme privacy, withholding feelings, and suspecting hidden negative motives.",
    9: "Relying on abstract theory, advice from others, or waiting passively for luck.",
    10: "Equating entire human worth with work output, external titles, and public status.",
    11: "Seeking safety in crowd consensus and prioritizing peer group approval.",
    12: "Escapist withdrawal, excessive surrender, and avoiding concrete worldly engagement.",
}

KARMIC_GROWTH_MAP: Dict[int, str] = {
    1: "Claiming personal self-direction, trusting your solo instinct, and leading unapologetically.",
    2: "Articulating clear personal values, building tangible stewardship, and speaking transparent truth.",
    3: "Rolling up sleeves for direct initiative, courageous daily communication, and hands-on execution.",
    4: "Cultivating unshakeable internal sanctuary, emotional grounding, and domestic peace.",
    5: "Authentic creative courage, joyful self-expression, and romantic vulnerability.",
    6: "Disciplined daily mastery, solving grounded problems, and defending healthy work boundaries.",
    7: "True collaborative partnership, co-creation, and deep commitment to an equal counterpart.",
    8: "Surrendering control to deep psychological intimacy, joint transformation, and shared truth.",
    9: "Stepping into long-range visionary wisdom, mentorship, and faith in higher life trajectory.",
    10: "Stepping onto the public stage, claiming professional authority, and building an enduring worldly mark.",
    11: "Building large-scale networks, serving collective goals, and expanding philanthropic reach.",
    12: "Conscious decompression, spiritual surrender, creative solitude, and letting go of control.",
}

ASC_ARCHETYPE_PREFIX: Dict[int, str] = {
    1: "Pioneering Catalyst",
    2: "Grounded Realist",
    3: "Curious Synthesizer",
    4: "Intuitive Protector",
    5: "Principled Anchor",
    6: "Discerning Craftsman",
    7: "Harmonious Architect",
    8: "Unflinching Realist",
    9: "Visionary Seeker",
    10: "Stoic Foundation",
    11: "Unconventional Systems-Thinker",
    12: "Oceanic Mystic",
}

AK_ARCHETYPE_NOUN: Dict[str, str] = {
    "Sun": "True-North Truth-Teller",
    "Moon": "Empathetic Anchor",
    "Mars": "Action Pioneer",
    "Mercury": "Perceptive Analyst",
    "Jupiter": "Ethical Mentor",
    "Venus": "Creative Peacemaker",
    "Saturn": "Patient Pillar of Endurance",
    "Rahu": "Transformative Visionary",
    "Ketu": "Transcendent Realist",
}

ASC_NATURAL_INSTINCT: Dict[int, str] = {
    1: "Direct, action-oriented initiator who moves on instinct and cuts through hesitation",
    2: "Patient, deliberate presence who takes time before speaking and anchors everyone around them",
    3: "Quick-witted, perceptive observer who reads the room instantly and connects ideas effortlessly",
    4: "Protective, receptive presence with an instinctive emotional radar that senses unspoken undercurrents",
    5: "Warm, dignified natural presence who carries quiet authority and values honesty above all",
    6: "Sharp, observant perfectionist who spots details others miss and brings immediate practical order",
    7: "Diplomatic, gracious listener who seeks balance and defuses tension before conflict erupts",
    8: "Intense, watchful guardian who keeps cards close to the chest and tests trust thoroughly",
    9: "Direct, open-hearted truth-teller who seeks higher meaning and resists being constrained",
    10: "Pragmatic, reserved builder who measures actions carefully and values competence over talk",
    11: "Independent, unconventional thinker who evaluates things objectively and charts their own course",
    12: "Gentle, imaginative soul who absorbs atmospheres deeply and moves by instinct rather than rigid logic",
}

MOON_HOUSE_EMOTIONAL_ANCHOR: Dict[int, str] = {
    1: "Autonomous emotional compass needing personal breathing room and authentic self-expression to feel centered",
    2: "Grounded domestic anchor that settles through material stability, familiar comforts, and quiet loyalty",
    3: "Curious, agile emotional rhythm that processes feelings through mental exploration, writing, and direct dialogue",
    4: "Deeply rooted private heart that requires a peaceful, undisturbed home sanctuary to recharge",
    5: "Warm, expressive emotional core craving authentic joy, creative flow, and reciprocal appreciation",
    6: "Conscientious, duty-driven nervous system that finds emotional relief through productive order and solving practical problems",
    7: "Devoted, relational heart that needs mutual transparency, equality, and deep partnership to feel truly safe",
    8: "Intense, subterranean emotional core that guards vulnerabilities fiercely and requires absolute trust before opening",
    9: "Expansive, philosophically minded spirit that finds emotional calm in higher principles, travel, and perspective",
    10: "Dignified, purpose-driven emotional compass that needs worldly competence and public self-respect to rest easy",
    11: "Egalitarian, community-minded heart that feels calmest when contributing to shared ideals with trusted allies",
    12: "Solitary, reflective soul sanctuary that requires deep sensory retreat, stillness, and emotional decompression to reset",
}

SUN_HOUSE_CORE_DRIVE: Dict[int, str] = {
    1: "Claiming complete self-determination and building a life directed entirely by personal vision",
    2: "Securing tangible enduring wealth and protecting the long-term well-being of family and lineage",
    3: "Testing courage through hands-on mastery, persuasive initiative, and fearless personal enterprise",
    4: "Cultivating unshakeable emotional peace, domestic security, and enduring personal roots",
    5: "Leaving a distinct creative mark, exercising independent intellect, and mentoring future potential",
    6: "Overcoming tangible obstacles through disciplined daily craft, resilience, and problem-solving mastery",
    7: "Forging high-trust partnerships, earning public credibility, and excelling in the public arena",
    8: "Mastering life's hidden levers, navigating high-stakes transformation, and achieving profound self-mastery",
    9: "Living in unwavering alignment with higher wisdom, truth, and leaving behind an ethical legacy",
    10: "Building recognized worldly achievement, institutional authority, and an enduring mark on your field",
    11: "Realizing ambitious collective aspirations and mobilizing networks of mutual advancement",
    12: "Transcending conventional ambition, seeking spiritual liberation, and serving a quiet purpose beyond ego",
}

AK_DEEPEST_HUNGER: Dict[str, str] = {
    "Sun": "Living in uncompromising alignment with your inner truth without ever wearing a mask or seeking permission",
    "Moon": "Experiencing unconditional emotional sanctuary and being truly seen and understood for who you are",
    "Mars": "Channeling fierce purposeful drive into tangible victories without burning out on battles that do not matter",
    "Mercury": "Achieving unclouded intellectual clarity, uncovering fundamental truths, and communicating with precision",
    "Jupiter": "Anchoring life to deep spiritual wisdom, living with integrity, and guiding others toward higher understanding",
    "Venus": "Experiencing profound devoted connection and bringing beauty, grace, and harmony into an imperfect world",
    "Saturn": "Fulfilling your life's duty with unflinching integrity and leaving behind a foundation that outlasts you",
    "Rahu": "Breaking past ancestral limitations, shattering stale conventions, and exploring uncharted frontiers",
    "Ketu": "Releasing worldly attachments, achieving inner stillness, and resting in complete spiritual freedom",
}

LAGNA_LORD_GOLDEN_LEVER: Dict[str, str] = {
    "Saturn": "Protecting one uninterrupted block of deep focus daily and trusting gradual, incremental compounding over rushed quick fixes.",
    "Jupiter": "Anchoring major choices to your highest ethical standard and refusing compromises that trade peace of mind for quick approval.",
    "Mars": "Channeling raw physical initiative into one decisive constructive action each morning before over-deliberation creates friction.",
    "Venus": "Protecting your energetic boundaries and curating harmonious surroundings before people-pleasing drains your reservoir.",
    "Mercury": "Externalizing mental clutter into written checklists and closing open cognitive tabs rather than holding everything in memory.",
    "Sun": "Stepping into quiet authority without waiting for external permission, while mentoring others rather than carrying the whole burden alone.",
    "Moon": "Honoring your natural emotional tides as valuable data rather than criticizing yourself for needing time to rest and reset.",
}

ELEMENT_GROUNDING_PRACTICE: Dict[str, str] = {
    "Earth": "Daily tactile grounding: walking barefoot on grass, handling natural materials, keeping fixed meal and sleep hours, and completing one physical task.",
    "Water": "Emotional hydration: warm evening baths, intentional daily hydration, listening to calming instrumental music, and releasing unexpressed grief.",
    "Fire": "Morning vitality activation: brisk cardiovascular movement at sunrise, exposure to direct sunlight, and eating warm, lightly spiced nourishing meals.",
    "Air": "Conscious breath and quiet space: uncluttering your immediate physical workspace, practicing 10 minutes of slow pranayama, and turning off screens.",
}

ASC_PARADOX_TRAITS: Dict[int, tuple] = {
    1: ("Assertive Initiator", "direct urgency, pioneering momentum, and immediate candor"),
    2: ("Grounded Realist", "deliberate patience, composure, and sensory steadiness"),
    3: ("Curious Synthesizer", "quick agility, conversational charm, and mental adaptability"),
    4: ("Protective Receptive Presence", "gentle empathy, instinctive sensitivity, and protective warmth"),
    5: ("Dignified Presence", "natural poise, calm self-assurance, and quiet authority"),
    6: ("Discerning Perfectionist", "analytical precision, observant modesty, and practical competence"),
    7: ("Diplomatic Connector", "graceful diplomacy, balanced charm, and social poise"),
    8: ("Watchful Guardian", "penetrating focus, intense composure, and guarded reserve"),
    9: ("Visionary Seeker", "open-hearted optimism, philosophical candor, and enthusiastic reach"),
    10: ("Pragmatic Builder", "deliberate composure, unshakeable patience, and pragmatic dependability"),
    11: ("Unconventional Thinker", "objective detachment, intellectual uniqueness, and calm equality"),
    12: ("Gentle Mystic", "fluid empathy, adaptable tolerance, and gentle intuition"),
}

MOON_HOUSE_PARADOX: Dict[int, tuple] = {
    1: ("Autonomous Emotional Intensity", "needs complete personal autonomy and authentic expression, struggling whenever others try to dictate how you should feel"),
    2: ("Deeply Guarded Material & Family Anchor", "is deeply anchored in material predictability and family safety, craving enduring emotional security behind your external interface"),
    3: ("Restless Mental Processing & Active Inquiry", "operates at high intellectual speed—processing feelings through mental dialogue, writing, or debate, privately impatient with vague communication"),
    4: ("Deep Private Sanctuary & Domestic Retreat", "craves an inviolable private home sanctuary to decompress, feeling deeply vulnerable whenever domestic harmony or emotional roots are disturbed"),
    5: ("Creative Heart & Hunger for Authentic Joy", "carries intense creative passion and romantic vulnerability, feeling deeply stifled by dry bureaucratic routine or lack of heartfelt appreciation"),
    6: ("High-Friction Troubleshooter & Duty-Driven Inspector", "operates as a relentless analytical troubleshooter—privately cataloging flaws, impatient with inefficiency, and quietly carrying the burden of solving messy friction"),
    7: ("Relational Mirror & Craving for Equal Partnership", "is intensely attuned to partnership dynamics—feeling incomplete without mutual transparency and respect, yet vulnerable to over-absorbing a partner's mood"),
    8: ("Subterranean Depths & Private Psychological Vault", "navigates intense, subterranean psychological currents—guarding vulnerabilities with fierce secrecy, demanding raw authenticity, and needing private space to process heavy transitions"),
    9: ("Philosophical Seeker & Long-Range Idealist", "finds peace only in higher principles, freedom of movement, and long-range vision, feeling suffocated by small-minded pettiness or narrow dogmas"),
    10: ("Severe Conscience & Public Accountability", "holds yourself to severe internal standards of competence and dignity, feeling privately uneasy unless your worldly contributions are undeniable and respected"),
    11: ("Collective Visionary & Network Anchor", "feels called to large-scale ideals and group camaraderie, yet privately fears losing individual self-direction within the crowd"),
    12: ("Solitary Decompression & Sensory Retreat", "carries an acute need for solitary decompression and sensory silence—feeling chronically drained by everyday noise and needing regular retreat to restore peace"),
}

# Relational Constants (Pillar 3: Love, Intimacy & Sacred Partnership)
MOON_HOUSE_ATTACHMENT_PREFIX: Dict[int, str] = {
    1: "Autonomous Co-Pilot",
    2: "Steadfast Hearth-Keeper",
    3: "Inquisitive Companion",
    4: "Devoted Sanctuary-Builder",
    5: "Playful Heart-Loyalist",
    6: "Quietly Attentive Anchor",
    7: "Deep-Mirroring Partner",
    8: "Uncompromising Truth-Seeker",
    9: "Expansive Soul-Companion",
    10: "Dignified Pillar of Support",
    11: "Egalitarian Best-Friend Partner",
    12: "Quiet Empathic Mystic",
}

DK_PARTNER_MIRROR_NOUN: Dict[str, str] = {
    "Sun": "Illuminating Leader",
    "Moon": "Empathetic Anchor",
    "Mars": "Dynamic Trailblazer",
    "Mercury": "Perceptive Synthesizer",
    "Jupiter": "Wise Ethical Guide",
    "Venus": "Gracious Aesthetic Harmonizer",
    "Saturn": "Steadfast Grounded Realist",
    "Rahu": "Unconventional Visionary",
    "Ketu": "Reflective Soulful Truth-Teller",
}

VENUS_DEVOTION_LANGUAGE: Dict[str, str] = {
    "Fire": "Direct adoration, spontaneous acts of courage, shared adventure, and celebrating each other's radiance.",
    "Earth": "Quiet acts of service, physical reliability, building a well-ordered home, and steady, unhurried physical presence.",
    "Air": "Thoughtful dialogue, mental rapport, sharing ideas, playful humor, and mutual intellectual respect.",
    "Water": "Emotional attunement, unspoken intuitive understanding, gentle physical touch, and feeling completely held in vulnerability.",
}

MEETING_ARENA_BY_HOUSE: Dict[int, str] = {
    1: "Direct personal encounters, mutual introductions through one-on-one partnerships, or situations where both of you step forward simultaneously.",
    2: "Through trusted family circles, neighborhood settings, celebratory domestic gatherings, or shared cultural and real-estate environments.",
    3: "During intellectual pursuits, conferences, higher study, writing/publishing circles, travel, or shared philosophical/cultural gatherings.",
    4: "Through domestic gatherings, mutual family connections, neighborhood circles, or shared personal property and home projects.",
    5: "Through shared creative projects, hobby communities, mutual friendship circles, cultural events, or collaborative celebration initiatives.",
    6: "Within professional working environments, structured organizational projects, healthcare/service initiatives, or daily problem-solving craftsmanship.",
    7: "Through direct reciprocal partnership encounters, public contract negotiations, social gatherings, or mutual close colleagues.",
    8: "In quiet, reflective, or retreat settings, during major personal transitions, behind-the-scenes research, or cross-cultural journeys.",
    9: "During higher learning, academic seminars, travel, philosophical circles, legal forums, or cross-cultural expeditions.",
    10: "Through executive leadership settings, professional conferences, public corporate projects, or recognized career milestones.",
    11: "Through mutual close friends, community collectives, professional networks, large-scale events, or shared visionary causes.",
    12: "In quiet contemplative environments, international travel, wellness retreats, creative sanctuaries, or solitary artistic spheres.",
}

# 27 Classical Nakshatra Psychological Essences (exact keys matching core.constants.NAKSHATRAS)
NAKSHATRA_PSYCH_ESSENCE: Dict[str, str] = {
    "Ashwini": "Rapid initiator; restless healer, decisive first-mover, impatient with slow drags",
    "Bharani": "Intense transformer; strong appetites, holds heavy duty, fiercely protective creator",
    "Krittika": "Sharp purist; cuts through illusion, blunt honesty, proud protective heat",
    "Rohini": "Magnetic creator; sensory richness, artistic appetite, growth-oriented charm",
    "Mrigashira": "Perpetual explorer; curious hunter of meaning, agile mind, easily restless once caught",
    "Ardra": "Storm-to-clarity thinker; intense curiosity, sharp inquiry, breakthrough after friction",
    "Punarvasu": "Resilient optimist; bounces back fast, principled thinker, seeks roomy freedom",
    "Pushya": "Steadfast nurturer; dependable duty, calm wisdom, quietly anchors people and systems",
    "Ashlesha": "Strategic psychologist; penetrating gaze, protective instincts, shrewd tactical mind",
    "Magha": "Ancestral dignitary; proud self-respect, legacy-minded, natural sense of gravitas",
    "Purva Phalguni": "Warm performer; craves joy, creative spark, generous charm, values pleasure and ease",
    "Uttara Phalguni": "Honorable stabilizer; loyal pact-maker, structured warmth, takes pride in keeping promises",
    "Hasta": "Skilled tactician; nimble hands and mind, observant humor, crafts order from details",
    "Chitra": "Aesthetic architect; design-obsessed, bold originality, drawn to precision and standout form",
    "Swati": "Independent breeze; fiercely self-directed, diplomatic tact, bends without ever breaking",
    "Vishakha": "Relentless contender; single-minded goal pursuit, ambitious drive, thrives on hard milestones",
    "Anuradha": "Devoted bridge-builder; fierce loyalty, thrives under adversity, deep emotional stamina",
    "Jyeshtha": "Protective strategist; sharp seniority instinct, carries weight quietly, dislikes weakness",
    "Mula": "Root-cause seeker; tears down false assumptions, blunt truth-hunger, fearless reset instinct",
    "Purva Ashadha": "Conviction-driven persuader; optimistic spark, fiercely independent, energizes debates",
    "Uttara Ashadha": "Unshakeable finisher; long-game integrity, disciplined authority, built for lasting wins",
    "Shravana": "Perceptive listener; absorbs unspoken subtext, disciplined learner, quiet counsel",
    "Dhanishta": "Rhythmic organizer; ambitious momentum, thrives on mastery, loves tangible impact",
    "Shatabhisha": "Detached analyst; solitary truth-seeker, unconventional logic, allergic to crowd dogma",
    "Purva Bhadrapada": "Radical idealist; passionate intensity, dual-sided depth, driven to break stale molds",
    "Uttara Bhadrapada": "Calm deep-water sage; steady patience, absorbs chaos quietly, profound inner composure",
    "Revati": "Compassionate guide; imaginative empathy, gentle closure instinct, wide emotional horizon",
}


class TrinetriOrchestrator:
    """Manages multi-agent parallel execution, fact sheet slicing, and streaming synthesis."""

    @classmethod
    def compute_constitutional_blueprint(cls, data: Dict[str, Any]) -> Dict[str, Any]:
        """Deterministically computes elemental percentages, Ayurvedic Prakriti, and natal paradoxes."""
        planets_table = data.get("planets_table", [])
        
        # 1. Elemental Balance
        elem_weights = {"Fire": 0.0, "Earth": 0.0, "Air": 0.0, "Water": 0.0}
        total_elem_w = 0.0

        for p in planets_table:
            pl_name = p.get("planet", "")
            s_id = p.get("sign_id")
            if not s_id or s_id not in ELEMENT_MAP:
                continue
            if "Ascendant" in pl_name or "Lagna" in pl_name:
                w = 2.5
            elif "Moon" in pl_name:
                w = 2.5
            elif "Sun" in pl_name:
                w = 1.5
            elif any(k in pl_name for k in ["Rahu", "Ketu"]):
                w = 0.5
            else:
                w = 1.0
            elem_weights[ELEMENT_MAP[s_id]] += w
            total_elem_w += w

        elem_pcts = {k: round((v / (total_elem_w or 1.0)) * 100) for k, v in elem_weights.items()}
        sorted_elems = sorted(elem_pcts.items(), key=lambda x: x[1], reverse=True)
        top1_elem, top1_val = sorted_elems[0]
        top2_elem, top2_val = sorted_elems[1]

        if top1_val - top2_val <= 6:
            element_label = f"{top1_elem}-{top2_elem} Balance ({top1_elem} {top1_val}%, {top2_elem} {top2_val}%)"
        else:
            element_label = f"{top1_elem} Dominant ({top1_val}%) with Secondary {top2_elem} ({top2_val}%)"

        # 2. Ayurvedic Doshas (Prakriti)
        dosha_scores = {"vata": 0.0, "pitta": 0.0, "kapha": 0.0}
        tot_dosha_w = 0.0

        for p in planets_table:
            pl_name = p.get("planet", "")
            s_id = p.get("sign_id")
            if not s_id or s_id not in SIGN_DOSHA_MAP:
                continue
            s_d = SIGN_DOSHA_MAP[s_id]

            if "Ascendant" in pl_name or "Lagna" in pl_name:
                w = 2.5
                for k in dosha_scores:
                    dosha_scores[k] += w * s_d.get(k, 0.0)
                tot_dosha_w += w
            else:
                matched_pl = next((pk for pk in PLANET_NATURAL_DOSHA if pk in pl_name), None)
                if not matched_pl:
                    continue
                w = 2.5 if matched_pl == "Moon" else (1.5 if matched_pl == "Sun" else (0.5 if matched_pl in ["Rahu", "Ketu"] else 1.0))
                p_d = PLANET_NATURAL_DOSHA[matched_pl]
                for k in dosha_scores:
                    dosha_scores[k] += w * (0.5 * s_d.get(k, 0.0) + 0.5 * p_d.get(k, 0.0))
                tot_dosha_w += w

        dosha_pcts = {k: round((v / (tot_dosha_w or 1.0)) * 100) for k, v in dosha_scores.items()}
        sorted_doshas = sorted(dosha_pcts.items(), key=lambda x: x[1], reverse=True)
        d1_name, d1_pct = sorted_doshas[0]
        d2_name, d2_pct = sorted_doshas[1]
        d3_name, d3_pct = sorted_doshas[2]

        if d1_pct - d2_pct <= 5 and d2_pct - d3_pct <= 5:
            prakriti_label = f"Tridoshic Balanced (Vata {dosha_pcts['vata']}%, Pitta {dosha_pcts['pitta']}%, Kapha {dosha_pcts['kapha']}%)"
        else:
            prakriti_label = f"{d1_name.capitalize()}-{d2_name.capitalize()} Predominant ({d1_name.capitalize()} {d1_pct}%, {d2_name.capitalize()} {d2_pct}%)"

        # 3. Core Identity, Character Archetype & Triad Tags
        summary = data.get("summary", {})
        asc = summary.get("ascendant", {})
        moon = summary.get("moon", {})
        sun = summary.get("sun", {})
        asc_sign_name = asc.get("sign", "")
        moon_sign_name = moon.get("sign", "")
        sun_sign_name = sun.get("sign", "")
        
        asc_sid = next((p.get("sign_id") for p in planets_table if "Ascendant" in p.get("planet", "")), 1)
        moon_row = next((p for p in planets_table if "Moon" in p.get("planet", "")), {})
        moon_sid = moon_row.get("sign_id", 1)
        moon_nakshatra = moon_row.get("nakshatra") or moon.get("nakshatra", "")
        sun_row = next((p for p in planets_table if "Sun" in p.get("planet", "")), {})
        sun_sid = sun_row.get("sign_id", 1)
        sun_house = sun_row.get("natal_house") or (((sun_sid - asc_sid) % 12) + 1)

        # Karakas (AK)
        karakas = data.get("chara_karakas_7") or data.get("karakas") or data.get("jaimini", {}).get("chara_karakas", [])
        ak_entry = next((k for k in karakas if (k.get("code") or k.get("karaka")) == "AK"), {})
        ak_graha = ak_entry.get("planet") or "Sun"

        # Ascendant Lord
        asc_lord = asc.get("lord") or ZODIAC_SIGNS.get(asc_sid, {}).get("lord", "Saturn")
        asc_lord_str = asc_lord.value if hasattr(asc_lord, "value") else str(asc_lord)

        # 4. Core Character Archetype
        arch_prefix = ASC_ARCHETYPE_PREFIX.get(asc_sid, "Grounded Realist")
        arch_noun = AK_ARCHETYPE_NOUN.get(ak_graha, "True-North Truth-Teller")
        character_archetype = f"The {arch_prefix} & {arch_noun}"

        # 5. Triad Tags (Lagna, Moon, Sun, AK)
        natural_instinct_tag = ASC_NATURAL_INSTINCT.get(asc_sid, "Patient, deliberate presence who takes time before speaking")
        moon_house_from_lagna = ((moon_sid - asc_sid) % 12) + 1
        emotional_anchor_tag = MOON_HOUSE_EMOTIONAL_ANCHOR.get(moon_house_from_lagna, "Private emotional sanctuary requiring space to recharge")
        core_drive_tag = SUN_HOUSE_CORE_DRIVE.get(sun_house, "Building unshakeable personal stability and purpose")
        deepest_hunger_tag = AK_DEEPEST_HUNGER.get(ak_graha, "Living in uncompromising alignment with your inner truth")

        # 6. Dynamic Inner Paradox (Lagna vs Moon House)
        asc_title, asc_stance = ASC_PARADOX_TRAITS.get(asc_sid, ("Steadfast Presence", "deliberate composure and grounded dependability"))
        moon_title, moon_need = MOON_HOUSE_PARADOX.get(moon_house_from_lagna, ("Private Inner World", "craves emotional safety and undisturbed peace"))
        
        planets_on_lagna = [p.get("planet") for p in planets_table if p.get("natal_house") == 1 and "Ascendant" not in p.get("planet", "")]
        lagna_influence = f" with {', '.join(planets_on_lagna)}" if planets_on_lagna else ""

        paradox_headline = f"{asc_title} ({asc_sign_name}{lagna_influence}) vs. {moon_title} ({moon_sign_name} Moon in House {moon_house_from_lagna})"
        paradox_narrative = (
            f"Outwardly, you project {asc_stance} ({asc_sign_name}). "
            f"Inwardly, however, your emotional center ({moon_sign_name} Moon in {moon_nakshatra}, House {moon_house_from_lagna}) {moon_need}."
        )

        # 7. Karmic Axis (Comfort Zone vs Growth Edge)
        rahu_row = next((p for p in planets_table if "Rahu" in p.get("planet", "")), {})
        ketu_row = next((p for p in planets_table if "Ketu" in p.get("planet", "")), {})
        rahu_h = rahu_row.get("natal_house", 10)
        ketu_h = ketu_row.get("natal_house", 4)
        rahu_sign = rahu_row.get("sign", "")
        ketu_sign = ketu_row.get("sign", "")

        comfort_desc = KARMIC_COMFORT_MAP.get(ketu_h, f"Defaulting to habits of House {ketu_h} ({ketu_sign}).")
        growth_desc = KARMIC_GROWTH_MAP.get(rahu_h, f"Expanding into the potential of House {rahu_h} ({rahu_sign}).")

        # 8. Deterministic Stress & Recovery Profile
        dominant_dosha = sorted_doshas[0][0]
        if dominant_dosha == "vata":
            stress_trigger = "Unpredictable schedule disruptions, sensory clutter, rushed multi-tasking, and being forced into split-second commitments."
            stress_reaction = "Mental scatter, shallow breathing, racing anxiety loops, and an urge to isolate or run away."
        elif dominant_dosha == "pitta":
            stress_trigger = "Incompetence or sloppiness in collaborators, avoidable procedural delays, and feeling micro-managed or stripped of control."
            stress_reaction = "Sharp irritability, physical heat, biting sarcasm, and an urge to aggressively take over the whole task."
        else:
            stress_trigger = "Sudden unexpected disruptions to routine, emotional hostility, feeling taken for granted, and sensory stagnation."
            stress_reaction = "Emotional shutdown, heavy lethargy, passive stubbornness, and retreating behind complete silence."

        # Lowest element for antidote
        sorted_elems_asc = sorted(elem_pcts.items(), key=lambda x: x[1])
        lowest_elem = sorted_elems_asc[0][0]
        stress_recovery = ELEMENT_GROUNDING_PRACTICE.get(lowest_elem, "Quiet stillness and intentional rest.")

        # 9. Growth Levers
        golden_lever = LAGNA_LORD_GOLDEN_LEVER.get(
            asc_lord_str,
            "Protecting one dedicated block of focused effort daily and prioritizing steady compounding over rushed quick fixes."
        )
        grounding_practice = ELEMENT_GROUNDING_PRACTICE.get(
            lowest_elem,
            "Daily quiet reflection and consistent routines to steady your vital energy."
        )

        # 10. Structural Chart Signatures Brief (pure dossier facts + Nakshatra psychology, zero canned prose)
        st = data.get("ai_dossier", {}).get("structured_payload", {})
        st_planets = {p.get("planet"): p for p in st.get("planets", [])}
        st_base = st.get("baseline", {})
        st_cond = st.get("planetary_conditions", {})
        st_asp = st.get("aspects_and_conjunctions", {})
        st_jaim = st.get("jaimini", {})
        st_kp = st.get("kp", {})
        st_av = st.get("ashtakavarga_summary", {})
        st_act = st.get("active_dasha_activation", {})
        st_houses = {h.get("house"): h for h in st.get("houses_matrix", [])}

        def _extract_nak_name(nak_raw: str) -> str:
            if not nak_raw:
                return ""
            return nak_raw.split(" (")[0].split(" P")[0].strip()

        asc_nak_raw = st_base.get("lagna_nakshatra") or asc.get("nakshatra", "")
        asc_nak_name = _extract_nak_name(asc_nak_raw)
        asc_nak_essence = NAKSHATRA_PSYCH_ESSENCE.get(asc_nak_name, "")
        ll_info = st_planets.get(asc_lord_str, {})
        ll_flags = []
        if ll_info.get("is_retrograde"):
            ll_flags.append("Retro")
        if ll_info.get("is_combust"):
            ll_flags.append(f"Combust {ll_info.get('combustion_orb_deg', '')}°")
        if ll_info.get("is_vargottama"):
            ll_flags.append("Vargottama")
        if ll_info.get("is_pushkara_navamsha"):
            ll_flags.append("Pushkara")
        ll_flag_s = f" [{', '.join(ll_flags)}]" if ll_flags else ""
        h1_info = st_houses.get(1, {})
        h1_occ = ", ".join(h1_info.get("occupants", [])) or "Vacant"
        h1_asp = ", ".join(h1_info.get("aspecting_grahas", [])) or "None"
        lagna_sig = {
            "sign": asc_sign_name,
            "nakshatra": asc_nak_raw,
            "nakshatra_essence": asc_nak_essence,
            "lagna_lord": asc_lord_str,
            "lagna_lord_placement": (
                f"{asc_lord_str} in H{ll_info.get('house', '-')} {ll_info.get('sign', '-')} "
                f"({ll_info.get('dignity_label', '-')}, Bala {round(ll_info.get('strength_score', 0))}%){ll_flag_s}"
            ),
            "h1_occupants": h1_occ,
            "h1_aspects": h1_asp,
        }

        moon_nak_name = _extract_nak_name(moon_nakshatra)
        moon_nak_essence = NAKSHATRA_PSYCH_ESSENCE.get(moon_nak_name, "")
        moon_st = st_planets.get("Moon", {})
        moon_h_info = st_houses.get(moon_house_from_lagna, {})
        moon_conj = [p for p in moon_h_info.get("occupants", []) if p != "Moon"]
        moon_asp = list(moon_h_info.get("aspecting_grahas", []))
        moon_sig = {
            "sign": moon_sign_name,
            "house": moon_house_from_lagna,
            "nakshatra": moon_nakshatra,
            "nakshatra_essence": moon_nak_essence,
            "bala_pct": round(moon_st.get("strength_score", 0)) if moon_st else None,
            "dignity": moon_st.get("dignity_label", "-"),
            "conjunct_with": moon_conj,
            "aspected_by": moon_asp,
        }

        sun_st = st_planets.get("Sun", {})
        sun_h_info = st_houses.get(sun_house, {})
        sun_sig = {
            "sign": sun_sign_name,
            "house": sun_house,
            "dignity": sun_st.get("dignity_label", "-"),
            "bala_pct": round(sun_st.get("strength_score", 0)) if sun_st else None,
            "conjunct_with": [p for p in sun_h_info.get("occupants", []) if p != "Sun"],
        }

        def _compact_planet_anchor(p_name: str) -> Dict[str, Any]:
            p_st = st_planets.get(p_name, {})
            if not p_st:
                return {}
            p_h = p_st.get("house")
            flags = []
            if p_st.get("is_retrograde"):
                flags.append("Retro")
            if p_st.get("is_combust"):
                flags.append(f"Combust {p_st.get('combustion_orb_deg', '')}°")
            conjs = [p for p in st_houses.get(p_h, {}).get("occupants", []) if p != p_name]
            return {
                "sign": p_st.get("sign", "-"),
                "house": p_h,
                "dignity": p_st.get("dignity_label", "-"),
                "bala_pct": round(p_st.get("strength_score", 0)),
                "flags": flags,
                "conjunct_with": conjs,
            }

        mind_and_connection = {
            "mercury": _compact_planet_anchor("Mercury"),
            "venus": _compact_planet_anchor("Venus"),
        }

        # 4-Way Identity Contrast (Lagna vs AL vs Moon vs AK/Karakamsha)
        al_pada = next((ap for ap in st_jaim.get("arudha_padas", []) if ap.get("pada") in ("AL", "AL (A1)")), {})
        if not al_pada:
            raw_al = next((ap for ap in data.get("arudha_padas", []) if ap.get("house_number") == 1), {})
            al_pada = {"sign": raw_al.get("sign", "-"), "house": raw_al.get("final_house", "-")}
        al_key = f"AL ({al_pada.get('sign', '')})"
        al_rd = st_jaim.get("rashi_drishti_key", {}).get(al_key, [])
        ak_v2 = next((k for k in st_jaim.get("chara_karakas_7", []) if k.get("role_code") == "AK"), {})
        four_way_identity = {
            "lagna_wiring": f"{asc_sign_name} ({asc_nak_name}) ruled by {lagna_sig['lagna_lord_placement']}",
            "public_mask_al": f"AL in {al_pada.get('sign', '-')} H{al_pada.get('house', '-')}" + (f" [Rashi Drishti: {', '.join(al_rd)}]" if al_rd else ""),
            "private_mind_moon": f"{moon_sign_name} ({moon_nak_name}) in H{moon_house_from_lagna}" + (f" [with {', '.join(moon_conj)}]" if moon_conj else ""),
            "soul_hunger_ak": f"AK {ak_graha} in H{ak_v2.get('d1_house', '-')} {ak_v2.get('d1_sign', '-')} | Karakamsha (D9): {ak_v2.get('d9_sign', '-')} H{ak_v2.get('d9_house', '-')}",
        }

        # Loudest Chart Signatures (anomalies that make this chart unmistakable)
        loudest_signals: List[str] = []
        for h_entry in st_asp.get("conjunctions_with_orb", []):
            h_num_c = h_entry.get("house")
            for pair in h_entry.get("pairs", []):
                if pair.get("orb_deg", 99.0) <= 5.0:
                    loudest_signals.append(f"Tight conjunction H{h_num_c}: {pair['planet1']}-{pair['planet2']} ({pair['orb_deg']}°)")
        for h_num_s, h_obj in sorted(st_houses.items()):
            occs = h_obj.get("occupants", [])
            if len(occs) >= 3:
                loudest_signals.append(f"Stellium in H{h_num_s} ({h_obj.get('sign', '')}): {', '.join(occs)}")
        for pv in st_cond.get("parivartanas", []):
            loudest_signals.append(f"{pv['type']}: {pv['planet1']}(H{pv['house1']})↔{pv['planet2']}(H{pv['house2']})")
        for p_rec in st.get("planets", []):
            tags = []
            if p_rec.get("is_exalted"):
                tags.append("Exalted")
            elif p_rec.get("is_debilitated"):
                tags.append("Debilitated[NB]" if p_rec.get("has_neechabhanga") else "Debilitated")
            if p_rec.get("is_vargottama"):
                tags.append("Vargottama")
            if p_rec.get("is_pushkara_navamsha"):
                tags.append("Pushkara")
            if p_rec.get("gandanta"):
                tags.append(p_rec["gandanta"])
            if p_rec.get("is_combust"):
                tags.append(f"Combust {p_rec.get('combustion_orb_deg', '')}°")
            if tags:
                loudest_signals.append(f"{p_rec['planet']} H{p_rec['house']} {p_rec['sign']}: {', '.join(tags)}")
        for w in st_cond.get("graha_yuddha", []):
            loudest_signals.append(f"Graha Yuddha: {w['winner']} defeats {w['loser']} ({w['orb_deg']}° in {w['sign']})")
        if st_cond.get("strongest_planet") or st_cond.get("weakest_planet"):
            loudest_signals.append(f"Strongest/Weakest Graha: {st_cond.get('strongest_planet', '-')} / {st_cond.get('weakest_planet', '-')}")
        if st_av.get("strongest_house") is not None:
            loudest_signals.append(
                f"SAV Peak/Low: H{st_av.get('strongest_house')} ({st_av.get('strongest_house_bindus')}) / "
                f"H{st_av.get('weakest_house')} ({st_av.get('weakest_house_bindus')})"
            )

        ketu_occ = [p for p in st_houses.get(ketu_h, {}).get("occupants", []) if p != "Ketu"]
        rahu_occ = [p for p in st_houses.get(rahu_h, {}).get("occupants", []) if p != "Rahu"]
        karmic_axis_facts = {
            "ketu": f"H{ketu_h} {ketu_sign}" + (f" [with {', '.join(ketu_occ)}]" if ketu_occ else ""),
            "rahu": f"H{rahu_h} {rahu_sign}" + (f" [with {', '.join(rahu_occ)}]" if rahu_occ else ""),
        }

        c1_v2 = next((c for c in st_kp.get("cusps", []) if c.get("cusp") == 1), {})
        kp_lagna_promise = {
            "cusp_1_csl": c1_v2.get("sub_lord", "-"),
            "csl_star_lord": c1_v2.get("csl_star_lord", "-"),
            "csl_star_lord_houses": c1_v2.get("csl_star_lord_houses", []),
            "csl_self_houses": c1_v2.get("csl_self_houses", []),
            "bhava_chalit_shifts": [
                f"{s['planet']}: H{s['whole_sign_house']}→Placidus H{s['placidus_house']}"
                for s in st_kp.get("bhava_chalit_shifts", [])
            ],
        }

        age_val, op_cycle = cls._get_baseline_age_and_cycle(data)
        active_season_strip = {
            "age": age_val,
            "operating_cycle": op_cycle,
            "md": st_act.get("md", {}),
            "ad": st_act.get("ad", {}),
            "pd": st_act.get("pd", {}),
        }

        chart_signatures = {
            "lagna_signature": lagna_sig,
            "moon_signature": moon_sig,
            "sun_signature": sun_sig,
            "mind_and_connection": mind_and_connection,
            "four_way_identity": four_way_identity,
            "loudest_signals": loudest_signals,
            "karmic_axis_facts": karmic_axis_facts,
            "kp_lagna_promise": kp_lagna_promise,
            "active_season_strip": active_season_strip,
        }

        return {
            "element_pcts": elem_pcts,
            "element_label": element_label,
            "dosha_pcts": dosha_pcts,
            "prakriti_label": prakriti_label,
            "character_archetype": character_archetype,
            "triad_tags": {
                "natural_instinct_tag": natural_instinct_tag,
                "emotional_anchor_tag": emotional_anchor_tag,
                "core_drive_tag": core_drive_tag,
                "deepest_hunger_tag": deepest_hunger_tag,
            },
            "paradox": {
                "headline": paradox_headline,
                "narrative": paradox_narrative,
            },
            "karmic_axis": {
                "headline": f"Comfort Zone (House {ketu_h}) vs. Growth Edge (House {rahu_h})",
                "comfort_zone": comfort_desc,
                "growth_edge": growth_desc,
            },
            "stress_response": {
                "trigger": stress_trigger,
                "reaction": stress_reaction,
                "recovery": stress_recovery,
            },
            "growth_levers": {
                "golden_lever": golden_lever,
                "habit_to_unlearn": comfort_desc,
                "grounding_practice": grounding_practice,
            },
            "chart_signatures": chart_signatures,
        }

    @classmethod
    def build_constitutional_ground_truth(cls, data: Dict[str, Any]) -> str:
        """Formats pure structural Chart Signatures & math invariants for bespoke Pillar 1 synthesis."""
        prof = cls.compute_constitutional_blueprint(data)
        cs = prof["chart_signatures"]
        ls = cs["lagna_signature"]
        ms = cs["moon_signature"]
        ss = cs["sun_signature"]
        fw = cs["four_way_identity"]
        ka = cs["karmic_axis_facts"]
        kp1 = cs["kp_lagna_promise"]
        act = cs["active_season_strip"]

        moon_rel = []
        if ms["conjunct_with"]:
            moon_rel.append(f"conj {', '.join(ms['conjunct_with'])}")
        if ms["aspected_by"]:
            moon_rel.append(f"asp by {', '.join(ms['aspected_by'])}")
        moon_rel_str = f" | {', '.join(moon_rel)}" if moon_rel else ""

        sun_conj_str = f" | conj {', '.join(ss['conjunct_with'])}" if ss["conjunct_with"] else ""
        shifts_str = "; ".join(kp1["bhava_chalit_shifts"]) or "All aligned"

        def _fmt_mc(label: str, rec: Dict[str, Any]) -> str:
            if not rec:
                return f"{label} -"
            f_s = f" [{', '.join(rec['flags'])}]" if rec.get("flags") else ""
            c_s = f" conj {', '.join(rec['conjunct_with'])}" if rec.get("conjunct_with") else ""
            return f"{label} H{rec['house']} {rec['sign']} ({rec['dignity']}, Bala {rec['bala_pct']}%){f_s}{c_s}"

        mc = cs.get("mind_and_connection", {})
        mc_line = f"{_fmt_mc('Mercury', mc.get('mercury', {}))} | {_fmt_mc('Venus', mc.get('venus', {}))}"

        lines = [
            "### COMPUTED CONSTITUTIONAL ENGINE & CHART SIGNATURES GROUND TRUTH (MATHEMATICAL FACT):",
            f"- **Native Age & Operating Cycle**: ~{act.get('age', '-')} years (Cycle: {act.get('operating_cycle', '-')})",
            f"- **Elemental Balance (Exact Math)**: {prof['element_label']} [Fire: {prof['element_pcts']['Fire']}%, Earth: {prof['element_pcts']['Earth']}%, Air: {prof['element_pcts']['Air']}%, Water: {prof['element_pcts']['Water']}%]",
            f"- **Ayurvedic Prakriti (Exact Math)**: {prof['prakriti_label']} [Vata: {prof['dosha_pcts']['vata']}%, Pitta: {prof['dosha_pcts']['pitta']}%, Kapha: {prof['dosha_pcts']['kapha']}%]",
            f"- **Lagna Signature**: {ls['sign']} | Nakshatra: {ls['nakshatra']} — *{ls['nakshatra_essence']}*",
            f"  *Lagna Lord*: {ls['lagna_lord_placement']} | H1 Occupants: {ls['h1_occupants']} | H1 Aspects: {ls['h1_aspects']}",
            f"- **Moon Signature**: {ms['sign']} H{ms['house']} ({ms['dignity']}, Bala {ms['bala_pct']}%) | Nakshatra: {ms['nakshatra']} — *{ms['nakshatra_essence']}*{moon_rel_str}",
            f"- **Sun Signature**: {ss['sign']} H{ss['house']} ({ss['dignity']}, Bala {ss['bala_pct']}%){sun_conj_str}",
            f"- **Mind & Connection Anchors**: {mc_line}",
            "- **4-Way Identity Contrast (Primary Paradox Source)**:",
            f"  *Outer Instinct (Lagna)*: {fw['lagna_wiring']}",
            f"  *Public Mask Strangers See (AL)*: {fw['public_mask_al']}",
            f"  *Private Nervous System (Moon)*: {fw['private_mind_moon']}",
            f"  *Soul Hunger (AK / Karakamsha)*: {fw['soul_hunger_ak']}",
            f"- **Karmic Axis (Pure Placement)**: Ketu {ka['ketu']} ↔ Rahu {ka['rahu']}",
            f"- **KP 1st Cusp Promise**: CSL {kp1['cusp_1_csl']} (SL {kp1['csl_star_lord']}: {kp1['csl_star_lord_houses']}; Self: {kp1['csl_self_houses']}) | Bhava Chalit Shifts: {shifts_str}",
        ]

        if cs["loudest_signals"]:
            lines.append("- **Loudest Chart Signatures (Prioritize These for Distinctiveness)**:")
            for sig in cs["loudest_signals"][:10]:
                lines.append(f"  * {sig}")

        if act.get("md") or act.get("ad") or act.get("pd"):
            md_s = f"{act['md'].get('planet', '-')} (H{act['md'].get('d1_house', '-')}, rules {act['md'].get('houses_ruled', [])})" if act.get("md") else "-"
            ad_s = f"{act['ad'].get('planet', '-')} (H{act['ad'].get('d1_house', '-')}, rules {act['ad'].get('houses_ruled', [])})" if act.get("ad") else "-"
            pd_s = f"{act['pd'].get('planet', '-')} (H{act['pd'].get('d1_house', '-')}, rules {act['pd'].get('houses_ruled', [])})" if act.get("pd") else "-"
            lines.append(f"- **Active Life-Season Strip**: MD {md_s} | AD {ad_s} | PD {pd_s}")

        lines.append(
            "(BESPOKE SYNTHESIS MANDATE: Use the exact Elemental Balance and Ayurvedic Prakriti strings verbatim. "
            "For ALL human narratives — archetype, triad tags, traits, inner paradox, superpowers, blind spots, "
            "stress response, growth levers, and arenas — DO NOT use generic clichés; synthesize fresh, unmistakably "
            "specific human psychology directly from the Nakshatra essences, 4-way Lagna/AL/Moon/AK contrast, "
            "tightest conjunctions, dignities, and active Dasha above.)"
        )
        return "\n".join(lines)

    @classmethod
    def _format_planet_brief(
        cls,
        p_name: str,
        pl_by_name: Dict[str, Any],
        st_planets: Optional[Dict[str, Any]] = None,
        include_d9: bool = False,
        include_d10: bool = False,
        include_nak: bool = True,
    ) -> str:
        """Formats a concise pure-fact planetary signature without 'None' literals."""
        p_row = pl_by_name.get(p_name) or {}
        p_st = (st_planets or {}).get(p_name) or {}
        sign = p_st.get("sign") or p_row.get("sign") or "-"
        house = p_st.get("house") or p_row.get("natal_house") or "-"
        dig = p_st.get("dignity_label") or p_row.get("dignity_label") or "Neutral"
        bala_raw = p_st.get("strength_score")
        if not isinstance(bala_raw, (int, float)):
            bala_raw = p_row.get("strength_score")
        bala_str = f"Bala {round(bala_raw)}%" if isinstance(bala_raw, (int, float)) else ""
        avastha = p_st.get("baladi_avastha") or p_row.get("baladi_avastha") or ""

        meta_parts = [dig]
        if bala_str:
            meta_parts.append(bala_str)
        if avastha and avastha != "-":
            meta_parts.append(str(avastha))

        flags: List[str] = []
        if p_st.get("is_retrograde") or p_row.get("is_retrograde"):
            flags.append("Retro")
        if p_st.get("is_exalted") or p_row.get("is_exalted"):
            flags.append("Exalted")
        elif p_st.get("is_debilitated") or p_row.get("is_debilitated"):
            flags.append("Debilitated[NB]" if (p_st.get("has_neechabhanga") or p_row.get("has_neechabhanga")) else "Debilitated")
        if p_st.get("is_vargottama") or p_row.get("is_vargottama"):
            flags.append("Vargottama")
        if p_st.get("is_pushkara_navamsha") or p_row.get("is_pushkara_navamsha"):
            flags.append("Pushkara")
        if p_st.get("is_combust") or p_row.get("is_combust"):
            c_orb = p_st.get("combustion_orb_deg") or p_row.get("combustion_orb_deg")
            flags.append(f"Combust {c_orb}°" if c_orb is not None else "Combust")
        gand = p_st.get("gandanta") or p_row.get("gandanta")
        if gand:
            flags.append(str(gand))
        sandhi = p_st.get("is_rashi_sandhi") or p_row.get("is_rashi_sandhi")
        if sandhi:
            flags.append("RashiSandhi")

        out = f"{p_name} H{house} {sign} ({', '.join(meta_parts)})"
        if flags:
            out += f" [{', '.join(flags)}]"
        if include_nak:
            nak_raw = p_st.get("nakshatra") or p_row.get("nakshatra") or ""
            nak_base = re.sub(r"\s+P\d+.*$", "", str(nak_raw)).strip()
            if nak_base and nak_base != "-":
                ess = NAKSHATRA_PSYCH_ESSENCE.get(nak_base, "")
                out += f" Nak {nak_base} [{ess}]" if ess else f" Nak {nak_base}"
        if include_d9:
            d9_s = p_st.get("d9_sign") or p_row.get("d9_sign") or "-"
            d9_h = p_st.get("d9_house") or p_row.get("d9_house") or "-"
            d9_d = p_st.get("d9_dignity") or p_row.get("d9_dignity") or ""
            out += f" | D9 {d9_s} H{d9_h}" + (f" ({d9_d})" if d9_d else "")
        if include_d10:
            d10_s = p_st.get("d10_sign") or p_row.get("d10_sign") or "-"
            d10_h = p_st.get("d10_house") or p_row.get("d10_house") or "-"
            d10_d = p_st.get("d10_dignity") or p_row.get("d10_dignity") or ""
            out += f" | D10 {d10_s} H{d10_h}" + (f" ({d10_d})" if d10_d else "")
        return cls._strip_none_literals(out)

    @classmethod
    def _extract_kp_cusp_promise(cls, data: Dict[str, Any], cusp_num: int) -> str:
        """Reads pre-resolved KP CSL Promise for a cusp (from dossier payload with kp_matrix fallback)."""
        st_kp = data.get("ai_dossier", {}).get("structured_payload", {}).get("kp", {})
        c_v2 = next((c for c in st_kp.get("cusps", []) if c.get("cusp") == cusp_num), None)
        if c_v2:
            sl_h = ",".join(str(x) for x in (c_v2.get("csl_star_lord_houses") or [])) or "-"
            self_h = ",".join(str(x) for x in (c_v2.get("csl_self_houses") or [])) or "-"
            return cls._strip_none_literals(
                f"C{cusp_num} CSL {c_v2.get('sub_lord', '-')} "
                f"(SL {c_v2.get('csl_star_lord', '-')}:[{sl_h}]; Self:[{self_h}])"
            )
        raw_c = next((c for c in data.get("kp_matrix", {}).get("cusps", []) if c.get("cusp") == cusp_num), None)
        if raw_c:
            return cls._strip_none_literals(
                f"C{cusp_num} CSL {raw_c.get('sub_lord', '-')} (SL {raw_c.get('star_lord', '-')})"
            )
        return f"C{cusp_num} -"

    @classmethod
    def _get_upcoming_vimshottari_ads(cls, data: Dict[str, Any], limit: int = 2) -> List[Dict[str, str]]:
        """Returns the next `limit` upcoming Antardashas after the active AD."""
        all_ads: List[Dict[str, Any]] = []
        for md in data.get("mahadashas", []):
            md_lord = md.get("lord", "")
            for ad in md.get("antardashas", []):
                all_ads.append({**ad, "md_lord": md_lord})
        active_idx = next((i for i, a in enumerate(all_ads) if a.get("is_active")), None)
        if active_idx is None:
            return []
        out: List[Dict[str, str]] = []
        for nxt in all_ads[active_idx + 1 : active_idx + 1 + limit]:
            out.append({
                "md_lord": str(nxt.get("md_lord", "-")),
                "ad_lord": str(nxt.get("lord", "-")),
                "start": str(nxt.get("start", "-")),
                "end": str(nxt.get("end", "-")),
                "range": f"{nxt.get('start', '-')} → {nxt.get('end', '-')}",
            })
        return out

    @classmethod
    def _angular_axis_label(cls, sign_a: int, sign_b: int) -> str:
        """Returns classical mutual house axis between two sign IDs (1..12)."""
        d = ((sign_b - sign_a) % 12) + 1
        axis_map = {
            1: "1/1 Conjunction",
            2: "2/12 Dwirdwadasha (Adjustment)",
            12: "2/12 Dwirdwadasha (Adjustment)",
            3: "3/11 Upachaya (Growth/Effort)",
            11: "3/11 Upachaya (Growth/Effort)",
            4: "4/10 Kendra (Action/Foundation)",
            10: "4/10 Kendra (Action/Foundation)",
            5: "5/9 Trikona (Natural Flow)",
            9: "5/9 Trikona (Natural Flow)",
            6: "6/8 Shadashtaka (Friction/Pivot)",
            8: "6/8 Shadashtaka (Friction/Pivot)",
            7: "7/7 Samasaptaka (Direct Polarity)",
        }
        return axis_map.get(d, f"{d}/12")

    @classmethod
    def compute_vocational_blueprint(cls, data: Dict[str, Any]) -> Dict[str, Any]:
        """Calculates deterministic vocational, enterprise, wealth, and authority alignments."""
        planets_table = data.get("planets_table", [])
        ashtakavarga = data.get("ashtakavarga", {})
        sav_list = ashtakavarga.get("sarvashtakavarga", [])
        sav_map = {entry.get("house_from_lagna"): entry.get("total_bindus", 28) for entry in sav_list if entry.get("house_from_lagna") is not None}

        # 1. Ascendant & House Rulers
        asc_sid = next((p.get("sign_id", 1) for p in planets_table if "Ascendant" in p.get("planet", "")), 1)

        def house_sign_id(h_num: int) -> int:
            return ((asc_sid - 1 + h_num - 1) % 12) + 1

        def house_lord_name(h_num: int) -> str:
            s_id = house_sign_id(h_num)
            l = ZODIAC_SIGNS.get(s_id, {}).get("lord", "")
            return l.value if hasattr(l, "value") else str(l)

        lord_10 = house_lord_name(10)
        lord_6 = house_lord_name(6)
        lord_7 = house_lord_name(7)
        lord_2 = house_lord_name(2)
        lord_11 = house_lord_name(11)

        pl_by_name = {p.get("planet"): p for p in planets_table}
        pl_in_house: Dict[int, List[str]] = {h: [] for h in range(1, 13)}
        for p in planets_table:
            h = p.get("natal_house")
            pl_name = p.get("planet")
            if h and pl_name and "Ascendant" not in pl_name:
                pl_in_house.setdefault(h, []).append(pl_name)

        karakas = data.get("chara_karakas_7", [])
        amk_entry = next((k for k in karakas if (k.get("code") or k.get("karaka")) == "AmK"), None)
        amk_planet = amk_entry.get("planet", "") if amk_entry else lord_10

        b3 = sav_map.get(3, 28)
        b6 = sav_map.get(6, 28)
        b7 = sav_map.get(7, 28)
        b10 = sav_map.get(10, 28)
        b11 = sav_map.get(11, 28)

        h_lord10 = pl_by_name.get(lord_10, {}).get("natal_house", 0)
        h_lord6 = pl_by_name.get(lord_6, {}).get("natal_house", 0)
        h_lord7 = pl_by_name.get(lord_7, {}).get("natal_house", 0)
        h_amk = pl_by_name.get(amk_planet, {}).get("natal_house", 0)

        # 2. Score 3 Distinct Career Paths
        # Track A: Independent Venture / Founder / Business Operator
        score_venture = 50.0
        if b7 >= 30: score_venture += 12.0
        if b10 >= 30: score_venture += 10.0
        if b3 >= 28: score_venture += 8.0
        if b7 > b6: score_venture += 10.0
        if len(pl_in_house.get(7, [])) > len(pl_in_house.get(6, [])): score_venture += 8.0
        if h_lord10 in (1, 7, 10, 11): score_venture += 16.0
        sun_h = pl_by_name.get("Sun", {}).get("natal_house", 0)
        mars_h = pl_by_name.get("Mars", {}).get("natal_house", 0)
        if sun_h == 10 or mars_h == 10: score_venture += 16.0
        if sun_h == 1 or mars_h == 1: score_venture += 10.0
        if "Rahu" in pl_in_house.get(10, []) or "Rahu" in pl_in_house.get(11, []) or "Rahu" in pl_in_house.get(3, []):
            score_venture += 10.0
        if h_amk in (1, 7, 10, 11): score_venture += 10.0

        # Track B: Leading Within an Established Organization / Institutional Pillar
        score_employment = 50.0
        if b6 >= 30: score_employment += 15.0
        if b6 > b7: score_employment += 12.0
        if len(pl_in_house.get(6, [])) > len(pl_in_house.get(7, [])): score_employment += 8.0
        if h_lord10 in (6, 2, 12): score_employment += 16.0
        if h_lord6 in (10, 1): score_employment += 14.0
        saturn_h = pl_by_name.get("Saturn", {}).get("natal_house", 0)
        if saturn_h in (1, 4, 7, 10, 3, 6, 11): score_employment += 12.0
        if h_amk == 6: score_employment += 14.0
        if lord_10 == "Saturn" or amk_planet == "Saturn": score_employment += 10.0
        if "Saturn" in pl_in_house.get(10, []) or "Saturn" in pl_in_house.get(6, []): score_employment += 10.0

        # Track C: Specialized Independent Practice & Expert Advisory
        score_advisory = 50.0
        if h_lord10 in (9, 5, 8): score_advisory += 18.0
        lord_9 = house_lord_name(9)
        lord_5 = house_lord_name(5)
        h_lord9 = pl_by_name.get(lord_9, {}).get("natal_house", 0)
        h_lord5 = pl_by_name.get(lord_5, {}).get("natal_house", 0)
        if h_lord9 == 10 or h_lord5 == 10: score_advisory += 16.0
        if lord_10 in ("Jupiter", "Mercury") or amk_planet in ("Jupiter", "Mercury"): score_advisory += 16.0
        jup_h = pl_by_name.get("Jupiter", {}).get("natal_house", 0)
        merc_h = pl_by_name.get("Mercury", {}).get("natal_house", 0)
        if jup_h in (10, 9, 1, 5) or merc_h in (10, 9, 1, 5): score_advisory += 12.0
        if "Ketu" in pl_in_house.get(10, []) or "Ketu" in pl_in_house.get(9, []) or "Ketu" in pl_in_house.get(8, []):
            score_advisory += 12.0

        scores = [
            ("venture", score_venture),
            ("employment", score_employment),
            ("advisory", score_advisory),
        ]
        scores.sort(key=lambda x: x[1], reverse=True)
        top_track = scores[0][0]

        if top_track == "venture":
            rec_path = "Building Your Own Independent Venture (Founder / Business Operator)"
            optimal_vehicle = "Independent enterprise, boutique founder, direct B2B venture, or commercial ownership"
            rationale = (
                f"Your 7th/10th houses of enterprise and commerce (SAV: H7 {b7}, H10 {b10}) dominate over service sectors (H6 {b6}), "
                f"with 10th lord {lord_10} placed in House {h_lord10}. You produce peak output when you have ultimate ownership "
                f"of decisions; working under corporate bureaucracy or risk-averse managers suffocates your momentum."
            )
        elif top_track == "employment":
            rec_path = "Leading Within an Established Organization (Executive / Institutional Pillar)"
            optimal_vehicle = "Senior executive leadership, operational director, or mission-critical institutional pillar"
            rationale = (
                f"Your 6th house of competitive service and institutional stamina holds {b6} SAV bindus, with 10th lord {lord_10} "
                f"anchoring organizational impact. You thrive when leveraging large organizational resources, scaling existing teams, "
                f"and exercising authority within a structured corporate or institutional ecosystem."
            )
        else:
            rec_path = "Specialized Independent Practice & Expert Advisory (Boutique Specialist / High-Trust Advisor)"
            optimal_vehicle = "Boutique advisory practice, specialized expert consulting, intellectual property, or autonomous partner"
            rationale = (
                f"Your chart anchors career impact in dharmic and knowledge houses (House 9/5/8) with {amk_planet} and {lord_10} "
                f"directing professional wisdom. You flourish when monetizing deep proprietary expertise and autonomy, rather than "
                f"managing mass corporate bureaucracies or standard retail operations."
            )

        primary_carrier = amk_planet or lord_10
        if primary_carrier == "Mars":
            vocation_archetype = "The High-Impact Operator & Turnaround Leader"
            craft_essence = "Cutting through organizational confusion, fixing broken execution pipelines under pressure, and delivering tangible results where others stall."
            leadership_style = "Decisive command, leading from the front lines, setting a fast pace, and demanding concrete accountability."
        elif primary_carrier == "Sun":
            vocation_archetype = "The Principled Strategist & Institutional Commander"
            craft_essence = "Setting high-level strategic direction, holding ultimate responsibility for vision and culture, and building enduring organizational reputation."
            leadership_style = "Grounded executive presence, leading by clear standards and integrity, and refusing to tolerate petty micromanagement."
        elif primary_carrier == "Mercury":
            vocation_archetype = "The Commercial Architect & Systems Dealmaker"
            craft_essence = "Structuring complex commercial deals, analyzing information asymmetry, and designing scalable automated workflows."
            leadership_style = "Agile collaboration, rapid problem-solving, transparent data-driven decisions, and sharp negotiations."
        elif primary_carrier == "Jupiter":
            vocation_archetype = "The Strategic Counselor & Governance Lead"
            craft_essence = "Guiding complex operations with ethical foresight, long-term capital preservation, and mentoring high-calibre specialists."
            leadership_style = "Wisdom-anchored guidance, building consensus through trust, and holding high moral authority."
        elif primary_carrier == "Venus":
            vocation_archetype = "The Creative Director & High-Trust Client Partner"
            craft_essence = "Curating elite client relationships, designing high-value aesthetic and commercial offerings, and mastering the psychology of persuasion."
            leadership_style = "Diplomatic mediation, inspiring creative brilliance, and elevating team morale through empathy and high standards."
        elif primary_carrier == "Saturn":
            vocation_archetype = "The Master Infrastructure Builder & Operational Anchor"
            craft_essence = "Constructing durable, unshakeable operating systems, enduring unglamorous groundwork, and compounding value through patient discipline."
            leadership_style = "Quiet technical competence, leading by example, unyielding quality control, and zero tolerance for superficial shortcuts."
        else:
            vocation_archetype = "The Intuitive Custodian & Public Impact Leader"
            craft_essence = "Reading collective market and consumer needs instinctively, building emotionally resonant offerings, and fostering deep public loyalty."
            leadership_style = "Empathetic leadership, community alignment, and attuning organizational goals to real human needs."

        h_lord2 = pl_by_name.get(lord_2, {}).get("natal_house", 0)
        h_lord11 = pl_by_name.get(lord_11, {}).get("natal_house", 0)
        if h_lord2 in (1, 10) or h_lord11 in (1, 10):
            wealth_channel = "Direct Profit-Sharing & Equity Value Creation"
            wealth_desc = f"Wealth flows most cleanly through equity ownership, profit-sharing, and self-directed control of high-impact ventures (2nd/11th lords in H{h_lord2}/H{h_lord11})."
        elif h_lord2 in (7, 3) or h_lord11 in (7, 3):
            wealth_channel = "Direct Commercial Dealmaking & Client Contracts"
            wealth_desc = f"Wealth flows through closing client deals, B2B commercial partnerships, and transaction-based trade (2nd/11th lords in H{h_lord2}/H{h_lord11})."
        elif h_lord2 == 6 or h_lord11 == 6:
            wealth_channel = "High-Tier Executive Compensation & Performance Bonuses"
            wealth_desc = f"Wealth flows through competitive organizational compensation, performance bonuses, and solving high-value institutional problems (2nd/11th lords in H6)."
        elif h_lord2 in (9, 5) or h_lord11 in (9, 5):
            wealth_channel = "Advisory Retainers, Intellectual Property & Royalties"
            wealth_desc = f"Wealth flows through proprietary expertise, high-ticket advisory retainers, and intellectual capital monetization (2nd/11th lords in H{h_lord2}/H{h_lord11})."
        else:
            wealth_channel = "Tangible Asset Holdings & Long-Term Compounding"
            wealth_desc = f"Wealth flows through physical asset accumulation, real estate development, and patient capital compounding (2nd/11th lords in H{h_lord2}/H{h_lord11})."

        s_12 = house_sign_id(12)
        elem_12 = ELEMENT_MAP.get(s_12, "Earth")
        if elem_12 == "Fire":
            leak_headline = "Impetuous Capital Deployment & Speculative Rushes"
            leak_pattern = "Deploying money impulsively into speculative ideas or high-risk ventures without rigorous due diligence."
            leak_antidote = "Enforce a mandatory 72-hour cooling-off rule on capital allocations above a defined threshold."
        elif elem_12 == "Air":
            leak_headline = "Scattered Venture Bets & Unmonetized Diversions"
            leak_pattern = "Spreading resources thin across multiple shiny new ideas, software, or unmonetized experiments."
            leak_antidote = "Prune secondary projects; refuse to fund new ventures until the core engine hits its profit target."
        elif elem_12 == "Water":
            leak_headline = "Emotional Lending & Boundary Slippage"
            leak_pattern = "Lending money out of emotional guilt or over-giving to peers, family, or partners without clear repayment terms."
            leak_antidote = "Separate personal empathy from financial capital; never lend money expecting it back."
        else:
            leak_headline = "Underpricing Expertise & Excessive Self-Sacrifice"
            leak_pattern = "Undercharging for specialized expertise, absorbing unexpected project costs yourself, or hesitating to demand premium compensation."
            leak_antidote = "Anchor pricing directly to the economic value generated for the client, never to the hours worked."

        # 3. Pure-Fact Vocational Chart Signatures (Dossier v2 parity)
        st = data.get("ai_dossier", {}).get("structured_payload", {})
        st_planets = {p["planet"]: p for p in st.get("planets", []) if "planet" in p}
        st_cond = st.get("planetary_conditions", {})
        st_asp = st.get("aspects_and_conjunctions", {})
        st_jaim = st.get("jaimini", {})
        st_cd = st.get("jaimini_chara_dasha", {})
        st_kp = st.get("kp", {})
        st_d9d10 = st.get("d9_d10_occupants", {})
        st_div = st.get("divisional_highlights", {})
        st_act = st.get("active_dasha_activation", {})
        st_gochar = st.get("gochar_transits") or data.get("gochar", {}).get("transits", [])
        bhava_aspects = data.get("aspects", {}).get("bhava_aspects", [])

        def _h_aspects(h_num: int) -> List[str]:
            b = next((x for x in bhava_aspects if x.get("house_number") == h_num), {})
            return list(b.get("benefics_aspecting", [])) + list(b.get("malefics_aspecting", []))

        def _h_brief(h_num: int, include_d10: bool = False) -> str:
            s_name = ZODIAC_SIGNS.get(house_sign_id(h_num), {}).get("sanskrit_name", "-")
            h_lord = house_lord_name(h_num)
            occs = ", ".join(pl_in_house.get(h_num, [])) or "Vacant"
            sav_v = sav_map.get(h_num, 28)
            asps = _h_aspects(h_num)
            asp_s = f", Asp: {', '.join(asps)}" if asps else ""
            lord_b = cls._format_planet_brief(
                h_lord, pl_by_name, st_planets, include_d10=include_d10, include_nak=(h_num == 10)
            )
            return f"H{h_num} {s_name} (SAV {sav_v}, Occ: {occs}{asp_s}) | Lord {lord_b}"

        d10_lagna = st.get("baseline", {}).get("d10_lagna", "-")
        d10_h10_occ = ", ".join(st_d9d10.get("d10_houses", {}).get("H10", [])) or "Vacant"
        d10_ll = st_d9d10.get("d10_lagna_lord", "-")
        amk_st = st_planets.get(amk_planet, {})
        d10_and_d2 = (
            f"D10 Lagna {d10_lagna} (LL {d10_ll}), D10 H10 Occ: {d10_h10_occ} | "
            f"AmK {amk_planet} in D10 {amk_st.get('d10_sign', '-')} H{amk_st.get('d10_house', '-')} | "
            f"D2 Hora: {st_div.get('D2', '-')}"
        )

        # Jaimini Career Axis
        ak_entry = next((k for k in (st_jaim.get("chara_karakas_7") or karakas) if (k.get("role_code") or k.get("code") or k.get("karaka")) == "AK"), {})
        ak_planet = ak_entry.get("planet", "-")
        arudhas_list = st_jaim.get("arudha_padas") or data.get("arudha_padas", [])

        def _ap_str(code: str, fallback_h: int) -> str:
            ap = next((a for a in arudhas_list if a.get("pada") in (code, f"{code} (A{fallback_h})") or a.get("pada_name") == code or a.get("house_number") == fallback_h), {})
            return f"{code}: {ap.get('sign', '-')} H{ap.get('house') or ap.get('final_house') or '-'}"

        rd_key = st_jaim.get("rashi_drishti_key", {})
        h10_rd = next((v for k, v in rd_key.items() if k.startswith("H10 ")), [])
        al_rd = next((v for k, v in rd_key.items() if k.startswith("AL ")), [])
        amk_brief = cls._format_planet_brief(amk_planet, pl_by_name, st_planets, include_d10=True, include_nak=True)
        jaimini_career = (
            f"AmK {amk_brief} | AK {ak_planet} (Karakamsha {ak_entry.get('d9_sign', '-')}) | "
            f"{_ap_str('AL', 1)}, {_ap_str('A10', 10)}, {_ap_str('A11', 11)} | "
            f"Rashi Drishti H10:[{', '.join(h10_rd) or '-'}] AL:[{', '.join(al_rd) or '-'}]"
        )

        # KP Career Promise
        kp_promises = [cls._extract_kp_cusp_promise(data, c_n) for c_n in (10, 2, 6, 11)]
        career_planets = {lord_10, lord_2, lord_6, lord_11, amk_planet}
        career_shifts = [
            f"{s['planet']}: H{s['whole_sign_house']}→Placidus H{s['placidus_house']}"
            for s in st_kp.get("bhava_chalit_shifts", [])
            if s.get("planet") in career_planets or s.get("whole_sign_house") in (2, 6, 10, 11) or s.get("placidus_house") in (2, 6, 10, 11)
        ]
        kp_career = " ; ".join(kp_promises) + (f" | Shifts: {', '.join(career_shifts)}" if career_shifts else " | Shifts: Aligned")

        # Special Career Modifiers & Yogas
        mods: List[str] = []
        for h_entry in st_asp.get("conjunctions_with_orb", []):
            h_c = h_entry.get("house")
            for pair in h_entry.get("pairs", []):
                if pair.get("orb_deg", 99.0) <= 5.0 and (h_c in (2, 6, 10, 11) or pair["planet1"] in career_planets or pair["planet2"] in career_planets):
                    mods.append(f"Tight conj H{h_c}: {pair['planet1']}-{pair['planet2']} ({pair['orb_deg']}°)")
        for pv in st_cond.get("parivartanas", []):
            if pv.get("house1") in (2, 6, 10, 11) or pv.get("house2") in (2, 6, 10, 11):
                mods.append(f"{pv['type']}: {pv['planet1']}(H{pv['house1']})↔{pv['planet2']}(H{pv['house2']})")
        for w in st_cond.get("graha_yuddha", []):
            if w.get("winner") in career_planets or w.get("loser") in career_planets:
                mods.append(f"Graha Yuddha: {w['winner']}>{w['loser']} ({w['orb_deg']}°)")
        for y in st.get("yogas", []):
            y_name = y.get("name", "")
            if any(tok in y_name for tok in ("Raja", "Dhana", "Mahapurusha", "Budhaditya", "Amala", "Lakshmi", "Vipareeta", "Bhadra", "Ruchaka", "Shasha", "Hamsa", "Malavya")):
                mods.append(y_name)
        special_mods_str = " | ".join(mods[:8]) or "No extreme flags; rely on house-lord strength & D10"

        # Active & Upcoming Timing
        ds = data.get("dasha_summary", {})
        up_ads = cls._get_upcoming_vimshottari_ads(data, limit=2)
        up_ad_str = " | ".join(f"{u['md_lord']}-{u['ad_lord']} ({u['range']})" for u in up_ads) or "-"
        sat_t = next((t for t in st_gochar if t.get("planet") == "Saturn"), {})
        jup_t = next((t for t in st_gochar if t.get("planet") == "Jupiter"), {})
        md_act = st_act.get("md", {})
        ad_act = st_act.get("ad", {})
        active_career_timing = (
            f"Active: MD {ds.get('md', '-')} (rules {md_act.get('houses_ruled', [])}, {ds.get('md_range', '-')}) / "
            f"AD {ds.get('ad', '-')} (rules {ad_act.get('houses_ruled', [])}, {ds.get('ad_range', '-')}) / "
            f"PD {ds.get('pd', '-')} ({ds.get('pd_range', '-')}) | "
            f"Next ADs: {up_ad_str} | "
            f"Chara: {st_cd.get('active_mahadasha', '-')}/{st_cd.get('active_antardasha', '-')} | "
            f"Gochar: Sat H{sat_t.get('house_from_lagna', '-')}(BAV {sat_t.get('bav_bindus', '-')}), "
            f"Jup H{jup_t.get('house_from_lagna', '-')}(BAV {jup_t.get('bav_bindus', '-')})"
        )

        vocational_signatures = {
            "tenth_house_profile": _h_brief(10, include_d10=True),
            "d10_and_d2_anchors": cls._strip_none_literals(d10_and_d2),
            "wealth_and_work_houses": cls._strip_none_literals(
                f"{_h_brief(2)} || {_h_brief(6)} || {_h_brief(11)} || Leak {_h_brief(12)}"
            ),
            "jaimini_career_axis": cls._strip_none_literals(jaimini_career),
            "kp_career_promise": cls._strip_none_literals(kp_career),
            "special_career_modifiers": cls._strip_none_literals(special_mods_str),
            "active_career_timing": cls._strip_none_literals(active_career_timing),
        }

        return {
            "recommended_path": rec_path,
            "optimal_vehicle": optimal_vehicle,
            "strategic_rationale": rationale,
            "vocation_archetype": vocation_archetype,
            "craft_essence": craft_essence,
            "leadership_style": leadership_style,
            "primary_carrier": primary_carrier,
            "wealth_channel": wealth_channel,
            "wealth_desc": wealth_desc,
            "leak_headline": leak_headline,
            "leak_pattern": leak_pattern,
            "leak_antidote": leak_antidote,
            "scores": {
                "venture": round(score_venture),
                "employment": round(score_employment),
                "advisory": round(score_advisory),
            },
            "vocational_signatures": vocational_signatures,
        }

    @classmethod
    def build_vocational_ground_truth(cls, data: Dict[str, Any]) -> str:
        """Formats the computed vocational verdict and pure-fact Chart Signatures Brief for bespoke synthesis."""
        prof = cls.compute_vocational_blueprint(data)
        vs = prof["vocational_signatures"]
        lines = [
            "### COMPUTED VOCATIONAL ENGINE & CAREER GROUND TRUTH (MATHEMATICAL FACT):",
            f"- **Enterprise vs. Employment Verdict**: {prof['recommended_path']} [Scores: Venture {prof['scores']['venture']}, Employment {prof['scores']['employment']}, Advisory {prof['scores']['advisory']}]",
            f"- **H10 & 10th Lord Profile**: {vs['tenth_house_profile']}",
            f"- **D10 Dashamsha & D2 Hora**: {vs['d10_and_d2_anchors']}",
            f"- **Wealth, Service & Leak Houses (H2 / H6 / H11 / H12)**: {vs['wealth_and_work_houses']}",
            f"- **Jaimini Career Axis (AmK / AK / AL / A10 / A11 & Rashi Drishti)**: {vs['jaimini_career_axis']}",
            f"- **KP Career Promise (Cusp 10 / 2 / 6 / 11 CSL & Bhava Chalit)**: {vs['kp_career_promise']}",
            f"- **Special Career Modifiers & Yogas**: {vs['special_career_modifiers']}",
            f"- **Active & Upcoming Career Timing**: {vs['active_career_timing']}",
            f"(BESPOKE SYNTHESIS MANDATE: Set 'enterprise_vs_employment.recommended_path' to '{prof['recommended_path']}' verbatim — NEVER output 'Hybrid Path' or any generic compromise. "
            f"Do NOT copy canned templates; synthesize 'vocation_archetype', 'work_genius', 'leadership_and_authority', 'wealth_engine' (including the real money-leak mechanics from H12/KP drainage), "
            f"'timing_weather', and 'tactical_levers' fresh from the specific H10/AmK/D10/Nakshatra/D2/KP/Yoga signatures above. Keep all astrological terms exclusively inside 'astrological_proof'.)",
        ]
        return cls._strip_none_literals("\n".join(lines))

    @classmethod
    def compute_relational_blueprint(cls, data: Dict[str, Any]) -> Dict[str, Any]:
        """Calculates deterministic emotional attachment, partner mirror, chemistry vs. peace, and union architecture."""
        planets_table = data.get("planets_table", [])
        summary = data.get("summary", {})
        asc = summary.get("ascendant", {})
        moon = summary.get("moon", {})
        sun = summary.get("sun", {})
        gender = (data.get("gender") or summary.get("gender") or "male").lower()
        rel_karaka = "Venus" if gender == "male" else ("Jupiter" if gender == "female" else "Venus & Jupiter")

        asc_sid = next((p.get("sign_id") for p in planets_table if "Ascendant" in p.get("planet", "")), 1)
        moon_row = next((p for p in planets_table if "Moon" in p.get("planet", "")), {})
        moon_sid = moon_row.get("sign_id", 1)
        moon_h = moon_row.get("natal_house") or (((moon_sid - asc_sid) % 12) + 1)
        moon_nak = moon_row.get("nakshatra") or moon.get("nakshatra", "")
        moon_sign_name = moon_row.get("sign") or moon.get("sign", "")

        venus_row = next((p for p in planets_table if "Venus" in p.get("planet", "")), {})
        venus_sid = venus_row.get("sign_id", 1)
        venus_elem = ELEMENT_MAP.get(venus_sid, "Air")

        mars_row = next((p for p in planets_table if "Mars" in p.get("planet", "")), {})
        saturn_row = next((p for p in planets_table if "Saturn" in p.get("planet", "")), {})
        jupiter_row = next((p for p in planets_table if "Jupiter" in p.get("planet", "")), {})
        rahu_row = next((p for p in planets_table if "Rahu" in p.get("planet", "")), {})
        ketu_row = next((p for p in planets_table if "Ketu" in p.get("planet", "")), {})
        sun_row = next((p for p in planets_table if "Sun" in p.get("planet", "")), {})

        karakas = data.get("chara_karakas_7") or data.get("karakas") or []
        dk_entry = next((k for k in karakas if (k.get("code") or k.get("karaka")) == "DK"), {})
        dk_graha = dk_entry.get("planet") or "Venus"
        dk_row = next((p for p in planets_table if p.get("planet") == dk_graha), {})
        dk_d1_sign = dk_row.get("sign", "")
        dk_d1_h = dk_row.get("natal_house", 7)
        dk_d1_dig = dk_row.get("dignity_label", "Neutral")
        dk_d9_sign = dk_row.get("d9_sign", "")
        dk_d9_h = dk_row.get("d9_house", 7)
        dk_d9_dig = dk_row.get("d9_dignity", "Neutral")

        s7_id = ((asc_sid - 1 + 6) % 12) + 1
        s7_name = ZODIAC_SIGNS[s7_id]["sanskrit_name"]
        s7_lord = ZODIAC_SIGNS[s7_id]["lord"].value
        lord_7_row = next((p for p in planets_table if p.get("planet") == s7_lord), {})
        lord_7_h = lord_7_row.get("natal_house", 7)
        lord_7_d1_dig = lord_7_row.get("dignity_label", "Neutral")
        lord_7_d9_sign = lord_7_row.get("d9_sign", "-")
        lord_7_d9_h = lord_7_row.get("d9_house", 7)
        lord_7_d9_dig = lord_7_row.get("d9_dignity", "Neutral")
        d9_asc_sign = summary.get("ascendant", {}).get("d9_sign") or data.get("planet_details", {}).get("Ascendant (Lagna)", {}).get("d9_sign", "")
        d9_7th_sign = summary.get("ascendant", {}).get("d9_7th_sign", "")
        d9_7th_lord = summary.get("ascendant", {}).get("d9_7th_lord", "")

        padas = data.get("arudha_padas", [])
        ul_entry = next((p for p in padas if p.get("pada_name") in ("UL", "UL (A12)") or p.get("house_number") == 12), {})
        ul_sign = ul_entry.get("sign", "")
        ul_h = ul_entry.get("final_house") or ul_entry.get("house_from_lagna", 12)
        ul_sign_id = ul_entry.get("sign_id", 12)
        second_ul_sign_id = ((ul_sign_id - 1 + 1) % 12) + 1
        second_ul_lord = ZODIAC_SIGNS[second_ul_sign_id]["lord"].value
        second_ul_sign_name = ZODIAC_SIGNS[second_ul_sign_id]["sanskrit_name"]

        a7_entry = next((p for p in padas if p.get("pada_name") in ("A7", "A7 (Darapada)") or p.get("house_number") == 7), {})
        a7_sign = a7_entry.get("sign", "")
        a7_h = a7_entry.get("final_house") or a7_entry.get("house_from_lagna", 7)

        al_entry = next((p for p in padas if p.get("pada_name") in ("AL", "AL (A1)") or p.get("house_number") == 1), {})
        al_h = al_entry.get("final_house") or al_entry.get("house_from_lagna", 1)
        axis_count = ((ul_h - al_h) % 12) + 1

        prefix = MOON_HOUSE_ATTACHMENT_PREFIX.get(moon_h, "Devoted Anchor")
        noun = DK_PARTNER_MIRROR_NOUN.get(dk_graha, "Steadfast Grounded Realist")
        relational_archetype = f"The {prefix} & {noun}"

        safety_needs_map = {
            1: "Complete emotional autonomy and unforced openness; you need a partner who accepts your raw feelings without demanding you edit yourself.",
            2: "Tangible stability, dependable family loyalty, and knowing that words of commitment are backed by concrete action.",
            3: "Active mental rapport, open verbal dialogue, and a partner who listens without dismissing your curiosity or humor.",
            4: "A peaceful domestic sanctuary where emotional tides are honored and the home is an undisturbed retreat from worldly demands.",
            5: "Heartfelt celebration, playful romance, and knowing your partner genuinely admires your individuality and creative spirit.",
            6: "Quiet reliability, mutual practical support in daily routines, and freedom from chronic criticism or emotional chaos.",
            7: "Mutual transparency, shared decisions, and feeling that your partner meets you as a complete equal in emotional presence.",
            8: "Uncompromising honesty, unwavering loyalty behind closed doors, and safety to let down your guard without fear of betrayal.",
            9: "Intellectual space, shared philosophical values, and a partner who encourages your growth rather than keeping you in a box.",
            10: "Mutual self-respect, unwavering loyalty to each other's public standing, and a partner who honors your sense of purpose.",
            11: "Deep friendship first, shared dreams for the future, and freedom to maintain personal friendships without guilt.",
            12: "Gentle non-verbal understanding, space for quiet solitary recharging, and a partner whose presence calms your nervous system.",
        }
        safety_need = safety_needs_map.get(moon_h, "Emotional safety and steady mutual presence.")
        devotion_lang = VENUS_DEVOTION_LANGUAGE.get(venus_elem, "Thoughtful dialogue and consistent emotional presence.")

        if saturn_row.get("natal_house") in (1, 7, 12) or ketu_row.get("natal_house") in (1, 7, 12):
            space_ratio = "60% Shared Rhythm / 40% Solo Breathing Room"
            suffocation_trigger = "Emotional micromanagement, constant check-ins, or being pressured to process feelings before having solitary time to reflect."
        elif mars_row.get("natal_house") in (1, 7) or sun_row.get("natal_house") in (1, 7):
            space_ratio = "65% Active Co-Creation / 35% Personal Autonomy"
            suffocation_trigger = "Passive-aggressive hints, indecision, or feeling held back from taking direct initiative."
        else:
            space_ratio = "75% Intimate Togetherness / 25% Quiet Sanctuary"
            suffocation_trigger = "Prolonged emotional stonewalling, cold detachment, or uncommunicated withdrawal."

        sunday_kitchen = "Standing together in the kitchen on a quiet evening, preparing dinner without needing to fill the silence, knowing you are completely safe and settled."

        initial_spark = f"Magnetic attraction toward dynamic, articulate personalities ({a7_sign} Darapada energy) who spark instant curiosity and playful banter."
        sustainable_anchor = f"Long-term emotional peace rooted in steady reliability, shared household values ({ul_sign} Upapada foundation), and a calm nervous system."
        attraction_bridge = "Do not mistake an unpredictable chase or nervous-system anxiety for passion. Look for someone whose presence settles your nervous system while keeping intellectual and romantic curiosity alive."

        char_presence = f"A {noun} carrying {s7_name} relational integrity in the world, with deep {d9_7th_sign} soul values behind closed doors. They embody the natural supportive grace of {rel_karaka}."
        meeting_ctx = MEETING_ARENA_BY_HOUSE.get(lord_7_h, "Through shared professional projects or mutual trusted circles.")
        comp_mirror = f"Where you tend to {safety_need.split(';')[0].lower()}, your partner provides a grounding, steadying counterweight that prevents overthinking and anchors the household."

        green_flags = [
            "Maintains consistent follow-through on small commitments without needing reminders.",
            "Respects your quiet recharging rhythms without taking your need for space personally.",
            "Addresses disagreements with direct, non-defensive honesty and genuine willingness to repair."
        ]
        red_flags = [
            "Using silent withdrawal or passive-aggressive withholding as a punishment during conflict.",
            "Attempting to micromanage your social circles, personal finances, or private thoughts.",
            "Inconsistency between grand romantic declarations and everyday real-world reliability."
        ]

        if "Exalted" in lord_7_d9_dig or "Own" in lord_7_d9_dig or "Exalted" in dk_d9_dig:
            trajectory = "The relationship dynamic matures and sweetens significantly with time. While early stages require patient communication and navigating expectations, shared years deepen trust, stability, and emotional fulfillment."
        elif "Debilitated" in lord_7_d9_dig or "Debilitated" in dk_d9_dig:
            trajectory = "High initial romance and magnetic chemistry that thrive best when both partners consciously maintain shared rituals, transparent household boundaries, and active communication rather than coasting on early momentum."
        else:
            trajectory = "A consistent, grounded connection where initial mutual respect translates directly into lasting household peace without drastic behavioral shifts."

        t1_score = 40
        if lord_7_h in (5, 7, 11): t1_score += 25
        if a7_h in (1, 4, 7, 10, 5, 11): t1_score += 15
        if venus_elem in ("Fire", "Air"): t1_score += 15
        if moon_h in (5, 7, 11): t1_score += 15

        t2_score = 40
        if lord_7_h in (2, 4, 9): t2_score += 25
        if ul_h in (1, 2, 4, 7, 9): t2_score += 20
        if venus_elem in ("Earth", "Water"): t2_score += 15
        if jupiter_row.get("natal_house") in (1, 4, 7, 9): t2_score += 15

        t3_score = 35
        if saturn_row.get("natal_house") in (1, 7, 12) or ketu_row.get("natal_house") in (1, 7, 12): t3_score += 30
        if lord_7_h in (1, 12, 8): t3_score += 20
        if moon_h in (1, 12): t3_score += 15

        if t1_score >= t2_score and t1_score >= t3_score:
            rec_struct = "Heart & Mind Union (Equal Intellectual & Emotional Partnership)"
            rationale = "Your chart thrives when intellectual rapport and organic emotional spark precede formal commitments. An authentic meeting of minds creates the bedrock for lifelong devotion."
            rhythm = "Daily unstructured quality time, shared creative pursuits, and fluid conversation without rigid ceremonial obligations."
            guardrail = "Ensure shared financial and family expectations are explicitly agreed upon early, rather than assuming romance alone will resolve logistical differences."
        elif t2_score >= t3_score:
            rec_struct = "Rooted Values & Family Foundation (Traditional Shared-Duty & Domestic Sanctuary)"
            rationale = "Your chart thrives when relationship foundations are built on deliberate shared values, clear life goals, and mutual family respect. Predictable stewardship creates the highest domestic peace."
            rhythm = "Consistent domestic rituals, transparent financial planning, and shared celebratory gatherings with extended loved ones."
            guardrail = "Protect private marital intimacy from excessive external family opinions by keeping marital agreements private."
        else:
            rec_struct = "High-Autonomy Interdependent Partnership (Two Independent Lives in Deep Alignment)"
            rationale = "Your chart requires deep emotional loyalty combined with independent breathing room. You thrive with a partner who has their own full life and respects your need for solitary focus."
            rhythm = "Separate creative workspaces, dedicated solo time each week, and intentional reunion over shared meals."
            guardrail = "Do not mistake self-reliance for total detachment; schedule dedicated touchpoints to ensure independence does not turn into emotional drift."

        stress_trigger = "Feeling criticized, micro-managed, or pressed for immediate answers before feeling emotionally settled."
        defense_wall = "Withdrawing behind complete silence or responding with sharp, clipped verbal precision."
        repair_reset = {
            "step_1": "Take a 10-minute pause to reset physical breathing before speaking.",
            "step_2": "State your underlying emotional need directly in one calm sentence without blame.",
            "step_3": "Use a gentle physical or verbal reconnection ritual to restore emotional safety."
        }
        shared_boundaries = "Keep household financial decisions transparent with a monthly review, and maintain a clear policy that marital disagreements remain private between both of you."
        trust_trap = "The unspoken trap is testing whether your partner can guess what is wrong; the antidote is stating your emotional need in one calm sentence before resentment builds."

        ds = data.get("dasha_summary", {})
        md_lord = ds.get("md", "-")
        ad_lord = ds.get("ad", "-")
        current_chapter_headline = f"Operating under Mahadasha {md_lord} and Antardasha {ad_lord}: A Season of Internal Calibration and Deepening Emotional Readiness"

        timing_windows = {
            "current_chapter_headline": current_chapter_headline,
            "next_0_6m": {
                "period": "Next 0 to 6 Months",
                "phase_title": "Internal Groundwork & Standard Setting",
                "if_opening_to_love": "Focus on mutual value alignment and shared projects rather than rushed declarations.",
                "if_in_committed_bond": "Establish simple daily connecting rituals and clarify shared household goals.",
                "caution": "Avoid making major long-term relationship decisions during moments of high professional fatigue."
            },
            "months_6_18": {
                "period": "Months 6 to 18",
                "phase_title": "Active Deepening & Collaborative Milestones",
                "if_opening_to_love": "Favorable window for meeting grounded prospects through professional, cultural, or community networks.",
                "if_in_committed_bond": "High-potential cycle for collaborative investments, travel, or deepening domestic security.",
                "caution": "Do not let extended family expectations override your core partnership agreement."
            },
            "year_2_ahead": {
                "period": "Year 2 Ahead",
                "phase_title": "Mature Companionship & Domestic Harmony",
                "if_opening_to_love": "Mature relationship timing where shared horizons and emotional readiness align naturally.",
                "if_in_committed_bond": "Consolidation cycle characterized by mutual ease, steady companionship, and shared achievements.",
                "caution": "Avoid complacency; continue investing in playful romance and intentional quality time."
            }
        }

        rules = {
            "best_habit": "Closing each day with five minutes of undivided attention without screens or logistical talk.",
            "habit_to_unlearn": "Assuming silence means disapproval; asking directly instead of building internal narratives.",
            "hard_conversation_mantra": "'We are on the same team solving this problem together, not opposing each other.'"
        }

        # Pure-Fact Relational Chart Signatures (Zero static boilerplate, Zero banned words)
        st = data.get("ai_dossier", {}).get("structured_payload", {})
        st_planets = {p["planet"]: p for p in st.get("planets", []) if "planet" in p}
        st_houses = {h["house"]: h for h in st.get("houses_matrix", []) if "house" in h}
        st_asp = st.get("aspects_and_conjunctions", {})
        st_jaim = st.get("jaimini", {})
        st_cd = st.get("jaimini_chara_dasha", {})
        st_kp = st.get("kp", {})
        st_d9d10 = st.get("d9_d10_occupants", {})
        st_act = st.get("active_dasha_activation", {})
        st_gochar = st.get("gochar_transits") or data.get("gochar", {}).get("transits", [])
        pl_by_name_r = {p.get("planet"): p for p in planets_table if p.get("planet")}
        sav_map_r = {
            entry.get("house_from_lagna"): entry.get("total_bindus", 28)
            for entry in data.get("ashtakavarga", {}).get("sarvashtakavarga", [])
            if entry.get("house_from_lagna") is not None
        }
        bhava_asp_r = data.get("aspects", {}).get("bhava_aspects", [])

        def _r_h_compact(h_num: int) -> str:
            s_id = ((asc_sid - 1 + h_num - 1) % 12) + 1
            s_nm = ZODIAC_SIGNS[s_id]["sanskrit_name"]
            ld = ZODIAC_SIGNS[s_id]["lord"].value
            occs = [p.get("planet") for p in planets_table if p.get("natal_house") == h_num and "Ascendant" not in p.get("planet", "")]
            b = next((x for x in bhava_asp_r if x.get("house_number") == h_num), {})
            asps = list(b.get("benefics_aspecting", [])) + list(b.get("malefics_aspecting", []))
            occ_s = ", ".join(occs) or "Vacant"
            asp_s = f", Asp:{','.join(asps)}" if asps else ""
            return f"H{h_num} {s_nm} (L:{ld}, Occ:{occ_s}, SAV {sav_map_r.get(h_num, 28)}{asp_s})"

        seventh_house_profile = (
            f"{_r_h_compact(7)} | 7th Lord {cls._format_planet_brief(s7_lord, pl_by_name_r, st_planets, include_d9=True, include_nak=True)}"
        )

        d9_h7_occ = ", ".join(st_d9d10.get("d9_houses", {}).get("H7", [])) or "Vacant"
        nat_karaka_list = ["Venus", "Jupiter"] if "Venus & Jupiter" in rel_karaka else [rel_karaka]
        nk_d9_parts = [
            f"{nk} D9 {st_planets.get(nk, {}).get('d9_sign', '-')} H{st_planets.get(nk, {}).get('d9_house', '-')} ({st_planets.get(nk, {}).get('d9_dignity', '-')})"
            for nk in nat_karaka_list
        ]
        d9_navamsha_profile = (
            f"D9 Lagna {d9_asc_sign or '-'} | D9 7th {d9_7th_sign or '-'} (Lord {d9_7th_lord or '-'}, Occ: {d9_h7_occ}) | "
            f"{' ; '.join(nk_d9_parts)} | DK {dk_graha} D9 {dk_d9_sign or '-'} H{dk_d9_h} ({dk_d9_dig})"
        )

        kuja_status = data.get("yogas_summary", {}).get("kuja_dosha_status", "-")
        moon_brief_r = cls._format_planet_brief("Moon", pl_by_name_r, st_planets, include_d9=False, include_nak=True)
        karaka_briefs_r = " ; ".join(
            cls._format_planet_brief(nk, pl_by_name_r, st_planets, include_d9=True, include_nak=False)
            for nk in nat_karaka_list
        )
        mars_brief_r = cls._format_planet_brief("Mars", pl_by_name_r, st_planets, include_d9=False, include_nak=False)
        karaka_and_emotional_wiring = (
            f"Moon: {moon_brief_r} | Karaka ({rel_karaka}): {karaka_briefs_r} | "
            f"Passion/Mars: {mars_brief_r} (Kuja Dosha: {kuja_status}) | "
            f"Support: {_r_h_compact(2)}; {_r_h_compact(4)}; {_r_h_compact(5)}; {_r_h_compact(8)}; {_r_h_compact(12)}"
        )

        up_info = st_jaim.get("upapada_analysis", {})
        sec_ul_occ = ", ".join(up_info.get("second_from_ul_occupants") or []) or "Vacant"
        rd_key_r = st_jaim.get("rashi_drishti_key", {})
        ul_rd = next((v for k, v in rd_key_r.items() if k.startswith("UL ")), [])
        h7_rd = next((v for k, v in rd_key_r.items() if k.startswith("H7 ")), [])
        dk_brief_r = cls._format_planet_brief(dk_graha, pl_by_name_r, st_planets, include_d9=True, include_nak=True)
        jaimini_relational_axis = (
            f"DK {dk_brief_r} | UL {ul_sign or up_info.get('ul_sign', '-')} H{ul_h} | "
            f"2nd-from-UL {second_ul_sign_name} (L:{second_ul_lord}, Occ:{sec_ul_occ}) | "
            f"AL-UL Axis: {axis_count} ({up_info.get('al_ul_type', '-')}) | "
            f"A7 {a7_sign} H{a7_h} | Rashi Drishti UL:[{', '.join(ul_rd) or '-'}] H7:[{', '.join(h7_rd) or '-'}]"
        )

        kp_rel_promises = [cls._extract_kp_cusp_promise(data, c_n) for c_n in (7, 5, 12, 2, 11)]
        rel_planets = {s7_lord, dk_graha, "Venus", "Jupiter", "Moon", "Mars"}
        rel_shifts = [
            f"{s['planet']}: H{s['whole_sign_house']}→Placidus H{s['placidus_house']}"
            for s in st_kp.get("bhava_chalit_shifts", [])
            if s.get("planet") in rel_planets or s.get("whole_sign_house") in (2, 5, 7, 12) or s.get("placidus_house") in (2, 5, 7, 12)
        ]
        kp_relational_promise = " ; ".join(kp_rel_promises) + (f" | Shifts: {', '.join(rel_shifts)}" if rel_shifts else " | Shifts: Aligned")

        conflict_hits: List[str] = []
        stress_grahas = {"Mars", "Saturn", "Rahu", "Ketu", "Mercury"}
        for h_entry in st_asp.get("conjunctions_with_orb", []):
            h_c = h_entry.get("house")
            for pair in h_entry.get("pairs", []):
                if pair.get("orb_deg", 99.0) <= 5.0 and (h_c in (2, 4, 7, 8, 12) or "Moon" in (pair["planet1"], pair["planet2"]) or s7_lord in (pair["planet1"], pair["planet2"])):
                    conflict_hits.append(f"Conj H{h_c}: {pair['planet1']}-{pair['planet2']} ({pair['orb_deg']}°)")
        for target_h in (2, 4, 7):
            b = next((x for x in bhava_asp_r if x.get("house_number") == target_h), {})
            hit_m = [p for p in b.get("malefics_aspecting", []) if p in stress_grahas]
            if hit_m:
                conflict_hits.append(f"H{target_h} asp by {', '.join(hit_m)}")
        if moon_h in st_houses:
            b_m = next((x for x in bhava_asp_r if x.get("house_number") == moon_h), {})
            m_mal = [p for p in b_m.get("malefics_aspecting", []) if p in stress_grahas]
            if m_mal:
                conflict_hits.append(f"Moon H{moon_h} asp by {', '.join(m_mal)}")
        conflict_and_trust_mechanics = " | ".join(conflict_hits[:8]) or "Low affliction on H2/H4/H7/Moon; friction stems from mismatched pace"

        up_ads_r = cls._get_upcoming_vimshottari_ads(data, limit=2)
        up_ad_str_r = " | ".join(f"{u['md_lord']}-{u['ad_lord']} ({u['range']})" for u in up_ads_r) or "-"
        sat_tr = next((t for t in st_gochar if t.get("planet") == "Saturn"), {})
        jup_tr = next((t for t in st_gochar if t.get("planet") == "Jupiter"), {})
        md_act_r = st_act.get("md", {})
        ad_act_r = st_act.get("ad", {})
        active_relational_timing = (
            f"Active: MD {md_lord} (rules {md_act_r.get('houses_ruled', [])}, {ds.get('md_range', '-')}) / "
            f"AD {ad_lord} (rules {ad_act_r.get('houses_ruled', [])}, {ds.get('ad_range', '-')}) / "
            f"PD {ds.get('pd', '-')} ({ds.get('pd_range', '-')}) | "
            f"Next ADs: {up_ad_str_r} | "
            f"Chara: {st_cd.get('active_mahadasha', '-')}/{st_cd.get('active_antardasha', '-')} | "
            f"Gochar: Sat H{sat_tr.get('house_from_lagna', '-')}(BAV {sat_tr.get('bav_bindus', '-')}), "
            f"Jup H{jup_tr.get('house_from_lagna', '-')}(BAV {jup_tr.get('bav_bindus', '-')})"
        )

        relational_signatures = {
            "seventh_house_profile": cls._strip_none_literals(seventh_house_profile),
            "d9_navamsha_profile": cls._strip_none_literals(d9_navamsha_profile),
            "karaka_and_emotional_wiring": cls._strip_none_literals(karaka_and_emotional_wiring),
            "jaimini_relational_axis": cls._strip_none_literals(jaimini_relational_axis),
            "kp_relational_promise": cls._strip_none_literals(kp_relational_promise),
            "conflict_and_trust_mechanics": cls._strip_none_literals(conflict_and_trust_mechanics),
            "active_relational_timing": cls._strip_none_literals(active_relational_timing),
        }

        return {
            "relational_archetype": relational_archetype,
            "natural_karaka": rel_karaka,
            "darakaraka": {
                "planet": dk_graha,
                "d1_sign": dk_d1_sign,
                "d1_house": dk_d1_h,
                "d1_dignity": dk_d1_dig,
                "d9_sign": dk_d9_sign,
                "d9_house": dk_d9_h,
                "d9_dignity": dk_d9_dig,
            },
            "attachment_wiring": {
                "emotional_safety_need": safety_need,
                "devotion_language": devotion_lang,
                "space_ratio": space_ratio,
                "sunday_kitchen_test": sunday_kitchen,
                "suffocation_trigger": suffocation_trigger,
            },
            "chemistry_vs_permanence": {
                "initial_spark": initial_spark,
                "sustainable_anchor": sustainable_anchor,
                "attraction_bridge": attraction_bridge,
            },
            "partner_blueprint": {
                "character_presence": char_presence,
                "meeting_context": meeting_ctx,
                "complementary_mirror": comp_mirror,
                "green_flags": green_flags,
                "red_flags": red_flags,
                "trajectory_d1_to_d9": trajectory,
            },
            "union_architecture": {
                "recommended_structure": rec_struct,
                "strategic_rationale": rationale,
                "ideal_daily_rhythm": rhythm,
                "commitment_guardrail": guardrail,
                "scores": {
                    "heart_and_mind": t1_score,
                    "rooted_pillars": t2_score,
                    "high_autonomy": t3_score,
                }
            },
            "conflict_and_intimacy": {
                "stress_trigger": stress_trigger,
                "defense_wall": defense_wall,
                "repair_reset": repair_reset,
                "shared_boundaries": shared_boundaries,
                "trust_trap_and_antidote": trust_trap,
            },
            "timing_weather_and_windows": timing_windows,
            "three_practical_rules": rules,
            "relational_signatures": relational_signatures,
        }

    @classmethod
    def build_relational_ground_truth(cls, data: Dict[str, Any]) -> str:
        """Formats the computed union verdict and pure-fact Relational Chart Signatures Brief."""
        prof = cls.compute_relational_blueprint(data)
        union = prof["union_architecture"]
        rs = prof["relational_signatures"]

        lines = [
            "### COMPUTED RELATIONAL ENGINE & SACRED PARTNERSHIP GROUND TRUTH (MATHEMATICAL FACT):",
            f"- **Relational Archetype (Seed — sharpen if your synthesis finds a cleaner match)**: {prof['relational_archetype']}",
            f"- **Recommended Union Structure**: {union['recommended_structure']} [Scores: Heart & Mind {union['scores']['heart_and_mind']}, Rooted Pillars {union['scores']['rooted_pillars']}, High-Autonomy {union['scores']['high_autonomy']}]",
            f"- **H7 & 7th Lord Profile**: {rs['seventh_house_profile']}",
            f"- **D9 Navamsha Partnership Profile**: {rs['d9_navamsha_profile']}",
            f"- **Emotional Wiring, Natural Karaka & Support Houses**: {rs['karaka_and_emotional_wiring']}",
            f"- **Jaimini Relational Axis (DK / UL / 2nd-from-UL / AL-UL / A7 & Rashi Drishti)**: {rs['jaimini_relational_axis']}",
            f"- **KP Relational Promise (Cusp 7 / 5 / 12 / 2 / 11 CSL & Bhava Chalit)**: {rs['kp_relational_promise']}",
            f"- **Conflict & Trust Mechanics (H2 / H4 / H7 / Moon Afflictions & Tight Pairs)**: {rs['conflict_and_trust_mechanics']}",
            f"- **Active & Upcoming Relationship Timing**: {rs['active_relational_timing']}",
            f"(BESPOKE SYNTHESIS MANDATE: Set 'union_architecture.recommended_structure' to '{union['recommended_structure']}' verbatim — zero fence-sitting. "
            f"Do NOT recycle canned templates; synthesize 'attachment_wiring', 'partner_blueprint' (including 3 bespoke green flags and 3 bespoke red flags tied to H7/DK/D9/UL), "
            f"'chemistry_vs_permanence.attraction_bridge' (contrasting H5/A7 spark vs D9/UL permanence), "
            f"'conflict_and_repair.argument_cycle.three_step_repair' (built from the real Mars/Saturn/H2/Moon mechanics above), "
            f"'timing_weather', and 'three_practical_rules' fresh from these signatures. Keep all astrological terms strictly inside 'astrological_proof'.)",
        ]
        return cls._strip_none_literals("\n".join(lines))

    @classmethod
    def build_houses_matrix(cls, data: Dict[str, Any]) -> str:
        """Constructs an unambiguous 12-house ground-truth table with Sign, Lord, Occupants, Aspects, and SAV."""
        lines = []
        lines.append("### 12 Bhavas (Houses) Ground-Truth Rulership & Occupancy Matrix:")
        lines.append("| House | Sign (Rashi) | Rashi Lord | Resident Grahas | Aspecting Grahas | SAV Bindus | House Portfolio |")
        lines.append("|---|---|---|---|---|---|---|")

        # Lookup SAV bindus by house
        sav_by_house: Dict[int, int] = {}
        for entry in data.get("ashtakavarga", {}).get("sarvashtakavarga", []):
            h = entry.get("house_from_lagna")
            if h is not None:
                sav_by_house[h] = entry.get("total_bindus", 28)

        # 1. Prefer bhava_aspects if available in aspects report
        bhava_aspects = data.get("aspects", {}).get("bhava_aspects", [])
        if bhava_aspects:
            for b in bhava_aspects:
                h_num = b.get("house_number")
                sign_name = b.get("sign_name", "")
                lord = b.get("lord", "")
                occupants = ", ".join(b.get("occupants", [])) or "Vacant"
                aspects = ", ".join(b.get("benefics_aspecting", []) + b.get("malefics_aspecting", [])) or "-"
                bindus = sav_by_house.get(h_num, 28)
                bindu_str = f"{bindus} [Strong]" if bindus >= 30 else (f"{bindus} [Challenging]" if bindus < 26 else f"{bindus} [Average]")
                portfolio = HOUSE_PORTFOLIOS.get(h_num, "")
                lines.append(f"| **H{h_num}** | {sign_name} | **{lord}** | {occupants} | {aspects} | {bindu_str} | {portfolio} |")
            return "\n".join(lines)

        # 2. Fallback if bhava_aspects is not populated
        planets_table = data.get("planets_table", [])
        occupants_map: Dict[int, List[str]] = {h: [] for h in range(1, 13)}
        for p in planets_table:
            pl_name = p.get("planet")
            h_natal = p.get("natal_house")
            if h_natal and pl_name and "Ascendant" not in pl_name:
                occupants_map.setdefault(h_natal, []).append(pl_name)

        asc_sign_id = 1
        for p in planets_table:
            if "Ascendant" in p.get("planet", ""):
                asc_sign_id = p.get("sign_id", 1)
                break

        for h_num in range(1, 13):
            s_id = ((asc_sign_id - 1 + h_num - 1) % 12) + 1
            s_meta = ZODIAC_SIGNS.get(s_id, {})
            sign_name = s_meta.get("sanskrit_name", "")
            lord = s_meta.get("lord", "")
            if hasattr(lord, "value"):
                lord = lord.value
            occupants = ", ".join(occupants_map.get(h_num, [])) or "Vacant"
            bindus = sav_by_house.get(h_num, 28)
            bindu_str = f"{bindus} [Strong]" if bindus >= 30 else (f"{bindus} [Challenging]" if bindus < 26 else f"{bindus} [Average]")
            portfolio = HOUSE_PORTFOLIOS.get(h_num, "")
            lines.append(f"| **H{h_num}** | {sign_name} | **{lord}** | {occupants} | - | {bindu_str} | {portfolio} |")

        return "\n".join(lines)

    @classmethod
    def build_dasha_timeline(cls, data: Dict[str, Any], count: int = 5) -> str:
        """Extracts the 3-tier Vimshottari timeline: macro eras, seasonal AD timeline, and tactical PD micro-dial."""
        lines = []
        ds = data.get("dasha_summary", {})
        mahadashas = data.get("mahadashas", [])

        lines.append("### Vimshottari Dasha Chronology & Running Periods:")
        lines.append(
            f"- **Current Active Running Period**: Mahadasha **{ds.get('md', '-')}** ({ds.get('md_range', '-')}) → "
            f"Antardasha **{ds.get('ad', '-')}** ({ds.get('ad_range', '-')}) → "
            f"Pratyantardasha **{ds.get('pd', '-')}** ({ds.get('pd_range', '-')})"
        )

        active_md_lord = ds.get("md")
        active_ad_lord = ds.get("ad")
        active_pd_lord = ds.get("pd")

        # 1. Macro Era Horizon (Mahadasha Eras: Previous -> Current -> Next)
        active_md_idx = next(
            (i for i, m in enumerate(mahadashas) if m.get("is_active") or m.get("lord") == active_md_lord),
            None
        )
        if active_md_idx is not None and mahadashas:
            lines.append("\n**Macro Era Horizon (Mahadasha Eras):**")
            if active_md_idx > 0:
                pm = mahadashas[active_md_idx - 1]
                lines.append(f"- **Previous Era (Concluded)**: {pm.get('lord')} ({pm.get('start')} → {pm.get('end')})")
            cm = mahadashas[active_md_idx]
            lines.append(f"- **Current Operating Era (ACTIVE)**: {cm.get('lord')} ({cm.get('start')} → {cm.get('end')})")
            if active_md_idx + 1 < len(mahadashas):
                nm = mahadashas[active_md_idx + 1]
                lines.append(f"- **Next Horizon Era (Upcoming)**: {nm.get('lord')} ({nm.get('start')} → {nm.get('end')})")

        # Flatten Antardashas across all Mahadashas
        all_ads = []
        active_ad_dict = None
        for md in mahadashas:
            md_lord = md.get("lord", "")
            for ad in md.get("antardashas", []):
                ad_lord = ad.get("lord", "")
                is_active = bool(ad.get("is_active") or (md_lord == active_md_lord and ad_lord == active_ad_lord))
                ad_item = {
                    "period": f"{md_lord}-{ad_lord}",
                    "md_lord": md_lord,
                    "ad_lord": ad_lord,
                    "start": ad.get("start", ""),
                    "end": ad.get("end", ""),
                    "duration": ad.get("duration", ""),
                    "is_active": is_active,
                    "status": ad.get("status", ""),
                    "pratyantardashas": ad.get("pratyantardashas", []),
                }
                if is_active:
                    active_ad_dict = ad_item
                all_ads.append(ad_item)

        # 2. Seasonal Strategic Timeline: Antardashas (Recent Past -> Current -> Upcoming)
        active_ad_idx = next((i for i, a in enumerate(all_ads) if a["is_active"]), None)
        if active_ad_idx is not None:
            lines.append("\n**Seasonal Strategic Timeline: Antardashas (Recent Past → Current → Upcoming):**")
            lines.append("| Period (MD-AD) | Start Date | End Date | Duration | Operational Status |")
            lines.append("|---|---|---|---|---|")
            start_ad = max(0, active_ad_idx - 2)
            end_ad = min(len(all_ads), active_ad_idx + 5)
            for idx in range(start_ad, end_ad):
                a_item = all_ads[idx]
                if a_item["is_active"]:
                    badge = "**CURRENT ACTIVE**"
                elif idx < active_ad_idx:
                    badge = "Recently Concluded" if idx == active_ad_idx - 1 else "Concluded"
                elif idx == active_ad_idx + 1:
                    badge = "Upcoming (Next Chapter)"
                else:
                    badge = "Upcoming"
                lines.append(
                    f"| **{a_item['period']}** | {a_item['start']} | {a_item['end']} | {a_item['duration']} | {badge} |"
                )

        # 3. Tactical Micro-Dial: Pratyantardashas (PD) for Active Antardasha
        if active_ad_dict and active_ad_dict.get("pratyantardashas"):
            pds = active_ad_dict["pratyantardashas"]
            active_pd_idx = next(
                (i for i, p in enumerate(pds) if p.get("is_active") or p.get("lord") == active_pd_lord),
                None
            )
            if active_pd_idx is not None:
                md_name = active_ad_dict["md_lord"]
                ad_name = active_ad_dict["ad_lord"]
                lines.append(f"\n**Tactical Micro-Dial: Pratyantardasha (PD) Timeline (Immediate 3–6 Months):**")
                lines.append(f"*Active tactical sub-cycles within Mahadasha {md_name} → Antardasha {ad_name}:*")
                lines.append("| Level (MD-AD-PD) | Start Date | End Date | Duration | Tactical Timing |")
                lines.append("|---|---|---|---|---|")
                start_pd = max(0, active_pd_idx - 1)
                end_pd = min(len(pds), active_pd_idx + 4)
                for p_idx in range(start_pd, end_pd):
                    pd_item = pds[p_idx]
                    if p_idx == active_pd_idx:
                        pst = "**CURRENT ACTIVE**"
                    elif p_idx < active_pd_idx:
                        pst = "Recently Concluded"
                    elif p_idx == active_pd_idx + 1:
                        pst = "Upcoming (Next 30–60d)"
                    else:
                        pst = "Upcoming"
                    level_str = f"{md_name}-{ad_name}-{pd_item.get('lord', '')}"
                    lines.append(
                        f"| **{level_str}** | {pd_item.get('start', '')} | {pd_item.get('end', '')} | {pd_item.get('duration', '')} | {pst} |"
                    )

        return "\n".join(lines)

    @classmethod
    def build_transits_summary(cls, data: Dict[str, Any]) -> str:
        """Extracts live planetary transit coordinates and house alignments from Gochar engine."""
        lines = []
        gochar = data.get("gochar", {})
        transits = gochar.get("transits", [])
        summary = gochar.get("summary", {})
        transit_date = summary.get("transit_date_formatted", "Current Ephemeris")

        if transits:
            lines.append(f"### Real-Time Live Transits in the Sky (Gochar as of {transit_date}):")
            lines.append("| Transit Graha | Sky Sign & Degree | House from Lagna | House from Moon | SAV Bindus | Classical Impact |")
            lines.append("|---|---|---|---|---|---|")
            for t in transits:
                pl = t.get("planet", "")
                sign = t.get("sign_name", "")
                deg = t.get("degree_formatted", "")
                h_lagna = t.get("house_from_lagna", "-")
                h_moon = t.get("house_from_moon", "-")
                sav = t.get("sav_bindus", "-")
                status = t.get("classical_status", "")
                lines.append(f"| **{pl}** | {sign} {deg} | House {h_lagna} | House {h_moon} | {sav} bindus | {status} |")

        return "\n".join(lines)

    @classmethod
    def build_aspects_summary(cls, data: Dict[str, Any]) -> str:
        """Extracts verified Graha Drishti, mutual aspects, and conjunctions."""
        lines = []
        aspects = data.get("aspects", {})
        planets_aspects = aspects.get("planets_aspects", {})
        if planets_aspects:
            lines.append("### Verified Planetary Aspects (Graha Drishti):")
            for pl_name, p_detail in planets_aspects.items():
                casts = p_detail.get("aspects_cast", [])
                if casts:
                    cast_strs = []
                    for c in casts:
                        tgt_h = c.get("target_house")
                        asp_type = c.get("aspect_type")
                        aspected_pls = c.get("aspected_planets", [])
                        occ_str = f" [hits {', '.join(aspected_pls)}]" if aspected_pls else ""
                        cast_strs.append(f"House {tgt_h} ({asp_type}){occ_str}")
                    lines.append(f"- **{pl_name}** (House {p_detail.get('natal_house')}): Aspects {'; '.join(cast_strs)}")

        mutuals = aspects.get("mutual_aspects", [])
        if mutuals:
            lines.append("\n**Mutual Aspect Connections (Paraspara Drishti):**")
            for m in mutuals:
                lines.append(f"- **{m.get('planet1')} ↔ {m.get('planet2')}**: {m.get('relation')}")

        conjs = aspects.get("conjunctions", [])
        if conjs:
            lines.append("\n**Key House Conjunctions (Yuti):**")
            for c in conjs:
                lines.append(f"- House {c.get('house')} ({c.get('sign')}): {', '.join(c.get('planets', []))}")

        return "\n".join(lines)

    @classmethod
    def _parse_dossier_sections(cls, data: Dict[str, Any]) -> Dict[int, str]:
        """Splits AI Dossier v2 markdown into numbered sections {1..9}."""
        md = data.get("ai_dossier", {}).get("markdown_dossier", "")
        if not md:
            return {}
        sections: Dict[int, str] = {}
        current_num: Optional[int] = None
        buf: List[str] = []
        for line in md.splitlines():
            m = re.match(r"^##\s+(\d+)\.\s+", line)
            if m:
                if current_num is not None:
                    sections[current_num] = "\n".join(buf).strip()
                current_num = int(m.group(1))
                buf = [line]
            elif current_num is not None:
                buf.append(line)
        if current_num is not None:
            sections[current_num] = "\n".join(buf).strip()
        return sections

    @classmethod
    def _strip_none_literals(cls, text: str) -> str:
        """Replaces standalone 'None' tokens with '-' to keep slices clean and unambiguous."""
        return re.sub(r"\bNone\b", "-", text)

    @classmethod
    def _normalize_dasha_section_markers(cls, section_5: str) -> str:
        """Ensures bold 3-tier Vimshottari markers exist alongside v2 markdown headings."""
        if not section_5:
            return section_5
        out = section_5.replace(
            "## 5. VIMSHOTTARI DASHA CHRONOLOGY & RUNNING PERIOD",
            "## 5. VIMSHOTTARI DASHA CHRONOLOGY & RUNNING PERIOD\n**Vimshottari Dasha Timeline:**",
        ).replace(
            "### Macro Era Horizon (Mahadasha Eras):",
            "**Macro Era Horizon (Mahadasha Eras):**",
        ).replace(
            "### Seasonal Strategic Timeline: Antardashas (Recent Past → Current → Upcoming):",
            "**Seasonal Strategic Timeline: Antardashas (Recent Past → Current → Upcoming):**",
        ).replace(
            "### Tactical Micro-Dial: Pratyantardasha (PD) Timeline (Immediate 3–6 Months):",
            "**Tactical Micro-Dial: Pratyantardasha (PD) Timeline (Immediate 3–6 Months):**",
        )
        return out

    @classmethod
    def _get_baseline_age_and_cycle(cls, data: Dict[str, Any]) -> Tuple[Optional[int], Optional[int]]:
        """Reads age and operating cycle from AI Dossier baseline (honoring target_date)."""
        baseline = data.get("ai_dossier", {}).get("structured_payload", {}).get("baseline", {})
        age = baseline.get("age")
        cycle = baseline.get("operating_cycle")
        if age is not None and cycle is not None:
            return int(age), int(cycle)
        eff_date = data.get("summary", {}).get("effective_date", "")
        if eff_date:
            try:
                from datetime import date
                b_year = int(eff_date.split("-")[0])
                cur_yr = date.today().year
                return max(0, cur_yr - b_year), cur_yr
            except Exception:
                pass
        return None, None

    @classmethod
    def compute_timing_blueprint(cls, data: Dict[str, Any]) -> Dict[str, Any]:
        """Deterministically computes Pillar 4 Timing, Operating Posture, Sky Weather & Dated Windows."""
        st = data.get("ai_dossier", {}).get("structured_payload", {})
        ds = data.get("dasha_summary", {})
        md_lord = ds.get("md", "-")
        ad_lord = ds.get("ad", "-")
        pd_lord = ds.get("pd", "-")
        md_range = ds.get("md_range", "-")
        ad_range = ds.get("ad_range", "-")
        pd_range = ds.get("pd_range", "-")

        act = st.get("active_dasha_activation", {})
        md_act = act.get("md", {})
        ad_act = act.get("ad", {})
        pd_act = act.get("pd", {})

        func = data.get("functional_nature", {})
        yks = set(func.get("yogakaraka_planets", []))
        marakas = set(func.get("maraka_planets", []))
        badhaka_lord = func.get("badhaka_lord", "")

        planets_by_name = {p.get("planet"): p for p in data.get("planets_table", [])}

        def _bala_num(lord_name: str, act_dict: Dict[str, Any]) -> float:
            p_row = planets_by_name.get(lord_name, {})
            val = p_row.get("strength_score")
            if isinstance(val, (int, float)):
                return float(val)
            raw_pct = str(act_dict.get("bala_pct", "")).replace("%", "").strip()
            try:
                return float(raw_pct)
            except Exception:
                return 55.0

        md_bala = _bala_num(md_lord, md_act)
        ad_bala = _bala_num(ad_lord, ad_act)

        md_kp_houses = set(md_act.get("kp_signified_houses") or [])
        ad_kp_houses = set(ad_act.get("kp_signified_houses") or [])
        if not md_kp_houses and md_lord in planets_by_name:
            for k in ("sig_a", "sig_b", "sig_c", "sig_d"):
                for tok in str(planets_by_name[md_lord].get(k, "")).split(","):
                    if tok.strip().isdigit():
                        md_kp_houses.add(int(tok.strip()))
        if not ad_kp_houses and ad_lord in planets_by_name:
            for k in ("sig_a", "sig_b", "sig_c", "sig_d"):
                for tok in str(planets_by_name[ad_lord].get(k, "")).split(","):
                    if tok.strip().isdigit():
                        ad_kp_houses.add(int(tok.strip()))
        combined_kp = md_kp_houses | ad_kp_houses

        gochar_sum = st.get("gochar_summary") or data.get("gochar", {}).get("summary", {})
        gochar_list = st.get("gochar_transits") or data.get("gochar", {}).get("transits", [])
        sade_sati = gochar_sum.get("sade_sati_phase", "Inactive")
        sade_active = bool(
            sade_sati and sade_sati not in ("Inactive", "Inactive (Clear)", "No", "-") and "Not Active" not in sade_sati
        )
        sat_t = next((t for t in gochar_list if t.get("planet") == "Saturn"), {})
        jup_t = next((t for t in gochar_list if t.get("planet") == "Jupiter"), {})
        sat_bav = sat_t.get("bav_bindus", 4)
        jup_bav = jup_t.get("bav_bindus", 4)
        jup_benefic = bool(jup_t.get("is_benefic_from_moon", False)) or jup_bav >= 4

        # 1. Score 3-Track Operating Posture
        score_push = 45.0
        if md_lord in yks:
            score_push += 18.0
        if ad_lord in yks:
            score_push += 12.0
        if md_bala >= 65.0:
            score_push += 14.0
        if ad_bala >= 65.0:
            score_push += 8.0
        score_push += min(len(combined_kp & {2, 10, 11}) * 5.0, 15.0)
        if jup_benefic:
            score_push += 10.0
        if not sade_active:
            score_push += 8.0

        score_consolidate = 52.0
        if md_lord in ("Saturn", "Mercury", "Sun") or ad_lord == "Saturn":
            score_consolidate += 12.0
        if 45.0 <= md_bala < 68.0:
            score_consolidate += 14.0
        if 3 <= sat_bav <= 5:
            score_consolidate += 8.0
        if combined_kp & {1, 3, 4, 6, 10}:
            score_consolidate += 8.0

        score_recalibrate = 40.0
        if sade_active:
            score_recalibrate += 20.0
        if md_lord in marakas or md_lord == badhaka_lord:
            score_recalibrate += 12.0
        if ad_lord in marakas or ad_lord == badhaka_lord:
            score_recalibrate += 8.0
        if md_bala < 45.0:
            score_recalibrate += 14.0
        if ad_bala < 45.0:
            score_recalibrate += 8.0
        score_recalibrate += min(len(combined_kp & {6, 8, 12}) * 5.0, 15.0)
        if jup_bav <= 3:
            score_recalibrate += 8.0
        if sat_bav <= 2:
            score_recalibrate += 10.0

        ranked = sorted(
            [
                ("push", score_push),
                ("consolidate", score_consolidate),
                ("recalibrate", score_recalibrate),
            ],
            key=lambda x: x[1],
            reverse=True,
        )
        top_posture = ranked[0][0]

        if top_posture == "push":
            rec_stance = "Push Forward & Expand (High-Tailwind Execution Window)"
            rationale = (
                f"Your active {md_lord}-{ad_lord} cycle carries strong structural support with constructive "
                f"growth house activation and supportive transit wind. Commit decisively to visible milestones."
            )
            when_to_push = "Green-light career moves, key agreements, launches, and long-horizon commitments during upcoming auspicious sub-windows."
            when_to_pause = "Avoid over-extending into scattered side projects; concentrate effort on your highest-return priority."
        elif top_posture == "consolidate":
            rec_stance = "Consolidate & Fortify (Disciplined Foundation-Building Window)"
            rationale = (
                f"Your active {md_lord}-{ad_lord} cycle favors steady craftsmanship, upgrading systems, and tightening "
                f"foundations over flashy gambles. Patient compounding now unlocks larger breakthroughs ahead."
            )
            when_to_push = "Double down on core skill mastery, durable partnerships, debt reduction, and completing half-finished work."
            when_to_pause = "Avoid burning reserves on impulsive pivots or chasing external validation before foundations are tested."
        else:
            rec_stance = "Recalibrate & Protect Energy (Strategic Pause & Pruning Window)"
            rationale = (
                f"Your active {md_lord}-{ad_lord} cycle paired with demanding transit weather asks for deliberate "
                f"pacing, honest pruning of dead weight, and disciplined nervous-system care rather than brute force."
            )
            when_to_push = "Simplify commitments, renegotiate draining boundaries, audit finances, and invest in restorative health routines."
            when_to_pause = "Avoid forcing irreversible life gambles, reactive confrontations, or high-leverage financial speculation."

        # 2. Season Archetype by MD Lord + Posture
        md_themes = {
            "Sun": ("Authority & Self-Definition", "Claiming Clear Voice & Quiet Ownership"),
            "Moon": ("Emotional Renewal & Sanctuary", "Calibrating Inner Security & Home Rhythm"),
            "Mars": ("Decisive Initiative & Breakthrough", "Channeling Drive Into Focused Action"),
            "Mercury": ("Craft, Strategy & Dealmaking", "Sharpening Judgment & Communication"),
            "Jupiter": ("Dharmic Expansion & Wisdom", "Scaling Vision Through Ethical Integrity"),
            "Venus": ("Harmony, Value & Connection", "Curating Quality, Bonds & Financial Balance"),
            "Saturn": ("Patient Architecture & Endurance", "Building Foundations That Outlast Trends"),
            "Rahu": ("Reinvention & Uncharted Reach", "Outgrowing Old Limits With Grounded Focus"),
            "Ketu": ("Simplification & Inner Clarity", "Shedding Noise to Keep What Truly Matters"),
        }
        base_theme, sub_theme = md_themes.get(md_lord, ("Steady Transition", "Navigating Shift With Clarity"))
        season_archetype = f"The Season of {base_theme}"

        # 3. Domain Forecast
        def _domain_weather(target_houses: set[int], strain_houses: set[int], extra_boost: int = 0) -> Tuple[str, str]:
            net = len(combined_kp & target_houses) - len(combined_kp & strain_houses) + extra_boost
            if top_posture == "push" and net >= 0:
                return "Tailwind", "Strong momentum for measurable progress when paired with decisive follow-through."
            if net >= 1:
                return "Tailwind", "Constructive alignment supporting clear steps forward and steady results."
            if net <= -2 or (top_posture == "recalibrate" and net < 0):
                return "Navigate With Care", "Mixed friction requiring patience, clear boundaries, and double-checked commitments."
            return "Steady Build", "Incremental progress built through consistency rather than rushed leaps."

        c_w, c_g = _domain_weather({6, 10, 11}, {8, 12}, 1 if jup_t.get("house_from_lagna") in (1, 2, 5, 9, 10, 11) else 0)
        m_w, m_g = _domain_weather({2, 4, 11}, {6, 8, 12}, 1 if jup_bav >= 5 else (-1 if jup_bav <= 2 else 0))
        l_w, l_g = _domain_weather({2, 5, 7, 11}, {6, 8, 12}, 0 if not sade_active else -1)
        v_w, v_g = _domain_weather({1, 4, 5, 9}, {6, 8, 12}, -1 if sade_active else 0)

        # 4. Dated Windows from actual active/upcoming PD & AD
        mahadashas = data.get("mahadashas", [])
        all_ads: List[Dict[str, Any]] = []
        active_ad_obj: Optional[Dict[str, Any]] = None
        for md in mahadashas:
            for ad in md.get("antardashas", []):
                entry = {**ad, "md_lord": md.get("lord", "")}
                all_ads.append(entry)
                if ad.get("is_active"):
                    active_ad_obj = entry
        active_ad_idx = next((i for i, a in enumerate(all_ads) if a.get("is_active")), None)

        next_pd_str = pd_range
        window2_start = ""
        if active_ad_obj:
            pds = active_ad_obj.get("pratyantardashas", [])
            active_pd_idx = next((i for i, p in enumerate(pds) if p.get("is_active")), None)
            if active_pd_idx is not None:
                if active_pd_idx + 1 < len(pds):
                    next_pd = pds[active_pd_idx + 1]
                    next_pd_str = f"{pds[active_pd_idx].get('start', '')} → {next_pd.get('end', '')}"
                if active_pd_idx + 2 < len(pds):
                    window2_start = pds[active_pd_idx + 2].get("start", "")
                elif active_ad_obj.get("end"):
                    window2_start = active_ad_obj.get("end", "")

        next_ad_1_dates = ad_range
        next_ad_1_label = f"{md_lord}-{ad_lord}"
        next_ad_2_dates = "Following 12 Months"
        next_ad_2_label = "Next Chapter"
        if active_ad_idx is not None:
            if active_ad_idx + 1 < len(all_ads):
                na1 = all_ads[active_ad_idx + 1]
                w2_start = window2_start or na1.get("start", "")
                next_ad_1_dates = f"{w2_start} → {na1.get('end', '')}"
                next_ad_1_label = f"{na1.get('md_lord')}-{na1.get('lord')}"
            if active_ad_idx + 2 < len(all_ads):
                na2 = all_ads[active_ad_idx + 2]
                next_ad_2_dates = f"{na2.get('start', '')} → {na2.get('end', '')}"
                next_ad_2_label = f"{na2.get('md_lord')}-{na2.get('lord')}"

        dated_windows = [
            {
                "window_label": "Immediate 0 to 3 Months",
                "exact_dates": next_pd_str,
                "phase_title": f"Immediate Micro-Dial ({md_lord}-{ad_lord}-{pd_lord})",
                "opportunity": "Close open loops, stabilize daily cadence, and prepare concrete groundwork for the next sub-period transition.",
                "caution": "Avoid reactive decisions during short-term fatigue or communication delays.",
            },
            {
                "window_label": "Next 3 to 9 Months",
                "exact_dates": next_ad_1_dates,
                "phase_title": f"Upcoming Turning Point ({next_ad_1_label})",
                "opportunity": "Shift focus toward the themes entering next in sequence; review partnerships, responsibilities, and resource allocation early.",
                "caution": "Do not carry outdated obligations passively across the seasonal handoff.",
            },
            {
                "window_label": "Months 9 to 24",
                "exact_dates": next_ad_2_dates,
                "phase_title": f"Longer Horizon Chapter ({next_ad_2_label})",
                "opportunity": "Scale the foundations tested during the current chapter into enduring stability and recognition.",
                "caution": "Stay grounded against complacency or over-promising when momentum picks up.",
            },
        ]

        chara_sum = st.get("jaimini_chara_dasha") or data.get("chara_dasha_summary", {})
        chara_md = chara_sum.get("active_mahadasha") or chara_sum.get("active_md", "-")
        chara_ad = chara_sum.get("active_antardasha") or chara_sum.get("active_ad", "-")

        anchors_map = {
            "push": (
                "Block one protected morning hour daily for your single highest-leverage move before checking messages.",
                "Chasing too many openings at once until quality and focus dilute.",
                "Move with steady purpose; momentum rewards clarity more than speed.",
            ),
            "consolidate": (
                "Finish one tangible, durable piece of groundwork each week before starting anything new.",
                "Comparing your quiet building phase to someone else's loud highlight reel.",
                "Depth beats haste; what I strengthen today holds everything tomorrow.",
            ),
            "recalibrate": (
                "Keep a strict evening shut-down rhythm and honor restorative sleep before making heavy calls.",
                "Treating a necessary pause as failure and forcing answers out of sheer exhaustion.",
                "Slowing down now is wisdom, not defeat; I protect my clarity first.",
            ),
        }
        g_habit, g_trap, g_mantra = anchors_map[top_posture]

        # 5. Pure-Fact Timing Chart Signatures (Activation Strip, MD-AD axis, upcoming handoff lords, Chara & Gochar precision)
        st_planets_t = {p["planet"]: p for p in st.get("planets", []) if "planet" in p}
        st_jaim_t = st.get("jaimini", {})
        st_cd_t = st.get("jaimini_chara_dasha", {})

        def _act_strip(level_name: str, act_d: Dict[str, Any], include_nak: bool = True) -> str:
            l_name = act_d.get("planet") or level_name
            if not l_name or l_name == "-":
                return "-"
            ruled = ",".join(f"H{h}" for h in (act_d.get("houses_ruled") or [])) or "Node"
            kp_h = ",".join(str(h) for h in (act_d.get("kp_signified_houses") or [])) or "-"
            brief = cls._format_planet_brief(
                l_name, planets_by_name, st_planets_t, include_d9=True, include_d10=True, include_nak=include_nak
            )
            return f"{brief} | Rules [{ruled}] | KP [{kp_h}]"

        md_sign_id = planets_by_name.get(md_lord, {}).get("sign_id")
        ad_sign_id = planets_by_name.get(ad_lord, {}).get("sign_id")
        md_ad_axis = (
            cls._angular_axis_label(int(md_sign_id), int(ad_sign_id))
            if isinstance(md_sign_id, int) and isinstance(ad_sign_id, int)
            else "-"
        )

        # Upcoming handoff lord details (next PD + next 2 ADs)
        upcoming_shifts: List[str] = []
        if active_ad_obj:
            pds = active_ad_obj.get("pratyantardashas", [])
            ap_idx = next((i for i, p in enumerate(pds) if p.get("is_active")), None)
            if ap_idx is not None and ap_idx + 1 < len(pds):
                npd = pds[ap_idx + 1]
                npd_lord = npd.get("lord", "-")
                npd_b = cls._format_planet_brief(npd_lord, planets_by_name, st_planets_t, include_nak=False)
                upcoming_shifts.append(f"Next PD {npd_lord} ({npd.get('start', '-')} → {npd.get('end', '-')}): {npd_b}")
        if active_ad_idx is not None:
            for offset in (1, 2):
                if active_ad_idx + offset < len(all_ads):
                    na = all_ads[active_ad_idx + offset]
                    na_l = na.get("lord", "-")
                    na_st = st_planets_t.get(na_l, {})
                    na_rules = ",".join(f"H{h}" for h in (na_st.get("houses_ruled") or [])) or "-"
                    na_b = cls._format_planet_brief(na_l, planets_by_name, st_planets_t, include_d9=True, include_nak=False)
                    upcoming_shifts.append(
                        f"Next AD+{offset} {na.get('md_lord')}-{na_l} ({na.get('start', '-')} → {na.get('end', '-')}): "
                        f"{na_b} | Rules [{na_rules}]"
                    )

        # Jaimini timing strip
        rd_key_t = st_jaim_t.get("rashi_drishti_key", {})
        chara_up_ads = st_cd_t.get("upcoming_antardashas", [])[:3]
        chara_up_str = " | ".join(
            f"{'*' if a.get('is_active') == 'True' else ''}{a.get('sign', '-')}({a.get('start', '')[:7]}→{a.get('end', '')[:7]})"
            for a in chara_up_ads
        ) or f"{chara_md} / {chara_ad}"
        active_chara_sign_name = str(chara_md or "")
        karakas_in_chara = [
            f"{k.get('role_code')}({k.get('planet')})"
            for k in st_jaim_t.get("chara_karakas_7", [])
            if active_chara_sign_name and active_chara_sign_name.lower() in str(k.get("d1_sign", "")).lower()
        ]
        arudhas_in_chara = [
            ap.get("pada")
            for ap in st_jaim_t.get("arudha_padas", [])
            if active_chara_sign_name and active_chara_sign_name.lower() in str(ap.get("sign", "")).lower()
        ]
        rd_summary = "; ".join(f"{k}:[{','.join(v)}]" for k, v in list(rd_key_t.items())[:4] if v) or "-"
        jaimini_timing_strip = (
            f"Chara Active {chara_md}/{chara_ad} | Window: {chara_up_str} | "
            f"In Chara MD: Karakas [{','.join(karakas_in_chara) or '-'}], Padas [{','.join(arudhas_in_chara) or '-'}] | "
            f"Rashi Drishti: {rd_summary}"
        )

        # Gochar precision (Saturn, Jupiter, Rahu, Ketu)
        gochar_parts: List[str] = []
        for g_name in ("Saturn", "Jupiter", "Rahu", "Ketu"):
            gt = next((t for t in gochar_list if t.get("planet") == g_name), {})
            if not gt:
                continue
            r_tag = "(R)" if gt.get("is_retrograde") else ""
            bav_s = f", OwnBAV {gt.get('bav_bindus', '-')}/8" if g_name in ("Saturn", "Jupiter") else ""
            kak_s = f", Kaksha {gt.get('kaksha_lord', '-')}" if gt.get("kaksha_lord") else ""
            # Natal planets sharing transit sign
            t_sign = gt.get("sign_name", "")
            hit_natal = [
                p.get("planet")
                for p in data.get("planets_table", [])
                if "Ascendant" not in p.get("planet", "") and t_sign and p.get("sign") == t_sign
            ]
            hit_s = f", over [{','.join(hit_natal)}]" if hit_natal else ""
            gochar_parts.append(
                f"{g_name}{r_tag} H{gt.get('house_from_lagna', '-')}/Lagna H{gt.get('house_from_moon', '-')}/Moon"
                f"{bav_s}{kak_s}{hit_s}"
            )
        gochar_precision = f"Sade Sati/Dhaiya: {sade_sati} | " + " ; ".join(gochar_parts)

        timing_signatures = {
            "md_activation": cls._strip_none_literals(_act_strip(md_lord, md_act, include_nak=True)),
            "ad_activation": cls._strip_none_literals(_act_strip(ad_lord, ad_act, include_nak=True)),
            "md_ad_axis": md_ad_axis,
            "pd_activation": cls._strip_none_literals(_act_strip(pd_lord, pd_act, include_nak=False)),
            "upcoming_shifts": [cls._strip_none_literals(s) for s in upcoming_shifts],
            "jaimini_timing_strip": cls._strip_none_literals(jaimini_timing_strip),
            "gochar_precision": cls._strip_none_literals(gochar_precision),
        }

        ad_theme = md_themes.get(ad_lord, ("Seasonal Shift", "Steady Adaptation"))[0]
        return {
            "season_archetype": season_archetype,
            "operating_posture": {
                "recommended_stance": rec_stance,
                "strategic_rationale": rationale,
                "when_to_push": when_to_push,
                "when_to_pause": when_to_pause,
                "scores": {
                    "push": int(round(score_push)),
                    "consolidate": int(round(score_consolidate)),
                    "recalibrate": int(round(score_recalibrate)),
                },
            },
            "current_season_pulse": {
                "macro_era": {"lord": md_lord, "range": md_range, "theme": base_theme},
                "seasonal_chapter": {"lord": ad_lord, "range": ad_range, "theme": ad_theme},
                "immediate_micro_dial": {"lord": pd_lord, "range": pd_range, "chara_pair": f"{chara_md} / {chara_ad}"},
            },
            "transit_weather": {
                "saturn": f"House {sat_t.get('house_from_lagna', '-')} from Lagna (House {sat_t.get('house_from_moon', '-')} from Moon), Own BAV {sat_bav}/8 | Sade Sati/Dhaiya: {sade_sati}",
                "jupiter": f"House {jup_t.get('house_from_lagna', '-')} from Lagna (House {jup_t.get('house_from_moon', '-')} from Moon), Own BAV {jup_bav}/8 | {gochar_sum.get('guru_gochar_summary', '-')}",
                "rahu_ketu": gochar_sum.get("rahu_ketu_summary", "-"),
            },
            "domain_forecast": {
                "career_and_craft": {"weather": c_w, "guidance": c_g},
                "money_and_assets": {"weather": m_w, "guidance": m_g},
                "love_and_home": {"weather": l_w, "guidance": l_g},
                "vitality_and_focus": {"weather": v_w, "guidance": v_g},
            },
            "dated_windows": dated_windows,
            "three_seasonal_anchors": {
                "golden_habit": g_habit,
                "trap_to_avoid": g_trap,
                "steady_nerves_mantra": g_mantra,
            },
            "timing_signatures": timing_signatures,
        }

    @classmethod
    def build_timing_ground_truth(cls, data: Dict[str, Any]) -> str:
        """Formats Pillar 4 deterministic posture, weather labels, dates, and pure-fact Timing Chart Signatures."""
        tp = cls.compute_timing_blueprint(data)
        op = tp["operating_posture"]
        pulse = tp["current_season_pulse"]
        df = tp["domain_forecast"]
        ts = tp["timing_signatures"]

        lines = [
            "### COMPUTED TIMING & DASHA ENGINE GROUND TRUTH (MATHEMATICAL FACT):",
            f"- **Season Archetype (Seed — use verbatim or sharpen around MD-AD axis)**: {tp['season_archetype']}",
            f"- **Recommended Operating Posture**: {op['recommended_stance']} [Scores: Push {op['scores']['push']}, Consolidate {op['scores']['consolidate']}, Recalibrate {op['scores']['recalibrate']}]",
            f"- **Active MD Activation ({pulse['macro_era']['range']})**: {ts['md_activation']}",
            f"- **Active AD Activation ({pulse['seasonal_chapter']['range']})**: {ts['ad_activation']}",
            f"- **MD–AD Mutual Angular Axis**: {ts['md_ad_axis']}",
            f"- **Immediate PD Micro-Dial ({pulse['immediate_micro_dial']['range']})**: {ts['pd_activation']}",
            f"- **Jaimini Chara Dasha & Rashi Drishti**: {ts['jaimini_timing_strip']}",
            f"- **Live Sky Precision (Gochar Own-BAV / Kaksha / Natal Hits)**: {ts['gochar_precision']}",
            f"- **4-Domain Weather Classification**: "
            f"Career & Craft = {df['career_and_craft']['weather']} | "
            f"Money & Assets = {df['money_and_assets']['weather']} | "
            f"Love & Home = {df['love_and_home']['weather']} | "
            f"Vitality & Focus = {df['vitality_and_focus']['weather']}",
            "- **Continuous 24-Month Dated Windows**:",
        ]
        for w in tp["dated_windows"]:
            lines.append(f"  * {w['window_label']} ({w['exact_dates']}): {w['phase_title']}")
        if ts["upcoming_shifts"]:
            lines.append("- **Upcoming Handoff Lords (Drive Windows 2 & 3 From These Specific Lords)**:")
            for u in ts["upcoming_shifts"]:
                lines.append(f"  * {u}")
        lines.append(
            f"(BESPOKE SYNTHESIS MANDATE: Set 'operating_posture.recommended_stance' to '{op['recommended_stance']}', "
            f"keep the exact 4 domain weather labels and exact computed dated window bounds verbatim, and set 'season_archetype' to '{tp['season_archetype']}' "
            f"(or a sharper 3–5 word title grounded in the MD-AD axis). Do NOT use generic filler prose; synthesize 'current_season_pulse', "
            f"'shed_vs_build', 'transit_weather', 'domain_forecast', 'timeline_roadmap', and 'three_seasonal_anchors' fresh from the exact "
            f"MD/AD/PD Activation Strips, MD–AD axis, upcoming handoff lords, Chara Dasha, and Gochar Own-BAV hits above. "
            f"Translate ALL planet names, houses, and Sanskrit labels into 100% plain human language outside 'astrological_proof'.)"
        )
        return cls._strip_none_literals("\n".join(lines))

    @classmethod
    def build_full_ground_truth_matrix(cls, data: Dict[str, Any], pillar: Optional[str] = None) -> str:
        """Assembles the unified ground-truth matrix: matching Section 0 pillar blueprint FIRST + AI Dossier v2."""
        dossier_sections = cls._parse_dossier_sections(data)
        blocks: List[str] = []

        # Section 0: ONLY the matching Pillar blueprint placed FIRST so Synthesizer prompts referencing Section 0 match verbatim
        if pillar == "comprehensive":
            blocks.append(f"## 0. {cls.build_constitutional_ground_truth(data).removeprefix('### ')}")
        elif pillar == "career":
            blocks.append(f"## 0. {cls.build_vocational_ground_truth(data).removeprefix('### ')}")
        elif pillar == "relationships":
            blocks.append(f"## 0. {cls.build_relational_ground_truth(data).removeprefix('### ')}")
        elif pillar == "dasha":
            blocks.append(f"## 0. {cls.build_timing_ground_truth(data).removeprefix('### ')}")

        if dossier_sections:
            # Canonical AI Dossier v2 (Single Source of Truth) with inline backward-compatible labels (no double headings)
            sec1 = dossier_sections.get(1, "")
            if sec1:
                blocks.append(
                    sec1.replace(
                        "## 1. NATAL BASELINE & ASTRONOMICAL ANCHORS",
                        "## 1. NATAL BASELINE & ASTRONOMICAL ANCHORS — Natal Baseline & Functional Roles",
                        1,
                    )
                )
            sec2 = dossier_sections.get(2, "")
            if sec2:
                blocks.append(
                    sec2.replace(
                        "## 2. PLANETARY PLACEMENTS & VEDIC STRENGTH MATRIX",
                        "## 2. PLANETARY PLACEMENTS & VEDIC STRENGTH MATRIX — Natal Planetary Placements, Dignities & Strengths",
                        1,
                    )
                )
            if 3 in dossier_sections:
                blocks.append(dossier_sections[3])
            sec4 = dossier_sections.get(4, "")
            if sec4:
                blocks.append(
                    sec4.replace(
                        "## 4. 12 BHAVAS (HOUSES) ASHTAKAVARGA & ENERGETIC MATRIX",
                        "## 4. 12 BHAVAS (HOUSES) ASHTAKAVARGA & ENERGETIC MATRIX — 12 Bhavas (Houses) Ground-Truth",
                        1,
                    )
                )
            sec5 = cls._normalize_dasha_section_markers(dossier_sections.get(5, ""))
            if sec5:
                blocks.append(sec5)
            if 6 in dossier_sections:
                blocks.append(dossier_sections[6])
            sec7 = dossier_sections.get(7, "")
            if sec7:
                # Ensure explicit AL (A1) / UL (A12) tags without nested parentheses
                sec7 = sec7.replace("**Upapada Lagna (UL)**:", "**Upapada Lagna — UL (A12)**:")
                if "AL (A1)" not in sec7:
                    sec7 = sec7.replace("A1:", "AL (A1):")
                if "UL (A12)" not in sec7:
                    sec7 = sec7.replace("A12:", "UL (A12):")
                blocks.append(sec7)
            sec8 = dossier_sections.get(8, "")
            if sec8:
                blocks.append(
                    sec8.replace(
                        "## 8. KP 12 PLACIDUS HOUSE CUSPS, BHAVA CHALIT & PROMISE MATRIX",
                        "## 8. KP 12 PLACIDUS HOUSE CUSPS, BHAVA CHALIT & PROMISE MATRIX — KP Cuspal Sub-Lords (CSL) Table",
                        1,
                    )
                )
            if 9 in dossier_sections:
                blocks.append(dossier_sections[9])
        else:
            # Fallback if ai_dossier is not attached in a synthetic unit-test payload
            summary = data.get("summary", {})
            asc = summary.get("ascendant", {})
            moon = summary.get("moon", {})
            sun = summary.get("sun", {})
            gender = data.get("gender") or summary.get("gender") or "male"
            rel_karaka = (
                "Venus (Kalatrakaraka - Wife/Partner)"
                if gender.lower() == "male"
                else (
                    "Jupiter (Patikaraka - Husband/Partner, with Mars for attraction)"
                    if gender.lower() == "female"
                    else "Venus & Jupiter (Primary Relationship Significators)"
                )
            )
            age_val, cur_yr = cls._get_baseline_age_and_cycle(data)
            age_str = f" | **Native Age**: ~{age_val} years (Operating Cycle: {cur_yr})" if age_val is not None else ""
            blocks.append("\n".join([
                "### Natal Baseline & Functional Roles:",
                f"- **Native Gender**: {gender.capitalize()}{age_str} | **Primary Natural Relationship Karaka**: {rel_karaka}",
                f"- **Lagna (Ascendant)**: {asc.get('sign')} at {asc.get('degree')} (Lord: **{asc.get('lord')}**, Nakshatra: {asc.get('nakshatra')})",
                f"- **Moon (Chandra)**: {moon.get('sign')} at {moon.get('degree')} (Lord: **{moon.get('lord')}**, Nakshatra: {moon.get('nakshatra')})",
                f"- **Sun (Surya)**: {sun.get('sign')} at {sun.get('degree')} (Lord: **{sun.get('lord')}**)",
            ]))
            blocks.append(cls.build_houses_matrix(data))
            blocks.append(cls.build_dasha_timeline(data, count=5))
            transit_str = cls.build_transits_summary(data)
            if transit_str:
                blocks.append(transit_str)

        return cls._strip_none_literals("\n\n".join(blocks))

    @classmethod
    def slice_parashari_facts(cls, data: Dict[str, Any], pillar: Optional[str] = None) -> str:
        """Extracts Parashari (BPHS) facts directly from AI Dossier v2 (Sections 1-6 + 9). No prose blueprints."""
        dossier_sections = cls._parse_dossier_sections(data)
        if dossier_sections:
            parts: List[str] = []
            for s_num in (1, 2, 3, 4, 5, 6, 9):
                sec = dossier_sections.get(s_num, "")
                if not sec:
                    continue
                if s_num == 3:
                    ys = data.get("yogas_summary", {})
                    if ys:
                        parts.append(
                            f"**Vedic Yogas Summary**: Total: {ys.get('total_yogas')}, "
                            f"Raja: {ys.get('raja_count')}, Dhana: {ys.get('dhana_count')}"
                        )
                if s_num == 5:
                    sec = cls._normalize_dasha_section_markers(sec)
                parts.append(sec)
            return cls._strip_none_literals("\n\n".join(parts))

        # Minimal fallback if ai_dossier absent
        lines = []
        summary = data.get("summary", {})
        asc = summary.get("ascendant", {})
        moon = summary.get("moon", {})
        sun = summary.get("sun", {})
        gender = data.get("gender") or summary.get("gender") or "male"
        rel_karaka = "Venus (Kalatrakaraka - Wife/Partner)" if gender.lower() == "male" else ("Jupiter (Patikaraka - Husband/Partner, with Mars for attraction)" if gender.lower() == "female" else "Venus & Jupiter (Primary Relationship Significators)")
        age_val, cur_yr = cls._get_baseline_age_and_cycle(data)
        age_str = f" | **Native Age**: ~{age_val} years (Operating Cycle: {cur_yr})" if age_val is not None else ""
        lines.append(f"- **Native Gender**: {gender.capitalize()}{age_str} | **Relationship Karaka**: {rel_karaka}")
        lines.append(f"- **Lagna (Ascendant)**: {asc.get('sign')} at {asc.get('degree')} (Lord: {asc.get('lord')}, Nakshatra: {asc.get('nakshatra')})")
        lines.append(f"- **Moon (Chandra)**: {moon.get('sign')} at {moon.get('degree')} (Lord: {moon.get('lord')}, Nakshatra: {moon.get('nakshatra')})")
        lines.append(f"- **Sun (Surya)**: {sun.get('sign')} at {sun.get('degree')} (Lord: {sun.get('lord')})")
        lines.append(f"\n{cls.build_houses_matrix(data)}")
        ys = data.get("yogas_summary", {})
        lines.append(f"\n**Vedic Yogas Summary**: Total: {ys.get('total_yogas')}, Raja: {ys.get('raja_count')}, Dhana: {ys.get('dhana_count')}")
        lines.append(f"\n{cls.build_dasha_timeline(data, count=4)}")
        transit_summary = cls.build_transits_summary(data)
        if transit_summary:
            lines.append(f"\n{transit_summary}")
        return cls._strip_none_literals("\n".join(lines))

    @classmethod
    def slice_kp_facts(cls, data: Dict[str, Any], pillar: Optional[str] = None) -> str:
        """Extracts KP facts directly from AI Dossier v2 (Sections 1, 5, 6, 8) including real Dasha dates."""
        dossier_sections = cls._parse_dossier_sections(data)
        if dossier_sections:
            parts: List[str] = []
            for s_num in (1, 5, 6, 8):
                sec = dossier_sections.get(s_num, "")
                if not sec:
                    continue
                if s_num == 5:
                    sec = cls._normalize_dasha_section_markers(sec)
                if s_num == 8:
                    sec = sec.replace(
                        "### KP 4-Fold Planetary Significators (Levels A, B, C, D):",
                        "### KP 4-Fold Planetary Significators (Significator Levels A, B, C, D):",
                    )
                    sec = "**12 Placidus House Cusps & Cuspal Sub-Lords (CSL) — Significator Levels:**\n" + sec
                parts.append(sec)
            return cls._strip_none_literals("\n\n".join(parts))

        # Minimal fallback if ai_dossier absent
        lines = ["**12 Placidus House Cusps & Cuspal Sub-Lords (1–249):**"]
        for c in data.get("cusps_table", []):
            h_name = c.get("house") or f"House {c.get('cusp')}"
            lines.append(f"- **{h_name}**: {c.get('sign')} {c.get('degree')} | Sign Lord: {c.get('sign_lord')} | Star Lord: {c.get('star_lord')} | **Sub-Lord (CSL): {c.get('sub_lord')}**")
        lines.append("\n**Planetary KP Sub-Lord Placements & Significator Levels:**")
        for p in data.get("planets_table", []):
            lines.append(f"- **{p.get('planet')}**: Star: {p.get('star_lord')}, Sub: **{p.get('sub_lord')}** | Significator Levels: A: [{p.get('sig_a') or '-'}], B: [{p.get('sig_b') or '-'}], C: [{p.get('sig_c') or '-'}], D: [{p.get('sig_d') or '-'}]")
        lines.append(f"\n{cls.build_dasha_timeline(data, count=4)}")
        return cls._strip_none_literals("\n".join(lines))

    @classmethod
    def slice_jaimini_facts(cls, data: Dict[str, Any], pillar: Optional[str] = None) -> str:
        """Extracts Jaimini facts directly from AI Dossier v2 (Sections 1, 5, 7) with real Chara & Vimshottari dates."""
        dossier_sections = cls._parse_dossier_sections(data)
        if dossier_sections:
            parts: List[str] = []
            for s_num in (1, 5, 7):
                sec = dossier_sections.get(s_num, "")
                if not sec:
                    continue
                if s_num == 5:
                    sec = cls._normalize_dasha_section_markers(sec)
                if s_num == 7:
                    # Keep explicit compatibility tags while preserving concise v2 tables
                    sec = sec.replace(
                        "### 7 Chara Karakas (with Karakamsha D9 & D10)",
                        "### 7 Chara Karakas (with Karakamsha (D9) & D10 Dashamsha)",
                    )
                    if "AL (A1)" not in sec:
                        sec = sec.replace("A1:", "AL (A1):")
                    if "UL (A12)" not in sec:
                        sec = sec.replace("A12:", "UL (A12):")
                    if "AL (A1)" not in sec:
                        sec = sec.replace("AL:", "AL (A1):")
                    if "UL (A12)" not in sec:
                        sec = sec.replace("UL:", "UL (A12):")
                parts.append(sec)
            return cls._strip_none_literals("\n\n".join(parts))

        # Minimal fallback if ai_dossier absent
        lines = ["**7 Chara Karakas (BPHS / Jaimini Classical) — Karakamsha (D9) & D10 Dashamsha:**"]
        for k in data.get("chara_karakas_7", []):
            lines.append(f"- **{k.get('role', '')} ({k.get('code', '')})**: {k.get('planet')} ({k.get('sign')} {k.get('degree')})")
        lines.append("\n**12 Arudha Padas (AL (A1) & UL (A12)):**")
        for ap in data.get("arudha_padas", []):
            lines.append(f"- **{ap.get('pada_name') or ap.get('pada')}**: {ap.get('sign')} ({ap.get('house')})")
        cs = data.get("chara_dasha_summary", {})
        if cs:
            lines.append(f"\n**Jaimini Chara Dasha**: MD {cs.get('active_md')} ({cs.get('md_range')}) -> AD {cs.get('active_ad')} ({cs.get('ad_range')})")
        return cls._strip_none_literals("\n".join(lines))

    @classmethod
    def get_chart_fingerprint(cls, data: Dict[str, Any]) -> str:
        """Generates a stable SHA-256 fingerprint from immutable astrological factsheet."""
        dossier = data.get("ai_dossier", {}).get("markdown_dossier", "")
        if not dossier:
            dossier = cls.build_full_ground_truth_matrix(data)
        return hashlib.sha256(dossier.encode("utf-8")).hexdigest()[:20]

    @classmethod
    def clear_three_eyes_cache(cls) -> None:
        """Clears the Three Eyes in-memory cache (useful for tests and memory cleanup)."""
        _THREE_EYES_CACHE.clear()

    @classmethod
    async def run_three_eyes(
        cls,
        data: Dict[str, Any],
        pillar: str = "comprehensive",
        custom_query: str = "",
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        force_refresh: bool = False,
    ) -> Dict[str, str]:
        """Runs Eye 1, Eye 2, and Eye 3 with chart-level caching and concurrency throttling."""
        chart_fp = cls.get_chart_fingerprint(data)
        clean_query = (custom_query or "").strip()
        cache_key = f"{chart_fp}_{pillar}_{clean_query}"
        macro_key = f"{chart_fp}_comprehensive_"

        if not force_refresh:
            # Exact match hit (per-chart, per-pillar, per-query)
            if cache_key in _THREE_EYES_CACHE:
                logger.info("Three Eyes cache HIT (exact): %s", cache_key)
                return _THREE_EYES_CACHE[cache_key]

        pillar_title = PILLAR_TITLES.get(pillar, PILLAR_TITLES["comprehensive"])

        p_facts = cls.slice_parashari_facts(data, pillar=pillar)
        kp_facts = cls.slice_kp_facts(data, pillar=pillar)
        j_facts = cls.slice_jaimini_facts(data, pillar=pillar)

        p_prompt = build_parashari_prompt(pillar_title, p_facts, custom_query)
        kp_prompt = build_kp_prompt(pillar_title, kp_facts, custom_query)
        j_prompt = build_jaimini_prompt(pillar_title, j_facts, custom_query)

        # Throttled execution via semaphore + stagger to avoid burst concurrency 429
        async def _throttled_generate(sys_instruction: str, user_prompt: str, stagger_delay: float) -> str:
            if stagger_delay > 0:
                await asyncio.sleep(stagger_delay)
            async with _EYES_SEMAPHORE:
                return await gemini_service.generate_content(
                    system_instruction=sys_instruction,
                    user_prompt=user_prompt,
                    api_key=api_key,
                    model=model,
                    role="eyes",
                    temperature=0.5,
                    max_output_tokens=6144,
                )

        if pillar == "comprehensive":
            p_sys = EYE_1_PARASHARI_WWH_SYSTEM_PROMPT
            kp_sys = EYE_2_KP_WWH_SYSTEM_PROMPT
            j_sys = EYE_3_JAIMINI_WWH_SYSTEM_PROMPT
        elif pillar == "career":
            p_sys = EYE_1_PARASHARI_CAREER_SYSTEM_PROMPT
            kp_sys = EYE_2_KP_CAREER_SYSTEM_PROMPT
            j_sys = EYE_3_JAIMINI_CAREER_SYSTEM_PROMPT
        elif pillar == "relationships":
            p_sys = EYE_1_PARASHARI_RELATIONSHIPS_SYSTEM_PROMPT
            kp_sys = EYE_2_KP_RELATIONSHIPS_SYSTEM_PROMPT
            j_sys = EYE_3_JAIMINI_RELATIONSHIPS_SYSTEM_PROMPT
        elif pillar == "dasha":
            p_sys = EYE_1_PARASHARI_DASHA_SYSTEM_PROMPT
            kp_sys = EYE_2_KP_DASHA_SYSTEM_PROMPT
            j_sys = EYE_3_JAIMINI_DASHA_SYSTEM_PROMPT
        else:
            p_sys = EYE_1_PARASHARI_SYSTEM_PROMPT
            kp_sys = EYE_2_KP_SYSTEM_PROMPT
            j_sys = EYE_3_JAIMINI_SYSTEM_PROMPT

        t1 = _throttled_generate(p_sys, p_prompt, 0.0)
        t2 = _throttled_generate(kp_sys, kp_prompt, 0.4)
        t3 = _throttled_generate(j_sys, j_prompt, 0.8)

        results = await asyncio.gather(t1, t2, t3, return_exceptions=True)
        res_p = results[0] if isinstance(results[0], str) else f"*(Parashari analysis note: {results[0]})*"
        res_kp = results[1] if isinstance(results[1], str) else f"*(KP analysis note: {results[1]})*"
        res_j = results[2] if isinstance(results[2], str) else f"*(Jaimini analysis note: {results[2]})*"

        # If all three failed with exceptions, raise the primary error
        if all(isinstance(r, Exception) for r in results):
            raise results[0]

        verdicts = {
            "parashari": res_p,
            "kp": res_kp,
            "jaimini": res_j,
        }

        # Store in LRU cache
        if len(_THREE_EYES_CACHE) >= _MAX_CACHE_ENTRIES:
            _THREE_EYES_CACHE.pop(next(iter(_THREE_EYES_CACHE)))
        _THREE_EYES_CACHE[cache_key] = verdicts
        if pillar == "comprehensive" and not clean_query:
            _THREE_EYES_CACHE[macro_key] = verdicts

        return verdicts

    @classmethod
    def calculate_triangulated_confluence(
        cls,
        data: Dict[str, Any],
        pillar: str = "comprehensive",
    ) -> Dict[str, Any]:
        """Calculates deterministic mathematical confluence (0-100%) across Parashara, KP, and Jaimini."""
        # 1. Parashari Score (0-100)
        p_score = 68.0
        cusps = data.get("cusps_table", [])
        karakas = data.get("chara_karakas_7", [])
        func = data.get("functional_nature", {})
        yogas = data.get("yogas_summary", {})
        ds = data.get("dasha_summary", {})
        md_lord = ds.get("md", "")
        yks = func.get("yogakaraka_planets", [])
        marakas = func.get("maraka_planets", [])
        badhaka_lord = func.get("badhaka_lord", "")

        if md_lord in yks:
            p_score += 15.0
        elif md_lord in marakas or md_lord == badhaka_lord:
            p_score -= 10.0

        raja_cnt = yogas.get("raja_count", 0)
        dhana_cnt = yogas.get("dhana_count", 0)
        p_score += min(raja_cnt * 3.0 + dhana_cnt * 2.0, 15.0)

        live_sade = data.get("gochar", {}).get("summary", {}).get("sade_sati_phase", "")
        if live_sade and live_sade not in ("Inactive", "Inactive (Clear)", "No", "None", "") and "Not Active" not in live_sade:
            p_score -= 8.0

        if pillar == "relationships":
            # 1. Parashari Score (40%) - Evaluates 7th Lord D1 & D9, Natural Karakas, H7 SAV, Kuja Dosha & cancellations
            p_rel = 66.0
            asc_sid = next((p.get("sign_id", 1) for p in data.get("planets_table", []) if "Ascendant" in p.get("planet", "")), 1)
            s7_id = ((asc_sid - 1 + 6) % 12) + 1
            s7_lord = ZODIAC_SIGNS[s7_id]["lord"].value
            l7_planet = next((p for p in data.get("planets_table", []) if p.get("planet") == s7_lord), None)
            if l7_planet:
                if l7_planet.get("is_exalted") or "Exalted" in l7_planet.get("dignity_label", ""):
                    p_rel += 8.0
                elif l7_planet.get("is_own_sign") or "Own" in l7_planet.get("dignity_label", ""):
                    p_rel += 5.0
                elif (l7_planet.get("is_debilitated") or "Debilitated" in l7_planet.get("dignity_label", "")) and not l7_planet.get("has_neechabhanga"):
                    p_rel -= 8.0

                d9_dig = l7_planet.get("d9_dignity", "")
                if "Exalted" in d9_dig:
                    p_rel += 6.0
                elif "Own" in d9_dig:
                    p_rel += 4.0
                elif "Debilitated" in d9_dig:
                    p_rel -= 6.0

            gender = (data.get("gender") or data.get("summary", {}).get("gender") or "male").lower()
            rel_grahas = ["Venus"] if gender == "male" else (["Jupiter", "Mars"] if gender == "female" else ["Venus", "Jupiter"])
            for rg in rel_grahas:
                pl_obj = next((p for p in data.get("planets_table", []) if p.get("planet") == rg), None)
                if pl_obj:
                    if pl_obj.get("is_exalted") or "Exalted" in pl_obj.get("dignity_label", "") or "Own" in pl_obj.get("dignity_label", ""):
                        p_rel += 4.0
                    elif (pl_obj.get("is_debilitated") or "Debilitated" in pl_obj.get("dignity_label", "")) and not pl_obj.get("has_neechabhanga"):
                        p_rel -= 5.0
                    if pl_obj.get("is_pushkara_navamsha"):
                        p_rel += 4.0
                    if pl_obj.get("is_combust"):
                        p_rel -= 4.0

            sav_list = data.get("ashtakavarga", {}).get("sarvashtakavarga", [])
            sav_h7 = next((s.get("total_bindus", 28) for s in sav_list if s.get("house_from_lagna") == 7), 28)
            if sav_h7 >= 30:
                p_rel += 6.0
            elif sav_h7 < 25:
                p_rel -= 5.0

            kuja_status = yogas.get("kuja_dosha_status", "")
            if kuja_status and not any(tok in kuja_status.lower() for tok in ("absent", "cancelled", "none", "inactive")):
                p_rel -= 5.0

            if l7_planet and md_lord == s7_lord:
                p_rel += 8.0

            p_score = max(35.0, min(95.0, p_rel))

            # 2. KP Score (30%) - Evaluates Cusp 7 CSL {2, 7, 11} vs {1, 6, 10, 8}
            kp_rel = 65.0
            c7 = next((c for c in cusps if c.get("cusp") == 7 or c.get("house") == "House 07"), None)
            if c7:
                csl_name = c7.get("sub_lord", "")
                csl_p = next((p for p in data.get("planets_table", []) if p.get("planet") == csl_name), None)
                if csl_p:
                    signif_houses = set()
                    for sig_key in ("sig_a", "sig_b", "sig_c", "sig_d"):
                        raw_str = csl_p.get(sig_key, "")
                        for h_token in raw_str.split(","):
                            h_token = h_token.strip()
                            if h_token.isdigit():
                                signif_houses.add(int(h_token))

                    union_hits = len(signif_houses.intersection({2, 5, 7, 11}))
                    friction_hits = len(signif_houses.intersection({1, 6, 10, 8}))
                    if union_hits >= 2:
                        kp_rel += min(union_hits * 5.0, 15.0)
                    elif union_hits == 1:
                        kp_rel += 5.0
                    if friction_hits >= 2:
                        kp_rel -= min(friction_hits * 4.0, 10.0)
                    elif friction_hits == 1:
                        kp_rel -= 4.0

            kp_score = max(35.0, min(95.0, kp_rel))

            # 3. Jaimini Score (30%) - Evaluates DK (D1 & D9), UL, 2nd from UL, and AL-UL axis
            j_rel = 65.0
            dk_k = next((k for k in karakas if (k.get("code") or k.get("karaka")) == "DK"), None)
            if dk_k:
                dk_p = next((p for p in data.get("planets_table", []) if p.get("planet") == dk_k.get("planet")), None)
                if dk_p:
                    h = dk_p.get("natal_house", 1)
                    if h in (1, 4, 7, 10, 5, 9, 11):
                        j_rel += 10.0
                    elif h in (6, 8, 12):
                        j_rel -= 8.0
                    d9_d = dk_p.get("d9_dignity", "")
                    if "Exalted" in d9_d or "Own" in d9_d:
                        j_rel += 6.0
                    elif "Debilitated" in d9_d:
                        j_rel -= 6.0
                    if dk_p.get("is_pushkara_navamsha"):
                        j_rel += 5.0

            padas_list = data.get("arudha_padas", [])
            ul_it = next((p for p in padas_list if p.get("pada_name") in ("UL", "UL (A12)") or p.get("house_number") == 12), None)
            al_it = next((p for p in padas_list if p.get("pada_name") in ("AL", "AL (A1)") or p.get("house_number") == 1), None)
            if ul_it and al_it:
                ul_h = ul_it.get("final_house") or ul_it.get("house_from_lagna", 12)
                al_h = al_it.get("final_house") or al_it.get("house_from_lagna", 1)
                ax = ((ul_h - al_h) % 12) + 1
                if ax in (1, 4, 7, 10, 5, 9, 3, 11):
                    j_rel += 6.0
                else:
                    j_rel -= 6.0

            j_score = max(35.0, min(95.0, j_rel))
        elif pillar == "dasha":
            st_payload = data.get("ai_dossier", {}).get("structured_payload", {})
            act = st_payload.get("active_dasha_activation", {})
            ad_lord = ds.get("ad", "")
            md_act = act.get("md", {})
            ad_act = act.get("ad", {})
            gochar_sum = st_payload.get("gochar_summary") or data.get("gochar", {}).get("summary", {})
            gochar_list = st_payload.get("gochar_transits") or data.get("gochar", {}).get("transits", [])
            planets_by_name = {p.get("planet"): p for p in data.get("planets_table", [])}

            # 1. Parashari (40%)
            p_dsh = 66.0
            for l_name in (md_lord, ad_lord):
                if not l_name:
                    continue
                if l_name in yks:
                    p_dsh += 10.0 if l_name == md_lord else 6.0
                elif l_name in marakas or l_name == badhaka_lord:
                    p_dsh -= 8.0 if l_name == md_lord else 5.0
                p_row = planets_by_name.get(l_name, {})
                b_score = p_row.get("strength_score", 55.0)
                if isinstance(b_score, (int, float)):
                    if b_score >= 65.0:
                        p_dsh += 6.0 if l_name == md_lord else 4.0
                    elif b_score < 45.0:
                        p_dsh -= 6.0 if l_name == md_lord else 4.0
            sade_str = gochar_sum.get("sade_sati_phase", "")
            if sade_str and sade_str not in ("Inactive", "Inactive (Clear)", "No", "-") and "Not Active" not in sade_str:
                p_dsh -= 7.0
            jup_t = next((t for t in gochar_list if t.get("planet") == "Jupiter"), {})
            sat_t = next((t for t in gochar_list if t.get("planet") == "Saturn"), {})
            if jup_t.get("is_benefic_from_moon") or jup_t.get("bav_bindus", 4) >= 4:
                p_dsh += 5.0
            sat_bav = sat_t.get("bav_bindus", 4)
            if sat_bav >= 4:
                p_dsh += 4.0
            elif sat_bav <= 2:
                p_dsh -= 4.0
            p_score = max(35.0, min(95.0, p_dsh))

            # 2. KP (30%) — active MD & AD signified houses
            kp_dsh = 65.0
            sig_houses = set(md_act.get("kp_signified_houses") or []) | set(ad_act.get("kp_signified_houses") or [])
            if not sig_houses:
                for l_name in (md_lord, ad_lord):
                    p_row = planets_by_name.get(l_name, {})
                    for sig_key in ("sig_a", "sig_b", "sig_c", "sig_d"):
                        for tok in str(p_row.get(sig_key, "")).split(","):
                            if tok.strip().isdigit():
                                sig_houses.add(int(tok.strip()))
            kp_dsh += min(len(sig_houses & {1, 2, 7, 9, 10, 11}) * 4.5, 20.0)
            kp_dsh -= min(len(sig_houses & {6, 8, 12}) * 4.0, 14.0)
            kp_score = max(35.0, min(95.0, kp_dsh))

            # 3. Jaimini (30%) — active Chara MD & AD lord placement + Rashi Drishti key links
            j_dsh = 65.0
            cs = st_payload.get("jaimini_chara_dasha") or data.get("chara_dasha_summary", {})
            c_md_lord = cs.get("active_mahadasha_lord") or cs.get("active_md_lord", "")
            c_ad_lord = cs.get("active_antardasha_lord") or cs.get("active_ad_lord", "")
            for cl in (c_md_lord, c_ad_lord):
                if not cl:
                    continue
                p_row = planets_by_name.get(cl, {})
                h = p_row.get("natal_house", 1)
                if h in (1, 4, 7, 10, 5, 9, 11):
                    j_dsh += 8.0 if cl == c_md_lord else 5.0
                elif h in (6, 8, 12):
                    j_dsh -= 6.0 if cl == c_md_lord else 4.0
                d9_d = p_row.get("d9_dignity", "")
                if "Exalted" in d9_d or "Own" in d9_d:
                    j_dsh += 4.0
                elif "Debilitated" in d9_d:
                    j_dsh -= 4.0
            j_score = max(35.0, min(95.0, j_dsh))
        else:
            p_score = max(35.0, min(95.0, p_score))

            # 2. KP Score (0-100) — uses pre-resolved CSL Promise houses when available
            kp_score = 70.0
            target_cusp_num = 10 if pillar == "career" else 1
            kp_cusps_v2 = data.get("ai_dossier", {}).get("structured_payload", {}).get("kp", {}).get("cusps", [])
            v2_cusp = next((c for c in kp_cusps_v2 if c.get("cusp") == target_cusp_num), None)
            if v2_cusp and pillar == "career":
                prom_houses = set(v2_cusp.get("csl_star_lord_houses") or []) | set(v2_cusp.get("csl_self_houses") or [])
                pos_hits = len(prom_houses & {2, 6, 10, 11})
                neg_hits = len(prom_houses & {5, 8, 12})
                kp_score = 65.0 + min(pos_hits * 6.5, 22.0) - min(neg_hits * 4.5, 14.0)
            else:
                target_cusp = next((c for c in cusps if c.get("cusp") == target_cusp_num or c.get("house") == f"House {target_cusp_num:02d}"), None)
                if target_cusp:
                    csl = target_cusp.get("sub_lord", "")
                    csl_planet = next((p for p in data.get("planets_table", []) if p.get("planet") == csl), None)
                    if csl_planet:
                        str_pct = csl_planet.get("strength_score", 60.0)
                        if isinstance(str_pct, (int, float)):
                            kp_score = 45.0 + (str_pct * 0.45)

            kp_score = max(35.0, min(95.0, kp_score))

            # 3. Jaimini Score (0-100)
            j_score = 68.0
            target_karaka_code = "AmK" if pillar == "career" else "AK"
            k_entry = next((k for k in karakas if (k.get("code") or k.get("karaka")) == target_karaka_code), None)
            if k_entry:
                k_planet = next((p for p in data.get("planets_table", []) if p.get("planet") == k_entry.get("planet")), None)
                if k_planet:
                    h = k_planet.get("natal_house", 1)
                    if h in (1, 4, 7, 10, 5, 9, 11):
                        j_score += 12.0
                    elif h in (6, 8, 12):
                        j_score -= 10.0

            j_score = max(35.0, min(95.0, j_score))

        total_score = int(round((p_score * 0.4) + (kp_score * 0.3) + (j_score * 0.3)))
        total_score = max(40, min(98, total_score))
        level = "Triple Confluence" if total_score >= 82 else ("Double Confluence" if total_score >= 65 else "Karmic Tension")

        return {
            "score": total_score,
            "level": level,
            "components": {
                "parashari": int(round(p_score)),
                "kp": int(round(kp_score)),
                "jaimini": int(round(j_score)),
            },
        }

    @classmethod
    async def stream_synthesis(
        cls,
        data: Dict[str, Any],
        pillar: str = "comprehensive",
        custom_query: str = "",
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        force_refresh: bool = False,
    ) -> AsyncIterator[str]:
        """Orchestrates 3-Eye evaluation and streams the final synthesis over SSE."""
        pillar_title = PILLAR_TITLES.get(pillar, PILLAR_TITLES["comprehensive"])

        # 1. Emit start event
        yield f"event: status\ndata: {json.dumps({'message': 'Awakening the Three Eyes (Parashara, KP, Jaimini)...', 'stage': 'three_eyes'})}\n\n"

        # 2. Run 3 eyes in parallel (cached by chart fingerprint)
        try:
            eyes_verdicts = await cls.run_three_eyes(
                data,
                pillar=pillar,
                custom_query=custom_query,
                api_key=api_key,
                model=model,
                force_refresh=force_refresh,
            )
        except Exception as exc:
            logger.error("Three Eyes evaluation error: %s", exc)
            yield f"event: error\ndata: {json.dumps({'error': str(exc)})}\n\n"
            return

        # 3. Calculate deterministic mathematical confluence
        confluence_meta = cls.calculate_triangulated_confluence(data, pillar=pillar)

        # 4. Emit individual eye results and confluence gauge so UI lights up immediately
        yield f"event: eyes_ready\ndata: {json.dumps(eyes_verdicts)}\n\n"
        yield f"event: confluence\ndata: {json.dumps(confluence_meta)}\n\n"
        yield f"event: status\ndata: {json.dumps({'message': 'Three Eyes evaluated. Synthesizing unified reading...', 'stage': 'synthesis'})}\n\n"

        # 5. Prepare Maha-Synthesizer Prompt (AI Dossier v2 + matching single pillar blueprint)
        natal_summary = cls.build_full_ground_truth_matrix(data, pillar=pillar)
        synth_prompt = build_synthesizer_prompt(
            pillar_title=pillar_title,
            parashari_verdict=eyes_verdicts["parashari"],
            kp_verdict=eyes_verdicts["kp"],
            jaimini_verdict=eyes_verdicts["jaimini"],
            natal_summary=natal_summary,
            custom_query=custom_query,
            confluence_meta=confluence_meta,
            pillar_key=pillar,
        )

        contents = [{"role": "user", "parts": [{"text": synth_prompt}]}]
        active_system_prompt = (
            WHAT_WHY_HOW_SYSTEM_PROMPT
            if pillar == "comprehensive"
            else CRAFT_WEALTH_CALLING_SYSTEM_PROMPT
            if pillar == "career"
            else LOVE_PARTNERSHIP_SYSTEM_PROMPT
            if pillar == "relationships"
            else DASHA_TIMING_SYSTEM_PROMPT
            if pillar == "dasha"
            else MAHA_SYNTHESIZER_SYSTEM_PROMPT
        )

        # 6. Stream final synthesis tokens
        try:
            async for token in gemini_service.stream_generate_content(
                system_instruction=active_system_prompt,
                contents=contents,
                api_key=api_key,
                model=model,
                role="synthesis",
                temperature=0.6,
                max_output_tokens=12288,
            ):
                yield f"event: token\ndata: {json.dumps({'token': token})}\n\n"

            yield f"event: complete\ndata: {json.dumps({'status': 'finished'})}\n\n"
        except Exception as exc:
            logger.error("Synthesis streaming error: %s", exc)
            yield f"event: error\ndata: {json.dumps({'error': str(exc)})}\n\n"

    @classmethod
    async def stream_chat(
        cls,
        data: Dict[str, Any],
        messages: List[Dict[str, str]],
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        active_reading_summary: Optional[str] = None,
    ) -> AsyncIterator[str]:
        """Streams conversation replies with ground truth dossier anchored in system_instruction."""
        ai_dossier = data.get("ai_dossier", {})
        dossier_md = ai_dossier.get("markdown_dossier") or cls.build_full_ground_truth_matrix(data)

        sanitized_summary = None
        if active_reading_summary:
            sanitized_summary = sanitize_evidence(active_reading_summary, max_chars=4000)

        system_instruction = build_chat_system_instruction(dossier_md, active_reading_summary=sanitized_summary)

        # Sliding window of last 12 messages to keep token usage lean and avoid context bloat
        recent_messages = messages[-12:] if len(messages) > 12 else messages

        # Convert conversation messages to Gemini format, ensuring alternating roles
        contents = []
        for msg in recent_messages:
            role = "model" if msg.get("role") in ["assistant", "model"] else "user"
            content_text = sanitize_user_text(msg.get("content") or "", MAX_CHAT_MESSAGE_CHARS)
            if not content_text:
                continue
            # Ensure alternating turn requirement for Gemini API
            if contents and contents[-1]["role"] == role:
                contents[-1]["parts"][0]["text"] += f"\n\n{content_text}"
            else:
                contents.append({
                    "role": role,
                    "parts": [{"text": content_text}],
                })

        # Gemini requires first turn to be 'user'
        if not contents or contents[0]["role"] != "user":
            contents.insert(0, {"role": "user", "parts": [{"text": "Hello, please review my horoscope blueprint."}]})

        try:
            async for token in gemini_service.stream_generate_content(
                system_instruction=system_instruction,
                contents=contents,
                api_key=api_key,
                model=model,
                role="chat",
                temperature=0.6,
                max_output_tokens=4096,
            ):
                yield f"event: token\ndata: {json.dumps({'token': token})}\n\n"

            yield f"event: complete\ndata: {json.dumps({'status': 'finished'})}\n\n"
        except Exception as exc:
            logger.error("Chat streaming error: %s", exc)
            yield f"event: error\ndata: {json.dumps({'error': str(exc)})}\n\n"
