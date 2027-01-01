/**
 * Module 3: The 12 Rashis (Zodiac Signs) — Environments of the Sky (m3-c1 .. m3-c4).
 * Strictly aligned to BPHS Ch. 4, Brihat Jataka Ch. 1, Phaladeepika Ch. 1,
 * and TrinetriAI's `core/constants.py` + `engines/dignity.py`.
 */

export const MODULE_ID = "m3";

export const LESSONS = {
  "m3-c1": {
    id: "m3-c1",
    subtitle: "Think of the 9 Grahas as actors and the 12 Rashis as the theaters and lighting rigs they perform inside. Master every classical classification axis first.",
    sections: [
      {
        id: "m3-c1-intro",
        heading: "1. What a Rashi Actually Does",
        blocks: [
          {
            type: "callout",
            kind: "intuition",
            title: "First-Principles Intuition",
            body: "A {{term:graha|Graha}} tells you **what** acts (e.g., Mars = drive, protection, cutting force). A {{term:rashi|Rashi}} tells you **how and in what climate** it acts — like the same warrior placed in a mountain forge (Aries), an irrigated meadow (Taurus), a library (Gemini), or a tidal reef (Cancer).",
          },
          {
            type: "prose",
            text: "Dividing the 360° sidereal ecliptic ({{term:kranti-vritta|Kranti Vritta}}) into 12 equal **30° arcs** produces the 12 Rashis, starting at `0°` **Mesha** (Aries) and culminating at `360°` **Meena** (Pisces). Every single sign sits at the intersection of four repeating structural axes plus rising mode, diurnal strength, and anatomy.",
          },
        ],
      },
      {
        id: "m3-c1-axes",
        heading: "2. The Four Primary Axes (Element, Modality, Polarity, Dhatu)",
        blocks: [
          {
            type: "key_grid",
            items: [
              {
                kicker: "4 Elements (Tattvas)",
                title: "Fire • Earth • Air • Water",
                body: "**Agni / Fire** (1,5,9): drive, vision, inspiration. **Prithvi / Earth** (2,6,10): utility, structure, tangible output. **Vayu / Air** (3,7,11): ideas, trade, social systems. **Jala / Water** (4,8,12): emotion, intuition, memory, dissolution.",
              },
              {
                kicker: "3 Modalities",
                title: "{{term:chara|Chara}} • {{term:sthira|Sthira}} • {{term:dwiswabhava|Dwiswabhava}}",
                body: "**Chara (Movable)** (1,4,7,10): starts chapters fast. **Sthira (Fixed)** (2,5,8,11): consolidates and endures. **Dwiswabhava (Dual)** (3,6,9,12): adapts, teaches, and bridges transitions.",
              },
              {
                kicker: "Alternating Polarity",
                title: "{{term:oja-yugma|Oja / Yugma}}",
                body: "**Odd / Oja** (1,3,5,7,9,11): solar, projective, outward-expressing. **Even / Yugma** (2,4,6,8,10,12): lunar, receptive, consolidating inward.",
              },
              {
                kicker: "Material Realm",
                title: "{{term:dhatu-moola-jeeva|Dhatu / Moola / Jeeva}}",
                body: "Movable = **Dhatu** (mineral/matter/resources). Fixed = **Moola** (roots/plants/property). Dual = **Jeeva** (living beings/intellect/people-work).",
              },
            ],
          },
          {
            type: "engine_table",
            tableKind: "rashis_overview",
          },
        ],
      },
      {
        id: "m3-c1-rising",
        heading: "3. Rising Mode, Day/Night Strength & Kala Purusha",
        blocks: [
          {
            type: "prose",
            text: "Classical texts (*BPHS Ch. 4*, *Brihat Jataka Ch. 1*) distinguish signs by **how they cross the eastern horizon** and when they gain peak strength:",
          },
          {
            type: "table",
            caption: "Classical Rising Modes & Diurnal Strength (BPHS Ch. 4 / Phaladeepika Ch. 1)",
            headers: ["Classification", "Exact Signs", "Classical Behavior"],
            rows: [
              ["**{{term:shirshodaya|Shirshodaya}}** (Head-Rising)", "3, 5, 6, 7, 8, 11 (Gemini, Leo, Virgo, Libra, Scorpio, Aquarius)", "Rise head-first; classically brisk, decisive, and visible in results."],
              ["**{{term:prishtodaya|Prishtodaya}}** (Back-Rising)", "1, 2, 4, 9, 10 (Aries, Taurus, Cancer, Sagittarius, Capricorn)", "Rise hind-first; classically steadier, reflective, and slower to unfold."],
              ["**{{term:ubhayodaya|Ubhayodaya}}** (Both-Rising)", "12 (Pisces only)", "Two fish facing opposite ways rise together — bridging worldly and spiritual realms."],
              ["**Night-Strong** (*Ratri Bala*)", "1, 2, 3, 4, 9, 10", "Peak potency during nocturnal hours (note: 3 Gemini is Shirshodaya yet Night-strong!)."],
              ["**Day-Strong** (*Dina Bala*)", "5, 6, 7, 8, 11, 12", "Peak potency during daylight hours (note: 12 Pisces is Ubhayodaya and Day-strong)."],
            ],
          },
          {
            type: "prose",
            text: "Finally, every sign maps one zone of the cosmic human body — {{term:kala-purusha|Kala Purusha}}: **Mesha** (head) → **Vrishabha** (face/throat) → **Mithuna** (shoulders/arms) → **Karka** (chest) → **Simha** (upper abdomen/spine) → **Kanya** (intestines/waist) → **Tula** (lower abdomen/kidneys) → **Vrishchika** (pelvic/reproductive) → **Dhanu** (thighs) → **Makara** (knees/joints) → **Kumbha** (calves/ankles) → **Meena** (feet).",
          },
          {
            type: "callout",
            kind: "master",
            title: "Why Notice Sign Varna?",
            body: "TrinetriAI exports **Sign Varna** directly from `ashtakoot.py`: Water = **Brahmin** (wisdom/reflection), Fire = **Kshatriya** (protection/leadership), Earth = **Vaishya** (trade/cultivation), Air = **Shudra** (service/execution). It is never social hierarchy — it describes elemental temperament.",
          },
        ],
      },
    ],
    drills: [
      {
        id: "m3-c1-d1",
        prompt: "Which zodiac sign is the ONLY Ubhayodaya (both-rising) sign in classical Jyotish?",
        options: [
          { id: "a", label: "Gemini (Mithuna)" },
          { id: "b", label: "Pisces (Meena)" },
          { id: "c", label: "Sagittarius (Dhanu)" },
        ],
        correctOptionId: "b",
        explanation: "Pisces (Meena) is depicted as two fish swimming head-to-tail, so both ends rise simultaneously on the eastern horizon.",
      },
      {
        id: "m3-c1-d2",
        prompt: "Which element-and-modality pair defines Karka (Cancer)?",
        options: [
          { id: "a", label: "Water + Movable (Chara)" },
          { id: "b", label: "Water + Fixed (Sthira)" },
          { id: "c", label: "Earth + Movable (Chara)" },
        ],
        correctOptionId: "a",
        explanation: "Cancer (Sign 4) is Water (emotional/receptive) + Movable/Chara (initiating), symbolized by the active, tide-moving crab.",
      },
      {
        id: "m3-c1-d3",
        prompt: "In the Kala Purusha anatomical map, which body zone corresponds to Makara (Capricorn, Sign 10)?",
        options: [
          { id: "a", label: "Thighs and hips" },
          { id: "b", label: "Knees and skeletal joints" },
          { id: "c", label: "Feet and ankles" },
        ],
        correctOptionId: "b",
        explanation: "Sagittarius = thighs, Capricorn = knees/joints (Saturn's structural hinge!), Aquarius = calves/ankles, Pisces = feet.",
      },
    ],
  },

  "m3-c2": {
    id: "m3-c2",
    subtitle: "The first quadrant of the zodiac (`0°–120°`): ignition (Mesha), preservation (Vrishabha), translation (Mithuna), and emotional sanctuary (Karka).",
    sections: [
      {
        id: "m3-c2-mesha",
        heading: "1. Mesha (Aries) — 0°–30° | Lord: Mars | Fire • Movable",
        blocks: [
          {
            type: "prose",
            text: "Mesha opens the zodiac with raw **beginnings**. Governed by **Mars (Mangala)**, Odd/{{term:chara|Chara}}/Fire/{{term:prishtodaya|Prishtodaya}}/Dhatu, it is symbolized by the **Ram** — head-down forward courage over rough terrain. In the {{term:kala-purusha|Kala Purusha}} it rules the head and cranial spark.",
          },
          {
            type: "list",
            items: [
              "**Core Gift:** Pioneering initiative, direct honesty, speed in crisis, entrepreneurship, surgical/athletic drive.",
              "**Shadow Trap:** Impatience, starting ten projects without finishing, reacting before gathering facts.",
              "**Planetary Climate:** **Sun exalts** (`10°` — leadership unleashed); **Mars Moolatrikona** (`0°–12°`); **Saturn debilitates** (`20°` — slow structure collides with sprint energy).",
            ],
          },
        ],
      },
      {
        id: "m3-c2-vrishabha",
        heading: "2. Vrishabha (Taurus) — 30°–60° | Lord: Venus | Earth • Fixed",
        blocks: [
          {
            type: "prose",
            text: "Once Aries ignites the spark, Vrishabha turns it into **lasting substance**. Ruled by **Venus (Shukra)**, Even/{{term:sthira|Sthira}}/Earth/Prishtodaya/Moola, its symbol is the **Bull** — calm, fertile, stubbornly loyal, and deeply connected to the face, throat, voice, and sensory beauty.",
          },
          {
            type: "list",
            items: [
              "**Core Gift:** Financial steadiness, craftsmanship, music/vocal tone, culinary & aesthetic discernment, reliable endurance.",
              "**Shadow Trap:** Over-attachment to comfort, resistance to necessary change, possessiveness.",
              "**Planetary Climate:** **Moon exalts** (`0°–3°`) & **Moolatrikona** (`3°–30°`) — the emotional mind finds deep sanctuary in steady Earth! **Rahu exalts** (`15°` midpoint convention) in TrinetriAI's engine.",
            ],
          },
        ],
      },
      {
        id: "m3-c2-mithuna",
        heading: "3. Mithuna (Gemini) — 60°–90° | Lord: Mercury | Air • Dual",
        blocks: [
          {
            type: "prose",
            text: "Having built a home base, consciousness reaches out to **name, compare, and trade ideas**. Ruled by **Mercury (Budha)**, Odd/{{term:dwiswabhava|Dwiswabhava}}/Air/{{term:shirshodaya|Shirshodaya}}/Jeeva, its symbol is a **youthful couple** (a man with a mace and a woman with a lute) — blending logic with artistry, ruled in the body by shoulders, arms, hands, and lungs.",
          },
          {
            type: "list",
            items: [
              "**Core Gift:** Rapid synthesis, writing, commerce, software/communications, wit, bilingual or cross-disciplinary fluency.",
              "**Shadow Trap:** Scattered curiosity, cleverness without emotional depth, chronic nervous restlessness.",
              "**Planetary Climate:** **Mercury Own Sign** (`0°–30°`). Jupiter and Saturn find communicative leverage here, though Mercury's Airy speed can challenge heavy Water emotions.",
            ],
          },
        ],
      },
      {
        id: "m3-c2-karka",
        heading: "4. Karka (Cancer) — 90°–120° | Lord: Moon | Water • Movable",
        blocks: [
          {
            type: "prose",
            text: "Karka closes the personal foundation quadrant with **belonging and emotional intelligence**. Ruled by **Moon (Chandra)**, Even/Chara/Water/Prishtodaya/Dhatu, its symbol is the **Crab** — soft interior guarded by a protective shell, walking sideways around threats rather than charging head-on. Governs chest, heart, breasts, and nurturing memory.",
          },
          {
            type: "list",
            items: [
              "**Core Gift:** Deep empathy, protective caretaking, hospitality, historical memory, real-estate intuition, psychological perception.",
              "**Shadow Trap:** Mood tides overriding objectivity, clinging defensively to past hurts, retreating inside the shell.",
              "**Planetary Climate:** **Jupiter exalts** (`5°` — wisdom nourished by compassion!); **Mars debilitates** (`28°` — raw fighting energy softens in protective Water).",
            ],
          },
        ],
      },
    ],
    drills: [
      {
        id: "m3-c2-d1",
        prompt: "Which sign hosts BOTH Moon's Exaltation (0°–3°) AND Moon's Moolatrikona (3°–30°)?",
        options: [
          { id: "a", label: "Cancer (Karka)" },
          { id: "b", label: "Taurus (Vrishabha)" },
          { id: "c", label: "Pisces (Meena)" },
        ],
        correctOptionId: "b",
        explanation: "Taurus stabilizes the fluctuating Moon with steady Earth: 0°–3° is Exalted, 3°–30° is Moolatrikona, while Cancer is Own Sign.",
      },
      {
        id: "m3-c2-d2",
        prompt: "Why does Jupiter reach its exaltation peak inside Cancer (Karka, 5°) rather than a Fire sign?",
        options: [
          { id: "a", label: "Because Jupiter is ruled by Saturn" },
          { id: "b", label: "Wisdom (Guru) reaches highest potency when anchored in empathy, nourishment, and emotional safety (Water/Moon)" },
          { id: "c", label: "Cancer is an Air sign" },
        ],
        correctOptionId: "b",
        explanation: "Jupiter in Aries/Sagittarius is bright principle; in Cancer (Moon's home), intellect fuses with universal care and generosity.",
      },
      {
        id: "m3-c2-d3",
        prompt: "Which sign in the first quadrant is Shirshodaya (head-rising) yet classically Night-strong?",
        options: [
          { id: "a", label: "Gemini (Mithuna)" },
          { id: "b", label: "Aries (Mesha)" },
          { id: "c", label: "Taurus (Vrishabha)" },
        ],
        correctOptionId: "a",
        explanation: "Gemini (Sign 3) is Shirshodaya (head-rising) and shares Night-strong (Ratri Bala) status with Signs 1, 2, 4, 9, and 10.",
      },
    ],
  },

  "m3-c3": {
    id: "m3-c3",
    subtitle: "The relational and analytical middle quadrant (`120°–240°`): sovereign expression (Simha), precision service (Kanya), fair equilibrium (Tula), and deep alchemy (Vrishchika).",
    sections: [
      {
        id: "m3-c3-simha",
        heading: "1. Simha (Leo) — 120°–150° | Lord: Sun | Fire • Fixed",
        blocks: [
          {
            type: "prose",
            text: "Simha moves Fire from Aries's sprint into **sustained royal radiance**. Ruled by **Sun (Surya)**, Odd/Sthira/Fire/{{term:shirshodaya|Shirshodaya}}/Moola, symbolized by the **Lion** holding its mountain ridge. Governs the upper abdomen, heart center, and spine.",
          },
          {
            type: "list",
            items: [
              "**Core Gift:** Dignified leadership, loyalty, mentorship, creative authority, courage to stand visibly for principle.",
              "**Shadow Trap:** Rigid pride, craving flattery, refusing to delegate or admit blind spots.",
              "**Planetary Climate:** **Sun Moolatrikona** (`0°–20°`) and **Own Sign** (`20°–30°`). Mars and Jupiter thrive warmly here; Saturn faces friction balancing humility with the throne.",
            ],
          },
        ],
      },
      {
        id: "m3-c3-kanya",
        heading: "2. Kanya (Virgo) — 150°–180° | Lord: Mercury | Earth • Dual",
        blocks: [
          {
            type: "prose",
            text: "After Leo declares the vision, Kanya **audits every single detail** to make it work in real life. Ruled by **Mercury (Budha)**, Even/Dwiswabhava/Earth/Shirshodaya/Jeeva, symbolized by a **maiden in a boat holding grain and fire** — pure discernment, healing, accounting, and harvest. Governs intestines, digestion, and lower waist.",
          },
          {
            type: "list",
            items: [
              "**Core Gift:** Precision diagnostics, medicine, law/compliance, data engineering, editing, practical craft, humble service.",
              "**Shadow Trap:** Hyper-criticism, perfectionist paralysis, anxiety over minor flaws.",
              "**Planetary Climate:** Mercury's **unique triple dignity**: `0°–15°` **Exalted**, `15°–20°` **Moolatrikona**, `20°–30°` **Own Sign**. **Venus debilitates** (`27°`) because clinical nitpicking undermines surrender and romance.",
            ],
          },
        ],
      },
      {
        id: "m3-c3-tula",
        heading: "3. Tula (Libra) — 180°–210° | Lord: Venus | Air • Movable",
        blocks: [
          {
            type: "prose",
            text: "Tula marks the exact **halfway pivot** of the zodiac (`180°`), shifting attention from the self (*Mesha*) toward the **Other** — contracts, fairness, trade, and partnership. Ruled by **Venus (Shukra)**, Odd/Chara/Air/Shirshodaya/Dhatu, symbolized by a **merchant holding scales**. Governs kidneys and lower abdomen.",
          },
          {
            type: "list",
            items: [
              "**Core Gift:** Diplomacy, negotiation, justice, architectural/visual symmetry, coalition building, commercial balance.",
              "**Shadow Trap:** Indecision to avoid conflict, people-pleasing, outsourcing personal convictions.",
              "**Planetary Climate:** **Saturn exalts** (`20°` — objective law meets patient fairness!); **Venus Moolatrikona** (`0°–15°`) / **Own** (`15°–30°`); **Sun debilitates** (`10°` — the solo king must negotiate as an equal).",
            ],
          },
        ],
      },
      {
        id: "m3-c3-vrishchika",
        heading: "4. Vrishchika (Scorpio) — 210°–240° | Lord: Mars (+ Ketu in Jaimini) | Water • Fixed",
        blocks: [
          {
            type: "prose",
            text: "Vrishchika is the zodiac's **deepest pressure chamber**. Ruled primarily by **Mars (Mangala)**, Even/Sthira/Water/Shirshodaya/Moola, symbolized by the **Scorpion** living beneath rocks. Where Cancer feels surface tides, Scorpio dives into hidden psychology, crisis transformation, research, and secret resilience. Governs pelvic and reproductive organs.",
          },
          {
            type: "list",
            items: [
              "**Core Gift:** Unflinching research, crisis leadership, surgery/psychology, emotional loyalty, occult depth, rebirth after setbacks.",
              "**Shadow Trap:** Secrecy, suspicion, holding grudges, intense all-or-nothing control battles.",
              "**Planetary Climate:** **Moon debilitates** (`3°` — turbulent, deeply private emotional waters!). **Ketu exalts** (`15°` midpoint convention) and **Rahu debilitates** in TrinetriAI's `DignityEngine`.",
            ],
          },
          {
            type: "callout",
            kind: "variant",
            title: "Classical Variants — Scorpio's Dual Lordship",
            body: "In Parashari functional lordship, **Mars alone** rules Scorpio (and Saturn alone rules Aquarius). In **Jaimini dual-lord calculations** (Chara Dasha & Arudha Padas), **Mars and Ketu co-rule Scorpio** (`engines/jaimini.py` resolves the stronger lord automatically!).",
          },
        ],
      },
    ],
    drills: [
      {
        id: "m3-c3-d1",
        prompt: "Why is Saturn classically exalted in Libra (Tula, 20°), ruled by Venus?",
        options: [
          { id: "a", label: "Airy Libra tempers Saturn's austerity with impartiality, law, and fair balance across people" },
          { id: "b", label: "Because Saturn and Venus are natural enemies" },
          { id: "c", label: "Libra is a Fixed Water sign" },
        ],
        correctOptionId: "a",
        explanation: "Saturn and Venus are natural friends; in Libra (the scales), Saturn's discipline manifests as objective justice, endurance, and fair civic systems.",
      },
      {
        id: "m3-c3-d2",
        prompt: "Which sign uniquely hosts Exaltation, Moolatrikona, AND Own Sign zones for its own ruler?",
        options: [
          { id: "a", label: "Leo (Sun)" },
          { id: "b", label: "Virgo (Mercury)" },
          { id: "c", label: "Scorpio (Mars)" },
        ],
        correctOptionId: "b",
        explanation: "Mercury in Virgo splits into 0°–15° Exalted, 15°–20° Moolatrikona, and 20°–30° Own Sign.",
      },
      {
        id: "m3-c3-d3",
        prompt: "In TrinetriAI's Jaimini dual-lordship rules, which two planets co-rule Scorpio (Vrishchika)?",
        options: [
          { id: "a", label: "Mars and Ketu" },
          { id: "b", label: "Mars and Rahu" },
          { id: "c", label: "Saturn and Rahu" },
        ],
        correctOptionId: "a",
        explanation: "Jaimini assigns Mars & Ketu to Scorpio, and Saturn & Rahu to Aquarius.",
      },
    ],
  },

  "m3-c4": {
    id: "m3-c4",
    subtitle: "The transpersonal culmination quadrant (`240°–360°`): higher law (Dhanu), institutional mastery (Makara), collective systems (Kumbha), and Moksha (Meena) — plus Lab #3.",
    sections: [
      {
        id: "m3-c4-dhanu",
        heading: "1. Dhanu (Sagittarius) — 240°–270° | Lord: Jupiter | Fire • Dual",
        blocks: [
          {
            type: "prose",
            text: "Emerging from Scorpio's crucible, Dhanu aims **upward and outward** toward {{term:dharma|Dharma}}, philosophy, and long horizons. Ruled by **Jupiter (Guru)**, Odd/Dwiswabhava/Fire/{{term:prishtodaya|Prishtodaya}}/Jeeva, symbolized by the **Centaur-Archer** — animal instinct aimed by higher human purpose. Governs hips and thighs.",
          },
          {
            type: "list",
            items: [
              "**Core Gift:** Teaching, ethics, law, cross-cultural vision, mentorship, optimism grounded in moral purpose.",
              "**Shadow Trap:** Preachiness, overlooking fine details, promising more than daily execution can deliver.",
              "**Planetary Climate:** **Jupiter Moolatrikona** (`0°–10°`) and **Own Sign** (`10°–30°`).",
            ],
          },
        ],
      },
      {
        id: "m3-c4-makara",
        heading: "2. Makara (Capricorn) — 270°–300° | Lord: Saturn | Earth • Movable",
        blocks: [
          {
            type: "prose",
            text: "Dhanu declares the ideal; Makara **builds the durable institution** that survives winter. Ruled by **Saturn (Shani)**, Even/Chara/Earth/Prishtodaya/Dhatu, symbolized by the mythical **Makara** (part crocodile, part deer — amphibious patience on land and in deep water). Governs knees and skeletal joints.",
          },
          {
            type: "list",
            items: [
              "**Core Gift:** Strategic perseverance, governance, engineering, resource stewardship, crisis endurance, climbing patiently to mastery.",
              "**Shadow Trap:** Over-identifying with duty/status, emotional stiffness, pessimism when effort slows.",
              "**Planetary Climate:** **Mars exalts** (`28°` — kinetic force disciplined into laser strategy); **Jupiter debilitates** (`5°` — boundless faith tested by cold material constraints); **Saturn Own Sign** (`0°–30°`).",
            ],
          },
        ],
      },
      {
        id: "m3-c4-kumbha",
        heading: "3. Kumbha (Aquarius) — 300°–330° | Lord: Saturn (+ Rahu co-ruler) | Air • Fixed",
        blocks: [
          {
            type: "prose",
            text: "Kumbha lifts Capricorn's structure onto the **collective network**. Ruled by **Saturn (Shani)** (with **Rahu** as classical co-ruler), Odd/Sthira/Air/Shirshodaya/Moola, symbolized by a **man pouring an earthen water pot** — distributing hard-won knowledge to the community. Governs calves and ankles.",
          },
          {
            type: "list",
            items: [
              "**Core Gift:** Systems thinking, science & technology, humanitarian networks, egalitarian reform, unorthodox originality.",
              "**Shadow Trap:** Emotional detachment, stubbornly defending theory over lived human nuance, alienation.",
              "**Planetary Climate:** **Saturn Moolatrikona** (`0°–20°`) and **Own Sign** (`20°–30°`).",
            ],
          },
        ],
      },
      {
        id: "m3-c4-meena",
        heading: "4. Meena (Pisces) — 330°–360° | Lord: Jupiter | Water • Dual",
        blocks: [
          {
            type: "prose",
            text: "Meena completes the cycle by **dissolving rigid borders** back into ocean. Ruled by **Jupiter (Guru)** (with **Ketu** as classical *Moksha* co-ruler in `dignity.py`), Even/Dwiswabhava/Water/{{term:ubhayodaya|Ubhayodaya}}/Jeeva, symbolized by **two opposite fish**. Governs feet, sleep, and lymphatic flow — bridging outer life and {{term:moksha|Moksha}}.",
          },
          {
            type: "list",
            items: [
              "**Core Gift:** Compassion, artistic imagination, spiritual synthesis, healing presence, intuitive pattern recognition.",
              "**Shadow Trap:** Escapism, fuzzy boundaries, absorbing others' chaos without grounding.",
              "**Planetary Climate:** **Venus exalts** (`27°` — unconditional devotion and beauty); **Mercury debilitates** (`15°` — linear spreadsheet logic bends inside oceanic intuition).",
            ],
          },
        ],
      },
      {
        id: "m3-c4-lab",
        heading: "5. Hands-On Lab: 360° Rashi Wheel & Attribute Comparator",
        blocks: [
          {
            type: "prose",
            text: "Filter the entire zodiac by Element, Modality, Rising Mode, or Diurnal Strength, and click any slice to compare two Rashis side by side — e.g., compare opposite polarity axes like **Aries vs. Libra** or **Cancer vs. Capricorn**!",
          },
          {
            type: "lab",
            labId: "rashi_wheel",
          },
        ],
      },
    ],
    drills: [
      {
        id: "m3-c4-d1",
        prompt: "Which planet reaches exaltation at 28° inside Saturn-ruled Capricorn (Makara)?",
        options: [
          { id: "a", label: "Jupiter (Guru)" },
          { id: "b", label: "Mars (Mangala)" },
          { id: "c", label: "Sun (Surya)" },
        ],
        correctOptionId: "b",
        explanation: "Mars exalts in Capricorn (28°) where disciplined structure focuses its energy, while Jupiter debilitates in Capricorn (5°).",
      },
      {
        id: "m3-c4-d2",
        prompt: "Why does Mercury debilitate in Pisces (Meena, 15°)?",
        options: [
          { id: "a", label: "Analytical, border-drawing intellect (Mercury) struggles inside boundaryless, intuitive Water (Pisces)" },
          { id: "b", label: "Because Jupiter is Mars's enemy" },
          { id: "c", label: "Pisces is an Earth sign" },
        ],
        correctOptionId: "a",
        explanation: "Mercury thrives in categorical Virgo (opposite sign); in oceanic Pisces, linear categorization blurs into symbolic intuition.",
      },
      {
        id: "m3-c4-d3",
        prompt: "Which sign contains Saturn's Moolatrikona range (0°–20°)?",
        options: [
          { id: "a", label: "Capricorn (Makara)" },
          { id: "b", label: "Libra (Tula)" },
          { id: "c", label: "Aquarius (Kumbha)" },
        ],
        correctOptionId: "c",
        explanation: "Saturn's Moolatrikona is Aquarius 0°–20° (20°–30° Own Sign); Capricorn is Own Sign, and Libra (20°) is Exaltation.",
      },
    ],
  },
};
