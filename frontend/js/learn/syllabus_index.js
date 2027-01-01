/**
 * Lightweight curriculum manifest for `/learn` (10 Modules, 44 Enumerated Lessons).
 * Enables instant left-rail search, filtering, and progress tracking WITHOUT eagerly
 * importing any `modules/module_XX.js` file on initial page load.
 */

export const TOTAL_MODULES = 10;
export const TOTAL_LESSONS = 44;

export const SYLLABUS_MODULES = [
  {
    id: "m1",
    number: 1,
    phase: 1,
    isAvailable: true,
    moduleChunk: "./modules/module_01.js",
    title: "Astronomical & Philosophical Foundations",
    shortTitle: "Foundations & Sky",
    lessons: [
      {
        id: "m1-c1",
        title: "What Is Jyotish? Light, Time & Karma",
        readMinutes: 9,
        tags: ["vedanga", "karma", "sanchita", "prarabdha", "kriyamana", "dridha", "desha-kala-patra", "philosophy"],
        terms: ["jyotish", "vedanga", "karma", "sanchita", "prarabdha", "kriyamana", "dridha", "desha-kala-patra"],
      },
      {
        id: "m1-c2",
        title: "Sky Mechanics: Tropical vs. Sidereal & Ayanamsha",
        readMinutes: 12,
        tags: ["ecliptic", "precession", "sayana", "nirayana", "ayanamsha", "lahiri", "raman", "kp", "lab"],
        terms: ["kranti-vritta", "sayana", "nirayana", "ayanamsha", "chitrapaksha", "rashi"],
      },
      {
        id: "m1-c3",
        title: "Space, Time & Janma Panchanga",
        readMinutes: 11,
        tags: ["lagna", "ascendant", "meridian", "mc", "panchanga", "tithi", "vara", "nakshatra", "yoga", "karana"],
        terms: ["lagna", "madhya-lagna", "panchanga", "tithi", "vara", "nakshatra", "nitya-yoga", "karana"],
      },
    ],
  },
  {
    id: "m2",
    number: 2,
    phase: 1,
    isAvailable: true,
    moduleChunk: "./modules/module_02.js",
    title: "The 9 Grahas (Planets) — Complete Anatomy",
    shortTitle: "The 9 Grahas",
    lessons: [
      {
        id: "m2-c1",
        title: "Architecture of the Navagraha",
        readMinutes: 12,
        tags: ["graha", "navagraha", "cabinet", "saumya", "krura", "guna", "tattva", "varna", "karaka", "digbala"],
        terms: ["graha", "navagraha", "saumya", "krura", "triguna", "pancha-tattva", "karaka", "digbala", "chaya-graha"],
      },
      {
        id: "m2-c2",
        title: "Surya (Sun) & Chandra (Moon): The Royal Luminaries",
        readMinutes: 13,
        tags: ["sun", "surya", "moon", "chandra", "luminaries", "paksha", "atman", "manas", "moolatrikona"],
        terms: ["surya", "chandra", "atman", "manas", "paksha-bala", "uchcha", "moolatrikona", "swakshetra"],
      },
      {
        id: "m2-c3",
        title: "Mangala (Mars) & Budha (Mercury): Force & Intellect",
        readMinutes: 12,
        tags: ["mars", "mangala", "mercury", "budha", "senapati", "buddhi", "virgo", "vishesha-drishti"],
        terms: ["mangala", "budha", "buddhi", "drishti", "vishesha-drishti", "paramochcha"],
      },
      {
        id: "m2-c4",
        title: "Guru (Jupiter) & Shukra (Venus): The Two Preceptors",
        readMinutes: 12,
        tags: ["jupiter", "guru", "brihaspati", "venus", "shukra", "dharma", "kama", "ojas", "wisdom"],
        terms: ["guru", "shukra", "dharma", "kama", "ojas", "akasha"],
      },
      {
        id: "m2-c5",
        title: "Shani (Saturn), Rahu & Ketu: Time, Hunger & Liberation",
        readMinutes: 15,
        tags: ["saturn", "shani", "rahu", "ketu", "nodes", "eclipse", "moksha", "lab", "variants"],
        terms: ["shani", "rahu", "ketu", "moksha", "neecha", "asta", "vakri"],
      },
    ],
  },
  {
    id: "m3",
    number: 3,
    phase: 2,
    isAvailable: true,
    moduleChunk: "./modules/module_03.js",
    title: "The 12 Rashis (Zodiac Signs)",
    shortTitle: "The 12 Rashis",
    lessons: [
      {
        id: "m3-c1",
        title: "Architecture of the 12 Rashis",
        readMinutes: 11,
        tags: ["rashi", "element", "modality", "chara", "sthira", "dwiswabhava", "shirshodaya", "prishtodaya", "ubhayodaya", "kala-purusha", "varna"],
        terms: ["rashi", "chara", "sthira", "dwiswabhava", "shirshodaya", "prishtodaya", "ubhayodaya", "kala-purusha", "dhatu-moola-jeeva", "oja-yugma"],
      },
      {
        id: "m3-c2",
        title: "Mesha, Vrishabha, Mithuna & Karka",
        readMinutes: 14,
        tags: ["aries", "taurus", "gemini", "cancer", "mesha", "vrishabha", "mithuna", "karka"],
        terms: ["rashi", "chara", "sthira", "dwiswabhava", "kala-purusha"],
      },
      {
        id: "m3-c3",
        title: "Simha, Kanya, Tula & Vrishchika",
        readMinutes: 14,
        tags: ["leo", "virgo", "libra", "scorpio", "simha", "kanya", "tula", "vrishchika"],
        terms: ["rashi", "shirshodaya", "uchcha", "swakshetra"],
      },
      {
        id: "m3-c4",
        title: "Dhanu, Makara, Kumbha & Meena",
        readMinutes: 15,
        tags: ["sagittarius", "capricorn", "aquarius", "pisces", "dhanu", "makara", "kumbha", "meena", "lab"],
        terms: ["rashi", "prishtodaya", "ubhayodaya", "moksha", "dharma"],
      },
    ],
  },
  {
    id: "m4",
    number: 4,
    phase: 2,
    isAvailable: true,
    moduleChunk: "./modules/module_04.js",
    title: "The 12 Bhavas (Houses) & Chart Geometry",
    shortTitle: "Bhavas & Charts",
    lessons: [
      {
        id: "m4-c1",
        title: "Reading North Diamond vs. South Grid Charts",
        readMinutes: 12,
        tags: ["north", "south", "geometry", "rosetta", "whole-sign", "bhava-madhya", "sandhi", "lab"],
        terms: ["bhava", "lagna", "rashi-tulya-bhava", "bhava-madhya", "bhava-sandhi"],
      },
      {
        id: "m4-c2",
        title: "Structural Groupings of Houses",
        readMinutes: 13,
        tags: ["kendra", "trikona", "dusthana", "upachaya", "maraka", "trishadaya", "panapara", "apoklima", "purushartha"],
        terms: ["kendra", "trikona", "dusthana", "upachaya", "trishadaya", "maraka", "panapara", "apoklima", "purushartha", "artha"],
      },
      {
        id: "m4-c3",
        title: "Houses 1 to 6: Self, Wealth, Effort & Struggle",
        readMinutes: 14,
        tags: ["tanu", "dhana", "sahaja", "sukha", "putra", "ari", "houses", "karaka"],
        terms: ["bhava", "karaka", "dharma", "artha", "kama", "moksha"],
      },
      {
        id: "m4-c4",
        title: "Houses 7 to 12: Bonds, Dharma, Karma & Moksha",
        readMinutes: 14,
        tags: ["yuvati", "randhra", "bhagya", "karma", "labha", "vyaya", "houses", "karaka"],
        terms: ["bhava", "karaka", "dusthana", "moksha", "dharma"],
      },
      {
        id: "m4-c5",
        title: "Bhavat Bhavam, Kala Purusha & Sudarshana Chakra",
        readMinutes: 14,
        tags: ["bhavat-bhavam", "kala-purusha", "sudarshana", "chandra-lagna", "surya-lagna", "derived"],
        terms: ["bhavat-bhavam", "kala-purusha", "sudarshana-chakra", "chandra-lagna", "surya-lagna"],
      },
    ],
  },
  {
    id: "m5",
    number: 5,
    phase: 2,
    isAvailable: true,
    moduleChunk: "./modules/module_05.js",
    title: "The 27 Nakshatras & 108 Padas",
    shortTitle: "Nakshatras",
    lessons: [
      {
        id: "m5-c1",
        title: "Mathematics of the Nakshatra Mandala",
        readMinutes: 12,
        tags: ["nakshatra", "pada", "gana", "nadi", "yoni", "abhijit", "pariyaya", "d9"],
        terms: ["nakshatra", "pada", "gana", "nadi", "yoni", "pariyaya", "abhijit", "shakti"],
      },
      {
        id: "m5-c2",
        title: "First Pariyaya: Ashwini to Ashlesha",
        readMinutes: 16,
        tags: ["ashwini", "bharani", "krittika", "rohini", "mrigashira", "ardra", "punarvasu", "pushya", "ashlesha"],
        terms: ["nakshatra", "pariyaya", "shakti", "pada"],
      },
      {
        id: "m5-c3",
        title: "Second Pariyaya: Magha to Jyeshtha",
        readMinutes: 16,
        tags: ["magha", "purva-phalguni", "uttara-phalguni", "hasta", "chitra", "swati", "vishakha", "anuradha", "jyeshtha"],
        terms: ["nakshatra", "pariyaya", "shakti", "pada"],
      },
      {
        id: "m5-c4",
        title: "Third Pariyaya: Mula to Revati",
        readMinutes: 16,
        tags: ["mula", "purva-ashadha", "uttara-ashadha", "shravana", "dhanishta", "shatabhisha", "purva-bhadrapada", "uttara-bhadrapada", "revati"],
        terms: ["nakshatra", "pariyaya", "shakti", "abhijit"],
      },
      {
        id: "m5-c5",
        title: "Gandanta, Pushkara Navamsha & Tarabala",
        readMinutes: 13,
        tags: ["gandanta", "pushkara", "pushkara-bhaga", "tarabala", "lab"],
        terms: ["gandanta", "pushkara-navamsha", "pushkara-bhaga", "tarabala"],
      },
    ],
  },
  {
    id: "m6",
    number: 6,
    phase: 3,
    isAvailable: false,
    moduleChunk: "./modules/module_06.js",
    title: "Dignity, Friendships & Functional Nature",
    shortTitle: "Dignity & Lagnas",
    lessons: [
      { id: "m6-c1", title: "Essential Dignity: Exaltation, Moolatrikona & Neecha Bhanga", readMinutes: 14, tags: ["exaltation", "moolatrikona", "moon", "mercury", "neechabhanga"], terms: ["uchcha", "moolatrikona", "swakshetra", "neecha"] },
      { id: "m6-c2", title: "Panchadha Maitri: Five-Fold Relationships", readMinutes: 11, tags: ["maitri", "friendship", "tatkalika"], terms: ["panchadha-maitri"] },
      { id: "m6-c3", title: "Special States: Vakri, Asta, Graha Yuddha & Avasthas", readMinutes: 13, tags: ["retrograde", "combust", "graha-yuddha", "avastha"], terms: ["vakri", "asta"] },
      { id: "m6-c4", title: "Functional Nature, Yogakaraka, Kendradhipati & Badhaka", readMinutes: 13, tags: ["yogakaraka", "kendradhipati", "badhaka", "maraka"], terms: ["yogakaraka", "maraka", "badhaka"] },
      { id: "m6-c5", title: "Complete 12-Lagna Functional Blueprint", readMinutes: 18, tags: ["ascendant", "bphs-34", "lagna-matrix"], terms: ["yogakaraka", "badhaka"] },
    ],
  },
  {
    id: "m7",
    number: 7,
    phase: 3,
    isAvailable: false,
    moduleChunk: "./modules/module_07.js",
    title: "Drishti, Conjunctions, Parivartana & Argala",
    shortTitle: "Drishti & Argala",
    lessons: [
      { id: "m7-c1", title: "Parashari Graha Drishti & Vishesha Aspects", readMinutes: 12, tags: ["drishti", "aspect", "vishesha", "nodes"], terms: ["drishti", "vishesha-drishti"] },
      { id: "m7-c2", title: "Yuti, Dispositor Chains & Parivartana Yoga", readMinutes: 11, tags: ["conjunction", "dispositor", "parivartana"], terms: ["yuti"] },
      { id: "m7-c3", title: "Argala & Virodhargala: Planetary Intervention", readMinutes: 10, tags: ["argala", "virodhargala", "intervention"], terms: ["argala"] },
    ],
  },
  {
    id: "m8",
    number: 8,
    phase: 4,
    isAvailable: false,
    moduleChunk: "./modules/module_08.js",
    title: "Shodashavarga (D1–D60) & Mathematical Strength",
    shortTitle: "Vargas & Strength",
    lessons: [
      { id: "m8-c1", title: "Philosophy & Math of the 16 Vargas", readMinutes: 13, tags: ["shodashavarga", "harmonic", "d1-d60"], terms: ["varga"] },
      { id: "m8-c2", title: "Mastering D9 Navamsha & Vargottama", readMinutes: 14, tags: ["d9", "navamsha", "vargottama", "marriage"], terms: ["vargottama", "navamsha"] },
      { id: "m8-c3", title: "Career & Lineage Vargas: D10, D3, D7 & D60", readMinutes: 14, tags: ["d10", "dashamsha", "d3", "d7", "d60"], terms: ["varga"] },
      { id: "m8-c4", title: "Shadbala & Bhava Bala: Six-Fold Strength", readMinutes: 13, tags: ["shadbala", "rupa", "digbala", "cheshta"], terms: ["shadbala", "digbala"] },
      { id: "m8-c5", title: "Ashtakavarga: BAV, SAV (337 Bindus) & Kakshya", readMinutes: 13, tags: ["ashtakavarga", "bav", "sav", "bindu", "kakshya"], terms: ["ashtakavarga"] },
    ],
  },
  {
    id: "m9",
    number: 9,
    phase: 5,
    isAvailable: false,
    moduleChunk: "./modules/module_09.js",
    title: "Predictive Core: Yogas, Doshas, Dashas & Transits",
    shortTitle: "Yogas & Timing",
    lessons: [
      { id: "m9-c1", title: "Classical Yogas: Mahapurusha, Raja, Dhana & Vipareeta", readMinutes: 15, tags: ["yogas", "mahapurusha", "raja-yoga", "dhana-yoga"], terms: ["raja-yoga"] },
      { id: "m9-c2", title: "Doshas & Mandatory Cancellation Rules", readMinutes: 14, tags: ["kuja-dosha", "kemadruma", "kala-sarpa", "kartari"], terms: ["dosha"] },
      { id: "m9-c3", title: "Vimshottari Dasha: 120-Year Karma Timeline", readMinutes: 15, tags: ["vimshottari", "mahadasha", "antardasha", "365.2425"], terms: ["vimshottari", "dasha"] },
      { id: "m9-c4", title: "Gochar Transits, Vedha, Kakshya & Sade Sati", readMinutes: 14, tags: ["gochar", "transit", "vedha", "sade-sati"], terms: ["gochar", "sade-sati"] },
    ],
  },
  {
    id: "m10",
    number: 10,
    phase: 6,
    isAvailable: false,
    moduleChunk: "./modules/module_10.js",
    title: "Multi-System Mastery & Full Chart Synthesis",
    shortTitle: "Jaimini, KP & Cases",
    lessons: [
      { id: "m10-c1", title: "Jaimini Sutras: 7 Chara Karakas, Rashi Drishti & Arudhas", readMinutes: 15, tags: ["jaimini", "atmakaraka", "darakaraka", "arudha", "upapada"], terms: ["chara-karaka", "arudha"] },
      { id: "m10-c2", title: "KP System: Sub-Lords & 4-Step Significators", readMinutes: 14, tags: ["kp", "sub-lord", "placidus", "significator"], terms: ["sub-lord"] },
      { id: "m10-c3", title: "Synastry & Compatibility: Beyond 36-Point Ashtakoot", readMinutes: 13, tags: ["compatibility", "ashtakoot", "synastry", "papa-samya"], terms: ["ashtakoot"] },
      { id: "m10-c4", title: "Sister Branches & Classical Upayas", readMinutes: 12, tags: ["prashna", "muhurta", "varshaphala", "upayas", "remedies"], terms: ["upaya"] },
      { id: "m10-c5", title: "10-Step PAC-D Protocol & Worked Case Studies", readMinutes: 20, tags: ["synthesis", "case-study", "pac-d", "ethics"], terms: ["desha-kala-patra"] },
    ],
  },
];

export function flattenLessons() {
  const flat = [];
  for (const mod of SYLLABUS_MODULES) {
    for (const lesson of mod.lessons) {
      flat.push({ ...lesson, moduleId: mod.id, moduleNumber: mod.number, moduleTitle: mod.title, moduleShortTitle: mod.shortTitle, phase: mod.phase, isAvailable: mod.isAvailable, moduleChunk: mod.moduleChunk });
    }
  }
  return flat;
}

export function findLessonMeta(lessonId) {
  return flattenLessons().find((l) => l.id === lessonId) || null;
}

export function getLiveLessonIds() {
  return flattenLessons().filter((l) => l.isAvailable).map((l) => l.id);
}
