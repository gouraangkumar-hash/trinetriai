"""Angle normalization, DMS formatting, and sign/nakshatra placement utilities."""

import math
from typing import Any, Optional

from core.constants import (
    NAKSHATRA_ARC_DEG,
    NAKSHATRAS,
    PADA_ARC_DEG,
    ZODIAC_SIGNS,
    PlanetEnum,
)


def normalize_degrees(degrees: float) -> float:
    """Normalizes an angle to the range [0.0, 360.0)."""
    return degrees % 360.0


def decimal_to_dms(decimal_deg: float) -> tuple[int, int, float, str]:
    """Converts decimal degrees into integer degrees, integer arcminutes, float arcseconds, and formatted string.

    Args:
        decimal_deg: Angle in decimal degrees (e.g. 124.5678).

    Returns:
        Tuple of (degrees, arcminutes, arcseconds, formatted_string).
        Example: (124, 34, 4.08, "124° 34' 04.08\\"")
    """
    is_negative = decimal_deg < 0
    abs_deg = abs(decimal_deg)

    d = int(math.floor(abs_deg))
    rem_min = (abs_deg - d) * 60.0
    m = int(math.floor(rem_min))
    s = (rem_min - m) * 60.0

    # Handle edge case where 2-decimal formatted rounding pushes seconds to 60.00
    if round(s, 2) >= 60.0:
        s = 0.0
        m += 1
        if m >= 60:
            m = 0
            d += 1

    s_disp = round(s, 2)
    prefix = "-" if is_negative else ""
    formatted = f'{prefix}{d}° {m:02d}\' {s_disp:05.2f}"'
    final_deg = -d if is_negative else d

    return final_deg, m, round(s, 4), formatted


def intra_sign_to_dms(intra_deg: float) -> tuple[int, int, float, str]:
    """Formats an intra-sign degree strictly clamped inside [0°, 30°)."""
    d, m, s, formatted = decimal_to_dms(intra_deg)
    if d >= 30:
        return 29, 59, 59.99, '29° 59\' 59.99"'
    return d, m, s, formatted


