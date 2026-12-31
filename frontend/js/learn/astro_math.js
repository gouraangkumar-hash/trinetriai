/**
 * Pure engine-parity astrological math utilities for `/learn` interactive labs.
 * Zero DOM dependencies so pytest can import and boundary-test this module directly in Node.
 * Every formula matches `core/astro_utils.py`, `engines/dignity.py`,
 * `engines/friendships.py`, and `engines/parashari.py` exactly.
 */

export const NAKSHATRA_ARC_DEG = 360.0 / 27.0;
export const PADA_ARC_DEG = NAKSHATRA_ARC_DEG / 4.0;
export const TOTAL_VIMSHOTTARI_YEARS = 120;
export const DAYS_PER_SOLAR_YEAR = 365.2425;

function pyFloorDiv(a, b) {
  // Matches Python's exact IEEE-754 `a // b` behavior at exact boundary points like 50.0°
  const rem = a % b;
  const adjustedRem = rem < 0 ? rem + b : rem;
  return Math.round((a - adjustedRem) / b);
}

export function normalizeDegrees(degrees) {
  const r = degrees % 360.0;
  return r < 0 ? r + 360.0 : r;
}

export function decimalToDms(decimalDeg) {
  const isNegative = decimalDeg < 0;
  const absDeg = Math.abs(decimalDeg);
  let d = Math.floor(absDeg);
  const remMin = (absDeg - d) * 60.0;
  let m = Math.floor(remMin);
  let s = (remMin - m) * 60.0;

  if (Number(s.toFixed(2)) >= 60.0) {
    s = 0.0;
    m += 1;
    if (m >= 60) {
      m = 0;
      d += 1;
    }
  }

  const sDisp = Number(s.toFixed(2));
  const prefix = isNegative ? "-" : "";
  const formatted = `${prefix}${d}° ${String(m).padStart(2, "0")}' ${sDisp.toFixed(2).padStart(5, "0")}"`;
  return {
    degrees: isNegative ? -d : d,
    minutes: m,
    seconds: Number(s.toFixed(4)),
    formatted,
  };
}

export function intraSignToDms(intraDeg) {
  const res = decimalToDms(intraDeg);
  if (res.degrees >= 30) {
    return {
      degrees: 29,
      minutes: 59,
      seconds: 59.99,
      formatted: `29° 59' 59.99"`,
    };
  }
  return res;
}

export function getSignPlacement(longitude, constants) {
  const lonNorm = normalizeDegrees(longitude);
  const signId = Math.floor(lonNorm / 30.0) + 1;
  const intraSignDeg = lonNorm % 30.0;
  const signInfo = constants.zodiac_signs[signId - 1];
  return {
    id: signInfo.id,
    sanskrit_name: signInfo.sanskrit_name,
    english_name: signInfo.english_name,
    lord: signInfo.lord,
    element: signInfo.element,
    modality: signInfo.modality,
    intra_sign_degree: intraSignDeg,
    dms: intraSignToDms(intraSignDeg),
  };
}

export function getNakshatraPlacement(longitude, constants) {
  const lonNorm = normalizeDegrees(longitude);
  let nakIdx = pyFloorDiv(lonNorm, NAKSHATRA_ARC_DEG) + 1;
  if (nakIdx > 27) nakIdx = 27;

  const nakInfo = constants.nakshatras[nakIdx - 1];
  let elapsedInNak = lonNorm - (nakIdx - 1) * NAKSHATRA_ARC_DEG;
  if (elapsedInNak < 0) elapsedInNak = 0.0;

  let pada = pyFloorDiv(elapsedInNak, PADA_ARC_DEG) + 1;
  if (pada > 4) pada = 4;

  const elapsedFraction = elapsedInNak / NAKSHATRA_ARC_DEG;
  const padaStart = (nakIdx - 1) * NAKSHATRA_ARC_DEG + (pada - 1) * PADA_ARC_DEG;
  return {
    id: nakInfo.id,
    sanskrit_name: nakInfo.sanskrit_name,
    lord: nakInfo.lord,
    dasha_years: nakInfo.dasha_years,
    pada,
    elapsed_degrees: elapsedInNak,
    elapsed_fraction: elapsedFraction,
    pada_start_deg: padaStart,
    pada_end_deg: padaStart + PADA_ARC_DEG,
  };
}

