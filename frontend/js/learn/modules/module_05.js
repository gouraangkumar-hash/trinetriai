/**
 * Module 5: The 27 Nakshatras & 108 Padas (m5-c1 .. m5-c5).
 * Strictly aligned to core/constants.py, core/astro_utils.py,
 * engines/compatibility/ashtakoot.py, and Taittiriya Brahmana Shaktis.
 */

export const MODULE_ID = "m5";

export const LESSONS = {
  "m5-c1": {
    id: "m5-c1",
    subtitle: "Why the 27 lunar mansions are the sub-atomic DNA of Jyotish — exact `13°20′` / `3°20′` geometry, the 3×9 Pariyaya cycle, D9 Pada links, and Abhijit.",
    sections: [
      {
        id: "m5-c1-math",
        heading: "1. The Exact Geometry of 27 Stars & 108 Padas",
        blocks: [
          {
            type: "callout",
            kind: "intuition",
            title: "First-Principles Intuition",
            body: "If the 12 **Rashis** are 12 countries, the 27 {{term:nakshatra|Nakshatras}} are **27 distinct cultural neighborhoods** beneath them. Two people with Sun in Aries can feel radically different depending on whether it sits in swift healer **Ashwini** (`0°–13°20′`) or intense transformer **Bharani** (`13°20′–26°40′`).",
          },
          {
            type: "list",
            items: [
              "**One Nakshatra:** `360° ÷ 27 = 13°20′` (`800` arcminutes). Matches the Moon's average ~13.2° daily motion across the stars!",
              "**One {{term:pada|Pada}} (Quarter):** `13°20′ ÷ 4 = 3°20′` (`200` arcminutes) — **exactly equal to one D9 Navamsha slice** (`30° ÷ 9 = 3°20′`)!",
              "**Total Sacred Padas:** `27 × 4 = 108` Padas = `12 signs × 9 Navamshas = 108` (the exact origin of the 108 beads on a *Japa Mala*!).",
              "**Three {{term:pariyaya|Pariyayas}} (120° Cycles):** Ketu → Venus → Sun → Moon → Mars → Rahu → Jupiter → Saturn → Mercury repeats **3 times**: `0°–120°` (Mesha–Karka), `120°–240°` (Simha–Vrishchika), and `240°–360°` (Dhanu–Meena).",
            ],
          },
        ],
      },
      {
        id: "m5-c1-layers",
        heading: "2. Temperament Keys & Abhijit (The 28th Mansion)",
        blocks: [
          {
            type: "key_grid",
            items: [
              {
                kicker: "3 Temperaments",
                title: "{{term:gana|Gana}}",
                body: "**Deva** (harmonious, idealistic), **Manushya** (balanced, worldly/human), and **Rakshasa** (bold, protective, intense).",
              },
              {
                kicker: "Ayurvedic Current",
                title: "{{term:nadi|Nadi}}",
                body: "**Adi** (Vata — air/movement), **Madhya** (Pitta — fire/metabolism), and **Antya** (Kapha — water/structure) cycling cleanly across the 27 stars.",
              },
              {
                kicker: "14 Archetypes",
                title: "{{term:yoni|Yoni}}",
                body: "Instinctive biological archetypes (Horse, Elephant, Serpent, Lion, etc.) used in classical vitality and *Ashtakoota* matching.",
              },
              {
                kicker: "Operative Power",
                title: "{{term:shakti|Shakti}}",
                body: "Each Nakshatra's Vedic deity wields a specific *Shakti* (codified in the **Taittiriya Brahmana**) explaining *how* planets inside it produce results.",
              },
            ],
          },
          {
            type: "callout",
            kind: "variant",
            title: "Classical Note — {{term:abhijit|Abhijit}} (The 28th Intercalary Nakshatra)",
            body: "For **Vimshottari Dasha** and natal charts, Jyotish uses strictly **27 equal Nakshatras**. In *Muhurta*, *Sarvatobhadra Chakra*, and *Vedic astronomy*, a 28th mansion — **Abhijit** (anchored to bright star **Vega**, ruled by **Brahma**) — occupies the final Pada of **Uttara Ashadha** plus the first `1/15th` of **Shravana** (`276°40′–280°53′20″` Capricorn).",
          },
        ],
      },
    ],
    drills: [
      {
        id: "m5-c1-d1",
        prompt: "Why does every single Nakshatra Pada (3°20′) map cleanly onto exactly ONE D9 Navamsha sign?",
        options: [
          { id: "a", label: "Because both 360° ÷ 108 and 30° ÷ 9 equal exactly 3°20′ (200 arcminutes)" },
          { id: "b", label: "Because each zodiac sign has 4 Nakshatras" },
          { id: "c", label: "Only for Fire signs" },
        ],
        correctOptionId: "a",
        explanation: "27 × 4 = 108 Padas, and 12 × 9 = 108 Navamshas — the exact same 3°20′ arc length binds the Nakshatra and Navamsha mandalas together.",
      },
      {
        id: "m5-c1-d2",
        prompt: "What is the repeating Vimshottari planetary ruler order across each 9-Nakshatra Pariyaya?",
        options: [
          { id: "a", label: "Sun, Moon, Mars, Mercury, Jupiter, Venus, Saturn, Rahu, Ketu" },
          { id: "b", label: "Ketu, Venus, Sun, Moon, Mars, Rahu, Jupiter, Saturn, Mercury" },
          { id: "c", label: "Saturn, Jupiter, Mars, Sun, Venus, Mercury, Moon, Ketu, Rahu" },
        ],
        correctOptionId: "b",
        explanation: "Every 120° Pariyaya opens with Ketu (Ashwini / Magha / Mula) and ends with Mercury (Ashlesha / Jyeshtha / Revati).",
      },
      {
        id: "m5-c1-d3",
        prompt: "Where is Abhijit (the 28th intercalary Nakshatra used in Muhurta) located?",
        options: [
          { id: "a", label: "Between Rohini and Mrigashira in Taurus" },
          { id: "b", label: "276°40′–280°53′20″ Capricorn (between Uttara Ashadha and Shravana)" },
          { id: "c", label: "At 0°00′ Mesha" },
        ],
        correctOptionId: "b",
        explanation: "Abhijit spans the final quarter of Uttara Ashadha and the opening 1/15th of Shravana inside Capricorn, centered near Vega.",
      },
    ],
  },

  "m5-c2": {
    id: "m5-c2",
    subtitle: "Complete classical profiles of the First {{term:pariyaya|Pariyaya}} (`0°–120°`, Mesha through Karka): **Ashwini, Bharani, Krittika, Rohini, Mrigashira, Ardra, Punarvasu, Pushya, and Ashlesha**.",
    sections: [
      {
        id: "m5-c2-table",
        heading: "1. First Pariyaya Master Profiles (Nakshatras 1–9)",
        blocks: [
          {
            type: "prose",
            text: "Notice how every *Pariyaya* opens with a Ketu-ruled spark of initiation inside a Fire sign (**Ashwini** in Mesha) and closes with a Mercury-ruled psychological culmination at a Water-sign edge (**Ashlesha** in Karka — a {{term:gandanta|Gandanta}} knot!).",
          },
          {
            type: "table",
            caption: "Nakshatras 1–9 (0°–120°): Span, Lord, Deity, Symbol, Shakti & Core Archetype",
            headers: ["#", "Nakshatra (Span)", "Lord • Gana / Nadi / Yoni", "Vedic Deity & Symbol", "Taittiriya Shakti & Psychological Signature"],
            rows: [
              ["1", "**Ashwini**\n`0°00′–13°20′` (Ar 4)", "Ketu (7y)\nDeva • Adi • Ashwa", "**Ashwini Kumaras**\nHorse Head", "*Shighravyapani* (swift healing). Trailblazers, emergency medicine, rapid breakthroughs, impatience with slow pace."],
              ["2", "**Bharani**\n`13°20′–26°40′` (Ar 4)", "Venus (20y)\nManushya • Madhya • Gaja", "**Yama**\nYoni / Triangle", "*Apabharani* (carrying & gestating). Holds heavy creative/moral responsibility, birth-and-death endurance, transformative discipline."],
              ["3", "**Krittika**\n`26°40′–40°00′` (Ar 1, Ta 3)", "Sun (6y)\nRakshasa • Antya • Mesha", "**Agni**\nRazor / Flame", "*Dahana* (burning & purifying). Cuts away impurity, culinary/forging mastery, fierce protection, blunt truth."],
              ["4", "**Rohini**\n`40°00′–53°20′` (Ta 4)", "Moon (10y)\nManushya • Antya • Sarpa", "**Prajapati / Brahma**\nOx-Cart / Chariot", "*Rohana* (making things grow). Fertile creativity, magnetic beauty, agriculture, arts, prosperity — watch possessiveness."],
              ["5", "**Mrigashira**\n`53°20′–66°40′` (Ta 2, Ge 2)", "Mars (7y)\nDeva • Madhya • Sarpa", "**Soma**\nDeer Head", "*Prinana* (fulfillment & quest). Perpetual seeker, curious researcher, gentle elegance, restless scanning for essence."],
              ["6", "**Ardra**\n`66°40′–80°00′` (Ge 4)", "Rahu (18y)\nManushya • Adi • Shwana", "**Rudra**\nTeardrop / Diamond", "*Yatna* (focused striving). Storms that clear stagnant air; deep intellect, tech/crisis resilience, cathartic honesty."],
              ["7", "**Punarvasu**\n`80°00′–93°20′` (Ge 3, Ca 1)", "Jupiter (16y)\nDeva • Adi • Marjara", "**Aditi**\nBow & Quiver", "*Vasutva Prapana* (restoring abundance). 'Return of the light' — resilience, nurturing optimism, archery/home renewal."],
              ["8", "**Pushya**\n`93°20′–106°40′` (Ca 4)", "Saturn (19y)\nDeva • Madhya • Mesha", "**Brihaspati**\nCow's Udder / Lotus", "*Brahmavarchasa* (spiritual nourishment). Premier auspicious Muhurta star for learning & steady nurturing (*watch dogma*)."],
              ["9", "**Ashlesha**\n`106°40′–120°00′` (Ca 4)", "Mercury (17y)\nRakshasa • Antya • Marjara", "**Sarpa (Nagas)**\nCoiled Serpent", "*Visasleshana* (penetrating insight/poison). Hypnotic depth, pharmacology, psychology, occult intuition — needs transparent ethics."],
            ],
          },
          {
            type: "callout",
            kind: "master",
            title: "Notice the D9 Pada Flow!",
            body: "Ashwini Pada 1 starts in **Aries D9**, Pada 2 Taurus D9, Pada 3 Gemini D9, Pada 4 Cancer D9 — continuing sequentially sign-by-sign! By Ashlesha Pada 4, the wheel hits **Pisces D9**, completing one exact 12-sign Navamsha cycle × 3 (`36 Navamshas = 120°`).",
          },
        ],
      },
    ],
    drills: [
      {
        id: "m5-c2-d1",
        prompt: "Which Nakshatra bridges Aries and Taurus (1 Pada in Aries, 3 Padas in Taurus) and is ruled by Agni (fire)?",
        options: [
          { id: "a", label: "Bharani" },
          { id: "b", label: "Krittika" },
          { id: "c", label: "Rohini" },
        ],
        correctOptionId: "b",
        explanation: "Krittika (26°40′–40°00′) puts Pada 1 in Aries (Sagittarius D9) and Padas 2–4 in Taurus; its deity is Agni with Dahana (purifying) Shakti.",
      },
      {
        id: "m5-c2-d2",
        prompt: "Which Cancer Nakshatra ruled by Saturn and Brihaspati is famed for spiritual nourishment and auspicious Muhurta?",
        options: [
          { id: "a", label: "Pushya" },
          { id: "b", label: "Ashlesha" },
          { id: "c", label: "Ardra" },
        ],
        correctOptionId: "a",
        explanation: "Pushya (93°20′–106°40′ Cancer) blends Brihaspati's wisdom with Saturn's steady nourishment.",
      },
      {
        id: "m5-c2-d3",
        prompt: "Which Nakshatra ends the First Pariyaya at 120°00′ (Cancer-Leo Gandanta knot)?",
        options: [
          { id: "a", label: "Punarvasu" },
          { id: "b", label: "Ashlesha" },
          { id: "c", label: "Mrigashira" },
        ],
        correctOptionId: "b",
        explanation: "Ashlesha closes 106°40′–120°00′ Cancer right at the Cancer→Leo Gandanta junction before Magha begins in Leo.",
      },
    ],
  },

  "m5-c3": {
    id: "m5-c3",
    subtitle: "Complete classical profiles of the Second Pariyaya (`120°–240°`, Simha through Vrishchika): **Magha, Purva Phalguni, Uttara Phalguni, Hasta, Chitra, Swati, Vishakha, Anuradha, and Jyeshtha**.",
    sections: [
      {
        id: "m5-c3-table",
        heading: "1. Second Pariyaya Master Profiles (Nakshatras 10–18)",
        blocks: [
          {
            type: "prose",
            text: "The Second Pariyaya shifts energy into **legacy, craft, social covenant, and mastery over power**. Open with **Magha**'s ancestral throne at `120°` Simha and close with **Jyeshtha**'s protective seniority at `240°` Vrishchika.",
          },
          {
            type: "table",
            caption: "Nakshatras 10–18 (120°–240°): Span, Lord, Deity, Symbol, Shakti & Core Archetype",
            headers: ["#", "Nakshatra (Span)", "Lord • Gana / Nadi / Yoni", "Vedic Deity & Symbol", "Taittiriya Shakti & Psychological Signature"],
            rows: [
              ["10", "**Magha**\n`120°00′–133°20′` (Le 4)", "Ketu (7y)\nRakshasa • Antya • Mushaka", "**Pitris (Ancestors)**\nRoyal Throne", "*Tyage Kshepani* (legacy beyond form). Lineage pride, leadership, reverence for heritage, executive poise."],
              ["11", "**Purva Phalguni**\n`133°20′–146°40′` (Le 4)", "Venus (20y)\nManushya • Madhya • Mushaka", "**Bhaga**\nFront Legs of Bed", "*Prajanana* (procreation & delight). Creativity, hospitality, charisma, artistic pleasure, rejuvenating rest."],
              ["12", "**Uttara Phalguni**\n`146°40′–160°00′` (Le 1, Vi 3)", "Sun (6y)\nManushya • Adi • Gau", "**Aryaman**\nBack Legs of Bed", "*Chayani* (union & patronage wealth). Fair alliances, marriage contracts, civic dependability, sustained generosity."],
              ["13", "**Hasta**\n`160°00′–173°20′` (Vi 4)", "Moon (10y)\nDeva • Adi • Mahisha", "**Savitr**\nOpen Hand", "*Asthapaniya* (grasping & manifesting). Manual dexterity, precision healing, wit, craftsmanship, turning ideas tangible."],
              ["14", "**Chitra**\n`173°20′–186°40′` (Vi 2, Li 2)", "Mars (7y)\nRakshasa • Madhya • Vyaghra", "**Tvashtr (Vishwakarma)**\nBright Jewel / Pearl", "*Punya Chayani* (craft & merit). Architectural beauty, design, fashion, visual engineering — *Spica marks 180°!*"],
              ["15", "**Swati**\n`186°40′–200°00′` (Li 4)", "Rahu (18y)\nDeva • Antya • Mahisha", "**Vayu**\nYoung Shoot in Wind", "*Pradhvamsa* (dispersing/adapting). Independent spirit, flexible trade, global travel, diplomacy like bending bamboo."],
              ["16", "**Vishakha**\n`200°00′–213°20′` (Li 3, Sc 1)", "Jupiter (16y)\nRakshasa • Antya • Vyaghra", "**Indra-Agni**\nTriumphal Arch", "*Vyapani* (achieving fruit). Relentless goal-focus, competitive ambition, split between material triumph and higher purpose."],
              ["17", "**Anuradha**\n`213°20′–226°40′` (Sc 4)", "Saturn (19y)\nDeva • Madhya • Mriga", "**Mitra**\nLotus / Archway", "*Radhana* (devotion & friendship). Loyal coalition-builder, blooming amid mud, deep research, musical/mathematical rhythm."],
              ["18", "**Jyeshtha**\n`226°40′–240°00′` (Sc 4)", "Mercury (17y)\nRakshasa • Adi • Mriga", "**Indra**\nEarring / Amulet", "*Arohana* (courageous ascent). Protective eldest-sibling aura, mastery in crises, sharp intellect — watch defensive isolation."],
            ],
          },
          {
            type: "callout",
            kind: "intuition",
            title: "Remember Module 1? Chitra = Spica!",
            body: "**Chitra** (`173°20′–186°40′`) literally straddles `180°` (0° Libra / Tula) — the exact bright star **Spica** anchoring India's official **Chitrapaksha (Lahiri)** Ayanamsha!",
          },
        ],
      },
    ],
    drills: [
      {
        id: "m5-c3-d1",
        prompt: "Which Nakshatra hosts the star Spica at 180° (0° Libra), anchoring the Chitrapaksha/Lahiri Ayanamsha?",
        options: [
          { id: "a", label: "Hasta" },
          { id: "b", label: "Chitra" },
          { id: "c", label: "Swati" },
        ],
        correctOptionId: "b",
        explanation: "Chitra spans 23°20′ Virgo to 6°40′ Libra (173°20′–186°40′) right across the 180° Chitra/Spica axis.",
      },
      {
        id: "m5-c3-d2",
        prompt: "Which Nakshatra in Scorpio is ruled by Mitra (god of friendship/devotion) and Saturn, blooming like a lotus in difficult water?",
        options: [
          { id: "a", label: "Anuradha" },
          { id: "b", label: "Jyeshtha" },
          { id: "c", label: "Magha" },
        ],
        correctOptionId: "a",
        explanation: "Anuradha (213°20′–226°40′ Scorpio) carries Radhana Shakti — steadfast devotion, friendship, and calm endurance.",
      },
      {
        id: "m5-c3-d3",
        prompt: "Which Nakshatra spans Leo and Virgo (1 Pada in Leo, 3 in Virgo) and governs marriage alliances & patronage?",
        options: [
          { id: "a", label: "Purva Phalguni" },
          { id: "b", label: "Uttara Phalguni" },
          { id: "c", label: "Swati" },
        ],
        correctOptionId: "b",
        explanation: "Uttara Phalguni (146°40′–160°00′), ruled by Sun and Aryaman, formalizes commitments and steady patronage.",
      },
    ],
  },

  "m5-c4": {
    id: "m5-c4",
    subtitle: "Complete classical profiles of the Third Pariyaya (`240°–360°`, Dhanu through Meena): **Mula, Purva Ashadha, Uttara Ashadha, Shravana, Dhanishta, Shatabhisha, Purva Bhadrapada, Uttara Bhadrapada, and Revati**.",
    sections: [
      {
        id: "m5-c4-table",
        heading: "1. Third Pariyaya Master Profiles (Nakshatras 19–27)",
        blocks: [
          {
            type: "prose",
            text: "The Third Pariyaya moves beyond personal ambition into **root truth, invincible dharma, collective networks, cosmic healing, and safe final crossing**. Opening at the intense `240°` Scorpio→Sagittarius {{term:gandanta|Gandanta}} (**Mula**) and culminating in **Revati** (`360°` Pisces).",
          },
          {
            type: "table",
            caption: "Nakshatras 19–27 (240°–360°): Span, Lord, Deity, Symbol, Shakti & Core Archetype",
            headers: ["#", "Nakshatra (Span)", "Lord • Gana / Nadi / Yoni", "Vedic Deity & Symbol", "Taittiriya Shakti & Psychological Signature"],
            rows: [
              ["19", "**Mula**\n`240°00′–253°20′` (Sg 4)", "Ketu (7y)\nRakshasa • Adi • Shwana", "**Nirriti**\nTied Roots", "*Barhana* (uprooting to rebuild). Goes straight to root causes, philosophical surgery, medicine/roots, fierce honesty."],
              ["20", "**Purva Ashadha**\n`253°20′–266°40′` (Sg 4)", "Venus (20y)\nManushya • Madhya • Vanara", "**Apas (Waters)**\nWinnowing Basket", "*Varchograhana* (invigoration). Invincible early conviction, purifying persuasion, creative flair, refining truth."],
              ["21", "**Uttara Ashadha**\n`266°40′–280°00′` (Sg 1, Cp 3)", "Sun (6y)\nManushya • Antya • Nakula", "**Vishvedevas**\nElephant Tusk", "*Apradhrishya* (unassailable victory). Long-term integrity, civic leadership, enduring partnerships; late-blooming triumph."],
              ["22", "**Shravana**\n`280°00′–293°20′` (Cp 4)", "Moon (10y)\nDeva • Antya • Vanara", "**Vishnu**\nEar / Three Footprints", "*Samhanana* (listening & connecting). Oral scholarship, counseling, languages, media, attentive wisdom."],
              ["23", "**Dhanishta**\n`293°20′–306°40′` (Cp 2, Aq 2)", "Mars (7y)\nRakshasa • Madhya • Simha", "**Ashta Vasus**\nDrum (*Mridanga*)", "*Khyapayitri* (fame & wealth). Rhythm, music, asset prosperity, synchronized teamwork, disciplined ambition."],
              ["24", "**Shatabhisha**\n`306°40′–320°00′` (Aq 4)", "Rahu (18y)\nRakshasa • Adi • Ashwa", "**Varuna**\nEmpty Circle / 100 Stars", "*Bheshaja* (deep healing). 'Hundred physicians' — astronomy, systems/data science, solitary truth-seeking, breaking paradigms."],
              ["25", "**Purva Bhadrapada**\n`320°00′–333°20′` (Aq 3, Pi 1)", "Jupiter (16y)\nManushya • Adi • Simha", "**Aja Ekapada**\nSword / Two-Faced Man", "*Yajamana Udyamana* (rising fire). Radical idealism, intense penance, bridging worldliness and fierce spiritual transformation."],
              ["26", "**Uttara Bhadrapada**\n`333°20′–346°40′` (Pi 4)", "Saturn (19y)\nManushya • Madhya • Gau", "**Ahir Budhnya**\nTwin / Back of Bed", "*Varshodyamana* (deep rain). Wise serenity, grounded mysticism, patient emotional depth, philanthropic stability."],
              ["27", "**Revati**\n`346°40′–360°00′` (Pi 4)", "Mercury (17y)\nDeva • Antya • Gaja", "**Pushan**\nFish / Drum", "*Kshiradyapani* (safe journey & nourishment). Protector of travelers, animals, poetry, gentle closure before rebirth at 0° Ashwini."],
            ],
          },
          {
            type: "callout",
            kind: "shloka",
            title: "Notice the Symmetrical Pairs!",
            body: "The **Phalgunis** (11–12), **Ashadhas** (20–21), and **Bhadrapadas** (25–26) form three *Purva/Uttara* ('Former/Latter') arcs — **Purva** sparks the impulse, while **Uttara** brings enduring maturation!",
          },
        ],
      },
    ],
    drills: [
      {
        id: "m5-c4-d1",
        prompt: "Which Nakshatra is known as 'the hundred physicians' (Varuna, Bheshaja Shakti) and excels at systemic healing and science?",
        options: [
          { id: "a", label: "Shatabhisha" },
          { id: "b", label: "Shravana" },
          { id: "c", label: "Dhanishta" },
        ],
        correctOptionId: "a",
        explanation: "Shatabhisha (306°40′–320°00′ Aquarius, Rahu-ruled) carries Varuna's healing circle and Bheshaja Shakti.",
      },
      {
        id: "m5-c4-d2",
        prompt: "Which Nakshatra opens the Third Pariyaya at 240°00′ Sagittarius with Nirriti's uprooting Shakti?",
        options: [
          { id: "a", label: "Mula" },
          { id: "b", label: "Revati" },
          { id: "c", label: "Purva Ashadha" },
        ],
        correctOptionId: "a",
        explanation: "Mula ('the root') sits at 240°00′–253°20′ Sagittarius right after the Scorpio→Sagittarius Gandanta edge.",
      },
      {
        id: "m5-c4-d3",
        prompt: "Which deity presides over Revati (the 27th and final Nakshatra), protecting safe journeys and nourishing crossings?",
        options: [
          { id: "a", label: "Yama" },
          { id: "b", label: "Pushan" },
          { id: "c", label: "Rudra" },
        ],
        correctOptionId: "b",
        explanation: "Pushan, solar shepherd of paths and journeys, guides Revati at 346°40′–360°00′ Pisces.",
      },
    ],
  },

  "m5-c5": {
    id: "m5-c5",
    subtitle: "Master the three high-precision Nakshatra zones — **Gandanta** knots, the 24 **Pushkara Navamsha** sanctuaries, and the 9-star **Tarabala** cycle — with Lab #5.",
    sections: [
      {
        id: "m5-c5-gandanta",
        heading: "1. Gandanta: The Three Water-to-Fire Karmic Knots",
        blocks: [
          {
            type: "prose",
            text: "{{term:gandanta|Gandanta}} (*Ganda* = knot, *Anta* = end) occurs at the **three exact borders where a Water sign ends AND a Fire sign begins** — matching `core/astro_utils.py:get_gandanta_status()` (`3°20′` = 1 Pada orb on each side!):",
          },
          {
            type: "table",
            caption: "The 3 Canonical Gandanta Junctions (6 Total Padas)",
            headers: ["Water End (Last Pada 3°20′)", "Exact Knot", "Fire Start (First Pada 3°20′)", "Symbolic Theme"],
            rows: [
              ["**Revati P4** (`26°40′–30°00′` Pisces)", "`360° / 0°`", "**Ashwini P1** (`0°00′–3°20′` Aries)", "Total rebirth; leaving oceanic dissolution to spark new life."],
              ["**Ashlesha P4** (`26°40′–30°00′` Cancer)", "`120°`", "**Magha P1** (`0°00′–3°20′` Leo)", "Emotional/psychological entanglement crossing into sovereign identity."],
              ["**Jyeshtha P4** (`26°40′–30°00′` Scorpio)", "`240°`", "**Mula P1** (`0°00′–3°20′` Sagittarius)", "Deep crisis/attachment uprooted toward unvarnished philosophical truth."],
            ],
          },
        ],
      },
      {
        id: "m5-c5-pushkara",
        heading: "2. Pushkara Navamsha (24 Padas) & Pushkara Bhagas",
        blocks: [
          {
            type: "prose",
            text: "{{term:pushkara-navamsha|Pushkara Navamsha}} (*'nourishing lotus pond'*) designates **2 Padas per zodiac sign (`12 × 2 = 24` total)** that regenerate, cushion, and elevate planets placed inside them — notice every single Pushkara Navamsha falls inside a **benefic sign** (Taurus, Cancer, Virgo, Libra, Sagittarius, or Pisces)!",
          },
          {
            type: "table",
            caption: "Canonical 24 Pushkara Navamshas (Matches `core/astro_utils.py:is_pushkara_navamsha`)",
            headers: ["Element Triad", "Signs", "Pushkara Navamshas (Intra-Sign Arcs)", "Resulting D9 Signs"],
            rows: [
              ["**Fire**", "Aries (1), Leo (5), Sagittarius (9)", "**7th** (`20°00′–23°20′`) & **9th** (`26°40′–30°00′`)", "Libra & Sagittarius"],
              ["**Earth**", "Taurus (2), Virgo (6), Capricorn (10)", "**3rd** (`6°40′–10°00′`) & **5th** (`13°20′–16°40′`)", "Pisces & Taurus"],
              ["**Air**", "Gemini (3), Libra (7), Aquarius (11)", "**6th** (`16°40′–20°00′`) & **8th** (`23°20′–26°40′`)", "Pisces & Taurus"],
              ["**Water**", "Cancer (4), Scorpio (8), Pisces (12)", "**1st** (`0°00′–3°20′`) & **3rd** (`6°40′–10°00′`)", "Cancer & Virgo"],
            ],
          },
          {
            type: "prose",
            text: "Even sharper is {{term:pushkara-bhaga|Pushkara Bhaga}} — a single nourishing degree per sign (e.g., `21°` Fire signs, `14°` Earth signs, `24°` Air signs, `7°` Water signs in common classical tables). **Note:** *Gandanta* and *Pushkara* are distinct — water-end `26°40′–30°` is **Gandanta**, while fire-end `26°40′–30°` is **Pushkara**!",
          },
        ],
      },
      {
        id: "m5-c5-tara",
        heading: "3. Tarabala (9-Star Cycle) & Lab #5 Explorer",
        blocks: [
          {
            type: "prose",
            text: "Counting inclusively from your birth Moon's Nakshatra (`1` to `27`) and folding modulo `9` reveals {{term:tarabala|Tarabala}} — the nine repeating resonance qualities used in **Muhurta**, **Gochar**, and **Ashtakoota** matching (`((target − janma + 27) % 27) % 9 + 1`):",
          },
          {
            type: "list",
            items: [
              "**Auspicious Taras:** `1. Janma` (self/vital — mixed in Muhurta, auspicious in basic Ashtakoot), `2. Sampat` (wealth), `4. Kshema` (well-being), `6. Sadhana` (achievement), `8. Mitra` (friend), `9. Ati-Mitra` (great friend).",
              "**Caution Taras:** `3. Vipat` (obstacles/turbulence), `5. Pratyak` (opposition/friction), `7. Naidhana` (endings/loss).",
            ],
          },
          {
            type: "lab",
            labId: "nakshatra_explorer",
          },
          {
            type: "cta_bridge",
            title: "Explore Real Nakshatras & Padas Locally",
            text: "Open TrinetriAI Vedic Studio to compute exact Nakshatra Padas, Pushkara flags, and Vimshottari balances via Swiss Ephemeris.",
            href: "/",
            ctaLabel: "Open Vedic Studio",
          },
        ],
      },
    ],
    drills: [
      {
        id: "m5-c5-d1",
        prompt: "Which three sign transitions create classical Gandanta karmic knots?",
        options: [
          { id: "a", label: "Water → Fire: Pisces→Aries, Cancer→Leo, Scorpio→Sagittarius" },
          { id: "b", label: "Fire → Earth: Aries→Taurus, Leo→Virgo, Sagittarius→Capricorn" },
          { id: "c", label: "Air → Water: Gemini→Cancer, Libra→Scorpio, Aquarius→Pisces" },
        ],
        correctOptionId: "a",
        explanation: "Gandanta happens only where a Water sign dissolves directly into a Fire sign (0°/360°, 120°, 240°), spanning 3°20′ on each side.",
      },
      {
        id: "m5-c5-d2",
        prompt: "Which two Navamshas in any Fire sign (Aries, Leo, Sagittarius) are Pushkara Navamshas?",
        options: [
          { id: "a", label: "1st and 3rd" },
          { id: "b", label: "7th (20°00′–23°20′) and 9th (26°40′–30°00′)" },
          { id: "c", label: "2nd and 4th" },
        ],
        correctOptionId: "b",
        explanation: "Fire signs hit Pushkara in their 7th (Libra D9) and 9th (Sagittarius D9) Navamshas.",
      },
      {
        id: "m5-c5-d3",
        prompt: "In Tarabala counting, which three Taras are classically marked as caution/challenging?",
        options: [
          { id: "a", label: "2 (Sampat), 4 (Kshema), 6 (Sadhana)" },
          { id: "b", label: "3 (Vipat), 5 (Pratyak), 7 (Naidhana)" },
          { id: "c", label: "1 (Janma), 8 (Mitra), 9 (Ati-Mitra)" },
        ],
        correctOptionId: "b",
        explanation: "Vipat (3rd), Pratyak (5th), and Naidhana (7th) are the classic caution stars in both Muhurta and Ashtakoota Tara checks.",
      },
    ],
  },
};
