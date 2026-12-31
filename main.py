"""TrinetriAI Vedic Studio - FastAPI backend.

Exposes REST endpoints for chart calculations, divisional Vargas,
Vimshottari and Chara Dashas, Ashtakavarga, transits, and AI dossier export.
"""

from collections import deque
from datetime import datetime, timedelta
import os
from pathlib import Path
import threading
import time
from typing import Any, Dict, List, Optional, Set
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

# Ensure local .env or .env.txt is loaded upon startup
for _fname in (".env", ".env.txt"):
    _ep = Path(__file__).resolve().parent / _fname
    if _ep.exists():
        load_dotenv(dotenv_path=_ep)
        break

from fastapi import FastAPI, Header, HTTPException, Query, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from core.astro_utils import decimal_to_dms, is_pushkara_navamsha
from core.constants import (
    AyanamshaType,
    HouseSystemType,
    NodeType,
    PlanetEnum,
    ZODIAC_SIGNS,
)
from core.ephemeris import EphemerisEngine
from core.geo import GeoResolver, to_utc_datetime
from engines.aspects import AspectsEngine
from engines.ashtakavarga import AshtakavargaEngine
from engines.gochar import GocharEngine
from engines.jaimini import JaiminiEngine
from engines.kp import KPEngine
from engines.parashari import (
    VargaChartEngine,
    VargaType,
    VimshottariDashaEngine,
)
from engines.dignity import (
    DignityEngine,
    EXALTATION_SIGNS,
    DEBILITATION_SIGNS,
    OWN_SIGNS,
)
from engines.friendships import FriendshipEngine
from engines.yogas import YogaDetectorEngine
from engines.functional import FunctionalNatureEngine
from engines.strength import PlanetaryStrengthEngine
from engines.ai_context import AIContextEngine
from engines.compatibility import CompatibilityEngine
from engines.compatibility.schemas import CompatibilityRequest, PartnerBirthInput
from engines.trinetri_orchestrator import TrinetriOrchestrator
from scripts.export_learn_constants import build_learn_constants_payload
from services.llm import (
    get_effective_api_key,
    DEFAULT_MODEL,
    SYNTHESIS_MODEL,
    FALLBACK_MODEL,
    PREFERRED_MODELS,
    ROLE_MODEL_CHAINS,
    discover_available_models,
)
from schemas.models import BirthInput, GeoLocationModel, UnifiedChartData
from visualizers.ashtakavarga_svg import generate_ashtakavarga_svg
from visualizers.compatibility_radar_svg import generate_compatibility_radar_svg
from visualizers.north_indian_svg import generate_north_indian_svg
from visualizers.south_indian_svg import generate_south_indian_svg

app = FastAPI(
    title="TrinetriAI Vedic Studio API",
    description="Vedic astrological calculation engine.",
    version="2.0.0",
)

