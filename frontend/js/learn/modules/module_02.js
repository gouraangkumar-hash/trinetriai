/**
 * Module 2: The 9 Grahas (Planets) — Complete Anatomy (m2-c1 .. m2-c5).
 * Structured data blocks with engine-backed tables, exact BPHS degree splits,
 * explicit Classical Variants callouts, and interactive Lab #2 (`navagraha_inspector`).
 */

export const MODULE_ID = "m2";

export const LESSONS = {
  "m2-c1": {
    id: "m2-c1",
    subtitle: "Before studying planets one by one, grasp the classical taxonomy: Luminaries vs. Shadow Nodes, the Royal Cabinet, Benefics vs. Malefics, Gunas, Tattvas, and Dig Bala.",
    sections: [
      {
        id: "m2-c1-meaning",
        heading: "1. What 'Graha' Really Means",
        blocks: [
          {
            type: "prose",
            text: "In Jyotish, we never say 'planets' casually — we say {{term:navagraha|Navagraha}}, nine {{term:graha|Grahas}}. Derived from the root *grah* ('to grasp, seize, hold'), a Graha is a **distinct intelligence or focal point of karma** that grasps consciousness and colors life experience. That is why classical Jyotish places the **Sun** (a star), the **Moon** (a satellite), five **visible planets**, and two mathematical **lunar nodes** ({{term:chaya-graha|Chaya Grahas}}) side-by-side inside one cohesive system.",
          },
          {
            type: "callout",
            kind: "variant",
            title: "Classical Variants — Why No Uranus, Neptune, or Pluto?",
            body: "Classical Parashari, Jaimini, and KP systems operate strictly with the **9 Vedic Grahas** visible to the naked eye (plus the Moon's eclipse nodes). Outer trans-Saturnian bodies move too slowly for classical Dasha, Ashtakavarga, and Nakshatra lordship tables — TrinetriAI computes them for astronomy display only and excludes them from Vedic strength/yoga engines.",
          },
        ],
      },
      {
        id: "m2-c1-cabinet",
        heading: "2. The Royal Cabinet & Cosmic Taxonomy",
        blocks: [
          {
            type: "prose",
            text: "In *Brihat Parashara Hora Shastra* (BPHS Ch. 3), sage Parashara pictures the Navagraha as a functioning royal court so beginners can immediately intuit how planets interact:",
          },
          {
            type: "table",
            caption: "Complete Classical Classification of the 9 Grahas (BPHS Ch. 3)",
            headers: ["Graha", "Cabinet Role", "Natural Tone", "{{term:triguna|Guna}}", "{{term:pancha-tattva|Tattva}}", "{{term:digbala|Dig Bala}} Peak"],
            rows: [
              ["☉ **Surya** (Sun)", "King (*Raja*)", "Mild {{term:krura|Krura}}", "Sattva", "Agni (Fire)", "House 10 (South)"],
              ["☽ **Chandra** (Moon)", "Queen (*Rani*)", "Shukla Ashtami→Krishna Ashtami: {{term:saumya|Saumya}} / Dark: Krura", "Sattva", "Jala (Water)", "House 4 (North)"],
              ["♂ **Mangala** (Mars)", "Commander (*Senapati*)", "Natural Krura", "Tamas", "Agni (Fire)", "House 10 (South)"],
              ["☿ **Budha** (Mercury)", "Crown Prince (*Yuvaraja*)", "Chameleon (Saumya alone)", "Rajas", "Prithvi (Earth)", "House 1 (East)"],
              ["♃ **Guru** (Jupiter)", "Minister & Preceptor (*Mantri*)", "Supreme Saumya", "Sattva", "Akasha (Ether)", "House 1 (East)"],
              ["♀ **Shukra** (Venus)", "Minister & Preceptor (*Mantri*)", "Natural Saumya", "Rajas", "Jala (Water)", "House 4 (North)"],
              ["♄ **Shani** (Saturn)", "Servant (*Sevaka*)", "Natural Krura", "Tamas", "Vayu (Air)", "House 7 (West)"],
              ["☊ **Rahu** (N. Node)", "Shadow Node (*later commentary: Army*)", "Natural Krura", "Tamas", "Vayu / Shadow", "— (Node)"],
              ["☋ **Ketu** (S. Node)", "Shadow Node (*later commentary: Flag*)", "Natural Krura", "Tamas (Moksha karaka)", "Agni / Shadow", "— (Node)"],
            ],
          },
          {
            type: "callout",
            kind: "master",
            title: "Natural vs. Functional Nature",
            body: "**Natural benefics** (Saumya) nourish through ease and growth; **natural malefics** (Krura) act through friction, pressure, pruning, or urgency. Crucially, a planet's *natural* tone is only half the story — later in Module 6 you will see how an Ascendant turns even natural malefics (like Saturn for Taurus/Libra) into supreme benefics (*Yogakaraka*)!",
          },
        ],
      },
      {
        id: "m2-c1-engine-snapshot",
        heading: "3. Live Reference Snapshot: Dignities & Aspects",
        blocks: [
          {
            type: "prose",
            text: "Every {{term:karaka|karaka}} and dignity value below is pulled live from TrinetriAI's generated `learn_constants.json` — zero drift from the backend engines. Bookmark the **Desk Reference Atlas** in the top bar whenever you want to look these up in seconds.",
          },
          {
            type: "engine_table",
            tableKind: "navagraha_overview",
          },
        ],
      },
    ],
    drills: [
      {
        id: "m2-c1-d1",
        prompt: "Which two planets operate as 'adaptive' natural benefics/malefics depending on lunar phase or planetary association?",
        options: [
          { id: "a", label: "Mars and Saturn" },
          { id: "b", label: "Moon (by Paksha brightness) and Mercury (by conjunction)" },
          { id: "c", label: "Jupiter and Venus" },
        ],
        correctOptionId: "b",
        explanation: "A waxing/bright Moon is Saumya (benefic) while a dark Moon near Amavasya leans Krura; Mercury acts benefic alone or with benefics, and mirrors malefics when closely conjoined with them.",
      },
      {
        id: "m2-c1-d2",
        prompt: "Which two planets gain peak directional strength (Dig Bala) in the 1st house (East / Lagna)?",
        options: [
          { id: "a", label: "Sun and Mars" },
          { id: "b", label: "Moon and Venus" },
          { id: "c", label: "Jupiter and Mercury" },
        ],
        correctOptionId: "c",
        explanation: "Jupiter (wisdom) and Mercury (intellect) peak in House 1 (East). Sun/Mars peak in H10 (South), Moon/Venus in H4 (North), and Saturn in H7 (West).",
      },
      {
        id: "m2-c1-d3",
        prompt: "Why are Rahu and Ketu called Chaya Grahas rather than Tara Grahas?",
        options: [
          { id: "a", label: "They are mathematical eclipse intersections (shadow points), not physical bodies" },
          { id: "b", label: "They are only used during daytime births" },
          { id: "c", label: "They move faster than the Moon" },
        ],
        correctOptionId: "a",
        explanation: "Chaya means 'shadow'. Rahu and Ketu are the exact ascending and descending points where the Moon's orbital plane crosses the Sun's ecliptic.",
      },
    ],
  },

  "m2-c2": {
    id: "m2-c2",
    subtitle: "The two royal luminaries: Surya anchors the enduring soul and vitality, while Chandra shapes the lived emotional mind and every predictive Dasha clock.",
    sections: [
      {
        id: "m2-c2-surya",
        heading: "1. Surya (Sun) — Soul, Sovereign Coherence & Vitality",
        blocks: [
          {
            type: "prose",
            text: "{{term:surya|Surya}} is the non-retrograde furnace of the chart — symbolizing {{term:atman|Atman}} (essential self-hood), physical immunity, **father**, government/authority, integrity, and the right eye. Whereas Mercury thinks and Moon feels, the Sun simply *is*. A strong Sun confers quiet dignity without needing applause; an afflicted Sun swings between brittle ego and deep self-doubt.",
          },
          {
            type: "list",
            items: [
              "**Dignity Map:** {{term:uchcha|Exalted}} in **Aries (Mesha)** (deepest at `10°`); {{term:moolatrikona|Moolatrikona}} in **Leo (Simha) `0°–20°`**; {{term:swakshetra|Own Sign}} in **Leo `20°–30°`**; Debilitated in **Libra (Tula)** (deepest at `10°`).",
              "**Body & Physiology:** Heart, spine, bones, right eye in male charts / left eye in female charts (reversed for Moon per classical texts), metabolic fire (*Agni* / Pitta).",
              "**Natural Relationships:** Friends with Moon, Mars, Jupiter • Neutral to Mercury • Enemies with Venus and Saturn (*BPHS Ch. 3 defines Naisargika Maitri strictly for the 7 physical planets*).",
              "**Why Mild Krura?** Heat and uncompromising clarity burn away illusions — the Sun scorches nearby planets through combustion (*Asta*).",
            ],
          },
        ],
      },
      {
        id: "m2-c2-chandra",
        heading: "2. Chandra (Moon) — Manas, Nourishment & Lived Experience",
        blocks: [
          {
            type: "prose",
            text: "{{term:chandra|Chandra}} is arguably the **most important practical pivot** in Vedic astrology. Representing {{term:manas|Manas}} (emotional mind), **mother**, memory, homeland, liquids, and public rapport, the Moon determines *how you experience* every event your chart predicts. Two people can achieve identical wealth; one feels serene, the other restless — the difference almost always lives in the Moon.",
          },
          {
            type: "list",
            items: [
              "**Exact Taurus Split (Engine Rule):** Exalted in **Taurus (Vrishabha) `0°–3°`** (deepest at `3°`); **Moolatrikona in Taurus `3°–30°`**; **Own Sign in Cancer (Karka) `0°–30°`**; Debilitated in **Scorpio (Vrishchika)** (deepest at `3°`).",
              "**{{term:paksha-bala|Paksha Bala}} (Lunar Phase):** Per **BPHS Ch. 3, Sloka 11**, the Moon is classically **benefic (*Purna/Saumya*) from Shukla Paksha Ashtami (8th waxing) through Krishna Paksha Ashtami (8th waning)**, and turns waning/malefic (*Kshina Chandra*) during the dark half around Amavasya.",
              "**Natural Relationships:** Friends with Sun and Mercury • Neutral to Mars, Jupiter, Venus, Saturn • **Considers no planet a natural enemy**!",
              "**Predictive Backbone:** The Moon's exact birth Nakshatra sets your starting **Vimshottari Dasha** and anchors **Gochar** (transits) and **Ashtakoota** matching.",
            ],
          },
          {
            type: "callout",
            kind: "trap",
            title: "Common Beginner Trap — Moon's Taurus Moolatrikona",
            body: "Many cheat sheets erroneously claim Moon is 'Exalted across all 30° of Taurus'. In strict *BPHS* (and inside TrinetriAI's `DignityEngine`), **0°–3° Taurus is Exaltation**, while **3°–30° Taurus is Moolatrikona**, and **Cancer is Own Sign**!",
          },
        ],
      },
    ],
    drills: [
      {
        id: "m2-c2-d1",
        prompt: "Under BPHS and TrinetriAI's DignityEngine, what is the dignity of the Moon at 14° Taurus (Vrishabha)?",
        options: [
          { id: "a", label: "Exalted (Uccha)" },
          { id: "b", label: "Moolatrikona (since 3°–30° Taurus is Moolatrikona)" },
          { id: "c", label: "Own Sign (Swa Kshetra)" },
        ],
        correctOptionId: "b",
        explanation: "Moon is Exalted in Taurus strictly from 0° to 3° (deep point 3°), Moolatrikona from 3° to 30° Taurus, and in Own Sign across Cancer.",
      },
      {
        id: "m2-c2-d2",
        prompt: "Which planet famously considers NO other planet a natural enemy (Naisargika Shatru)?",
        options: [
          { id: "a", label: "Jupiter (Guru)" },
          { id: "b", label: "Venus (Shukra)" },
          { id: "c", label: "Moon (Chandra)" },
        ],
        correctOptionId: "c",
        explanation: "The receptive Moon reflects everyone — Sun and Mercury are friends, the rest are neutral, and it holds zero natural enemies (even though Mercury views Moon as an enemy!).",
      },
      {
        id: "m2-c2-d3",
        prompt: "At 24° Leo (Simha), what is the exact dignity of the Sun?",
        options: [
          { id: "a", label: "Own Sign (Swa Kshetra)" },
          { id: "b", label: "Moolatrikona" },
          { id: "c", label: "Exalted" },
        ],
        correctOptionId: "a",
        explanation: "Sun's Moolatrikona in Leo spans 0°–20°. From 20°–30° Leo, it sits in Own Sign (Swa Kshetra).",
      },
    ],
  },

  "m2-c3": {
    id: "m2-c3",
    subtitle: "Mangala drives courage, engineering, and decisive boundaries; Budha masters speech, trade, mathematics, and rapid pattern discrimination.",
    sections: [
      {
        id: "m2-c3-mangala",
        heading: "1. Mangala (Mars) — Disciplined Force & Protection",
        blocks: [
          {
            type: "prose",
            text: "{{term:mangala|Mangala}} (literally 'auspicious', also *Bhauma* — 'born of Earth') is the court's **Commander-in-Chief**. Mars rules raw execution power: courage under pressure, younger siblings, real estate/land, mechanical & software engineering, athletics, surgery, red blood cells, and bone marrow. Well-channeled Mars builds bridges and defends truth; unchanneled Mars burns bridges through impatience and anger.",
          },
          {
            type: "list",
            items: [
              "**Dignity Map:** Exalted in **Capricorn (Makara)** (deepest `28°` — where passion submits to structure!); Moolatrikona in **Aries `0°–12°`**; Own Signs in **Aries `12°–30°`** and **Scorpio (Vrishchika)**; Debilitated in **Cancer (Karka)** (deepest `28°`).",
              "**Special {{term:vishesha-drishti|Vishesha Drishti}}:** Beyond the universal 7th {{term:drishti|aspect}}, Mars casts **full 4th and 8th aspects** — guarding its territory (4th) and watching hidden vulnerabilities (8th).",
              "**Combustion Orb:** `17°` from the Sun (the widest solar combustion threshold).",
            ],
          },
        ],
      },
      {
        id: "m2-c3-budha",
        heading: "2. Budha (Mercury) — Discrimination, Trade & Speech",
        blocks: [
          {
            type: "prose",
            text: "{{term:budha|Budha}} is the nimble Crown Prince governing {{term:buddhi|Buddhi}} (analytical intelligence — distinct from Moon's emotional *Manas*), articulation, writing, commerce, accounting, coding, humor, and the peripheral nervous system. Notice how Mercury is the **only planet** whose exaltation sign is also one of its own signs!",
          },
          {
            type: "list",
            items: [
              "**Exact Virgo Three-Way Split:** In **Virgo (Kanya)**, `0°–15°` = **Exalted** ({{term:paramochcha|Paramochcha}} `15°`), `15°–20°` = **Moolatrikona**, and `20°–30°` = **Own Sign**. **Gemini (Mithuna)** is Own Sign (`0°–30°`). Debilitated in **Pisces (Meena)** (deepest `15°`).",
              "**Combustion Exception:** `14°` when direct, tightening to **`12°`** when retrograde (*Vakri*). Because Mercury never travels more than ~28° from the Sun, combustion is common and rarely catastrophic alone — inspect house lordship and Shadbala before judging!",
              "**Adaptive Nature:** With Jupiter/Venus, Mercury becomes generous wisdom; with Saturn/Mars/Rahu, it sharpens into forensic skepticism, satire, or high-stress calculation.",
            ],
          },
          {
            type: "callout",
            kind: "intuition",
            title: "Why Is Mars Exalted in Capricorn (Saturn's Sign)?",
            body: "Raw fire without a container is a wildfire. Inside Saturn's disciplined, earth-bound Capricorn, Mars becomes **laser-guided engineering, surgery, and strategy** — explaining why Mars reaches peak output under patience and rules.",
          },
        ],
      },
    ],
    drills: [
      {
        id: "m2-c3-d1",
        prompt: "Beyond its standard 7th-house aspect, which two special houses does Mars (Mangala) fully aspect?",
        options: [
          { id: "a", label: "3rd and 10th houses" },
          { id: "b", label: "4th and 8th houses" },
          { id: "c", label: "5th and 9th houses" },
        ],
        correctOptionId: "b",
        explanation: "Mars casts Vishesha Drishti on the 4th and 8th houses from its position (Jupiter = 5th & 9th; Saturn = 3rd & 10th).",
      },
      {
        id: "m2-c3-d2",
        prompt: "Mercury sits at 17° Virgo (Kanya). Under TrinetriAI's BPHS DignityEngine, how is Mercury classified?",
        options: [
          { id: "a", label: "Exalted (Uccha)" },
          { id: "b", label: "Moolatrikona (15°–20° Virgo)" },
          { id: "c", label: "Own Sign (20°–30° Virgo)" },
        ],
        correctOptionId: "b",
        explanation: "Virgo splits cleanly into three zones for Mercury: 0°–15° Exalted (deep 15°), 15°–20° Moolatrikona, and 20°–30° Own Sign.",
      },
      {
        id: "m2-c3-d3",
        prompt: "Why does Mercury's combustion threshold narrow from 14° to 12° when retrograde?",
        options: [
          { id: "a", label: "During inferior conjunction (retrograde), Mercury is closer to Earth with altered apparent visibility relative to the Sun" },
          { id: "b", label: "Retrograde Mercury rules Pisces" },
          { id: "c", label: "It is an arbitrary mistake in ancient texts" },
        ],
        correctOptionId: "a",
        explanation: "Classical Siddhantas adjust planetary heliacal visibility orbs (Astangata) when inner planets Mercury (14°→12°) and Venus (10°→8°) pass retrograde near the Sun.",
      },
    ],
  },

  "m2-c4": {
    id: "m2-c4",
    subtitle: "The two Brahmin preceptors balance life's highest compass: Guru governs ethical wisdom and Dharma, while Shukra refines beauty, partnership, and worldly Ojas.",
    sections: [
      {
        id: "m2-c4-guru",
        heading: "1. Guru (Jupiter / Brihaspati) — Grace, Law & Expansion",
        blocks: [
          {
            type: "prose",
            text: "{{term:guru|Guru}} (*Brihaspati*, preceptor of the Devas) governs {{term:akasha|Akasha}} (ether/space) — the all-encompassing field that holds meaning together. It signifies {{term:dharma|Dharma}}, ethics, teachers, **children** (*Putrakaraka*), wealth accumulation (*Dhanakaraka*), **husband** (traditional female-chart karaka), higher education, liver/adipose metabolism, and generous hope.",
          },
          {
            type: "list",
            items: [
              "**Dignity Map:** Exalted in **Cancer (Karka)** (deepest `5°` — wisdom steeped in empathy!); Moolatrikona in **Sagittarius (Dhanu) `0°–10°`**; Own Signs in **Sagittarius `10°–30°`** and **Pisces (Meena)**; Debilitated in **Capricorn (Makara)** (deepest `5°`).",
              "**Protective Aspects:** Full 7th + special **5th and 9th** trinal aspects — Jupiter's gaze is considered nectar (*Amrita*) that stabilizes afflicted houses.",
              "**Shadow Expression:** Over-optimism, dogma, entitlement, unchecked expansion, or avoiding gritty details.",
            ],
          },
        ],
      },
      {
        id: "m2-c4-shukra",
        heading: "2. Shukra (Venus / Shukracharya) — Refinement, Devotion & Ojas",
        blocks: [
          {
            type: "prose",
            text: "Never underestimate {{term:shukra|Shukra}} as merely 'romance and shopping'. In Vedic mythology, *Shukracharya* held the **Sanjeevani Vidya** — the mantra of regeneration and bringing life back from collapse. Venus rules {{term:kama|Kama}} (harmonious desire), **marriage & partnership** (*Kalatrakaraka*), diplomacy, design, music, luxury, vehicles, reproductive vitality, and {{term:ojas|Ojas}} (magnetic resilience).",
          },
          {
            type: "list",
            items: [
              "**Dignity Map:** Exalted in **Pisces (Meena)** (deepest `27°` — unconditional aesthetic devotion!); Moolatrikona in **Libra (Tula) `0°–15°`**; Own Signs in **Libra `15°–30°`** and **Taurus (Vrishabha)**; Debilitated in **Virgo (Kanya)** (deepest `27°` — hyper-analyzing love until magic evaporates!).",
              "**Combustion Orb:** `10°` direct, narrowing to **`8°`** when retrograde.",
              "**Key Contrast with Jupiter:** Guru asks *'Is it wise and principled?'* Shukra asks *'Is it harmonious, practical, and worth sustaining together?'* Both are Brahmin teachers; both are essential for a whole life.",
            ],
          },
        ],
      },
    ],
    drills: [
      {
        id: "m2-c4-d1",
        prompt: "Which two special houses does Jupiter (Guru) cast Vishesha Drishti upon?",
        options: [
          { id: "a", label: "5th and 9th houses (trines)" },
          { id: "b", label: "4th and 8th houses" },
          { id: "c", label: "3rd and 10th houses" },
        ],
        correctOptionId: "a",
        explanation: "Jupiter's special full aspects land on the 5th and 9th Dharma/Trikona houses — along with the universal 7th.",
      },
      {
        id: "m2-c4-d2",
        prompt: "At 27° Pisces (Meena), Venus is at its exact Paramochcha point. What is the opposite sign where Venus is deeply debilitated?",
        options: [
          { id: "a", label: "Capricorn (Makara) 27°" },
          { id: "b", label: "Virgo (Kanya) 27°" },
          { id: "c", label: "Aries (Mesha) 27°" },
        ],
        correctOptionId: "b",
        explanation: "Debilitation is always exactly 180° opposite Exaltation: Pisces 27° ↔ Virgo 27°.",
      },
      {
        id: "m2-c4-d3",
        prompt: "Why do classical texts call Venus the master of 'Sanjeevani' resilience, not just romance?",
        options: [
          { id: "a", label: "Venus governs Ojas, diplomacy, regeneration, and the restorative capacity to bounce back from setbacks" },
          { id: "b", label: "Venus rules the 6th house of litigation in all charts" },
          { id: "c", label: "Venus never turns retrograde" },
        ],
        correctOptionId: "a",
        explanation: "Shukracharya symbolizes practical mastery, regenerative vitality (Ojas), and finding constructive harmony amid worldly pressure.",
      },
    ],
  },

  "m2-c5": {
    id: "m2-c5",
    subtitle: "The karmic heavyweights: Shani enforces endurance and truth over time, while Rahu and Ketu reveal where the soul hungers to grow — and where it is ready to release.",
    sections: [
      {
        id: "m2-c5-shani",
        heading: "1. Shani (Saturn) — Time, Structure & Earned Mastery",
        blocks: [
          {
            type: "prose",
            text: "{{term:shani|Shani}} (*Shanaih-chara* = 'the slow mover', taking ~2.5 years per sign and ~29.5 years per zodiac lap) is not your enemy — it is the **auditor of reality**. Saturn rules **longevity** (*Ayushkaraka*), discipline, structural integrity, agriculture/infrastructure, service, humility, chronic endurance, bones/joints/teeth, and earned authority.",
          },
          {
            type: "list",
            items: [
              "**Dignity Map:** Exalted in **Libra (Tula)** (deepest `20°` — justice balanced by fairness!); Moolatrikona in **Aquarius (Kumbha) `0°–20°`**; Own Signs in **Aquarius `20°–30°`** and **Capricorn (Makara)**; {{term:neecha|Debilitated}} in **Aries (Mesha)** (deepest `20°` — impatient haste colliding with Saturn's slow precision).",
              "**Special Aspects:** Universal 7th + **3rd** (effort, courage) and **10th** (sustained karma/work).",
              "**Golden Rule of Saturn:** Saturn rarely denies permanently; it **delays** until maturity matches the weight of the blessing.",
            ],
          },
        ],
      },
      {
        id: "m2-c5-nodes",
        heading: "2. Rahu & Ketu — The Lunar Eclipse Axis",
        blocks: [
          {
            type: "prose",
            text: "Unlike the seven physical bodies, {{term:rahu|Rahu}} (North / Ascending Node) and {{term:ketu|Ketu}} (South / Descending Node) are **always exactly 180° apart** and move almost perpetually **{{term:vakri|retrograde}}** (~18.6 years per full lap). Because they swallow the Sun and Moon during eclipses, they never suffer solar {{term:asta|combustion}} — instead they amplify, distort, or spiritualize whatever planet or sign hosts them.",
          },
          {
            type: "key_grid",
            items: [
              {
                kicker: "North Node • Expansion & Hunger",
                title: "Rahu (Head Without Body)",
                body: "Insatiable curiosity, unconventional leaps, technology, foreign cultures, media amplification, worldly mastery, and breaking outdated taboos. Acts like Saturn in flavor (*Shanivad Rahu*) and channels its sign lord.",
              },
              {
                kicker: "South Node • Mastery & Release",
                title: "Ketu (Body Without Head)",
                body: "Surgical intuition, research depth, past-life competence, abrupt detachment, mysticism, and {{term:moksha|Moksha}}. Acts like Mars in sharp intensity (*Kujavad Ketu*) and strips away false status.",
              },
            ],
          },
          {
            type: "callout",
            kind: "variant",
            title: "Classical Variants — Nodal Dignities, 15° Midpoint & Drishti",
            body: "**BPHS Ch. 3, Sloka 49–50** specifies exact *Paramochcha* deep-exaltation degrees **only for the 7 physical planets (Sun–Saturn)**. TrinetriAI maps **Rahu exalted in Taurus (`15°` sign-midpoint convention), co-ruling Aquarius** and **Ketu exalted in Scorpio (`15°` sign-midpoint convention), co-ruling Scorpio alongside Mars** (aligned with Jaimini dual-lord resolution), with both Nodes casting **`[5, 7, 9]`** aspects. Alternative schools place nodal exaltation in **Gemini/Sagittarius**, assign Ketu co-lordship of **Pisces** (the Moksha abode), or restrict nodal Drishti to 7th-only/none.",
          },
        ],
      },
      {
        id: "m2-c5-lab",
        heading: "3. Hands-On Lab: Explore All 9 Grahas Live",
        blocks: [
          {
            type: "prose",
            text: "Use the inspector below to switch across every single Graha, inspect its live engine-verified exaltation, Moolatrikona, combustion orb, natural friendships, and view its Parashari aspect rays on a live **North Diamond / South Grid** chart.",
          },
          {
            type: "lab",
            labId: "navagraha_inspector",
          },
          {
            type: "cta_bridge",
            title: "Ready to See All 9 Grahas Placed in a Real Chart?",
            text: "Launch TrinetriAI Vedic Studio to compute planetary dignities, combustion flags, and aspect rays locally for any birth date.",
            href: "/",
            ctaLabel: "Launch Vedic Studio",
          },
        ],
      },
    ],
    drills: [
      {
        id: "m2-c5-d1",
        prompt: "Which two special houses receive Saturn's (Shani's) Vishesha Drishti?",
        options: [
          { id: "a", label: "3rd (effort) and 10th (sustained work/karma)" },
          { id: "b", label: "4th and 8th" },
          { id: "c", label: "5th and 9th" },
        ],
        correctOptionId: "a",
        explanation: "Saturn aspects the 3rd, 7th, and 10th houses — symbolizing effort, partnership responsibilities, and disciplined career karma.",
      },
      {
        id: "m2-c5-d2",
        prompt: "In TrinetriAI's primary Parashari DignityEngine, which sign hosts Rahu's exaltation?",
        options: [
          { id: "a", label: "Taurus (Vrishabha), deep point 15°" },
          { id: "b", label: "Leo (Simha), deep point 10°" },
          { id: "c", label: "Cancer (Karka), deep point 5°" },
        ],
        correctOptionId: "a",
        explanation: "TrinetriAI sets Rahu Exalted in Taurus (15°) / Debilitated in Scorpio (15°), and Ketu Exalted in Scorpio (15°) / Debilitated in Taurus (15°), while noting the Gemini/Sagittarius variant.",
      },
      {
        id: "m2-c5-d3",
        prompt: "Can Rahu or Ketu ever become combust (Astangata) when sitting close to the Sun?",
        options: [
          { id: "a", label: "Yes — within 12° of the Sun" },
          { id: "b", label: "No — they are shadow eclipse points and eclipse the Sun rather than burning up" },
          { id: "c", label: "Only during retrograde motion" },
        ],
        correctOptionId: "b",
        explanation: "Only the Moon and the five star planets suffer Astangata (combustion). Rahu and Ketu cause eclipses when near the Sun or Moon.",
      },
    ],
  },
};
