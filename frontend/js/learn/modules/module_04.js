/**
 * Module 4: The 12 Bhavas (Houses) & Chart Geometry (m4-c1 .. m4-c5).
 * Strictly aligned to BPHS Ch. 11, 12–24, 32, 67, Phaladeepika Ch. 15,
 * and TrinetriAI's Whole-Sign + Placidus architecture.
 */

export const MODULE_ID = "m4";

export const LESSONS = {
  "m4-c1": {
    id: "m4-c1",
    subtitle: "Learn to read BOTH North Indian Diamond and South Indian Grid charts effortlessly — plus Whole Sign vs. unequal house cusps — using the interactive Rosetta Stone Trainer.",
    sections: [
      {
        id: "m4-c1-geometry",
        heading: "1. Two Geometries, One Identical Sky",
        blocks: [
          {
            type: "callout",
            kind: "intuition",
            title: "First-Principles Intuition",
            body: "North Indian and South Indian charts carry **100% identical astronomical facts**. North Indian locks the **Houses (Bhavas)** in place and moves the signs; South Indian locks the **Signs (Rashis)** in place and moves the Ascendant marker (`Lagna`).",
          },
          {
            type: "table",
            caption: "Side-by-Side Comparison: North Diamond vs. South Grid",
            headers: ["Feature", "North Indian Diamond", "South Indian Grid"],
            rows: [
              ["**What stays fixed?**", "**Houses 1–12** (H1 is always top center diamond)", "**Signs 1–12** (Mesha top-row col 2; Meena top-left corner)"],
              ["**Direction of flow**", "**Anti-clockwise** (`H1 → H2 → H3 … H12`)", "**Clockwise** (`Meena → Mesha → Vrishabha …`)"],
              ["**How to find Lagna?**", "Always top-center diamond (`H1`); its sign number sits inside", "Look for the diagonal double-slash corner marker"],
              ["**Numbers inside boxes**", "Sign IDs (`1`=Mesha .. `12`=Meena)", "Often omitted; signs are known by fixed cell position"],
              ["**Best mental superpower**", "Instant eye for **Kendras, Trikonas & Yogas**", "Instant eye for **Sign Exaltations & Transits**"],
            ],
          },
          {
            type: "lab",
            labId: "rosetta_stone",
          },
        ],
      },
      {
        id: "m4-c1-systems",
        heading: "2. Whole Sign vs. Unequal House Systems",
        blocks: [
          {
            type: "prose",
            text: "Even before interpreting houses, know **which house system** a technique expects:",
          },
          {
            type: "list",
            items: [
              "**{{term:rashi-tulya-bhava|Rashi Tulya Bhava}} (Whole Sign):** The entire sign rising at birth is House 1, the entire next sign is House 2, etc. Standard for **Parashari Yogas, Vargas, Functional Nature, Ashtakavarga, and Jaimini** in TrinetriAI.",
              "**Sripathi / Bhava Chalit (Unequal):** Defines each house peak at {{term:bhava-madhya|Bhava Madhya}} (house center) and border seam at {{term:bhava-sandhi|Bhava Sandhi}}. Used to check whether a planet near a sign edge shifts into an adjacent house arena.",
              "**Placidus Cusps:** Primary quadrant cusp system required for **Krishnamurti Paddhati (KP)** Sub-Lords and 4-Fold Significators (`engines/kp.py`).",
            ],
          },
          {
            type: "callout",
            kind: "variant",
            title: "Classical Variants — Rashi vs. Bhava Chalit",
            body: "Planets near `0°–2°` or `28°–30°` sometimes shift houses in Sripathi/Placidus. Classical Parashari keeps **sign lordship, dignity, and yogas** anchored in Whole Sign (**Rashi**), while inspecting **Bhava Chalit** as a secondary check for outer event delivery.",
          },
        ],
      },
    ],
    drills: [
      {
        id: "m4-c1-d1",
        prompt: "In a North Indian Diamond chart, where is House 1 (Lagna) located?",
        options: [
          { id: "a", label: "It moves clockwise depending on the rising sign" },
          { id: "b", label: "Always the top-center diamond, with the rising sign's number written inside" },
          { id: "c", label: "Always the bottom-right corner" },
        ],
        correctOptionId: "b",
        explanation: "North Indian charts fix the 12 house polygons (H1 top-center, flowing anti-clockwise) and rotate the sign numbers inside them.",
      },
      {
        id: "m4-c1-d2",
        prompt: "If a South Indian chart has the diagonal Lagna slash inside the fixed Aquarius (Kumbha) cell, which fixed cell becomes House 4?",
        options: [
          { id: "a", label: "Taurus (Vrishabha) — counting 4 signs clockwise including Aquarius" },
          { id: "b", label: "Scorpio (Vrishchika)" },
          { id: "c", label: "Capricorn (Makara)" },
        ],
        correctOptionId: "a",
        explanation: "Inclusive clockwise count: 1=Aquarius, 2=Pisces, 3=Aries, 4=Taurus (Vrishabha).",
      },
      {
        id: "m4-c1-d3",
        prompt: "Which house system is strictly used by Krishnamurti Paddhati (KP) inside TrinetriAI?",
        options: [
          { id: "a", label: "Whole Sign (Rashi Tulya)" },
          { id: "b", label: "Placidus cusps" },
          { id: "c", label: "Equal House from Moon" },
        ],
        correctOptionId: "b",
        explanation: "KP relies on Placidus unequal cuspal longitudes to assign Cuspal Sub-Lords (CSLs) and 4-fold significators.",
      },
    ],
  },

  "m4-c2": {
    id: "m4-c2",
    subtitle: "Memorize the geometry of power: Kendras, Trikonas, Dusthanas, Upachayas, Trishadayas, Marakas, Panapara, Apoklima, and the four Purushartha trines.",
    sections: [
      {
        id: "m4-c2-groups",
        heading: "1. The Essential House Classifications",
        blocks: [
          {
            type: "prose",
            text: "Every {{term:bhava|Bhava}} belongs to overlapping architectural families. Once these groupings click, **functional nature**, **Yogakarakas**, and **Raja Yogas** become transparent arithmetic instead of rote memorization!",
          },
          {
            type: "table",
            caption: "Complete Structural Families of the 12 Bhavas",
            headers: ["Group", "Houses", "Classical Epithet & Operative Meaning"],
            rows: [
              ["**{{term:kendra|Kendras}}** (Angles)", "1, 4, 7, 10", "*Vishnu Sthanas* — pillars of action, visibility, stability, and concrete execution."],
              ["**{{term:trikona|Trikonas}}** (Trines)", "1, 5, 9", "*Lakshmi Sthanas* — grace, intelligence, dharma, fortune. (H1 is **both** Kendra & Trikona!)"],
              ["**{{term:dusthana|Dusthanas}}** (*Trika*)", "6, 8, 12", "Houses of resistance, crisis, hidden transformation, service, loss & release."],
              ["**{{term:upachaya|Upachayas}}** (Growth)", "3, 6, 10, 11", "Improve steadily with age, effort, and skill — natural malefics often excel here!"],
              ["**{{term:trishadaya|Trishadayas}}**", "3, 6, 11", "Desire-driven Upachayas whose lords generate ambition, rivalry, and functional friction."],
              ["**{{term:maraka|Marakas}}**", "2, 7", "12th-from-3rd (longevity) and 12th-from-8th (longevity) — chapter-ending & transition houses."],
              ["**{{term:panapara|Panapara}}** (Succedent)", "2, 5, 8, 11", "Consolidate resources, sustain output, and follow through after Kendra initiation."],
              ["**{{term:apoklima|Apoklima}}** (Cadent)", "3, 6, 9, 12", "Adaptive, learning, mobile, and distributive arenas transitioning toward the next Kendra."],
            ],
          },
        ],
      },
      {
        id: "m4-c2-purushartha",
        heading: "2. The Four Purushartha Trines (Aims of Life)",
        blocks: [
          {
            type: "key_grid",
            items: [
              {
                kicker: "Fire Trine • Houses 1, 5, 9",
                title: "{{term:dharma|Dharma}} — Purpose & Law",
                body: "Identity (1), creative merit (5), higher ethics & grace (9). Why are you here?",
              },
              {
                kicker: "Earth Trine • Houses 2, 6, 10",
                title: "{{term:artha|Artha}} — Wealth & Work",
                body: "Resources & speech (2), daily craft/service (6), public vocation (10). How do you sustain life?",
              },
              {
                kicker: "Air Trine • Houses 3, 7, 11",
                title: "{{term:kama|Kama}} — Desire & Bond",
                body: "Curiosity & effort (3), committed partnership (7), community & fulfilled gains (11). What connects you?",
              },
              {
                kicker: "Water Trine • Houses 4, 8, 12",
                title: "{{term:moksha|Moksha}} — Peace & Release",
                body: "Inner sanctuary (4), deep ego-alchemy (8), complete liberation (12). Where do you find peace?",
              },
            ],
          },
          {
            type: "callout",
            kind: "trap",
            title: "Common Beginner Trap — Demonizing Dusthanas",
            body: "Houses 6, 8, and 12 are **not** 'bad luck zones'. Doctors, lawyers, and elite troubleshooters thrive on **6th house** problem-solving; scientists, surgeons, and psychologists rely on **8th house** depth; global remote workers, artists, and contemplatives blossom in **12th house** solitude and foreign reach.",
          },
        ],
      },
    ],
    drills: [
      {
        id: "m4-c2-d1",
        prompt: "Which single house is simultaneously BOTH a Kendra (Vishnu Sthana) AND a Trikona (Lakshmi Sthana)?",
        options: [
          { id: "a", label: "House 10 (Karma)" },
          { id: "b", label: "House 1 (Lagna / Tanu)" },
          { id: "c", label: "House 9 (Bhagya)" },
        ],
        correctOptionId: "b",
        explanation: "House 1 anchors both Kendras (1, 4, 7, 10) and Trikonas (1, 5, 9), making the Lagna lord a perennial pillar of protection.",
      },
      {
        id: "m4-c2-d2",
        prompt: "Why are Houses 2 and 7 classically designated as Maraka (chapter-ending) houses?",
        options: [
          { id: "a", label: "Because they are 12th (loss) from the two longevity houses — 3rd and 8th" },
          { id: "b", label: "Because they are Dusthana houses" },
          { id: "c", label: "Because they are ruled by Saturn" },
        ],
        correctOptionId: "a",
        explanation: "Ayur (longevity) resides in H8 and H3 (8th-from-8th). Counting 12th from H3 gives H2; counting 12th from H8 gives H7.",
      },
      {
        id: "m4-c2-d3",
        prompt: "Which three houses form the Artha (material sustainability & work) Purushartha trine?",
        options: [
          { id: "a", label: "Houses 1, 5, 9" },
          { id: "b", label: "Houses 2, 6, 10" },
          { id: "c", label: "Houses 4, 8, 12" },
        ],
        correctOptionId: "b",
        explanation: "Artha spans H2 (accumulated wealth), H6 (service/daily work), and H10 (career/reputation). (Dharma = 1-5-9; Kama = 3-7-11; Moksha = 4-8-12.)",
      },
    ],
  },

  "m4-c3": {
    id: "m4-c3",
    subtitle: "The personal foundation half of the chart (`H1–H6`): body, wealth, courage, home, creative merit, and daily problem-solving — with classical Karakas.",
    sections: [
      {
        id: "m4-c3-table",
        heading: "1. Deep Anatomy of Houses 1 to 6",
        blocks: [
          {
            type: "prose",
            text: "Notice how each house separates **living significations** (people connected to it) from **non-living significations** (objects, environments, inner faculties). Keep the {{term:karaka|Naisargika Bhava Karakas}} (*BPHS Ch. 32 / Phaladeepika Ch. 15*) beside every house reading:",
          },
          {
            type: "table",
            caption: "Houses 1–6: Classical Names, Karakas & Dual Significations",
            headers: ["House", "Sanskrit Name", "Bhava Karaka(s)", "Living Significations", "Non-Living / Inner Arenas"],
            rows: [
              ["**H1**", "*Tanu Bhava*", "Sun (Surya)", "Self, physical body", "Constitution, head, vitality, temperament, visible personality, life direction."],
              ["**H2**", "*Dhana / Kutumba*", "Jupiter (Guru)", "Early family, clan", "Liquid wealth, speech, voice, food habits, education basics, right/left eye (M/F)."],
              ["**H3**", "*Sahaja / Parakrama*", "Mars (Mangala)", "Younger siblings, peers", "Initiative, hands/skills, writing, short trips, media, daily courage."],
              ["**H4**", "*Sukha / Matru*", "Moon, Mercury", "Mother, domestic circle", "Inner peace (*Sukha*), home, land, vehicles, foundational schooling, chest/heart."],
              ["**H5**", "*Putra / Purva Punya*", "Jupiter (Guru)", "Children, students", "Creative intelligence, *mantra*, romance/affection, speculation, past-life merit."],
              ["**H6**", "*Ari / Roga / Runa*", "Mars, Saturn", "Rivals, patients, pets, staff", "Daily work & service, health recovery, debts, litigation, competitive grit."],
            ],
          },
          {
            type: "callout",
            kind: "intuition",
            title: "Why Both Mars & Saturn Signify House 6",
            body: "House 6 deals with **active combat/competition** (Mars: surgery, victory over rivals, acute inflammation) and **chronic endurance/service** (Saturn: debt repayment, disciplined routines, persistent ailments).",
          },
        ],
      },
    ],
    drills: [
      {
        id: "m4-c3-d1",
        prompt: "Which two planets serve as classical Bhava Karakas for House 4 (home, mother, education & contentment)?",
        options: [
          { id: "a", label: "Moon (mother, Sukha) and Mercury (foundational learning)" },
          { id: "b", label: "Mars and Saturn" },
          { id: "c", label: "Sun and Rahu" },
        ],
        correctOptionId: "a",
        explanation: "Per Phaladeepika Ch. 15, Moon signifies mother and inner happiness (Sukha), while Mercury signifies learning/education linked with H4.",
      },
      {
        id: "m4-c3-d2",
        prompt: "Which house governs younger siblings, hands-on skills, short travel, and writing/communication courage?",
        options: [
          { id: "a", label: "House 2 (Dhana)" },
          { id: "b", label: "House 3 (Sahaja / Parakrama)" },
          { id: "c", label: "House 11 (Labha)" },
        ],
        correctOptionId: "b",
        explanation: "H3 (Sahaja/Parakrama) rules younger siblings, initiative, writing, and crafts; elder siblings belong to H11 (Labha).",
      },
      {
        id: "m4-c3-d3",
        prompt: "A strong Mars placed in House 6 (an Upachaya house) classically indicates what?",
        options: [
          { id: "a", label: "Capacity to overcome rivals, excel in competitive or technical problem-solving, and build stamina" },
          { id: "b", label: "Guaranteed lifelong defeat" },
          { id: "c", label: "No ability to work hard" },
        ],
        correctOptionId: "a",
        explanation: "Natural malefics (like Mars/Saturn) often perform splendidly in Upachaya H6 by crushing obstacles and powering disciplined execution.",
      },
    ],
  },

  "m4-c4": {
    id: "m4-c4",
    subtitle: "The public, relational, and transcendent half (`H7–H12`): committed bonds, transformation, Dharma, career zenith, gains, and release.",
    sections: [
      {
        id: "m4-c4-table",
        heading: "1. Deep Anatomy of Houses 7 to 12",
        blocks: [
          {
            type: "table",
            caption: "Houses 7–12: Classical Names, Karakas & Dual Significations",
            headers: ["House", "Sanskrit Name", "Bhava Karaka(s)", "Living Significations", "Non-Living / Inner Arenas"],
            rows: [
              ["**H7**", "*Yuvati / Kalatra*", "Venus (Shukra)", "Spouse, business partners, clients", "Marriage, legal contracts, trade, public mirror, distant travel out."],
              ["**H8**", "*Randhra / Ayur*", "Saturn (Shani)", "In-laws, researchers", "Longevity (*Ayus*), sudden shifts, inheritance, joint finances, occult/depth inquiry."],
              ["**H9**", "*Dharma / Bhagya*", "Jupiter, Sun", "Father, Guru/mentors", "Ethics, higher wisdom, fortune (*Bhagya*), pilgrimage, long international travel."],
              ["**H10**", "*Karma / Rajya*", "Sun, Mercury, Jupiter, Saturn", "Leaders, bosses, society", "Vocation, public authority, legacy, reputation, visible actions in the world."],
              ["**H11**", "*Labha*", "Jupiter (Guru)", "Elder siblings, friends, allies", "Income, return on career, fulfilled aspirations, networks & communities."],
              ["**H12**", "*Vyaya / Moksha*", "Saturn (Shani)", "Foreigners, monks, retreats", "Expenses, sleep & dreams, hospitals/ashrams, foreign residence, surrender, {{term:moksha|Moksha}}."],
            ],
          },
          {
            type: "callout",
            kind: "master",
            title: "Why House 10 Has FOUR Classical Karakas",
            body: "Per *Phaladeepika Ch. 15*, career success requires four distinct energies simultaneously: **Sun** (authority & visibility), **Mercury** (commerce & intellect), **Jupiter** (ethical wisdom & scale), and **Saturn** (consistent labor & execution). Inspect all four alongside the 10th lord and D10 Dashamsha!",
          },
          {
            type: "callout",
            kind: "variant",
            title: "Classical Variants — Father: House 9 vs. House 10",
            body: "Most North Indian Parashari lineages (and **TrinetriAI's primary curriculum**) assign **father to House 9** (Dharma, lineage, Guru) with **Sun** as natural Karaka. Some South Indian/Jaimini traditions examine **House 10** for father (7th-from-4th = mother's spouse). Masters cross-check **both** H9/H10 and Sun!",
          },
        ],
      },
    ],
    drills: [
      {
        id: "m4-c4-d1",
        prompt: "Per Phaladeepika Ch. 15, which four planets are ALL classical Bhava Karakas for House 10 (Karma / Career)?",
        options: [
          { id: "a", label: "Moon, Venus, Mars, Rahu" },
          { id: "b", label: "Sun, Mercury, Jupiter, and Saturn" },
          { id: "c", label: "Sun, Moon, Mars, and Ketu" },
        ],
        correctOptionId: "b",
        explanation: "Authority (Sun), commerce/skill (Mercury), wisdom (Jupiter), and sustained labor (Saturn) jointly govern the 10th house of vocation.",
      },
      {
        id: "m4-c4-d2",
        prompt: "Which house governs elder siblings, social networks, income, and fulfilled desires?",
        options: [
          { id: "a", label: "House 11 (Labha)" },
          { id: "b", label: "House 3 (Sahaja)" },
          { id: "c", label: "House 12 (Vyaya)" },
        ],
        correctOptionId: "a",
        explanation: "House 11 (Labha) is gains/returns on House 10 effort, elder siblings, and allied networks.",
      },
      {
        id: "m4-c4-d3",
        prompt: "Which classical perspective accurately frames House 8 (Randhra / Ayur)?",
        options: [
          { id: "a", label: "Solely sudden misfortune with no constructive value" },
          { id: "b", label: "Longevity, deep transformation, shared resources, inheritance, and investigative/occult insight" },
          { id: "c", label: "Short local errands and younger siblings" },
        ],
        correctOptionId: "b",
        explanation: "H8 is a powerful depth chamber supporting longevity, regenerative psychology, joint wealth, and breakthrough research.",
      },
    ],
  },

  "m4-c5": {
    id: "m4-c5",
    subtitle: "Unlock the three master lenses of classical chart reading: Bhavat Bhavam derived houses, Kala Purusha overlay, and the Three-Eyed Sudarshana Chakra.",
    sections: [
      {
        id: "m4-c5-bhavat",
        heading: "1. Bhavat Bhavam: 'From the House, to That House'",
        blocks: [
          {
            type: "prose",
            text: "{{term:bhavat-bhavam|Bhavat Bhavam}} (*'from the house, to that same house'*) reveals why two houses form an inseparable mirror. To find a house's secondary amplifier, count **N houses forward from House N** (`((N + N − 2) % 12) + 1`).",
          },
          {
            type: "table",
            caption: "High-Leverage Bhavat Bhavam Mirrors & Relative Houses",
            headers: ["Derived Relationship", "House Math", "Real-World Meaning"],
            rows: [
              ["**5th from 5th**", "`H5 → H9`", "Higher intelligence, past-life merit, and Dharma deepen into fortune & wisdom (**H9**)."],
              ["**8th from 8th**", "`H8 → H3`", "Why **H3** is a secondary longevity (*Ayur*) house — vitality and will to survive!"],
              ["**10th from 10th**", "`H10 → H7`", "Public reach & trade partnerships (**H7**) are the outward visibility of career (**H10**)."],
              ["**4th from 4th**", "`H4 → H7`", "Why home peace (**H4**) matures into partnership harmony (**H7**), and mother's property."],
              ["**2nd from 9th**", "`H9 → H10`", "Father's (**H9**) resources & livelihood show up in **H10**."],
              ["**12th from 1st**", "`H1 → H12`", "Sleep, solitude, and letting go (**H12**) refresh the physical self (**H1**)."],
            ],
          },
        ],
      },
      {
        id: "m4-c5-kalapurusha",
        heading: "2. Overlaying Kala Purusha Onto Any Natal Lagna",
        blocks: [
          {
            type: "prose",
            text: "Every natal house blends **two layers**: the natal house theme from *Lagna* AND the archetypal {{term:kala-purusha|Kala Purusha}} sign occupying it. For a **Makara (Capricorn) Lagna**, House 4 holds **Mesha (Aries)** — so domestic peace and home matters (*H4*) carry energetic, independent, fast-moving Mars/Aries undertones (*Kala Purusha H1*)!",
          },
        ],
      },
      {
        id: "m4-c5-sudarshana",
        heading: "3. The Trinetri Lens: Sudarshana Chakra (BPHS Ch. 67)",
        blocks: [
          {
            type: "prose",
            text: "Why is this studio named **Trinetri** (*Three Eyes*)? In *BPHS Ch. 67*, sage Parashara teaches the {{term:sudarshana-chakra|Sudarshana Chakra}} — reading every chart **simultaneously from three concentric Ascendants**:",
          },
          {
            type: "key_grid",
            items: [
              {
                kicker: "Eye 1 • Physical Body & Events",
                title: "{{term:lagna|Lagna}} (Ascendant)",
                body: "Objective material circumstances, body, timing of outer milestones, and visible action.",
              },
              {
                kicker: "Eye 2 • Mind & Lived Feeling",
                title: "{{term:chandra-lagna|Chandra Lagna}} (Moon)",
                body: "How events actually *feel* inside consciousness — mental steadiness, relationships, and emotional weather.",
              },
              {
                kicker: "Eye 3 • Soul & Authority",
                title: "{{term:surya-lagna|Surya Lagna}} (Sun)",
                body: "Core purpose, integrity, career command, vitality, and enduring dharma across decades.",
              },
            ],
          },
          {
            type: "cta_bridge",
            title: "Practice Switching Houses Live in a Real Chart",
            text: "Open TrinetriAI Vedic Studio to toggle North Diamond / South Grid and inspect Lagna, Moon, and Sun placements instantaneously.",
            href: "/",
            ctaLabel: "Open Vedic Studio",
          },
        ],
      },
    ],
    drills: [
      {
        id: "m4-c5-d1",
        prompt: "Using Bhavat Bhavam, which house is the 5th-from-5th amplifying intelligence and Purva Punya?",
        options: [
          { id: "a", label: "House 9 (Dharma / Bhagya)" },
          { id: "b", label: "House 10 (Karma)" },
          { id: "c", label: "House 11 (Labha)" },
        ],
        correctOptionId: "a",
        explanation: "Count 5 inclusively from H5: 5, 6, 7, 8, 9 → House 9 (Dharma/Bhagya) is the Bhavat Bhavam mirror of House 5.",
      },
      {
        id: "m4-c5-d2",
        prompt: "Which THREE reference points form the classical Sudarshana Chakra (BPHS Ch. 67)?",
        options: [
          { id: "a", label: "Lagna, Rahu, and Ketu" },
          { id: "b", label: "Lagna (body), Chandra Lagna (mind), and Surya Lagna (soul)" },
          { id: "c", label: "Mars, Jupiter, and Saturn" },
        ],
        correctOptionId: "b",
        explanation: "Sudarshana Chakra aligns Lagna, Moon, and Sun as three concentric Ascendants so events are judged physically, emotionally, and spiritually.",
      },
      {
        id: "m4-c5-d3",
        prompt: "In Bhavat Bhavam, why is House 3 also examined alongside House 8 for longevity (Ayur)?",
        options: [
          { id: "a", label: "House 3 is the 8th-from-8th house" },
          { id: "b", label: "House 3 is opposite House 8" },
          { id: "c", label: "House 3 is ruled by Saturn in every chart" },
        ],
        correctOptionId: "a",
        explanation: "Counting 8 inclusively from H8: 8, 9, 10, 11, 12, 1, 2, 3 → House 3 mirrors House 8.",
      },
    ],
  },
};