# CORS middleware: restrict credentials when using wildcard origins
_cors_env = [o.strip() for o in os.getenv("TRINETRI_CORS_ORIGINS", "").split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_env if _cors_env else ["*"],
    allow_credentials=bool(_cors_env),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Sliding-window per-IP rate limiter for AI endpoints
_AI_RATE_LOCK = threading.Lock()
_AI_RATE_BUCKETS: Dict[str, deque] = {}
_AI_RATE_MAX_IPS = 512


def _check_ai_rate_limit(
    request: Request,
    max_requests: int = 20,
    window_seconds: float = 60.0,
) -> None:
    """Enforces a bounded sliding-window per-IP rate limit on AI streaming endpoints."""
    client_host = (request.client.host if request.client else "unknown") or "unknown"
    now = time.monotonic()
    cutoff = now - window_seconds
    with _AI_RATE_LOCK:
        bucket = _AI_RATE_BUCKETS.get(client_host)
        if bucket is None:
            if len(_AI_RATE_BUCKETS) >= _AI_RATE_MAX_IPS:
                # Evict stale buckets first, otherwise drop oldest entry
                stale_keys = [k for k, v in _AI_RATE_BUCKETS.items() if not v or v[-1] <= cutoff]
                for k in stale_keys:
                    _AI_RATE_BUCKETS.pop(k, None)
                if len(_AI_RATE_BUCKETS) >= _AI_RATE_MAX_IPS:
                    _AI_RATE_BUCKETS.pop(next(iter(_AI_RATE_BUCKETS)), None)
            bucket = deque()
            _AI_RATE_BUCKETS[client_host] = bucket
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()
        if len(bucket) >= max_requests:
            raise HTTPException(
                status_code=429,
                detail="Rate limit exceeded for AI endpoints. Please wait before retrying.",
            )
        bucket.append(now)

_LEARN_CONSTANTS_CACHE: Optional[Dict[str, Any]] = None


def _is_dev_mode() -> bool:
    """Returns True when running in local/development/debug mode."""
    env_val = os.getenv("TRINETRI_ENV", "production").strip().lower()
    debug_val = os.getenv("TRINETRI_DEBUG", "").strip().lower()
    return env_val in {"dev", "development", "debug", "local"} or debug_val in {"1", "true", "yes"}


def _is_learn_static_path(path: str) -> bool:
    return (
        path.startswith("/static/js/learn/")
        or path == "/static/css/learn.css"
        or path == "/static/data/learn_constants.json"
    )


@app.middleware("http")
async def add_cache_control_headers(request: Request, call_next):
    """Apply environment-gated caching for /learn assets while preserving legacy Studio headers."""
    response = await call_next(request)
    path = request.url.path
    if _is_learn_static_path(path):
        if _is_dev_mode():
            response.headers["Cache-Control"] = "no-cache, must-revalidate"
        else:
            response.headers["Cache-Control"] = "public, max-age=3600, must-revalidate"
    elif path.startswith("/static/"):
        response.headers["Cache-Control"] = "no-cache, must-revalidate"
    return response

BASE_DIR = Path(__file__).resolve().parent
FRONTEND_DIR = BASE_DIR / "frontend"

# Initialize computational engines
ephemeris_engine = EphemerisEngine()
geo_resolver = GeoResolver()


# --- Request & Response Schemas ---

class ChartCalculationRequest(BaseModel):
    year: int = Field(default=1995, ge=1, le=9999)
    month: int = Field(default=10, ge=1, le=12)
    day: int = Field(default=15, ge=1, le=31)
    hour: int = Field(default=14, ge=0, le=23)
    minute: int = Field(default=30, ge=0, le=59)
    second: float = Field(default=0.0, ge=0.0, lt=60.0)
    city: str = Field(default="Jaipur, India")
    latitude: float = Field(default=26.9124, ge=-90.0, le=90.0)
    longitude: float = Field(default=75.7873, ge=-180.0, le=180.0)
    timezone_str: str = Field(default="Asia/Kolkata")
    time_offset_seconds: int = Field(default=0)
    ayanamsha: str = Field(default="Lahiri")
    node_type: str = Field(default="Mean")
    chart_style: str = Field(default="north")  # "north" or "south"
    sign_mode: str = Field(default="sanskrit")  # "sanskrit" or "english"
    theme_mode: str = Field(default="light")  # "light" or "dark"
    selected_varga: str = Field(default="D1")
    show_gochar: bool = Field(default=False)
    target_date: Optional[str] = Field(default=None, description="Optional target date for Dasha/transit lookup (YYYY-MM-DD or ISO)")
    gender: str = Field(default="male", description="Gender of the native ('male', 'female', 'other')")


class VargaCalculationRequest(BaseModel):
    varga: str = Field(default="D9")
    chart_params: ChartCalculationRequest


class AISynthesizeRequest(BaseModel):
    chart_params: ChartCalculationRequest
    pillar: str = Field(default="comprehensive")
    custom_query: Optional[str] = Field(default=None)
    user_api_key: Optional[str] = Field(default=None)
    model: Optional[str] = Field(default=None)
    force_refresh: bool = Field(default=False)


class AIChatRequest(BaseModel):
    chart_params: ChartCalculationRequest
    messages: List[Dict[str, str]] = Field(default_factory=list)
    user_api_key: Optional[str] = Field(default=None)
    model: Optional[str] = Field(default=None)
    active_reading_summary: Optional[str] = Field(default=None, max_length=6000)


# --- Chart Calculation Pipeline Helpers ---

def _build_birth_input(req: ChartCalculationRequest) -> BirthInput:
    """Builds a normalized BirthInput model from chart calculation request parameters."""
    base_dt = datetime(
        year=req.year,
        month=req.month,
        day=req.day,
        hour=req.hour,
        minute=req.minute,
        second=int(req.second),
        microsecond=int((req.second % 1.0) * 1_000_000),
    )
    effective_dt = base_dt + timedelta(seconds=req.time_offset_seconds)

    ayanamsha_val = req.ayanamsha.replace("-", "_") if req.ayanamsha == "Fagan-Bradley" else req.ayanamsha
    ayan_enum = AyanamshaType(ayanamsha_val)
    node_enum = NodeType.TRUE if req.node_type == "True" else NodeType.MEAN

    return BirthInput(
        year=effective_dt.year,
        month=effective_dt.month,
        day=effective_dt.day,
        hour=effective_dt.hour,
        minute=effective_dt.minute,
        second=float(effective_dt.second) + (effective_dt.microsecond / 1_000_000.0),
        location=GeoLocationModel(
            latitude=req.latitude,
            longitude=req.longitude,
            city=req.city,
            timezone_str=req.timezone_str,
        ),
        ayanamsha=ayan_enum,
        node_type=node_enum,
        house_system=HouseSystemType.PLACIDUS,
        gender=req.gender,
    )


def _parse_target_datetime(target_date: Optional[str]) -> datetime:
    """Resolves target evaluation datetime for Dashas & Transits (defaults to current UTC)."""
    now_utc = datetime.now(ZoneInfo("UTC"))
    if not target_date:
        return now_utc
    try:
        parsed_td = datetime.fromisoformat(target_date.replace("Z", "+00:00"))
        if parsed_td.tzinfo is None:
            parsed_td = parsed_td.replace(tzinfo=ZoneInfo("UTC"))
        return parsed_td
    except Exception:
        return now_utc


def _build_varga_table(
    chart: UnifiedChartData,
    varga_chart: Optional[Any],
    varga_enum: VargaType,
    sign_mode: str = "sanskrit",
    neechabhanga_planets: Optional[Set[str]] = None,
) -> List[Dict[str, Any]]:
    """Constructs the divisional varga table for the given chart and harmonic."""
    if neechabhanga_planets is None:
        neechabhanga_planets = set()

    asc_sign = chart.angles.ascendant_sign
    varga_table: List[Dict[str, Any]] = []

    if varga_chart is not None:
        asc_v = varga_chart.ascendant
        asc_v_sign = ZODIAC_SIGNS[asc_v.sign_id]["english_name"] if sign_mode == "english" else asc_v.sign_name
        is_asc_v = bool(varga_enum == VargaType.D9 and asc_sign.id == asc_v.sign_id)
        varga_table.append({
            "planet": "Ascendant (Lagna)",
            "sign": asc_v_sign,
            "degree": asc_v.dms.formatted,
            "sign_lord": asc_v.sign_lord.value,
            "house": "House 1 (Lagna)",
            "is_retro": False,
            "is_combust": False,
            "is_exalted": False,
            "is_debilitated": False,
            "is_own_sign": False,
            "is_vargottama": is_asc_v,
            "dignity_label": "Vargottama Lagna" if is_asc_v else "Lagna",
            "dignity_short": "[V]" if is_asc_v else "",
        })
        asc_sign_id = asc_v.sign_id
        for p_enum, v_pos in varga_chart.planets.items():
            if p_enum in (PlanetEnum.URANUS, PlanetEnum.NEPTUNE, PlanetEnum.PLUTO):
                continue
            s_name = ZODIAC_SIGNS[v_pos.sign_id]["english_name"] if sign_mode == "english" else v_pos.sign_name
            house_num = ((v_pos.sign_id - asc_sign_id) % 12) + 1
            is_retro = chart.planets[p_enum].is_retrograde if p_enum in chart.planets else False
            is_combust = chart.planets[p_enum].is_combust if p_enum in chart.planets else False

            v_deg = v_pos.intra_sign_degree
            v_dignity = DignityEngine.evaluate_planet_dignity(
                planet=p_enum,
                sign_id=v_pos.sign_id,
                sign_name=s_name,
                degree_in_sign=None if varga_enum != VargaType.D1 else v_deg,
            )
            d1_sign_id = chart.planets[p_enum].sign.id
            is_varg = bool(varga_enum == VargaType.D9 and d1_sign_id == v_pos.sign_id)

            badges = []
            if v_dignity.is_exalted:
                badges.append("[Ex]")
            elif v_dignity.is_debilitated:
                badges.append("[Deb]")
            elif v_dignity.is_own_sign:
                badges.append("[Own]")
            if is_varg:
                badges.append("[V]")
            dignity_short_str = " ".join(badges)

            varga_table.append({
                "planet": p_enum.value,
                "sign": s_name,
                "degree": v_pos.dms.formatted,
                "sign_lord": v_pos.sign_lord.value,
                "house": f"House {house_num}",
                "is_retro": is_retro,
                "is_combust": is_combust,
                "is_exalted": v_dignity.is_exalted,
                "is_debilitated": v_dignity.is_debilitated,
                "is_own_sign": v_dignity.is_own_sign,
                "is_vargottama": is_varg,
                "dignity_label": v_dignity.dignity_label,
                "dignity_short": dignity_short_str,
            })
    else:
        # D1 fallback
        asc_name = asc_sign.english_name if sign_mode == "english" else asc_sign.sanskrit_name
        varga_table.append({
            "planet": "Ascendant (Lagna)",
            "sign": asc_name,
            "degree": asc_sign.dms.formatted,
            "sign_lord": asc_sign.lord.value,
            "house": "House 1 (Lagna)",
            "is_retro": False,
            "is_combust": False,
            "is_exalted": False,
            "is_debilitated": False,
            "is_own_sign": False,
            "is_vargottama": False,
            "dignity_label": "Lagna",
            "dignity_short": "",
        })
        asc_id = asc_sign.id
        for p_enum, p_pos in chart.planets.items():
            if p_enum in (PlanetEnum.URANUS, PlanetEnum.NEPTUNE, PlanetEnum.PLUTO):
                continue
            s_name = p_pos.sign.english_name if sign_mode == "english" else p_pos.sign.sanskrit_name
            house_num = ((p_pos.sign.id - asc_id) % 12) + 1
            intra_deg = p_pos.sign.intra_sign_degree
            v_dignity = DignityEngine.evaluate_planet_dignity(
                planet=p_enum,
                sign_id=p_pos.sign.id,
                sign_name=s_name,
                degree_in_sign=intra_deg,
                neechabhanga_planets=neechabhanga_planets,
            )
            d9_placement = VargaChartEngine.calculate_point_varga(
                longitude=p_pos.longitude,
                varga=VargaType.D9,
                planet=p_enum,
                is_ascendant=False,
            )
            is_varg = bool(p_pos.sign.id == d9_placement.sign_id)

            badges = []
            if v_dignity.is_exalted:
                badges.append("[Ex]")
            elif v_dignity.is_debilitated:
                badges.append("[Deb]")
            elif v_dignity.is_own_sign:
                badges.append("[Own]")
            if is_varg:
                badges.append("[V]")
            dignity_short_str = " ".join(badges)

            varga_table.append({
                "planet": p_enum.value,
                "sign": s_name,
                "degree": p_pos.sign.dms.formatted,
                "sign_lord": p_pos.sign.lord.value,
                "house": f"House {house_num}",
                "is_retro": p_pos.is_retrograde,
                "is_combust": p_pos.is_combust,
                "is_exalted": v_dignity.is_exalted,
                "is_debilitated": v_dignity.is_debilitated,
                "is_own_sign": v_dignity.is_own_sign,
                "is_vargottama": is_varg,
                "dignity_label": v_dignity.dignity_label,
                "dignity_short": dignity_short_str,
            })

    return varga_table


def _compute_varga_only(req: ChartCalculationRequest, varga_str: str) -> dict[str, Any]:
    """Lightweight calculation for switching harmonic divisional charts without re-evaluating full synthesis."""
    birth_input = _build_birth_input(req)
    chart = ephemeris_engine.calculate_chart(birth_input)
    varga_enum = VargaType(varga_str)

    transit_overlay = None
    if req.show_gochar:
        target_dt = _parse_target_datetime(req.target_date)
        transit_overlay = GocharEngine.calculate_transit_chart(chart, transit_dt=target_dt)

    neechabhanga_planets: Set[str] = set()
    if varga_enum == VargaType.D1:
        yogas_report = YogaDetectorEngine.evaluate(chart, sign_mode=req.sign_mode)
        for y in yogas_report.yogas:
            if y.id.startswith("neechabhanga_"):
                neechabhanga_planets.add(y.id.removeprefix("neechabhanga_").capitalize())

    varga_chart = None
    if varga_enum != VargaType.D1:
        varga_chart = VargaChartEngine.generate_varga_chart(chart, varga_enum)

    varga_table = _build_varga_table(
        chart=chart,
        varga_chart=varga_chart,
        varga_enum=varga_enum,
        sign_mode=req.sign_mode,
        neechabhanga_planets=neechabhanga_planets,
    )

    varga_title = f"{varga_str} Chart"
    if req.chart_style == "north":
        chart_svg = generate_north_indian_svg(
            chart=chart,
            varga_chart=varga_chart,
            transit_chart=transit_overlay,
            title=varga_title,
            sign_mode=req.sign_mode,
            theme_mode=req.theme_mode,
        )
    else:
        chart_svg = generate_south_indian_svg(
            chart=chart,
            varga_chart=varga_chart,
            transit_chart=transit_overlay,
            title=varga_title,
            sign_mode=req.sign_mode,
            theme_mode=req.theme_mode,
        )

    return {
        "status": "success",
        "varga": varga_str,
        "chart_svg": chart_svg,
        "varga_table": varga_table,
    }


# --- Chart Calculation Pipeline ---

def _compute_chart_and_visuals(req: ChartCalculationRequest) -> dict[str, Any]:
    """Runs complete end-to-end calculations and serializes data for frontend consumption."""
    birth_input = _build_birth_input(req)
    effective_dt = datetime(
        year=birth_input.year,
        month=birth_input.month,
        day=birth_input.day,
        hour=birth_input.hour,
        minute=birth_input.minute,
        second=int(birth_input.second),
        microsecond=int((birth_input.second % 1.0) * 1_000_000),
    )

    chart = ephemeris_engine.calculate_chart(birth_input)

    # Varga Chart calculation
    varga_enum = VargaType(req.selected_varga)
    varga_chart = None
    if varga_enum != VargaType.D1:
        varga_chart = VargaChartEngine.generate_varga_chart(chart, varga_enum)

    # KP Sub-Lords and 4-Fold Significators
    kp_matrix = KPEngine.calculate_4fold_significators(chart)

    # Jaimini Sutras
    karakas_7 = JaiminiEngine.calculate_chara_karakas(chart, scheme=7)
    karakas_8 = JaiminiEngine.calculate_chara_karakas(chart, scheme=8)
    arudhas = JaiminiEngine.calculate_arudha_padas(chart)
    rashi_drishti = JaiminiEngine.calculate_rashi_drishti(chart)

    # Resolve target evaluation datetime for Dashas & Transits (defaults to current UTC)
    target_dt = _parse_target_datetime(req.target_date)

    chara_dasha = JaiminiEngine.calculate_chara_dasha(chart, target_date=target_dt)

    # Vimshottari Dashas
    moon_lon = chart.planets[PlanetEnum.MOON].longitude
    dashas = VimshottariDashaEngine.generate_dasha_tree(chart.utc_datetime, moon_lon)

    # Classical Yogas & Doshas Evaluation
    yogas_report = YogaDetectorEngine.evaluate(chart, sign_mode=req.sign_mode)

    # Classical Ashtakavarga Evaluation
    ashtakavarga_report = AshtakavargaEngine.evaluate(chart, sign_mode=req.sign_mode)

    # Classical Gochar (Planetary Transits) Evaluation
    gochar_report = GocharEngine.evaluate(
        chart,
        ashtakavarga_report,
        transit_dt=target_dt,
        sign_mode=req.sign_mode,
    )
    transit_overlay = gochar_report.transit_chart if req.show_gochar else None

    # Classical Parashari Planetary Aspects (Graha Drishti)
    aspects_report = AspectsEngine.evaluate(chart, sign_mode=req.sign_mode)

    # Classical Planetary Friendships (Pancha-Dha Maitri)
    friendships_report = FriendshipEngine.evaluate(chart)

    # Identify planets with classical Neechabhanga cancellation
    neechabhanga_planets: Set[str] = set()
    for y in yogas_report.yogas:
        if y.id.startswith("neechabhanga_"):
            neechabhanga_planets.add(y.id.removeprefix("neechabhanga_").capitalize())

    # Classical Functional Nature (BPHS Chapter 34)
    functional_report = FunctionalNatureEngine.evaluate(chart)

    # Algorithmic Planetary Strength Index (Bala 0-100%)
    strength_report = PlanetaryStrengthEngine.evaluate(
        chart=chart,
        ashtakavarga_report=ashtakavarga_report,
        aspects_report=aspects_report,
        friendships_report=friendships_report,
        neechabhanga_planets=neechabhanga_planets,
    )

    # 1. Primary Angles Summary
    asc_sign = chart.angles.ascendant_sign
    asc_nak = chart.angles.ascendant_nakshatra
    mc_sign = chart.angles.mc_sign
    moon_pos = chart.planets[PlanetEnum.MOON]
    sun_pos = chart.planets[PlanetEnum.SUN]

    asc_sign_name = asc_sign.english_name if req.sign_mode == "english" else asc_sign.sanskrit_name
    mc_sign_name = mc_sign.english_name if req.sign_mode == "english" else mc_sign.sanskrit_name
    moon_sign_name = moon_pos.sign.english_name if req.sign_mode == "english" else moon_pos.sign.sanskrit_name
    sun_sign_name = sun_pos.sign.english_name if req.sign_mode == "english" else sun_pos.sign.sanskrit_name

    # Ascendant D9 and D10 placements
    asc_kp = KPEngine.resolve_kp_sub(chart.angles.ascendant)
    asc_d9 = VargaChartEngine.calculate_point_varga(
        longitude=chart.angles.ascendant,
        varga=VargaType.D9,
        is_ascendant=True,
    )
    is_asc_vargottama = bool(asc_sign.id == asc_d9.sign_id)
    asc_d9_sign_name = ZODIAC_SIGNS[asc_d9.sign_id]["english_name"] if req.sign_mode == "english" else asc_d9.sign_name
    asc_vargottama_status = f"Vargottama (D1 & D9 in {asc_sign_name})" if is_asc_vargottama else f"No (D9 in {asc_d9_sign_name})"

    asc_d10 = VargaChartEngine.calculate_point_varga(
        longitude=chart.angles.ascendant,
        varga=VargaType.D10,
        is_ascendant=True,
    )
    asc_d10_sign_name = ZODIAC_SIGNS[asc_d10.sign_id]["english_name"] if req.sign_mode == "english" else asc_d10.sign_name

    d9_7th_sign_id = ((asc_d9.sign_id - 1 + 6) % 12) + 1
    d9_7th_info = ZODIAC_SIGNS[d9_7th_sign_id]
    d9_7th_name = d9_7th_info["english_name"] if req.sign_mode == "english" else d9_7th_info["sanskrit_name"]
    d9_7th_lord = d9_7th_info["lord"].value

    summary = {
        "ascendant": {
            "sign": asc_sign_name,
            "degree": asc_sign.dms.formatted,
            "nakshatra": f"{asc_nak.sanskrit_name} (Pada {asc_nak.pada})",
            "lord": asc_sign.lord.value,
            "d9_sign": asc_d9_sign_name,
            "d9_house": 1,
            "d9_7th_sign": d9_7th_name,
            "d9_7th_lord": d9_7th_lord,
        },
        "moon": {
            "sign": moon_sign_name,
            "degree": moon_pos.sign.dms.formatted,
            "nakshatra": f"{moon_pos.nakshatra.sanskrit_name} (Pada {moon_pos.nakshatra.pada})",
            "lord": moon_pos.sign.lord.value,
        },
        "sun": {
            "sign": sun_sign_name,
            "degree": sun_pos.sign.dms.formatted,
            "nakshatra": f"{sun_pos.nakshatra.sanskrit_name} (Pada {sun_pos.nakshatra.pada})",
            "lord": sun_pos.sign.lord.value,
        },
        "mc": {
            "sign": mc_sign_name,
            "degree": mc_sign.dms.formatted,
            "nakshatra": f"{chart.angles.mc_nakshatra.sanskrit_name} (Pada {chart.angles.mc_nakshatra.pada})",
            "lord": mc_sign.lord.value,
        },
        "julian_day_ut": round(chart.julian_day_ut, 6),
        "julian_day_et": round(chart.julian_day_et, 6),
        "ayanamsha_name": chart.ayanamsha_name.value,
        "ayanamsha_degree": chart.ayanamsha_dms.formatted,
        "effective_time": effective_dt.strftime("%H:%M:%S"),
        "effective_date": effective_dt.strftime("%Y-%m-%d"),
        "birth_profile": f"{req.city} • {effective_dt.strftime('%d %b %Y, %H:%M:%S')} • {req.gender.capitalize()} • {req.ayanamsha}",
        "gender": req.gender,
    }

    # 2. Planetary Positions Table (9 classical + nodes)
    planets_table = []
    planet_details = {}
    for p_name, p_pos in chart.planets.items():
        if p_name in (PlanetEnum.URANUS, PlanetEnum.NEPTUNE, PlanetEnum.PLUTO):
            continue
        kp_res = KPEngine.resolve_kp_sub(p_pos.longitude)
        signifs = kp_matrix.planets_significations.get(p_name, {})
        s_name = p_pos.sign.english_name if req.sign_mode == "english" else p_pos.sign.sanskrit_name

        sig_a = ",".join(map(str, signifs.get("A", []))) or "-"
        sig_b = ",".join(map(str, signifs.get("B", []))) or "-"
        sig_c = ",".join(map(str, signifs.get("C", []))) or "-"
        sig_d = ",".join(map(str, signifs.get("D", []))) or "-"

        # Find Karaka role if assigned
        karaka_role = "None"
        for k_item in karakas_7.karakas:
            if k_item.planet == p_name:
                karaka_role = f"{k_item.role_code} ({k_item.role_name.value})"
                break

        # Classical Sign Dignity Check (Exalted, Debilitated, Moolatrikona, Own Sign)
        intra_deg = p_pos.sign.intra_sign_degree
        dignity_rep = DignityEngine.evaluate_planet_dignity(
            planet=p_name,
            sign_id=p_pos.sign.id,
            sign_name=s_name,
            degree_in_sign=intra_deg,
            neechabhanga_planets=neechabhanga_planets,
        )

        # Vargottama dignity check (D1 Rashi sign == D9 Navamsha sign)
        d9_placement = VargaChartEngine.calculate_point_varga(
            longitude=p_pos.longitude,
            varga=VargaType.D9,
            planet=p_name,
            is_ascendant=False,
        )
        is_vargottama = bool(p_pos.sign.id == d9_placement.sign_id)
        d9_sign_name = ZODIAC_SIGNS[d9_placement.sign_id]["english_name"] if req.sign_mode == "english" else d9_placement.sign_name
        vargottama_status = f"Vargottama (D1 & D9 in {s_name})" if is_vargottama else f"No (D9 in {d9_sign_name})"
        d9_house_num = ((d9_placement.sign_id - asc_d9.sign_id) % 12) + 1
        if d9_placement.sign_id == EXALTATION_SIGNS.get(p_name):
            d9_dignity_label = "Exalted"
        elif d9_placement.sign_id == DEBILITATION_SIGNS.get(p_name):
            d9_dignity_label = "Debilitated"
        elif d9_placement.sign_id in OWN_SIGNS.get(p_name, []):
            d9_dignity_label = "Own Sign"
        else:
            d9_dignity_label = "Neutral"
        is_pushkara = is_pushkara_navamsha(p_pos.sign.id, intra_deg)

        d10_placement = VargaChartEngine.calculate_point_varga(
            longitude=p_pos.longitude,
            varga=VargaType.D10,
            planet=p_name,
            is_ascendant=False,
        )
        d10_sign_name = ZODIAC_SIGNS[d10_placement.sign_id]["english_name"] if req.sign_mode == "english" else d10_placement.sign_name

        graha_aspect = aspects_report.planets_aspects.get(p_name.value)
        drishti_badges = graha_aspect.summary_badges if graha_aspect else []
        aspects_cast_list = [c.model_dump() for c in graha_aspect.aspects_cast] if graha_aspect else []
        aspects_received_list = [r.model_dump() for r in graha_aspect.aspects_received] if graha_aspect else []
        mutuals_list = graha_aspect.mutual_aspects if graha_aspect else []
        conjunctions_list = graha_aspect.conjunctions if graha_aspect else []
        ray_color_light = graha_aspect.ray_color_light if graha_aspect else "#B45309"
        ray_color_dark = graha_aspect.ray_color_dark if graha_aspect else "#FBBF24"
        natal_house = graha_aspect.natal_house if graha_aspect else 1

        func_prof = functional_report.profiles.get(p_name.value)
        func_role = func_prof.primary_role.value if func_prof else "Neutral"
        func_badges = func_prof.badges if func_prof else []
        str_prof = strength_report.profiles.get(p_name.value)

        p_dict = {
            "planet": p_name.value,
            "sign": s_name,
            "sign_id": p_pos.sign.id,
            "degree": p_pos.sign.dms.formatted,
            "absolute_longitude": round(p_pos.longitude, 4),
            "speed": f"{p_pos.speed:.4f}°/d",
            "nakshatra": f"{p_pos.nakshatra.sanskrit_name} (Pada {p_pos.nakshatra.pada})",
            "star_lord": kp_res.star_lord.value,
            "sub_lord": kp_res.sub_lord.value,
            "sub_sub_lord": kp_res.sub_sub_lord.value,
            "sig_a": sig_a,
            "sig_b": sig_b,
            "sig_c": sig_c,
            "sig_d": sig_d,
            "is_retro": p_pos.is_retrograde,
            "is_combust": p_pos.is_combust,
            "karaka_role": karaka_role,
            "is_exalted": dignity_rep.is_exalted,
            "is_debilitated": dignity_rep.is_debilitated,
            "is_own_sign": dignity_rep.is_own_sign,
            "is_moolatrikona": dignity_rep.is_moolatrikona,
            "dignity": dignity_rep.dignity.value,
            "dignity_label": dignity_rep.dignity_label,
            "dignity_short": dignity_rep.dignity_short,
            "dignity_desc": dignity_rep.dignity_desc,
            "dignity_sanskrit": dignity_rep.dignity_sanskrit,
            "has_neechabhanga": dignity_rep.has_neechabhanga,
            "is_vargottama": is_vargottama,
            "vargottama_status": vargottama_status,
            "d9_sign": d9_sign_name,
            "d9_degree": d9_placement.dms.formatted,
            "d9_house": d9_house_num,
            "d9_dignity": d9_dignity_label,
            "is_pushkara_navamsha": is_pushkara,
            "d10_sign": d10_sign_name,
            "d10_degree": d10_placement.dms.formatted,
            "natal_house": natal_house,
            "drishti_badges": drishti_badges,
            "aspects_cast": aspects_cast_list,
            "aspects_received": aspects_received_list,
            "mutual_aspects": mutuals_list,
            "conjunctions": conjunctions_list,
            "ray_color_light": ray_color_light,
            "ray_color_dark": ray_color_dark,
            "friendships": (
                friendships_report.profiles[p_name.value].model_dump()
                if p_name.value in friendships_report.profiles
                else None
            ),
            "functional_nature": func_prof.model_dump() if func_prof else None,
            "functional_role": func_role,
            "functional_badges": func_badges,
            "strength": str_prof.model_dump() if str_prof else None,
            "strength_percentage": str_prof.percentage_str if str_prof else "-",
            "strength_grade": str_prof.grade if str_prof else "-",
            "strength_score": str_prof.total_score if str_prof else 0.0,
        }
        planets_table.append(p_dict)
        planet_details[p_name.value] = p_dict

    asc_dict = {
        "planet": "Ascendant (Lagna)",
        "sign": asc_sign_name,
        "sign_id": asc_sign.id,
        "degree": asc_sign.dms.formatted,
        "absolute_longitude": round(chart.angles.ascendant, 4),
        "speed": "-",
        "nakshatra": f"{asc_nak.sanskrit_name} (Pada {asc_nak.pada})",
        "star_lord": asc_kp.star_lord.value,
        "sub_lord": asc_kp.sub_lord.value,
        "sub_sub_lord": asc_kp.sub_sub_lord.value,
        "sig_a": "-",
        "sig_b": "-",
        "sig_c": "-",
        "sig_d": "-",
        "is_retro": False,
        "is_combust": False,
        "karaka_role": "Lagna",
        "is_exalted": False,
        "is_debilitated": False,
        "is_own_sign": False,
        "is_moolatrikona": False,
        "dignity": "Neutral",
        "dignity_label": "Lagna (Ascendant)",
        "dignity_short": "",
        "dignity_desc": "Ascendant Point",
        "dignity_sanskrit": "लग्न",
        "has_neechabhanga": False,
        "is_vargottama": is_asc_vargottama,
        "vargottama_status": asc_vargottama_status,
        "d9_sign": asc_d9_sign_name,
        "d9_degree": asc_d9.dms.formatted,
        "d9_house": 1,
        "d9_dignity": "Neutral",
        "is_pushkara_navamsha": is_pushkara_navamsha(asc_sign.id, chart.angles.ascendant % 30.0),
        "d10_sign": asc_d10_sign_name,
        "d10_degree": asc_d10.dms.formatted,
        "natal_house": 1,
        "drishti_badges": [],
        "aspects_cast": [],
        "aspects_received": [],
        "mutual_aspects": [],
        "conjunctions": [],
        "ray_color_light": "#B45309",
        "ray_color_dark": "#FBBF24",
        "friendships": None,
        "functional_nature": None,
        "functional_role": "Ascendant (Lagna)",
        "functional_badges": [f"Badhaka: H{functional_report.badhaka_house}"] if functional_report.badhaka_house else [],
        "strength": None,
        "strength_percentage": "-",
        "strength_grade": "-",
        "strength_score": 0.0,
    }
    planets_table.insert(0, asc_dict)
    planet_details["Ascendant (Lagna)"] = asc_dict
    planet_details["Ascendant"] = asc_dict

    # 3. Varga Table Data for current selected varga
    varga_table = _build_varga_table(
        chart=chart,
        varga_chart=varga_chart,
        varga_enum=varga_enum,
        sign_mode=req.sign_mode,
        neechabhanga_planets=neechabhanga_planets,
    )

    # 4. Placidus House Cusps & KP Table
    cusps_table = []
    for cusp in chart.placidus_houses:
        h_num = cusp.house_number
        kp_res = KPEngine.resolve_kp_sub(cusp.cusp_longitude)
        h_signifs = kp_matrix.houses.get(h_num)

        a_p = ",".join(p.value[:2] for p in h_signifs.level_a) if h_signifs and h_signifs.level_a else "-"
        b_p = ",".join(p.value[:2] for p in h_signifs.level_b) if h_signifs and h_signifs.level_b else "-"
        c_p = ",".join(p.value[:2] for p in h_signifs.level_c) if h_signifs and h_signifs.level_c else "-"
        d_p = ",".join(p.value[:2] for p in h_signifs.level_d) if h_signifs and h_signifs.level_d else "-"
        s_name = cusp.sign.english_name if req.sign_mode == "english" else cusp.sign.sanskrit_name

        cusps_table.append({
            "house": f"House {h_num:02d}",
            "cusp": h_num,
            "sign": s_name,
            "sign_lord": cusp.sign.lord.value,
            "degree": cusp.dms.formatted,
            "star_lord": kp_res.star_lord.value,
            "sub_lord": kp_res.sub_lord.value,
            "sub_sub_lord": kp_res.sub_sub_lord.value,
            "sig_a": a_p,
            "sig_b": b_p,
            "sig_c": c_p,
            "sig_d": d_p,
        })

    # 5. Jaimini Karakas (7 and 8 schemes) and Arudha Padas
    chara_karakas_7 = [
        {
            "code": item.role_code,
            "role": item.role_name.value,
            "karaka": item.role_code,
            "karaka_name": item.role_name.value,
            "planet": item.planet.value,
            "sign": ZODIAC_SIGNS[item.sign_id]["english_name"] if req.sign_mode == "english" else item.sign_name,
            "degree": item.dms.formatted,
        }
        for item in karakas_7.karakas
    ]

    chara_karakas_8 = [
        {
            "code": item.role_code,
            "role": item.role_name.value,
            "karaka": item.role_code,
            "karaka_name": item.role_name.value,
            "planet": item.planet.value,
            "sign": ZODIAC_SIGNS[item.sign_id]["english_name"] if req.sign_mode == "english" else item.sign_name,
            "degree": item.dms.formatted,
        }
        for item in karakas_8.karakas
    ]

    arudha_padas = [
        {
            "pada_name": item.pada_name,
            "pada": item.pada_name,
            "house": f"House {item.final_house}",
            "house_number": item.house_number,
            "house_from_lagna": item.final_house,
            "final_house": item.final_house,
            "sign_id": item.sign_id,
            "sign": ZODIAC_SIGNS[item.sign_id]["english_name"] if req.sign_mode == "english" else item.sign_name,
            "sign_lord": item.sign_lord.value,
            "exception": "10-House Shift" if item.is_exception_applied else "Standard",
            "is_special": item.house_number in (1, 12),
        }
        for item in arudhas.padas
    ]

    # 6. Vimshottari Dashas with 120-year tree
    active_dasha = VimshottariDashaEngine.get_current_dasha(dashas, target_dt)

    current_pratyantardashas = []
    if active_dasha and active_dasha[1]:
        pds_list = active_dasha[1].pratyantardashas
        for pd_idx, pd in enumerate(pds_list):
            is_last_pd = pd_idx == len(pds_list) - 1
            is_active_pd = (pd.start_date <= target_dt <= pd.end_date) if is_last_pd else (pd.start_date <= target_dt < pd.end_date)
            pd_status = "ACTIVE" if is_active_pd else ("COMPLETED" if pd.end_date <= target_dt else "UPCOMING")
            pd_days = pd.duration_days
            pd_duration_str = f"{pd_days:.1f}d" if pd_days >= 1 else f"{pd_days * 24:.0f}h"
            current_pratyantardashas.append({
                "lord": pd.lord.value,
                "start": pd.start_date.strftime("%d %b %Y"),
                "end": pd.end_date.strftime("%d %b %Y"),
                "duration": pd_duration_str,
                "is_active": is_active_pd,
                "status": pd_status,
            })

    dasha_summary = {
        "md": active_dasha[0].lord.value if active_dasha else "-",
        "ad": active_dasha[1].lord.value if active_dasha else "-",
        "pd": active_dasha[2].lord.value if active_dasha else "-",
        "md_range": f"{active_dasha[0].start_date.strftime('%b %Y')} → {active_dasha[0].end_date.strftime('%b %Y')}" if active_dasha else "-",
        "ad_range": f"{active_dasha[1].start_date.strftime('%d %b %Y')} → {active_dasha[1].end_date.strftime('%d %b %Y')}" if active_dasha else "-",
        "pd_range": f"{active_dasha[2].start_date.strftime('%d %b %Y')} → {active_dasha[2].end_date.strftime('%d %b %Y')}" if active_dasha else "-",
        "current_pratyantardashas": current_pratyantardashas,
    }

    # Format Jaimini Chara Dasha (K.N. Rao System)
    chara_dasha_summary = {
        "lagna_sign": chara_dasha.lagna_sign_english if req.sign_mode == "english" else chara_dasha.lagna_sign_name,
        "ninth_sign": chara_dasha.ninth_sign_english if req.sign_mode == "english" else chara_dasha.ninth_sign_name,
        "order": "Direct (Savya)" if chara_dasha.is_direct_order else "Reverse (Apasavya)",
        "active_md": (
            chara_dasha.active_mahadasha.sign_english if req.sign_mode == "english" else chara_dasha.active_mahadasha.sign_name
        ) if chara_dasha.active_mahadasha else "-",
        "active_md_lord": chara_dasha.active_mahadasha.sign_lord if chara_dasha.active_mahadasha else "-",
        "active_ad": (
            chara_dasha.active_antardasha.sign_english if req.sign_mode == "english" else chara_dasha.active_antardasha.sign_name
        ) if chara_dasha.active_antardasha else "-",
        "active_ad_lord": chara_dasha.active_antardasha.sign_lord if chara_dasha.active_antardasha else "-",
        "md_range": f"{chara_dasha.active_mahadasha.start_date.strftime('%b %Y')} → {chara_dasha.active_mahadasha.end_date.strftime('%b %Y')}" if chara_dasha.active_mahadasha else "-",
        "ad_range": f"{chara_dasha.active_antardasha.start_date.strftime('%d %b %Y')} → {chara_dasha.active_antardasha.end_date.strftime('%d %b %Y')}" if chara_dasha.active_antardasha else "-",
    }

    chara_dasha_periods = []
    for md_idx, md in enumerate(chara_dasha.mahadashas):
        ad_rows = []
        for ad in md.antardashas:
            ad_status = "ACTIVE" if ad.is_active else ("COMPLETED" if ad.end_date < target_dt else "UPCOMING")
            ad_rows.append({
                "sign_id": ad.sign_id,
                "sign": ad.sign_english if req.sign_mode == "english" else ad.sign_name,
                "lord": ad.sign_lord,
                "duration": f"{ad.duration_months:.0f} Mo",
                "start": ad.start_date.strftime("%d %b %Y"),
                "end": ad.end_date.strftime("%d %b %Y"),
                "is_active": ad.is_active,
                "status": ad_status,
            })
        md_status = "ACTIVE" if md.is_active else ("COMPLETED" if md.end_date < target_dt else "UPCOMING")
        chara_dasha_periods.append({
            "idx": md_idx,
            "cycle": md.cycle,
            "sign_id": md.sign_id,
            "sign": md.sign_english if req.sign_mode == "english" else md.sign_name,
            "lord": md.sign_lord,
            "duration": f"{md.duration_years} Yrs",
            "start": md.start_date.strftime("%d %b %Y"),
            "end": md.end_date.strftime("%d %b %Y"),
            "is_active": md.is_active,
            "status": md_status,
            "antardashas": ad_rows,
        })

    # AI Ground-Truth Context Dossier & Serializer
    ai_dossier = AIContextEngine.generate(
        chart=chart,
        yogas_report=yogas_report,
        ashtakavarga_report=ashtakavarga_report,
        dashas=dashas,
        gochar_report=gochar_report,
        aspects_report=aspects_report,
        friendships_report=friendships_report,
        functional_report=functional_report,
        strength_report=strength_report,
        dasha_summary=dasha_summary,
        birth_city=req.city,
        effective_time_str=effective_dt.strftime("%H:%M:%S"),
        effective_date_str=effective_dt.strftime("%Y-%m-%d"),
        chara_dasha=chara_dasha,
        gender=req.gender,
        chara_karakas_7=karakas_7,
        chara_karakas_8=karakas_8,
        arudhas=arudhas,
        rashi_drishti=rashi_drishti,
        kp_matrix=kp_matrix,
        reference_dt=target_dt if req.target_date else None,
    )

    mahadashas = []
    mds_list = dashas.mahadashas
    for md_idx, md in enumerate(mds_list):
        is_last_md = md_idx == len(mds_list) - 1
        is_active_md = (md.start_date <= target_dt <= md.end_date) if is_last_md else (md.start_date <= target_dt < md.end_date)
        md_status = "ACTIVE" if is_active_md else ("COMPLETED" if md.end_date <= target_dt else "UPCOMING")
        md_duration_years = md.duration_days / 365.2425

        antardashas = []
        ads_list = md.antardashas
        for ad_idx, ad in enumerate(ads_list):
            is_last_ad = ad_idx == len(ads_list) - 1
            is_active_ad = (ad.start_date <= target_dt <= ad.end_date) if is_last_ad else (ad.start_date <= target_dt < ad.end_date)
            ad_status = "ACTIVE" if is_active_ad else ("COMPLETED" if ad.end_date <= target_dt else "UPCOMING")
            ad_months = ad.duration_days / 30.4375
            ad_duration_str = f"{ad_months:.1f}m" if ad_months >= 1 else f"{int(ad.duration_days)}d"

            pratyantardashas = []
            pds_inner = ad.pratyantardashas
            for pd_idx, pd in enumerate(pds_inner):
                is_last_pd = pd_idx == len(pds_inner) - 1
                is_active_pd = (pd.start_date <= target_dt <= pd.end_date) if is_last_pd else (pd.start_date <= target_dt < pd.end_date)
                pd_status = "ACTIVE" if is_active_pd else ("COMPLETED" if pd.end_date <= target_dt else "UPCOMING")
                pd_days = pd.duration_days
                pd_duration_str = f"{pd_days:.1f}d" if pd_days >= 1 else f"{pd_days * 24:.0f}h"
                pratyantardashas.append({
                    "lord": pd.lord.value,
                    "start": pd.start_date.strftime("%d %b %Y"),
                    "end": pd.end_date.strftime("%d %b %Y"),
                    "duration": pd_duration_str,
                    "is_active": is_active_pd,
                    "status": pd_status,
                })

            antardashas.append({
                "lord": ad.lord.value,
                "start": ad.start_date.strftime("%d %b %Y"),
                "end": ad.end_date.strftime("%d %b %Y"),
                "duration": ad_duration_str,
                "is_active": is_active_ad,
                "status": ad_status,
                "pratyantardashas": pratyantardashas,
            })

        mahadashas.append({
            "lord": md.lord.value,
            "start": md.start_date.strftime("%d %b %Y"),
            "end": md.end_date.strftime("%d %b %Y"),
            "duration": f"{md_duration_years:.1f} Yrs",
            "is_active": is_active_md,
            "status": md_status,
            "antardashas": antardashas,
        })

    # 7. Render Chart SVG
    varga_title = f"{req.selected_varga} Chart"
    if req.chart_style == "north":
        svg_str = generate_north_indian_svg(
            chart=chart,
            varga_chart=varga_chart,
            transit_chart=transit_overlay,
            title=varga_title,
            sign_mode=req.sign_mode,
            theme_mode=req.theme_mode,
        )
    else:
        svg_str = generate_south_indian_svg(
            chart=chart,
            varga_chart=varga_chart,
            transit_chart=transit_overlay,
            title=varga_title,
            sign_mode=req.sign_mode,
            theme_mode=req.theme_mode,
        )

    # 8. Render Sarvashtakavarga (SAV) Visual Chart
    sav_chart_svg = generate_ashtakavarga_svg(
        chart=chart,
        av_report=ashtakavarga_report,
        chart_style=req.chart_style,
        sign_mode=req.sign_mode,
        theme_mode=req.theme_mode,
    )

    return {
        "status": "success",
        "summary": summary,
        "chart_svg": svg_str,
        "sav_chart_svg": sav_chart_svg,
        "selected_varga": req.selected_varga,
        "chart_style": req.chart_style,
        "sign_mode": req.sign_mode,
        "theme_mode": req.theme_mode,
        "show_gochar": req.show_gochar,
        "planets_table": planets_table,
        "planet_details": planet_details,
        "varga_table": varga_table,
        "cusps_table": cusps_table,
        "chara_karakas_7": chara_karakas_7,
        "chara_karakas_8": chara_karakas_8,
        "arudha_padas": arudha_padas,
        "rashi_drishti": rashi_drishti.model_dump(),
        "chara_dasha_summary": chara_dasha_summary,
        "chara_dasha_periods": chara_dasha_periods,
        "dasha_summary": dasha_summary,
        "mahadashas": mahadashas,
        "yogas_summary": yogas_report.summary.model_dump(),
        "yogas_list": [y.model_dump() for y in yogas_report.yogas],
        "ashtakavarga": ashtakavarga_report.model_dump(),
        "gochar": gochar_report.model_dump(),
        "aspects": aspects_report.model_dump(),
        "friendships": friendships_report.model_dump(),
        "functional_nature": functional_report.model_dump(),
        "planetary_strength": strength_report.model_dump(),
        "ai_dossier": ai_dossier.model_dump(),
        "gender": req.gender,
    }


# --- API Endpoints ---

@app.post("/api/calculate")
def calculate_chart(req: ChartCalculationRequest):
    """Calculates all chart features and returns formatted data with active SVG."""
    try:
        return _compute_chart_and_visuals(req)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/ai/dossier")
def get_ai_dossier(req: ChartCalculationRequest):
    """Generates the ground-truth AI dossier for LLM interpretation."""
    try:
        data = _compute_chart_and_visuals(req)
        return {
            "status": "success",
            "ai_dossier": data["ai_dossier"],
        }
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.get("/api/ai/config")
async def get_ai_config(x_gemini_api_key: Optional[str] = Header(default=None)):
    """Returns AI configuration status (whether a server API key is configured and supported models)."""
    server_key = get_effective_api_key()
    api_key = x_gemini_api_key
    effective_key = api_key.strip() if (api_key and api_key.strip()) else server_key
    available_models: List[str] = []
    if effective_key:
        available_models = await discover_available_models(effective_key)
    return {
        "status": "success",
        "has_server_key": bool(server_key),
        "default_model": DEFAULT_MODEL,
        "synthesis_model": SYNTHESIS_MODEL,
        "fallback_model": FALLBACK_MODEL,
        "preferred_models": PREFERRED_MODELS,
        "role_models": ROLE_MODEL_CHAINS,
        "available_models": available_models,
    }


@app.post("/api/ai/synthesize")
async def ai_synthesize(
    req: AISynthesizeRequest,
    request: Request,
    x_gemini_api_key: Optional[str] = Header(default=None),
):
    """Streams multi-agent Three Eyes analysis and Maha-Synthesis via SSE."""
    _check_ai_rate_limit(request)
    effective_key = (
        x_gemini_api_key.strip()
        if (x_gemini_api_key and x_gemini_api_key.strip())
        else req.user_api_key
    )
    try:
        data = await run_in_threadpool(_compute_chart_and_visuals, req.chart_params)
        return StreamingResponse(
            TrinetriOrchestrator.stream_synthesis(
                data=data,
                pillar=req.pillar,
                custom_query=req.custom_query or "",
                api_key=effective_key,
                model=req.model,
                force_refresh=req.force_refresh,
            ),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            },
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/ai/chat")
async def ai_chat(
    req: AIChatRequest,
    request: Request,
    x_gemini_api_key: Optional[str] = Header(default=None),
):
    """Streams conversational astrological dialogue with ground-truth dossier anchor."""
    _check_ai_rate_limit(request)
    effective_key = (
        x_gemini_api_key.strip()
        if (x_gemini_api_key and x_gemini_api_key.strip())
        else req.user_api_key
    )
    try:
        data = await run_in_threadpool(_compute_chart_and_visuals, req.chart_params)
        return StreamingResponse(
            TrinetriOrchestrator.stream_chat(
                data=data,
                messages=req.messages,
                api_key=effective_key,
                model=req.model,
                active_reading_summary=req.active_reading_summary,
            ),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            },
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/vargas")
def calculate_vargas(req: VargaCalculationRequest):
    """Calculates a specific harmonic Varga chart and returns updated SVG and table."""
    try:
        return _compute_varga_only(req.chart_params, req.varga)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


def _build_partner_birth_input(
    partner: PartnerBirthInput,
    ayanamsha: str,
    node_type: str,
) -> BirthInput:
    """Normalizes a PartnerBirthInput into a BirthInput for Swiss Ephemeris calculation."""
    ayanamsha_val = ayanamsha.replace("-", "_") if ayanamsha == "Fagan-Bradley" else ayanamsha
    ayan_enum = AyanamshaType(ayanamsha_val)
    node_enum = NodeType.TRUE if node_type == "True" else NodeType.MEAN
    return BirthInput(
        year=partner.year,
        month=partner.month,
        day=partner.day,
        hour=partner.hour,
        minute=partner.minute,
        second=partner.second,
        location=GeoLocationModel(
            latitude=partner.latitude,
            longitude=partner.longitude,
            city=partner.city,
            timezone_str=partner.timezone_str,
        ),
        ayanamsha=ayan_enum,
        node_type=node_enum,
        house_system=HouseSystemType.PLACIDUS,
        gender=partner.gender,
    )


def _compute_compatibility_and_visuals(req: CompatibilityRequest) -> dict[str, Any]:
    """Runs full 5-layer deterministic Trinetri compatibility analysis + isolated SVGs."""
    bi_a = _build_partner_birth_input(req.partner_a, req.ayanamsha, req.node_type)
    bi_b = _build_partner_birth_input(req.partner_b, req.ayanamsha, req.node_type)

    chart_a = ephemeris_engine.calculate_chart(bi_a)
    chart_b = ephemeris_engine.calculate_chart(bi_b)

    ref_dt = _parse_target_datetime(req.reference_date)
    report = CompatibilityEngine.evaluate(
        chart_a=chart_a,
        chart_b=chart_b,
        label_a=(req.partner_a.label or "Partner A").strip() or "Partner A",
        label_b=(req.partner_b.label or "Partner B").strip() or "Partner B",
        sign_mode=req.sign_mode,
        reference_dt=ref_dt,
    )

    d9_a = VargaChartEngine.generate_varga_chart(chart_a, VargaType.D9)
    d9_b = VargaChartEngine.generate_varga_chart(chart_b, VargaType.D9)

    svg_fn = generate_north_indian_svg if req.chart_style == "north" else generate_south_indian_svg
    lbl_a = report.partner_a_summary["label"]
    lbl_b = report.partner_b_summary["label"]

    report.partner_a_d1_svg = svg_fn(
        chart=chart_a,
        title=f"{lbl_a} — D1 Rashi",
        sign_mode=req.sign_mode,
        theme_mode=req.theme_mode,
        id_prefix="pa_d1_",
    )
    report.partner_b_d1_svg = svg_fn(
        chart=chart_b,
        title=f"{lbl_b} — D1 Rashi",
        sign_mode=req.sign_mode,
        theme_mode=req.theme_mode,
        id_prefix="pb_d1_",
    )
    report.partner_a_d9_svg = svg_fn(
        chart=chart_a,
        varga_chart=d9_a,
        title=f"{lbl_a} — D9 Navamsha",
        sign_mode=req.sign_mode,
        theme_mode=req.theme_mode,
        id_prefix="pa_d9_",
    )
    report.partner_b_d9_svg = svg_fn(
        chart=chart_b,
        varga_chart=d9_b,
        title=f"{lbl_b} — D9 Navamsha",
        sign_mode=req.sign_mode,
        theme_mode=req.theme_mode,
        id_prefix="pb_d9_",
    )
    report.radar_svg = generate_compatibility_radar_svg(
        pillars=report.pillars,
        theme_mode=req.theme_mode,
    )

    return report.model_dump()


@app.post("/api/compatibility/calculate")
def calculate_compatibility(req: CompatibilityRequest):
    """Calculates full 5-layer Trinetri romantic/marriage compatibility with SVGs and AI dossier."""
    try:
        return _compute_compatibility_and_visuals(req)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.get("/api/geocode")
def geocode_city(query: str = Query(..., min_length=2)):
    """Geocodes a city or location query, returning coordinates and IANA timezone."""
    try:
        lat, lon, city, country = geo_resolver.geocode(query)
        tz = geo_resolver.get_timezone_for_coordinates(lat, lon)
        return {
            "status": "success",
            "city": city or query,
            "country": country or "",
            "latitude": round(lat, 4),
            "longitude": round(lon, 4),
            "timezone_str": tz,
            "display_name": f"{city or query}, {country}" if country else (city or query),
        }
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Location lookup failed: {str(exc)}")


# --- Static Assets & Frontend Serving ---

if FRONTEND_DIR.is_dir():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")

@app.get("/favicon.ico")
def serve_favicon():
    """Serves the website favicon."""
    favicon_file = FRONTEND_DIR / "favicon.png"
    if favicon_file.exists():
        return FileResponse(
            str(favicon_file),
            media_type="image/png",
            headers={
                "Cache-Control": "public, max-age=86400",
            },
        )
    return JSONResponse(status_code=404, content={"message": "Favicon not found."})

@app.get("/api/learn/constants")
def get_learn_constants():
    """Returns canonical Vedic astrology constants serialized directly from local engines."""
    global _LEARN_CONSTANTS_CACHE
    if _LEARN_CONSTANTS_CACHE is None:
        _LEARN_CONSTANTS_CACHE = build_learn_constants_payload()
    cache_header = "no-cache, must-revalidate" if _is_dev_mode() else "public, max-age=3600, must-revalidate"
    return JSONResponse(content=_LEARN_CONSTANTS_CACHE, headers={"Cache-Control": cache_header})


@app.get("/learn")
def serve_learn():
    """Serves the dedicated Trinetri Jyotish Academy (/learn) HTML page."""
    learn_file = FRONTEND_DIR / "learn.html"
    if not learn_file.exists():
        return JSONResponse(
            status_code=404,
            content={"message": "Learn page not yet created."},
        )
    if _is_dev_mode():
        headers = {
            "Cache-Control": "no-cache, no-store, must-revalidate",
            "Pragma": "no-cache",
            "Expires": "0",
        }
    else:
        headers = {
            "Cache-Control": "public, max-age=300, must-revalidate",
        }
    return FileResponse(str(learn_file), headers=headers)


@app.get("/compatibility")
def serve_compatibility():
    """Serves the dedicated Trinetri Compatibility Analysis HTML page."""
    compat_file = FRONTEND_DIR / "compatibility.html"
    if not compat_file.exists():
        return JSONResponse(
            status_code=404,
            content={"message": "Compatibility page not yet created."},
        )
    return FileResponse(
        str(compat_file),
        headers={
            "Cache-Control": "no-cache, no-store, must-revalidate",
            "Pragma": "no-cache",
            "Expires": "0",
        },
    )


@app.get("/")
def serve_index():
    """Serves the main application HTML page."""
    index_file = FRONTEND_DIR / "index.html"
    if not index_file.exists():
        return JSONResponse(
            status_code=404,
            content={"message": "Frontend index.html not yet created."},
        )
    return FileResponse(
        str(index_file),
        headers={
            "Cache-Control": "no-cache, no-store, must-revalidate",
            "Pragma": "no-cache",
            "Expires": "0",
        },
    )
