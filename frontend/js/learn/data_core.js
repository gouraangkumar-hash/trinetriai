/**
 * Thin data loader & accessor over the generated `frontend/data/learn_constants.json`.
 * Contains zero duplicated astrological tables — all truth originates in Python engines.
 */

const CONSTANTS_STATIC_URL = "/static/data/learn_constants.json?v=1.1.0";
const CONSTANTS_API_URL = "/api/learn/constants";

let _cachedConstants = null;

export const GRAHA_SANSKRIT_NAMES = {
  Sun: "Surya",
  Moon: "Chandra",
  Mars: "Mangala",
  Mercury: "Budha",
  Jupiter: "Guru",
  Venus: "Shukra",
  Saturn: "Shani",
  Rahu: "Rahu",
  Ketu: "Ketu",
};

export async function loadLearnConstants() {
  if (_cachedConstants) return _cachedConstants;
  let response = await fetch(CONSTANTS_STATIC_URL);
  if (!response.ok) {
    response = await fetch(CONSTANTS_API_URL);
  }
  if (!response.ok) {
    throw new Error(`Unable to load learn constants (HTTP ${response.status}).`);
  }
  _cachedConstants = await response.json();
  return _cachedConstants;
}

export function getConstantsSync() {
  if (!_cachedConstants) {
    throw new Error("Learn constants have not been loaded yet.");
  }
  return _cachedConstants;
}

export function getSignById(signId, constants = _cachedConstants) {
  return constants.zodiac_signs[signId - 1] || null;
}

export function formatSignName(signId, signMode = "sanskrit", constants = _cachedConstants) {
  const s = getSignById(signId, constants);
  if (!s) return "";
  return signMode === "english" ? s.english_name : s.sanskrit_name;
}

export function formatPlanetName(planetEn, signMode = "sanskrit") {
  if (signMode === "english") return planetEn;
  const sk = GRAHA_SANSKRIT_NAMES[planetEn];
  return sk ? sk : planetEn;
}

export function formatPlanetDual(planetEn) {
  const sk = GRAHA_SANSKRIT_NAMES[planetEn];
  if (!sk || sk === planetEn) return planetEn;
  return `${sk} (${planetEn})`;
}

export function getPlanetShortLabel(planetEn, signMode = "sanskrit") {
  const mapEn = {
    Sun: "Su", Moon: "Mo", Mars: "Ma", Mercury: "Me",
    Jupiter: "Ju", Venus: "Ve", Saturn: "Sa", Rahu: "Ra", Ketu: "Ke",
  };
  const mapSk = {
    Sun: "Sy", Moon: "Ch", Mars: "Ma", Mercury: "Bu",
    Jupiter: "Gu", Venus: "Sk", Saturn: "Sh", Rahu: "Ra", Ketu: "Ke",
  };
  return (signMode === "english" ? mapEn : mapSk)[planetEn] || planetEn.slice(0, 2);
}

export function getDignitySummaryForPlanet(planet, signMode = "sanskrit", constants = _cachedConstants) {
  const d = constants.dignity;
  const exSign = d.exaltation_signs[planet];
  const exDeg = d.deep_exaltation_degrees[planet];
  const debSign = d.debilitation_signs[planet];
  const debDeg = d.deep_debilitation_degrees[planet];
  const ownList = d.own_signs[planet] || [];
  const mt = d.moolatrikona_ranges[planet] || null;

  return {
    exaltationSignId: exSign,
    exaltationLabel: `${formatSignName(exSign, signMode, constants)} (${exDeg}°)`,
    debilitationSignId: debSign,
    debilitationLabel: `${formatSignName(debSign, signMode, constants)} (${debDeg}°)`,
    ownSignIds: ownList,
    ownLabels: ownList.map((id) => formatSignName(id, signMode, constants)),
    moolatrikona: mt
      ? {
          signId: mt.sign_id,
          label: `${formatSignName(mt.sign_id, signMode, constants)} ${mt.min_deg}°–${mt.max_deg}°`,
          minDeg: mt.min_deg,
          maxDeg: mt.max_deg,
        }
      : null,
  };
}