export function calculateVargaSign(longitude, vargaType) {
  const lonNorm = normalizeDegrees(longitude);
  const rashiSign = Math.floor(lonNorm / 30.0) + 1;
  const intraDeg = lonNorm % 30.0;
  const isOdd = rashiSign % 2 !== 0;

  let targetSignId;
  let targetIntraDeg;

  if (vargaType === "D1") {
    targetSignId = rashiSign;
    targetIntraDeg = intraDeg;
  } else if (vargaType === "D2") {
    const part = Math.floor(intraDeg / 15.0);
    if (isOdd) {
      targetSignId = part === 0 ? 5 : 4;
    } else {
      targetSignId = part === 0 ? 4 : 5;
    }
    targetIntraDeg = (intraDeg % 15.0) * 2.0;
  } else if (vargaType === "D3") {
    const part = Math.floor(intraDeg / 10.0);
    targetSignId = ((rashiSign - 1 + part * 4) % 12) + 1;
    targetIntraDeg = (intraDeg % 10.0) * 3.0;
  } else if (vargaType === "D4") {
    const part = Math.min(Math.floor(intraDeg / 7.5), 3);
    targetSignId = ((rashiSign - 1 + part * 3) % 12) + 1;
    targetIntraDeg = (intraDeg % 7.5) * 4.0;
  } else if (vargaType === "D7") {
    const step = 30.0 / 7.0;
    const part = Math.min(Math.floor(intraDeg / step), 6);
    targetSignId = isOdd
      ? ((rashiSign - 1 + part) % 12) + 1
      : ((rashiSign - 1 + 6 + part) % 12) + 1;
    targetIntraDeg = (intraDeg % step) * 7.0;
  } else if (vargaType === "D9") {
    const step = 30.0 / 9.0;
    const part = Math.min(Math.floor(intraDeg / step), 8);
    let startSign;
    if (rashiSign === 1 || rashiSign === 5 || rashiSign === 9) {
      startSign = 1;
    } else if (rashiSign === 2 || rashiSign === 6 || rashiSign === 10) {
      startSign = 10;
    } else if (rashiSign === 3 || rashiSign === 7 || rashiSign === 11) {
      startSign = 7;
    } else {
      startSign = 4;
    }
    targetSignId = ((startSign - 1 + part) % 12) + 1;
    targetIntraDeg = (intraDeg % step) * 9.0;
  } else if (vargaType === "D10") {
    const part = Math.min(Math.floor(intraDeg / 3.0), 9);
    targetSignId = isOdd
      ? ((rashiSign - 1 + part) % 12) + 1
      : ((rashiSign - 1 + 8 + part) % 12) + 1;
    targetIntraDeg = (intraDeg % 3.0) * 10.0;
  } else if (vargaType === "D12") {
    const part = Math.min(Math.floor(intraDeg / 2.5), 11);
    targetSignId = ((rashiSign - 1 + part) % 12) + 1;
    targetIntraDeg = (intraDeg % 2.5) * 12.0;
  } else if (vargaType === "D16") {
    const step = 30.0 / 16.0;
    const part = Math.min(Math.floor(intraDeg / step), 15);
    const startSign = [1, 4, 7, 10].includes(rashiSign) ? 1 : [2, 5, 8, 11].includes(rashiSign) ? 5 : 9;
    targetSignId = ((startSign - 1 + part) % 12) + 1;
    targetIntraDeg = (intraDeg % step) * 16.0;
  } else if (vargaType === "D20") {
    const step = 1.5;
    const part = Math.min(Math.floor(intraDeg / step), 19);
    const startSign = [1, 4, 7, 10].includes(rashiSign) ? 1 : [2, 5, 8, 11].includes(rashiSign) ? 9 : 5;
    targetSignId = ((startSign - 1 + part) % 12) + 1;
    targetIntraDeg = (intraDeg % step) * 20.0;
  } else if (vargaType === "D24") {
    const step = 1.25;
    const part = Math.min(Math.floor(intraDeg / step), 23);
    const startSign = isOdd ? 5 : 4;
    targetSignId = ((startSign - 1 + part) % 12) + 1;
    targetIntraDeg = (intraDeg % step) * 24.0;
  } else if (vargaType === "D27") {
    const step = 30.0 / 27.0;
    const part = Math.min(Math.floor(intraDeg / step), 26);
    const startSign = [1, 5, 9].includes(rashiSign)
      ? 1
      : [2, 6, 10].includes(rashiSign)
      ? 4
      : [3, 7, 11].includes(rashiSign)
      ? 7
      : 10;
    targetSignId = ((startSign - 1 + part) % 12) + 1;
    targetIntraDeg = (intraDeg % step) * 27.0;
  } else if (vargaType === "D30") {
    if (isOdd) {
      if (intraDeg < 5.0) {
        targetSignId = 1;
        targetIntraDeg = (intraDeg / 5.0) * 30.0;
      } else if (intraDeg < 10.0) {
        targetSignId = 11;
        targetIntraDeg = ((intraDeg - 5.0) / 5.0) * 30.0;
      } else if (intraDeg < 18.0) {
        targetSignId = 9;
        targetIntraDeg = ((intraDeg - 10.0) / 8.0) * 30.0;
      } else if (intraDeg < 25.0) {
        targetSignId = 3;
        targetIntraDeg = ((intraDeg - 18.0) / 7.0) * 30.0;
      } else {
        targetSignId = 7;
        targetIntraDeg = ((intraDeg - 25.0) / 5.0) * 30.0;
      }
    } else {
      if (intraDeg < 5.0) {
        targetSignId = 2;
        targetIntraDeg = (intraDeg / 5.0) * 30.0;
      } else if (intraDeg < 12.0) {
        targetSignId = 6;
        targetIntraDeg = ((intraDeg - 5.0) / 7.0) * 30.0;
      } else if (intraDeg < 20.0) {
        targetSignId = 12;
        targetIntraDeg = ((intraDeg - 12.0) / 8.0) * 30.0;
      } else if (intraDeg < 25.0) {
        targetSignId = 10;
        targetIntraDeg = ((intraDeg - 20.0) / 5.0) * 30.0;
      } else {
        targetSignId = 8;
        targetIntraDeg = ((intraDeg - 25.0) / 5.0) * 30.0;
      }
    }
  } else if (vargaType === "D40") {
    const step = 0.75;
    const part = Math.min(Math.floor(intraDeg / step), 39);
    const startSign = isOdd ? 1 : 7;
    targetSignId = ((startSign - 1 + part) % 12) + 1;
    targetIntraDeg = (intraDeg % step) * 40.0;
  } else if (vargaType === "D45") {
    const step = 30.0 / 45.0;
    const part = Math.min(Math.floor(intraDeg / step), 44);
    const startSign = [1, 4, 7, 10].includes(rashiSign) ? 1 : [2, 5, 8, 11].includes(rashiSign) ? 5 : 9;
    targetSignId = ((startSign - 1 + part) % 12) + 1;
    targetIntraDeg = (intraDeg % step) * 45.0;
  } else if (vargaType === "D60") {
    const part = Math.min(Math.floor(intraDeg / 0.5), 59);
    targetSignId = ((rashiSign - 1 + part) % 12) + 1;
    targetIntraDeg = (intraDeg % 0.5) * 60.0;
  } else {
    throw new Error(`Unsupported vargaType: ${vargaType}`);
  }

  return {
    varga: vargaType,
    sign_id: targetSignId,
    intra_sign_degree: targetIntraDeg,
    dms: intraSignToDms(targetIntraDeg),
  };
}

