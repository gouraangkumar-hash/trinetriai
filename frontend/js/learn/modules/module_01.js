/**
 * Module 1: Astronomical & Philosophical Foundations of Jyotish (m1-c1 .. m1-c3).
 * Structured data blocks only (no massive raw HTML strings).
 * Voice: Lucid first-principles masterclass backed by classical BPHS & Surya Siddhanta rules.
 */

export const MODULE_ID = "m1";

export const LESSONS = {
  "m1-c1": {
    id: "m1-c1",
    subtitle: "Why Vedic astrology exists, how classical karma philosophy separates fixed fate from malleable effort, and why context always outranks mechanical rules.",
    sections: [
      {
        id: "m1-c1-light",
        heading: "1. The Science of Light",
        blocks: [
          {
            type: "callout",
            kind: "intuition",
            title: "First-Principles Intuition",
            body: "Planets do not shoot mystical laser beams that force you to fail an exam or marry a stranger. Think of a birth chart as a **high-resolution clock face**: a clock does not *cause* noon, yet by reading its hands you know the exact season of daylight outside.",
          },
          {
            type: "prose",
            text: "{{term:jyotish|Jyotish}} (*Jyotis* = celestial light + *-a* = pertaining to) is traditionally classified as one of the six {{term:vedanga|Vedangas}} — the auxiliary sciences that keep Vedic knowledge functional. Specifically, Jyotisha is honored as the **Chakshuh** (eyes) of the Veda: without seeing the structure of time, rituals, decisions, and human rhythms happen blind.",
          },
          {
            type: "prose",
            text: "Classical Jyotish rests on **correspondence** rather than physical coercion. The same astronomical order turning Earth, Moon, and the solar system turns biological circadian clocks, tidal cycles, and psychological patterns of readiness. Reading a chart means learning to decode the *quality of time* active at birth and unfolding across decades.",
          },
        ],
      },
      {
        id: "m1-c1-karma",
        heading: "2. Three Streams & Three Tiers of Karma",
        blocks: [
          {
            type: "prose",
            text: "Modern students often fear astrology as rigid fatalism. Classical texts expressly reject that view. {{term:karma|Karma}} simply means momentum created by prior actions, divided across **three timelines**:",
          },
          {
            type: "key_grid",
            items: [
              {
                kicker: "Reservoir",
                title: "{{term:sanchita|Sanchita Karma}}",
                body: "The accumulated archive of every unripened action and habit pattern — like grain stored in a vast warehouse.",
              },
              {
                kicker: "Birth Chart Map",
                title: "{{term:prarabdha|Prarabdha Karma}}",
                body: "The specific sack of grain allocated to ripen in **this lifetime**. Your birth chart (Kundali) diagrams Prarabdha.",
              },
              {
                kicker: "Free Will",
                title: "{{term:kriyamana|Kriyamana Karma}}",
                body: "Choices made **right now**. Conscious effort reshapes how future chapters unfold and softens malleable tensions.",
              },
            ],
          },
          {
            type: "prose",
            text: "Even inside Prarabdha (the birth chart itself), classical masters separate tendencies by how strongly they resist change — known as the {{term:dridha|Dridha / Adridha}} spectrum:",
          },
          {
            type: "table",
            caption: "Classical Rigidity Tiers of Karma in a Birth Chart",
            headers: ["Tier", "Sanskrit Root", "Everyday Metaphor", "Role of Effort & Timing"],
            rows: [
              ["**Fixed**", "*Dridha*", "A stone wall or birth circumstance", "Very hard to alter; best met with preparedness, timing, and acceptance."],
              ["**Semi-Fixed**", "*Dridha-Adridha*", "A river bend or strong habit", "Responds steadily to sustained discipline, skill-building, and right timing."],
              ["**Fluid / Malleable**", "*Adridha*", "Loose sand or light inclination", "Shifts readily through conscious choice, environment, and daily habits."],
            ],
          },
          {
            type: "callout",
            kind: "master",
            title: "How Masters Read It",
            body: "A single planet rarely creates Dridha (fixed) karma. Masters look for **convergence** — when the same theme repeats across D1 Rashi, D9 Navamsha, Chandra Lagna, and an active Dasha period. Single isolated factors almost always indicate malleable inclinations rather than destiny.",
          },
        ],
      },
      {
        id: "m1-c1-dkp",
        heading: "3. Desha–Kala–Patra: The Golden Ethics Rule",
        blocks: [
          {
            type: "prose",
            text: "Before memorizing a single planet or sign, internalize {{term:desha-kala-patra|Desha–Kala–Patra}} — **Place, Time/Era, and Person**. A 2,000-year-old verse praising 'command over chariots and elephants' describes mobility, engineering leadership, or logistics today — not literally buying a horse.",
          },
          {
            type: "callout",
            kind: "trap",
            title: "Common Beginner Trap",
            body: "Copying literal medieval textbook warnings ('loss of kingdom', 'exile to foreign lands') directly onto modern lives creates unnecessary fear. In a global economy, a 12th-house foreign placement often signifies remote tech careers, international graduate degrees, or peaceful travel.",
          },
        ],
      },
    ],
    drills: [
      {
        id: "m1-c1-d1",
        prompt: "Which stream of karma is specifically mapped by a person's birth chart (Kundali)?",
        options: [
          { id: "a", label: "Sanchita Karma — the entire unripened archive of all lifetimes" },
          { id: "b", label: "Prarabdha Karma — the portion selected to ripen in this lifetime" },
          { id: "c", label: "Kriyamana Karma — only future decisions not yet made" },
        ],
        correctOptionId: "b",
        explanation: "Prarabdha is the active portion of accumulated karma (Sanchita) unfolding in the current life, while Kriyamana represents present free-will choices.",
      },
      {
        id: "m1-c1-d2",
        prompt: "Why do classical teachers insist on reading every chart through Desha–Kala–Patra?",
        options: [
          { id: "a", label: "To ignore planetary dignities whenever convenient" },
          { id: "b", label: "To translate timeless planetary archetypes accurately into the native's geography, historical era, and life context" },
          { id: "c", label: "Because sidereal longitudes change based on local laws" },
        ],
        correctOptionId: "b",
        explanation: "Archetypes stay constant, but their concrete expression depends on place (Desha), era (Kala), and individual readiness (Patra).",
      },
      {
        id: "m1-c1-d3",
        prompt: "When a chart shows one isolated difficult combination with no repetition in D9 or Chandra Lagna, how should you classify it?",
        options: [
          { id: "a", label: "Likely Adridha or semi-malleable rather than fixed Dridha fate" },
          { id: "b", label: "Guaranteed irreversible disaster" },
          { id: "c", label: "Ignore the entire birth chart" },
        ],
        correctOptionId: "a",
        explanation: "Strong Dridha patterns require repeated confirmation across independent layers of the chart; isolated factors stay far more adaptable.",
      },
    ],
  },

  "m1-c2": {
    id: "m1-c2",
    subtitle: "How Earth's slow axial wobble separates seasonal Western signs from fixed star-anchored Vedic constellations — with an interactive Precession Ring.",
    sections: [
      {
        id: "m1-c2-ecliptic",
        heading: "1. The 360° Ecliptic Belt",
        blocks: [
          {
            type: "callout",
            kind: "intuition",
            title: "First-Principles Intuition",
            body: "Stand on Earth and trace the Sun's apparent path against the background stars over one full year. That glowing circular highway — tilted ~23.4° relative to Earth's equator — is the **Ecliptic**. Planets orbit close to this belt like runners sharing lanes on a stadium track.",
          },
          {
            type: "prose",
            text: "Sanskrit astronomy calls this 360° circle {{term:kranti-vritta|Kranti Vritta}}. Dividing 360° equally by 12 gives twelve **30°** zodiac signs ({{term:rashi|Rashis}}). Dividing 360° equally by 27 gives twenty-seven **13°20′** lunar mansions ({{term:nakshatra|Nakshatras}}).",
          },
        ],
      },
      {
        id: "m1-c2-precession",
        heading: "2. Precession: Why Tropical & Sidereal Diverge",
        blocks: [
          {
            type: "prose",
            text: "Earth does not spin upright like a frozen statue; like a slowing spinning top, its axis wobbles slowly backward at roughly **50.29 arcseconds per year** (completing one full 360° cycle every ~**25,772 years**). Because of this axial precession, the March Vernal Equinox point drifts westward by about **1° every 71.6 years** against the fixed stars.",
          },
          {
            type: "table",
            caption: "Comparing Sayana (Tropical) vs. Nirayana (Sidereal) Zodiacs",
            headers: ["Dimension", "{{term:sayana|Sayana}} (Tropical)", "{{term:nirayana|Nirayana}} (Sidereal — Jyotish)"],
            rows: [
              ["**Anchor Point**", "Seasonal Vernal Equinox (0° Aries = first day of Spring in Northern Hemisphere)", "Fixed background stars / constellations (0° Mesha anchored opposite Spica)"],
              ["**Drifts Against Stars?**", "Yes — ~1° every 71.6 years backward", "No — stays locked to visible Nakshatras"],
              ["**Formula Relationship**", "`Tropical = Sidereal + Ayanamsha`", "`Sidereal = Tropical − Ayanamsha`"],
              ["**Primary Usage**", "Western astrology & solar calendars", "Vedic astrology (Parashara, Jaimini, KP)"],
            ],
          },
          {
            type: "prose",
            text: "The exact angular gap between the two zodiacs in any given year is called the {{term:ayanamsha|Ayanamsha}} (*Ayana* = drift, *Amsha* = degree). TrinetriAI defaults to **{{term:chitrapaksha|Chitrapaksha (Lahiri)}}**, which fixes the bright star *Chitra* (Spica) precisely at **180°** (0° Libra / Tula), placing 0° Mesha directly opposite it.",
          },
          {
            type: "callout",
            kind: "variant",
            title: "Classical Variants — Major Ayanamshas",
            body: "TrinetriAI defaults to **Lahiri (Chitrapaksha)** (zero-year ~285 CE, ~24.2° in 2026) and also supports **Krishnamurti (KP)** (zero-year ~291 CE, ~5–6 arcminutes smaller, essential for KP Sub-Lord cusps), **Raman** (zero-year ~397 CE, ~1.4° smaller), and **Yukteshwar**. Always confirm which Ayanamsha matches the technique you are practicing.",
          },
        ],
      },
      {
        id: "m1-c2-lab",
        heading: "3. Hands-On Lab: Watch the Precession Split Live",
        blocks: [
          {
            type: "prose",
            text: "Slide the Epoch Year from **285 CE** (when both zodiacs aligned near 0°) forward to **2026 CE** and beyond. Notice how a planet sitting at **10° Tropical Taurus** physically occupies **Sidereal Aries (Mesha)** once you subtract ~24° of Ayanamsha — which explains why roughly 80% of people have a different Vedic Sun sign than their newspaper Western Sun sign.",
          },
          {
            type: "lab",
            labId: "precession_ring",
          },
        ],
      },
    ],
    drills: [
      {
        id: "m1-c2-d1",
        prompt: "If a planet is at 12° Tropical Taurus and the active Lahiri Ayanamsha is 24°, where is it in the Sidereal (Vedic) zodiac?",
        options: [
          { id: "a", label: "6° Gemini (Mithuna)" },
          { id: "b", label: "18° Aries (Mesha)" },
          { id: "c", label: "12° Taurus (Vrishabha)" },
        ],
        correctOptionId: "b",
        explanation: "Sidereal = Tropical − Ayanamsha. 12° Taurus is 42° from 0° Aries; subtracting 24° leaves 18° — solidly inside Aries (Mesha).",
      },
      {
        id: "m1-c2-d2",
        prompt: "Which astronomical reference star anchors the Lahiri / Chitrapaksha Ayanamsha at exactly 180° (0° Libra)?",
        options: [
          { id: "a", label: "Polaris (Dhruva)" },
          { id: "b", label: "Chitra (Spica)" },
          { id: "c", label: "Sirius (Lubdhaka)" },
        ],
        correctOptionId: "b",
        explanation: "Chitrapaksha literally means 'Chitra-sided': it places Spica at 0° Tula (180°), fixing 0° Mesha directly opposite it.",
      },
      {
        id: "m1-c2-d3",
        prompt: "Approximately how many years does it take for the Ayanamsha to grow by 1°?",
        options: [
          { id: "a", label: "~12 years" },
          { id: "b", label: "~71.6 years" },
          { id: "c", label: "~365 years" },
        ],
        correctOptionId: "b",
        explanation: "At ~50.29″ per year, precession advances 3,600″ (1°) roughly every 71.6 years.",
      },
    ],
  },

  "m1-c3": {
    id: "m1-c3",
    subtitle: "How Earth's daily spin turns an infinite sky into a personal birth chart via Lagna & Meridian — plus the 5 elemental limbs of Janma Panchanga.",
    sections: [
      {
        id: "m1-c3-lagna",
        heading: "1. Slicing the Sky for One Breath: Lagna & MC",
        blocks: [
          {
            type: "prose",
            text: "Every hour, planets move slowly across the stars — yet Earth rotates a full **360° every 24 hours**, sweeping a new zodiac sign across the eastern horizon roughly every **2 hours**. The exact sign and degree rising due east at your birth moment and GPS coordinates is the {{term:lagna|Lagna (Ascendant)}}.",
          },
          {
            type: "prose",
            text: "Why does birth time matter so much? Because Lagna anchors **House 1** (your body, temperament, and lens on the world) and dictates which signs fall into Houses 2 through 12. Overhead along your local meridian sits {{term:madhya-lagna|Madhya Lagna (MC / Midheaven)}} — the highest ecliptic point indicating public visibility and peak orientation.",
          },
          {
            type: "chart_demo",
            caption: "A clean blank framework anchored to Mesha (Aries) Lagna. Toggle 'North Diamond / South Grid' and 'Sanskrit / English' in the top header to see how House 1 stays anchored.",
            config: {
              ascSignId: 1,
              placements: [],
              highlightHouses: [1],
              centerTitle: "Mesha Lagna",
              centerSubtitle: "House 1 Anchor",
              ariaLabel: "Example chart anchored to Mesha Aries Ascendant",
            },
          },
        ],
      },
      {
        id: "m1-c3-panchanga",
        heading: "2. Janma Panchanga: The Five Limbs of Birth Time",
        blocks: [
          {
            type: "callout",
            kind: "intuition",
            title: "First-Principles Intuition",
            body: "Before astrologers even interpret houses or yogas, they inspect the birth moment's {{term:panchanga|Panchanga}} — five elemental dials capturing the baseline *texture* of the day you arrived.",
          },
          {
            type: "table",
            caption: "The Five Limbs of Janma Panchanga & Their Exact Formulas",
            headers: ["Limb", "Element", "Mathematical Formula", "Constitutional Signature"],
            rows: [
              ["**{{term:tithi|Tithi}}** (Lunar Day)", "Jala (Water)", "`(Moon − Sun) ÷ 12°` → 1..30", "Emotional rhythm, social bonding, relationship give-and-take, nourishment."],
              ["**{{term:vara|Vara}}** (Weekday)", "Agni (Fire)", "Sunrise-to-sunrise planetary ruler", "Core vitality, physical stamina, drive, and signature energy tone."],
              ["**{{term:nakshatra|Nakshatra}}** (Star)", "Vayu (Air)", "`Moon ÷ 13°20′` → 1..27", "Mental wiring, instinctive motivation, Prana, and starting Vimshottari Dasha."],
              ["**{{term:nitya-yoga|Nitya Yoga}}** (Union)", "Akasha (Ether)", "`(Moon + Sun) ÷ 13°20′` → 1..27", "How inner mind (Moon) and soul purpose (Sun) synthesize or hold tension."],
              ["**{{term:karana|Karana}}** (Half-Tithi)", "Prithvi (Earth)", "`(Moon − Sun) ÷ 6°` (60/month: 7 *Chara*×8 + 4 *Sthira* = 11 types)", "Tangible work style, follow-through, and everyday task execution."],
            ],
          },
          {
            type: "callout",
            kind: "shloka",
            title: "Classical Citation — Surya Siddhanta Ch. 1, Verse 36",
            quote: "udayād udayam bhānoḥ sāvanam",
            body: "In classical Vedic timekeeping (*Surya Siddhanta* 1.36), the civil solar day (*Savana* / **Vara**) runs from **local sunrise to local sunrise**, not midnight. Someone born at 2:00 AM on a Tuesday before sunrise still carries Monday's (*Chandra's*) Vara energy!",
          },
          {
            type: "cta_bridge",
            title: "Curious What Real Sidereal Positions Look Like?",
            text: "Open TrinetriAI Vedic Studio to compute any birth chart locally via Swiss Ephemeris with full Panchanga angles, D1/D9/D10 charts, and Dashas.",
            href: "/",
            ctaLabel: "Open Vedic Studio",
          },
        ],
      },
    ],
    drills: [
      {
        id: "m1-c3-d1",
        prompt: "Roughly how long does it take for the zodiac sign rising at the Lagna (eastern horizon) to change to the next sign?",
        options: [
          { id: "a", label: "About 2 hours (varies by latitude and sign obliquity)" },
          { id: "b", label: "About 2.5 days" },
          { id: "c", label: "About 30 days" },
        ],
        correctOptionId: "a",
        explanation: "360° ÷ 24 hours = 15° per hour, so one 30° sign rises roughly every 2 hours (shorter or longer depending on latitude and sign rising speed).",
      },
      {
        id: "m1-c3-d2",
        prompt: "Which Panchanga limb measures the 12° angular separation from Sun to Moon and governs the Water element (relationships)?",
        options: [
          { id: "a", label: "Karana" },
          { id: "b", label: "Tithi" },
          { id: "c", label: "Vara" },
        ],
        correctOptionId: "b",
        explanation: "Each Tithi equals 12° of (Moon − Sun) elongation. Half a Tithi (6°) is a Karana (Earth/action).",
      },
      {
        id: "m1-c3-d3",
        prompt: "A child is born at 3:15 AM on Friday morning before local sunrise (6:05 AM). What is their classical Vedic Vara?",
        options: [
          { id: "a", label: "Thursday (Guru Vara)" },
          { id: "b", label: "Friday (Shukra Vara)" },
          { id: "c", label: "Saturday (Shani Vara)" },
        ],
        correctOptionId: "a",
        explanation: "Because a Vedic day runs from sunrise to sunrise, births before Friday sunrise belong to Thursday (ruled by Jupiter/Guru).",
      },
    ],
  },
};