def get_sign_placement(longitude: float) -> dict[str, Any]:
    """Determines zodiac sign placement and intra-sign degrees (0° - 30°) from absolute longitude.

    Args:
        longitude: Sidereal longitude in degrees (0.0 to 360.0).

    Returns:
        Dictionary containing sign id, sanskrit name, english name, lord,
        intra-sign degree, and intra-sign DMS.
    """
    lon_norm = normalize_degrees(longitude)
    sign_idx = int(lon_norm // 30.0) + 1
    intra_sign_deg = lon_norm % 30.0

    sign_info = ZODIAC_SIGNS[sign_idx]
    deg, minutes, seconds, dms_str = intra_sign_to_dms(intra_sign_deg)

    return {
        "id": sign_info["id"],
        "sanskrit_name": sign_info["sanskrit_name"],
        "english_name": sign_info["english_name"],
        "lord": sign_info["lord"],
        "element": sign_info["element"],
        "modality": sign_info["modality"],
        "intra_sign_degree": intra_sign_deg,
        "dms": {
            "degrees": deg,
            "minutes": minutes,
            "seconds": seconds,
            "formatted": dms_str,
        },
    }


def get_nakshatra_placement(longitude: float) -> dict[str, Any]:
    """Calculates Nakshatra index (1-27), Pada (1-4), elapsed arc, and elapsed fraction.

    Args:
        longitude: Sidereal longitude in degrees (0.0 to 360.0).

    Returns:
        Dictionary containing nakshatra id, sanskrit name, lord, dasha years,
        pada (1-4), elapsed degrees, and elapsed fraction (0.0 - 1.0) for Vimshottari dasha.
    """
    lon_norm = normalize_degrees(longitude)
    nak_idx = int(lon_norm // NAKSHATRA_ARC_DEG) + 1
    if nak_idx > 27:
        nak_idx = 27

    nak_info = NAKSHATRAS[nak_idx]
    elapsed_in_nak = lon_norm - ((nak_idx - 1) * NAKSHATRA_ARC_DEG)
    if elapsed_in_nak < 0:
        elapsed_in_nak = 0.0

    pada = int(elapsed_in_nak // PADA_ARC_DEG) + 1
    if pada > 4:
        pada = 4

    elapsed_fraction = elapsed_in_nak / NAKSHATRA_ARC_DEG
    pada_start = (nak_idx - 1) * NAKSHATRA_ARC_DEG + (pada - 1) * PADA_ARC_DEG
    pada_end = pada_start + PADA_ARC_DEG

    return {
        "id": nak_info["id"],
        "sanskrit_name": nak_info["sanskrit_name"],
        "lord": nak_info["lord"],
        "dasha_years": nak_info["dasha_years"],
        "pada": pada,
        "elapsed_degrees": elapsed_in_nak,
        "elapsed_fraction": elapsed_fraction,
        "pada_start_deg": pada_start,
        "pada_end_deg": pada_end,
    }


def angular_distance(lon1: float, lon2: float) -> float:
    """Computes the shortest angular distance between two longitudes on a 360° circle.

    Args:
        lon1: First longitude in degrees.
        lon2: Second longitude in degrees.

    Returns:
        Shortest distance in degrees in range [0.0, 180.0].
    """
    diff = abs(normalize_degrees(lon1) - normalize_degrees(lon2)) % 360.0
    return 360.0 - diff if diff > 180.0 else diff


def is_pushkara_navamsha(sign_id: int, intra_sign_deg: float) -> bool:
    """Determines whether a degree placement falls within a canonical Pushkara Navamsha (3°20' arc).

    Canonical 24 Pushkara Navamshas across the zodiac:
    - Fire signs (Aries 1, Leo 5, Sagittarius 9): 7th (index 6) & 9th (index 8) Navamshas.
    - Earth signs (Taurus 2, Virgo 6, Capricorn 10): 3rd (index 2) & 5th (index 4) Navamshas.
    - Air signs (Gemini 3, Libra 7, Aquarius 11): 6th (index 5) & 8th (index 7) Navamshas.
    - Water signs (Cancer 4, Scorpio 8, Pisces 12): 1st (index 0) & 3rd (index 2) Navamshas.
    """
    step = 30.0 / 9.0
    part = min(int(intra_sign_deg / step), 8)
    if sign_id in (1, 5, 9):
        return part in (6, 8)
    elif sign_id in (2, 6, 10):
        return part in (2, 4)
    elif sign_id in (3, 7, 11):
        return part in (5, 7)
    elif sign_id in (4, 8, 12):
        return part in (0, 2)
    return False


_BALADI_ODD: tuple[str, ...] = ("Bala", "Kumara", "Yuva", "Vriddha", "Mrita")
_BALADI_EVEN: tuple[str, ...] = ("Mrita", "Vriddha", "Yuva", "Kumara", "Bala")
_STAR_PLANETS: tuple[PlanetEnum, ...] = (
    PlanetEnum.MARS,
    PlanetEnum.MERCURY,
    PlanetEnum.JUPITER,
    PlanetEnum.VENUS,
    PlanetEnum.SATURN,
)


def get_baladi_avastha(sign_id: int, intra_sign_deg: float) -> str:
    """Returns the classical Baladi Avastha (age state) based on 6° sign segments.

    Odd signs: Bala (0-6°), Kumara (6-12°), Yuva (12-18°), Vriddha (18-24°), Mrita (24-30°).
    Even signs: reversed order (Mrita -> Bala).
    """
    idx = min(max(int(intra_sign_deg // 6.0), 0), 4)
    return _BALADI_ODD[idx] if (sign_id % 2 == 1) else _BALADI_EVEN[idx]


def get_gandanta_status(sign_id: int, intra_sign_deg: float) -> Optional[str]:
    """Detects whether a placement falls in a Water-Fire Gandanta junction (3°20' orb)."""
    arc = 10.0 / 3.0
    if sign_id in (4, 8, 12) and intra_sign_deg >= (30.0 - arc):
        return "Gandanta (Water-end)"
    if sign_id in (1, 5, 9) and intra_sign_deg < arc:
        return "Gandanta (Fire-start)"
    return None


def is_rashi_sandhi(intra_sign_deg: float) -> bool:
    """Returns True if a point sits within 1° of a sign boundary (Rashi Sandhi)."""
    return bool(intra_sign_deg < 1.0 or intra_sign_deg > 29.0)


def detect_graha_yuddha(planets: dict[PlanetEnum, Any]) -> list[dict[str, Any]]:
    """Detects classical Planetary War (Graha Yuddha) among the 5 star planets.

    Occurs when two of Mars, Mercury, Jupiter, Venus, Saturn lie within 1.0°
    of ecliptic longitude. Winner holds the higher northern ecliptic latitude.
    """
    present = [p for p in _STAR_PLANETS if p in planets]
    wars: list[dict[str, Any]] = []
    for i in range(len(present)):
        for j in range(i + 1, len(present)):
            p1, p2 = present[i], present[j]
            pos1, pos2 = planets[p1], planets[p2]
            dist = angular_distance(pos1.longitude, pos2.longitude)
            if dist <= 1.0:
                if pos1.latitude >= pos2.latitude:
                    w_enum, w_pos, l_enum = p1, pos1, p2
                else:
                    w_enum, w_pos, l_enum = p2, pos2, p1
                wars.append({
                    "winner": w_enum.value,
                    "loser": l_enum.value,
                    "orb_deg": round(dist, 2),
                    "sign": w_pos.sign.sanskrit_name,
                })
    wars.sort(key=lambda item: item["orb_deg"])
    return wars