export function isPushkaraNavamsha(signId, intraSignDeg) {
  const step = 30.0 / 9.0;
  const part = Math.min(Math.floor(intraSignDeg / step), 8);
  if (signId === 1 || signId === 5 || signId === 9) return part === 6 || part === 8;
  if (signId === 2 || signId === 6 || signId === 10) return part === 2 || part === 4;
  if (signId === 3 || signId === 7 || signId === 11) return part === 5 || part === 7;
  if (signId === 4 || signId === 8 || signId === 12) return part === 0 || part === 2;
  return false;
}

export function getGandantaStatus(signId, intraSignDeg) {
  const arc = 10.0 / 3.0;
  if ((signId === 4 || signId === 8 || signId === 12) && intraSignDeg >= 30.0 - arc) {
    return "Gandanta (Water-end)";
  }
  if ((signId === 1 || signId === 5 || signId === 9) && intraSignDeg < arc) {
    return "Gandanta (Fire-start)";
  }
  return null;
}

export function evaluateDignity(planet, signId, intraSignDeg, constants) {
  const { exaltation_signs, debilitation_signs, own_signs, moolatrikona_ranges } = constants.dignity;

  let isExalted = false;
  if (signId === exaltation_signs[planet]) {
    if (intraSignDeg !== null && intraSignDeg !== undefined) {
      if (planet === "Moon") {
        isExalted = intraSignDeg <= 3.0;
      } else if (planet === "Mercury") {
        isExalted = intraSignDeg <= 15.0;
      } else {
        isExalted = true;
      }
    } else {
      isExalted = true;
    }
  }

  const isDebilitated = signId === debilitation_signs[planet];

  let isMoolatrikona = false;
  const mtRange = moolatrikona_ranges[planet];
  if (intraSignDeg !== null && intraSignDeg !== undefined && mtRange) {
    if (signId === mtRange.sign_id && intraSignDeg >= mtRange.min_deg && intraSignDeg <= mtRange.max_deg) {
      isMoolatrikona = true;
    }
  }

  const isOwnSign = Array.isArray(own_signs[planet]) && own_signs[planet].includes(signId);

  if (isExalted) return "Exalted";
  if (isDebilitated) return "Debilitated";
  if (isMoolatrikona) return "Moolatrikona";
  if (isOwnSign) return "Own Sign";
  return "Neutral";
}

export function computePanchadhaMaitri(sourcePlanet, sourceSignId, targetPlanet, targetSignId, constants) {
  if (sourcePlanet === targetPlanet) {
    return { natural: "Self", naturalScore: 0, temporal: "Self", temporalScore: 0, compound: "Self", compoundScore: 0, houseOffset: 1 };
  }
  const rules = constants.friendships.naisargika_maitri[sourcePlanet];
  let natural = "Neutral";
  let naturalScore = 0;
  if (rules.friends.includes(targetPlanet)) {
    natural = "Friend";
    naturalScore = 1;
  } else if (rules.enemies.includes(targetPlanet)) {
    natural = "Enemy";
    naturalScore = -1;
  }

  const houseOffset = (((targetSignId - sourceSignId) % 12) + 12) % 12 + 1;
  const isTempFriend = constants.friendships.temporal_friend_houses.includes(houseOffset);
  const temporal = isTempFriend ? "Friend" : "Enemy";
  const temporalScore = isTempFriend ? 1 : -1;

  const combined = naturalScore + temporalScore;
  let compound = "Neutral";
  if (combined >= 2) compound = "Great Friend";
  else if (combined === 1) compound = "Friend";
  else if (combined === 0) compound = "Neutral";
  else if (combined === -1) compound = "Enemy";
  else compound = "Great Enemy";

  return {
    houseOffset,
    natural,
    naturalScore,
    temporal,
    temporalScore,
    compound,
    compoundScore: combined,
  };
}

export function computeVimshottariBalanceAndAntardashas(moonLongitude, constants) {
  const nak = getNakshatraPlacement(moonLongitude, constants);
  const daysPerYear = constants.vimshottari.days_per_solar_year ?? DAYS_PER_SOLAR_YEAR;
  const totalYears = constants.vimshottari.total_years ?? TOTAL_VIMSHOTTARI_YEARS;
  const balanceFraction = 1.0 - nak.elapsed_fraction;
  const balanceYears = nak.dasha_years * balanceFraction;
  const balanceDays = balanceYears * daysPerYear;

  const order = constants.vimshottari.order;
  const startIdx = order.findIndex((item) => item.lord === nak.lord);
  const mdYears = nak.dasha_years;

  const antardashas = [];
  for (let j = 0; j < 9; j += 1) {
    const ad = order[(startIdx + j) % 9];
    const durationYears = (mdYears * ad.years) / totalYears;
    antardashas.push({
      lord: ad.lord,
      duration_years: durationYears,
      duration_days: durationYears * daysPerYear,
    });
  }

  return {
    moon_nakshatra_id: nak.id,
    moon_nakshatra_name: nak.sanskrit_name,
    pada: nak.pada,
    birth_mahadasha_lord: nak.lord,
    elapsed_fraction: nak.elapsed_fraction,
    balance_fraction: balanceFraction,
    balance_years: balanceYears,
    balance_days: balanceDays,
    antardashas,
  };
}
