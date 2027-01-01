"""Pytest Test Suite for Phase 2 Domain Logic Engines (Parashari, KP, and Jaimini).

Validates:
- BPHS Divisional Charts (D1, D2, D3, D7, D9, D10, D12, D30, D60)
- Recursive Vimshottari Dasha generation with exact calendar end-dates
- KP 1–249 Sub-Lord table generation and Sub/Sub-Sub resolution
- KP 4-Fold Significators Matrix (Levels A, B, C, D)
- Jaimini 7 and 8 Chara Karaka rankings with Rahu degree inversion
- Arudha Padas calculation with BPHS 1st/7th shift exceptions
- Rashi Drishti sign aspect matrix
"""

from datetime import datetime
import pytest
from zoneinfo import ZoneInfo

from core.constants import AyanamshaType, HouseSystemType, NodeType, PlanetEnum
from core.ephemeris import EphemerisEngine
from engines.jaimini import JaiminiEngine, JaiminiKarakaRole
from engines.kp import KPEngine
from engines.parashari import (
    VargaChartEngine,
    VargaType,
    VimshottariDashaEngine,
)
from engines.aspects import AspectsEngine
from engines.ashtakavarga import AshtakavargaEngine
from engines.gochar import GocharEngine
from engines.yogas import YogaDetectorEngine, YogaNature
from engines.trinetri_orchestrator import TrinetriOrchestrator
from schemas.models import BirthInput, GeoLocationModel


@pytest.fixture(scope="module")
def reference_chart():
    """Generates the verified reference birth chart (Jaipur, India: Oct 15, 1995 14:30 IST)."""
    engine = EphemerisEngine()
    birth_input = BirthInput(
        year=1995,
        month=10,
        day=15,
        hour=14,
        minute=30,
        second=0.0,
        location=GeoLocationModel(
            latitude=26.9124,
            longitude=75.7873,
            city="Jaipur",
            country="India",
            timezone_str="Asia/Kolkata",
        ),
        ayanamsha=AyanamshaType.LAHIRI,
        node_type=NodeType.TRUE,
        house_system=HouseSystemType.PLACIDUS,
    )
    return engine.calculate_chart(birth_input)


# =========================================================================
# 1. Parashari Varga Charts Tests
# =========================================================================

class TestParashariVargas:
    def test_d9_navamsha_calculations(self, reference_chart) -> None:
        """Validates Navamsha (D9) calculation for Sun and Ascendant."""
        d9_chart = VargaChartEngine.generate_varga_chart(reference_chart, VargaType.D9)

        # Sun is at 177.73° (Virgo / Kanya 27°43' 57")
        # Virgo is Earthy sign (starts from Capricorn 10).
        # Intra-deg = 27.7325 / 3.333333 = part 8 -> (10 + 8 - 1) % 12 + 1 = 6 (Virgo / Kanya)
        sun_d9 = d9_chart.planets[PlanetEnum.SUN]
        assert sun_d9.sign_name == "Kanya"
        assert sun_d9.sign_id == 6

        # Ascendant is at 289.048° (Capricorn / Makara 19°02' 52")
        # Capricorn is Earthy sign (starts from Capricorn 10).
        # Intra-deg = 19.048 / 3.333333 = part 5 -> (10 + 5 - 1) % 12 + 1 = 3 (Gemini / Mithuna)
        asc_d9 = d9_chart.ascendant
        assert asc_d9.sign_name == "Mithuna"
        assert asc_d9.sign_id == 3

    def test_all_supported_vargas(self, reference_chart) -> None:
        """Ensures all 16 Parashari Shodashavarga charts calculate without errors."""
        vargas = list(VargaType)
        assert len(vargas) == 16
        for v in vargas:
            chart = VargaChartEngine.generate_varga_chart(reference_chart, v)
            assert chart.varga == v
            assert 1 <= chart.ascendant.sign_id <= 12
            assert len(chart.planets) == 12  # 9 Grahas + 3 Outers

    def test_new_shodashavargas_bphs_spot_checks(self) -> None:
        """Verifies BPHS Ch. 6 sign formulas for D4, D16, D20, D24, D27, D40, and D45."""
        cases = [
            (10.0, VargaType.D4, 4),    # Aries 10° -> Cancer
            (1.0, VargaType.D16, 1),    # Aries 1° (part 0, < 1.875°) -> Aries
            (31.0, VargaType.D16, 5),   # Taurus 1° (part 0, < 1.875°) -> Leo
            (1.0, VargaType.D20, 1),    # Aries 1° -> Aries
            (31.0, VargaType.D20, 9),   # Taurus 1° -> Sagittarius
            (1.0, VargaType.D24, 5),    # Aries 1° -> Leo
            (31.0, VargaType.D24, 4),   # Taurus 1° -> Cancer
            (1.0, VargaType.D27, 1),    # Aries 1° -> Aries
            (31.0, VargaType.D27, 4),   # Taurus 1° -> Cancer
            (0.5, VargaType.D40, 1),    # Aries 0.5° -> Aries
            (30.5, VargaType.D40, 7),   # Taurus 0.5° -> Libra
            (0.5, VargaType.D45, 1),    # Aries 0.5° -> Aries
            (30.5, VargaType.D45, 5),   # Taurus 0.5° -> Leo
        ]
        for lon, varga, expected_sign in cases:
            pos = VargaChartEngine.calculate_point_varga(lon, varga)
            assert pos.sign_id == expected_sign, (
                f"{varga.value} at {lon}°: expected sign {expected_sign}, got {pos.sign_id}"
            )


# =========================================================================
# 2. Vimshottari Dasha Engine Tests
# =========================================================================

class TestVimshottariDasha:
    def test_birth_dasha_balance(self, reference_chart) -> None:
        """Validates Moon's birth dasha balance calculation."""
        moon_lon = reference_chart.planets[PlanetEnum.MOON].longitude
        birth_dt = reference_chart.utc_datetime

        tree = VimshottariDashaEngine.generate_dasha_tree(birth_dt, moon_lon)

        # Moon is in Ardra (Lord: Rahu, 18 years)
        assert tree.moon_nakshatra_name == "Ardra"
        assert tree.birth_mahadasha_lord == PlanetEnum.RAHU

        # 0.0 < balance < 18.0 years
        assert 0.0 < tree.birth_balance_years < 18.0

        # First Mahadasha should end at birth + balance_years
        first_md = tree.mahadashas[0]
        assert first_md.lord == PlanetEnum.RAHU
        assert first_md.start_date == birth_dt
        assert len(first_md.antardashas) >= 1

        # Second Mahadasha must be Jupiter (16 years)
        second_md = tree.mahadashas[1]
        assert second_md.lord == PlanetEnum.JUPITER
        assert abs(second_md.duration_days - (16 * 365.2425)) < 1.0

    def test_current_dasha_lookup(self, reference_chart) -> None:
        """Validates resolving active MD, AD, PD for a specific date."""
        moon_lon = reference_chart.planets[PlanetEnum.MOON].longitude
        birth_dt = reference_chart.utc_datetime

        tree = VimshottariDashaEngine.generate_dasha_tree(birth_dt, moon_lon)
        target_date = datetime(2026, 8, 25, 0, 0, 0, tzinfo=ZoneInfo("UTC"))

        res = VimshottariDashaEngine.get_current_dasha(tree, target_date)
        assert res is not None
        md, ad, pd = res
        assert md.start_date <= target_date <= md.end_date
        assert ad.start_date <= target_date <= ad.end_date
        assert pd.start_date <= target_date <= pd.end_date


# =========================================================================
# 3. KP System Engine Tests
# =========================================================================

class TestKPEngine:
    def test_kp_249_table_generation(self) -> None:
        """Validates canonical 249-entry table integrity and boundaries."""
        table = KPEngine.get_kp_249_table()
        assert len(table) == 249

        # Row 1 must start at 0.0° (Aries, Ashwini, Ketu star, Ketu sub)
        first = table[0]
        assert first.sub_number == 1
        assert first.sign_id == 1
        assert first.star_lord == PlanetEnum.KETU
        assert first.sub_lord == PlanetEnum.KETU
        assert first.start_longitude == 0.0

        # Row 249 must end at 360.0° (Pisces, Revati, Mercury star, Saturn sub)
        last = table[-1]
        assert last.sub_number == 249
        assert last.sign_id == 12
        assert abs(last.end_longitude - 360.0) < 1e-6

        # Check continuity (no gaps between consecutive subs)
        for i in range(len(table) - 1):
            assert abs(table[i].end_longitude - table[i + 1].start_longitude) < 1e-6

    def test_kp_sub_resolution(self) -> None:
        """Validates resolving a known longitude to 4-tier KP lords."""
        # 177.7325° (Virgo / Kanya, Chitra Nakshatra)
        res = KPEngine.resolve_kp_sub(177.7325)
        assert res.sign_name == "Kanya"
        assert res.sign_lord == PlanetEnum.MERCURY
        assert res.nakshatra_name == "Chitra"
        assert res.star_lord == PlanetEnum.MARS
        assert 1 <= res.sub_number <= 249
        assert res.sub_start_deg <= 177.7325 <= res.sub_end_deg
        assert res.sub_sub_start_deg <= 177.7325 <= res.sub_sub_end_deg

    def test_kp_sub_sub_split_boundary_continuity(self) -> None:
        """Validates KP Sub-Sub Lord continuity across 30° zodiac boundaries."""
        # Krittika (Star lord Sun) Rahu sub crosses 30° boundary (Part 1 in Aries, Part 2 in Taurus)
        # Part 1 just before boundary: 29.95°
        res_before = KPEngine.resolve_kp_sub(29.95)
        # Part 2 just after boundary: 30.05°
        res_after = KPEngine.resolve_kp_sub(30.05)

        assert res_before.sub_lord == PlanetEnum.RAHU
        assert res_after.sub_lord == PlanetEnum.RAHU
        assert res_before.sign_name == "Mesha"
        assert res_after.sign_name == "Vrishabha"

        # Both points must properly resolve sub-sub intervals
        assert res_before.sub_sub_start_deg <= 29.95 <= res_before.sub_sub_end_deg
        assert res_after.sub_sub_start_deg <= 30.05 <= res_after.sub_sub_end_deg

    def test_kp_4fold_significators(self, reference_chart) -> None:
        """Validates 4-Fold Significators Matrix across all 12 houses."""
        matrix = KPEngine.calculate_4fold_significators(reference_chart)
        assert len(matrix.houses) == 12

        # House 1 should have Level D as Capricorn lord (Saturn)
        h1 = matrix.houses[1]
        assert h1.level_d == [PlanetEnum.SATURN]

        # Verify planets significations dictionary structure
        for p in reference_chart.planets.keys():
            assert p in matrix.planets_significations
            assert "A" in matrix.planets_significations[p]
            assert "B" in matrix.planets_significations[p]
            assert "C" in matrix.planets_significations[p]
            assert "D" in matrix.planets_significations[p]


# =========================================================================
# 4. Jaimini Engine Tests
# =========================================================================

class TestJaiminiEngine:
    def test_7_chara_karakas(self, reference_chart) -> None:
        """Validates classical 7 Chara Karaka ranking (AK down to DK)."""
        result = JaiminiEngine.calculate_chara_karakas(reference_chart, scheme=7)
        assert len(result.karakas) == 7

        # Ensure degrees are strictly descending
        degrees = [k.effective_ranking_degree for k in result.karakas]
        for i in range(len(degrees) - 1):
            assert degrees[i] >= degrees[i + 1]

        # In reference chart: Sun is at 27.73° (highest) -> AK
        assert result.by_role["AK"].planet == PlanetEnum.SUN
        assert result.by_role["AK"].role_name == JaiminiKarakaRole.AK

    def test_8_chara_karakas_rahu_inversion(self, reference_chart) -> None:
        """Validates 8 Chara Karaka ranking with Rahu reverse-degree mathematics."""
        result = JaiminiEngine.calculate_chara_karakas(reference_chart, scheme=8)
        assert len(result.karakas) == 8

        # Rahu is at Libra 2°43' -> Intra deg is 2.72° -> Inverted is 30.0 - 2.72 = 27.28°
        rahu_item = result.by_planet[PlanetEnum.RAHU]
        assert abs(rahu_item.effective_ranking_degree - (30.0 - rahu_item.intra_sign_degree)) < 1e-4

        # Degrees must be strictly sorted descending
        degrees = [k.effective_ranking_degree for k in result.karakas]
        for i in range(len(degrees) - 1):
            assert degrees[i] >= degrees[i + 1]

    def test_arudha_padas_with_exceptions(self, reference_chart) -> None:
        """Validates Arudha Padas and 1st/7th shift exceptions."""
        result = JaiminiEngine.calculate_arudha_padas(reference_chart)
        assert len(result.padas) == 12

        # Verify no Arudha Pada falls in the 1st or 7th house from its source house
        for pada in result.padas:
            h = pada.house_number
            seventh = ((h - 1 + 6) % 12) + 1
            assert pada.final_house != h
            assert pada.final_house != seventh
            assert 1 <= pada.sign_id <= 12
            assert 1 <= pada.final_house <= 12
            assert pada.sign_lord is not None

        # AL (Arudha Lagna) and UL (Upapada Lagna) must be defined
        assert result.arudha_lagna.pada_name == "AL (A1)"
        assert result.upapada_lagna.pada_name == "UL (A12)"

    def test_rashi_drishti_aspects(self, reference_chart) -> None:
        """Validates Jaimini Rashi Drishti sign aspect matrix."""
        aspects = JaiminiEngine.calculate_rashi_drishti(reference_chart)

        # Aries (1, Movable) aspects Scorpio (8), Aquarius (11), Leo (5)
        assert aspects.sign_aspects_map[1] == [8, 11, 5]

        # Taurus (2, Fixed) aspects Cancer (4), Libra (7), Capricorn (10)
        assert aspects.sign_aspects_map[2] == [4, 7, 10]

        # Gemini (3, Dual) aspects Virgo (6), Sagittarius (9), Pisces (12)
        assert aspects.sign_aspects_map[3] == [6, 9, 12]

    def test_chara_dasha_calculation_reference_chart(self, reference_chart) -> None:
        """Validates K.N. Rao Chara Dasha Mahadasha progression and durations under single-lordship."""
        result = JaiminiEngine.calculate_chara_dasha(reference_chart, cycles=2)

        # Lagna is Capricorn (10), 9th from Lagna is Virgo (6)
        assert result.lagna_sign_id == 10
        assert result.ninth_sign_id == 6
        # Virgo (6) is in Apasavya group -> Progression is reverse (indirect)
        assert result.is_direct_order is False

        expected_order = [10, 9, 8, 7, 6, 5, 4, 3, 2, 1, 12, 11]
        assert result.progression_signs == expected_order

        # Verify Cycle 1 durations match canonical K.N. Rao single-lordship rules
        expected_durations = {
            10: 11,  # Capricorn: Saturn in Aquarius (12 - 1 = 11)
            9: 11,   # Sagittarius: Jupiter in Scorpio (12 - 1 = 11)
            8: 12,   # Scorpio: Mars in Scorpio (own sign = 12 under K.N. Rao single-lordship)
            7: 12,   # Libra: Venus in Libra (own sign = 12)
            6: 12,   # Virgo: Mercury in Virgo (own sign = 12)
            5: 11,   # Leo: Sun in Virgo (12 - 1 = 11)
            4: 1,    # Cancer: Moon in Gemini (2 - 1 = 1)
            3: 3,    # Gemini: Mercury in Virgo (4 - 1 = 3)
            2: 5,    # Taurus: Venus in Libra (6 - 1 = 5)
            1: 7,    # Aries: Mars in Scorpio (8 - 1 = 7)
            12: 4,   # Pisces: Jupiter in Scorpio (5 - 1 = 4)
            11: 12,  # Aquarius: Saturn in Aquarius (own sign = 12 under K.N. Rao single-lordship)
        }

        cycle_1_mds = result.mahadashas[:12]
        for md in cycle_1_mds:
            assert md.duration_years == expected_durations[md.sign_id]
            assert md.cycle == 1
            if md.sign_id == 8:
                assert md.sign_lord == "Mars"
            elif md.sign_id == 11:
                assert md.sign_lord == "Saturn"
            for ad in md.antardashas:
                if ad.sign_id == 8:
                    assert ad.sign_lord == "Mars"
                elif ad.sign_id == 11:
                    assert ad.sign_lord == "Saturn"

        # Total Cycle 1 years: 11+11+12+12+12+11+1+3+5+7+4+12 = 101 years
        total_c1_years = sum(md.duration_years for md in cycle_1_mds)
        assert total_c1_years == 101

        # Cycle 2 should also contain 12 signs
        assert len(result.mahadashas) == 24
        assert result.mahadashas[12].cycle == 2

        # Validate Cycle 2 durations (12 if Cycle 1 was 12, else 12 - Cycle 1)
        cycle_2_mds = result.mahadashas[12:]
        for md2 in cycle_2_mds:
            c1_dur = expected_durations[md2.sign_id]
            expected_c2_dur = 12 if c1_dur == 12 else (12 - c1_dur)
            assert md2.duration_years == expected_c2_dur
            assert md2.cycle == 2

    def test_chara_dasha_antardashas(self, reference_chart) -> None:
        """Validates 12 Antardashas per Mahadasha with the Mahadasha sign positioned last."""
        result = JaiminiEngine.calculate_chara_dasha(reference_chart)
        first_md = result.mahadashas[0]  # Capricorn (10)

        assert len(first_md.antardashas) == 12
        # 9th from Capricorn is Virgo (Apasavya) -> Antardashas move reverse, Capricorn is last
        expected_ad_signs = [9, 8, 7, 6, 5, 4, 3, 2, 1, 12, 11, 10]
        actual_ad_signs = [ad.sign_id for ad in first_md.antardashas]
        assert actual_ad_signs == expected_ad_signs

        # Each Antardasha duration = 11 months
        for ad in first_md.antardashas:
            assert ad.duration_months == 11.0

        # Continuous chronological sequence
        for i in range(len(first_md.antardashas) - 1):
            assert first_md.antardashas[i].end_date == first_md.antardashas[i + 1].start_date

    def test_chara_dasha_active_period(self, reference_chart) -> None:
        """Validates active Mahadasha and Antardasha resolution at birth."""
        result = JaiminiEngine.calculate_chara_dasha(reference_chart, target_date=reference_chart.utc_datetime)
        assert result.active_mahadasha is not None
        assert result.active_mahadasha.sign_id == 10  # Capricorn
        assert result.active_antardasha is not None
        assert result.active_antardasha.sign_id == 9   # Sagittarius

    def test_chara_dasha_naive_target_date(self, reference_chart) -> None:
        """Verifies naive datetime inputs do not raise TypeError and resolve active periods cleanly."""
        naive_target = datetime(2000, 6, 15, 12, 0, 0)
        result = JaiminiEngine.calculate_chara_dasha(reference_chart, target_date=naive_target)
        assert result.active_mahadasha is not None
        assert result.active_antardasha is not None

    def test_chara_dasha_boundary_uniqueness(self, reference_chart) -> None:
        """Verifies that on an exact boundary transition, only one Mahadasha is marked active."""
        result = JaiminiEngine.calculate_chara_dasha(reference_chart)
        # Test exact boundary of first Mahadasha
        boundary_dt = result.mahadashas[0].end_date
        res_at_boundary = JaiminiEngine.calculate_chara_dasha(reference_chart, target_date=boundary_dt)
        active_mds = [md for md in res_at_boundary.mahadashas if md.is_active]
        assert len(active_mds) == 1

    def test_chara_dasha_dual_lord_vedic_graha_filtering(self, reference_chart) -> None:
        """Verifies outer planets (Uranus, Neptune, Pluto) do not affect inactive _resolve_dual_lord helper."""
        # Scorpio: Mars in Scorpio (own sign), Ketu in Aries.
        lord, sign_id = JaiminiEngine._resolve_dual_lord(reference_chart, sign_id=8)
        assert lord == PlanetEnum.KETU
        assert sign_id == 1  # Aries

    def test_resolve_dual_lord_sign_nature_rule(self, reference_chart) -> None:
        """Verifies Sign Nature precedence (Dual > Fixed > Movable) in inactive _resolve_dual_lord helper."""
        from core.constants import ZODIAC_SIGNS

        def move(chart, planet: PlanetEnum, sid: int, deg: float):
            p = chart.planets[planet]
            si = ZODIAC_SIGNS[sid]
            return p.model_copy(
                update={
                    "longitude": (sid - 1) * 30.0 + deg,
                    "sign": p.sign.model_copy(
                        update={
                            "id": sid,
                            "sanskrit_name": si["sanskrit_name"],
                            "english_name": si["english_name"],
                            "lord": si["lord"],
                            "intra_sign_degree": deg,
                        }
                    ),
                }
            )

        # Isolate all other Vedic grahas in Pisces (12) so Mars/Ketu and Saturn/Rahu have 0 conjuncts each
        def isolate_others(chart, keep: tuple[PlanetEnum, PlanetEnum]):
            pls = dict(chart.planets)
            for p in JaiminiEngine.VEDIC_GRAHAS:
                if p not in keep:
                    pls[p] = move(chart, p, 12, 10.0)
            return chart.model_copy(update={"planets": pls})

        # Scorpio: Mars in Gemini (Dual, 5 deg) beats Ketu in Leo (Fixed, 5 deg -> traversed 25 deg)
        c1 = isolate_others(reference_chart, (PlanetEnum.MARS, PlanetEnum.KETU))
        c1 = c1.model_copy(update={"planets": {**c1.planets, PlanetEnum.MARS: move(c1, PlanetEnum.MARS, 3, 5.0), PlanetEnum.KETU: move(c1, PlanetEnum.KETU, 5, 5.0)}})
        lord1, s1 = JaiminiEngine._resolve_dual_lord(c1, sign_id=8)
        assert lord1 == PlanetEnum.MARS and s1 == 3

        # Scorpio: Ketu in Leo (Fixed, 25 deg -> traversed 5 deg) beats Mars in Aries (Movable, 28 deg)
        c2 = isolate_others(reference_chart, (PlanetEnum.MARS, PlanetEnum.KETU))
        c2 = c2.model_copy(update={"planets": {**c2.planets, PlanetEnum.MARS: move(c2, PlanetEnum.MARS, 1, 28.0), PlanetEnum.KETU: move(c2, PlanetEnum.KETU, 5, 25.0)}})
        lord2, s2 = JaiminiEngine._resolve_dual_lord(c2, sign_id=8)
        assert lord2 == PlanetEnum.KETU and s2 == 5

        # Aquarius: Saturn in Gemini (Dual, 2 deg) beats Rahu in Leo (Fixed, 2 deg -> traversed 28 deg)
        c3 = isolate_others(reference_chart, (PlanetEnum.SATURN, PlanetEnum.RAHU))
        c3 = c3.model_copy(update={"planets": {**c3.planets, PlanetEnum.SATURN: move(c3, PlanetEnum.SATURN, 3, 2.0), PlanetEnum.RAHU: move(c3, PlanetEnum.RAHU, 5, 2.0)}})
        lord3, s3 = JaiminiEngine._resolve_dual_lord(c3, sign_id=11)
        assert lord3 == PlanetEnum.SATURN and s3 == 3

        # Aquarius: Rahu in Leo (Fixed, 28 deg -> traversed 2 deg) beats Saturn in Aries (Movable, 29 deg)
        c4 = isolate_others(reference_chart, (PlanetEnum.SATURN, PlanetEnum.RAHU))
        c4 = c4.model_copy(update={"planets": {**c4.planets, PlanetEnum.SATURN: move(c4, PlanetEnum.SATURN, 1, 29.0), PlanetEnum.RAHU: move(c4, PlanetEnum.RAHU, 5, 28.0)}})
        lord4, s4 = JaiminiEngine._resolve_dual_lord(c4, sign_id=11)
        assert lord4 == PlanetEnum.RAHU and s4 == 5


# =========================================================================
# 5. Classical Yogas & Doshas Engine Tests
# =========================================================================

class TestYogaEngine:
    def test_yoga_evaluation_structure(self, reference_chart) -> None:
        """Validates complete evaluation report, counts, and active status."""
        report = YogaDetectorEngine.evaluate(reference_chart)
        assert report.summary.total_yogas > 0
        assert report.summary.auspicious_count > 0
        assert report.summary.evaluated_count == len(report.yogas)
        assert report.summary.total_yogas == sum(
            1 for y in report.yogas if y.is_active and not y.is_cancelled
        )

    def test_pancha_mahapurusha_malavya(self, reference_chart) -> None:
        """Validates Malavya Mahapurusha detection (Venus in Libra 10th house Kendra)."""
        report = YogaDetectorEngine.evaluate(reference_chart)
        malavya = next((y for y in report.yogas if y.id == "mahapurusha_venus"), None)
        assert malavya is not None
        assert malavya.nature == YogaNature.MAHAPURUSHA
        assert malavya.is_active is True
        assert "Venus" in malavya.planets_involved

    def test_budhaditya_and_amala_yogas(self, reference_chart) -> None:
        """Validates Budhaditya and Amala Yogas in reference chart."""
        report = YogaDetectorEngine.evaluate(reference_chart)
        budhaditya = next((y for y in report.yogas if y.id == "budhaditya_yoga"), None)
        assert budhaditya is not None
        assert "Sun" in budhaditya.planets_involved
        assert "Mercury" in budhaditya.planets_involved

        amala = next((y for y in report.yogas if y.id == "amala_yoga"), None)
        assert amala is not None
        assert amala.nature == YogaNature.RAJA

    def test_kuja_dosha_cancellation_apavada(self, reference_chart) -> None:
        """Validates Kuja Dosha detection with classical cancellation rule applied."""
        report = YogaDetectorEngine.evaluate(reference_chart)
        kuja = next((y for y in report.yogas if y.id == "kuja_dosha"), None)
        assert kuja is not None
        assert kuja.is_cancelled is True
        assert "Cancelled" in kuja.intensity or kuja.intensity == "Cancelled"
        assert kuja.cancellation_reason is not None
        assert "Vrishchika" in kuja.cancellation_reason

    def test_neechabhanga_7_rules_multi_cancellation(self) -> None:
        """Validates 7-rule Neechabhanga Raja Yoga detection on Sun in Libra chart."""
        engine = EphemerisEngine()
        inp = BirthInput(
            year=1995,
            month=10,
            day=24,
            hour=14,
            minute=30,
            second=0.0,
            location=GeoLocationModel(
                latitude=26.9124,
                longitude=75.7873,
                city="Jaipur",
                country="India",
                timezone_str="Asia/Kolkata",
            ),
            ayanamsha=AyanamshaType.LAHIRI,
            node_type=NodeType.TRUE,
            house_system=HouseSystemType.PLACIDUS,
        )
        chart = engine.calculate_chart(inp)
        report = YogaDetectorEngine.evaluate(chart)
        nb_sun = next((y for y in report.yogas if y.id == "neechabhanga_sun"), None)
        assert nb_sun is not None
        assert "Neechabhanga Raja Yoga" in nb_sun.name
        assert nb_sun.intensity == "Strong"
        assert nb_sun.nature == YogaNature.RAJA
        assert "Venus" in nb_sun.planets_involved
        assert "Dispositor" in nb_sun.description

    def test_shani_sade_sati_card_both_active_and_inactive(self, reference_chart) -> None:
        """Validates that Shani Sade Sati info card is reliably generated for both active and clear charts."""
        # 1. Inactive case (reference chart: Moon in Gemini, Saturn in Aquarius -> 9th from Moon)
        rep = YogaDetectorEngine.evaluate(reference_chart)
        sade = next((y for y in rep.yogas if y.id == "sade_sati"), None)
        assert sade is not None
        assert sade.is_active is False
        assert sade.is_cancelled is True
        assert "Inactive" in sade.intensity
        assert "9th house from natal Moon" in sade.description
        assert sade.cancellation_reason is not None
        assert rep.summary.sade_sati_status == "Inactive"

        # 2. Active 1st phase case (Nov 5 1995: Moon in Pisces, Saturn in Aquarius -> 12th from Moon)
        engine = EphemerisEngine()
        inp_active = BirthInput(
            year=1995,
            month=11,
            day=5,
            hour=12,
            minute=0,
            second=0.0,
            location=GeoLocationModel(
                latitude=26.9124,
                longitude=75.7873,
                city="Jaipur",
                country="India",
                timezone_str="Asia/Kolkata",
            ),
            ayanamsha=AyanamshaType.LAHIRI,
            node_type=NodeType.TRUE,
            house_system=HouseSystemType.PLACIDUS,
        )
        chart_active = engine.calculate_chart(inp_active)
        rep_active = YogaDetectorEngine.evaluate(chart_active)
        sade_active = next((y for y in rep_active.yogas if y.id == "sade_sati"), None)
        assert sade_active is not None
        assert sade_active.is_active is True
        assert sade_active.is_cancelled is False
        assert sade_active.intensity == "Rising (12th)"
        assert "12th house from natal Moon" in sade_active.description
        assert rep_active.summary.sade_sati_status == "Rising (12th)"


# =========================================================================
# 6. Classical Ashtakavarga Engine Tests
# =========================================================================

class TestAshtakavargaEngine:
    def test_sav_337_bindus_invariant(self, reference_chart) -> None:
        """Validates that Sarvashtakavarga (SAV) strictly sums to the classical 337 bindus."""
        report = AshtakavargaEngine.evaluate(reference_chart)
        assert report.summary.total_bindus == 337
        assert sum(sd.total_bindus for sd in report.sarvashtakavarga) == 337
        assert len(report.sarvashtakavarga) == 12

    def test_all_7_planets_bav_totals(self, reference_chart) -> None:
        """Validates individual Bhinnashtakavarga (BAV) classical totals for all 7 planets."""
        report = AshtakavargaEngine.evaluate(reference_chart)
        expected_totals = {
            "Sun": 48,
            "Moon": 49,
            "Mars": 39,
            "Mercury": 54,
            "Jupiter": 56,
            "Venus": 52,
            "Saturn": 39,
        }
        for planet, expected in expected_totals.items():
            assert planet in report.bhinna
            assert report.bhinna[planet].total_raw_bindus == expected
            assert len(report.bhinna[planet].signs) == 12

        # Sum of all 7 planet BAV totals must equal 337
        assert sum(report.bhinna[p].total_raw_bindus for p in expected_totals) == 337

    def test_shodhana_and_shodya_pinda_reductions(self, reference_chart) -> None:
        """Validates Trikona Shodhana, Ekadhipatya Shodhana, and Shodya Pinda calculations."""
        report = AshtakavargaEngine.evaluate(reference_chart)
        for planet, p_rep in report.bhinna.items():
            # Invariant: Reductions can only decrease or maintain bindu totals
            assert p_rep.total_trikona_reduced <= p_rep.total_raw_bindus
            assert p_rep.total_ekadhipatya_reduced <= p_rep.total_trikona_reduced
            # Shodya Pinda
            assert p_rep.rashi_pinda > 0
            assert p_rep.graha_pinda >= 0
            assert p_rep.yoga_pinda == p_rep.rashi_pinda + p_rep.graha_pinda

    def test_lagna_kaksha_calculation(self, reference_chart) -> None:
        """Validates BPHS Chapter 68 Lagna Kaksha subdivision and Lord assignment."""
        report = AshtakavargaEngine.evaluate(reference_chart)
        assert report.lagna_kaksha is not None
        lk = report.lagna_kaksha
        assert lk.lagna_sign_id == 10  # Makara
        assert lk.active_kaksha_number == 6
        assert lk.active_kaksha_lord == "Mercury"
        assert lk.active_kaksha_lord_sanskrit == "Budha"
        assert lk.active_kaksha_range == "18°45' – 22°30'"
        assert len(lk.kakshas) == 8
        assert lk.kakshas[5].is_current is True
        assert lk.kakshas[0].lord == "Saturn"
        assert lk.kakshas[7].lord == "Lagna"
        assert 0.0 <= lk.kaksha_progress_pct <= 100.0

    def test_kaksha_time_rectification_shift(self) -> None:
        """Validates that scrubbing birth time by -5m shifts Lagna into preceding Kaksha."""
        from datetime import datetime, timedelta
        engine = EphemerisEngine()
        base_dt = datetime(1995, 10, 15, 14, 30, 0)
        dt_minus_5m = base_dt - timedelta(minutes=5)

        inp_base = BirthInput(
            year=base_dt.year, month=base_dt.month, day=base_dt.day,
            hour=base_dt.hour, minute=base_dt.minute, second=float(base_dt.second),
            location=GeoLocationModel(latitude=26.9124, longitude=75.7873, city="Jaipur", timezone_str="Asia/Kolkata"),
            ayanamsha=AyanamshaType.LAHIRI, node_type=NodeType.TRUE, house_system=HouseSystemType.PLACIDUS,
        )
        inp_minus_5m = BirthInput(
            year=dt_minus_5m.year, month=dt_minus_5m.month, day=dt_minus_5m.day,
            hour=dt_minus_5m.hour, minute=dt_minus_5m.minute, second=float(dt_minus_5m.second),
            location=GeoLocationModel(latitude=26.9124, longitude=75.7873, city="Jaipur", timezone_str="Asia/Kolkata"),
            ayanamsha=AyanamshaType.LAHIRI, node_type=NodeType.TRUE, house_system=HouseSystemType.PLACIDUS,
        )

        chart_base = engine.calculate_chart(inp_base)
        chart_minus_5m = engine.calculate_chart(inp_minus_5m)

        rep_base = AshtakavargaEngine.evaluate(chart_base)
        rep_minus_5m = AshtakavargaEngine.evaluate(chart_minus_5m)

        assert rep_base.lagna_kaksha.active_kaksha_number == 6
        assert rep_base.lagna_kaksha.active_kaksha_lord == "Mercury"

        # -5 minutes shifts ~1.25° back from 19°02' to ~17°47', entering Kaksha 5 (Venus: 15°00' - 18°45')
        assert rep_minus_5m.lagna_kaksha.active_kaksha_number == 5
        assert rep_minus_5m.lagna_kaksha.active_kaksha_lord == "Venus"
        assert rep_minus_5m.lagna_kaksha.active_kaksha_lord_sanskrit == "Shukra"


# =========================================================================
# 7. Classical Gochar (Planetary Transits) Engine Tests
# =========================================================================

class TestGocharEngine:
    def test_gochar_evaluation(self, reference_chart) -> None:
        """Validates real-time Gochar evaluation for 9 classical Grahas."""
        av_report = AshtakavargaEngine.evaluate(reference_chart)
        gochar_report = GocharEngine.evaluate(reference_chart, av_report)

        assert gochar_report.summary is not None
        s = gochar_report.summary
        assert s.transit_utc != ""
        assert s.transit_date_formatted != ""
        assert s.natal_moon_sign == "Mithuna"
        assert s.natal_lagna_sign == "Makara"
        assert s.benefic_count >= 0
        assert s.challenging_count >= 0
        assert s.benefic_count + s.challenging_count == 9  # All 9 classical Grahas (Sun..Ketu)

        # 9 Transits
        assert len(gochar_report.transits) == 9
        planet_names = [t.planet for t in gochar_report.transits]
        for expected in ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"]:
            assert expected in planet_names

        for t in gochar_report.transits:
            assert 1 <= t.sign_id <= 12
            assert 1 <= t.house_from_lagna <= 12
            assert 1 <= t.house_from_moon <= 12
            assert t.sav_bindus > 0
            assert t.kaksha_lord != ""
            assert t.transit_phala != ""
            assert t.glyph != ""

        # Transit chart is populated
        assert gochar_report.transit_chart is not None
        assert len(gochar_report.transit_chart.planets) >= 9

    def test_gochar_deterministic_positions(self, reference_chart) -> None:
        """Validates Gochar calculations for a fixed historic transit date."""
        av_report = AshtakavargaEngine.evaluate(reference_chart)
        fixed_dt = datetime(2024, 6, 1, 12, 0, 0, tzinfo=ZoneInfo("UTC"))
        gochar_report = GocharEngine.evaluate(reference_chart, av_report, transit_dt=fixed_dt)

        # On 2024-06-01:
        # Jupiter was in Taurus (Vrishabha, sign 2)
        # Saturn was in Aquarius (Kumbha, sign 11)
        # Rahu was in Pisces (Meena, sign 12)
        transits_by_planet = {t.planet: t for t in gochar_report.transits}

        assert transits_by_planet["Jupiter"].sign_id == 2  # Taurus
        assert transits_by_planet["Jupiter"].sign_sanskrit == "Vrishabha"
        # From natal Moon (Mithuna, sign 3): Taurus is house 12
        assert transits_by_planet["Jupiter"].house_from_moon == 12

        assert transits_by_planet["Saturn"].sign_id == 11  # Aquarius
        assert transits_by_planet["Saturn"].sign_sanskrit == "Kumbha"
        # From natal Moon (sign 3): Aquarius is house 9
        assert transits_by_planet["Saturn"].house_from_moon == 9
        # House 9 Saturn is challenging per Phaladeepika (benefic in 3, 6, 11)
        assert transits_by_planet["Saturn"].is_benefic_from_moon is False


class TestAspectsEngine:
    """Validates Parashari Graha Drishti, Vishesha Drishti, and Bhava aspects."""

    def test_parashari_full_aspects_rules(self, reference_chart) -> None:
        """Validates that Mars (4, 7, 8), Jupiter (5, 7, 9), Saturn (3, 7, 10), Rahu/Ketu (5, 7, 9) and others (7) are cast."""
        aspects_report = AspectsEngine.evaluate(reference_chart)
        planets = aspects_report.planets_aspects

        # 1. Mars special aspects: 4th, 7th, 8th
        mars_casts = planets["Mars"].aspects_cast
        mars_offsets = [c.aspect_offset for c in mars_casts]
        assert mars_offsets == [4, 7, 8]
        assert any(c.is_special for c in mars_casts if c.aspect_offset in (4, 8))

        # 2. Jupiter special aspects: 5th, 7th, 9th
        jupiter_casts = planets["Jupiter"].aspects_cast
        jupiter_offsets = [c.aspect_offset for c in jupiter_casts]
        assert jupiter_offsets == [5, 7, 9]

        # 3. Saturn special aspects: 3rd, 7th, 10th
        saturn_casts = planets["Saturn"].aspects_cast
        saturn_offsets = [c.aspect_offset for c in saturn_casts]
        assert saturn_offsets == [3, 7, 10]

        # 4. Rahu & Ketu special aspects: 5th, 7th, 9th
        rahu_casts = planets["Rahu"].aspects_cast
        rahu_offsets = [c.aspect_offset for c in rahu_casts]
        assert rahu_offsets == [5, 7, 9]

        ketu_casts = planets["Ketu"].aspects_cast
        ketu_offsets = [c.aspect_offset for c in ketu_casts]
        assert ketu_offsets == [5, 7, 9]

        # 5. Sun, Moon, Mercury, Venus: only 7th
        for p in ["Sun", "Moon", "Mercury", "Venus"]:
            casts = planets[p].aspects_cast
            assert [c.aspect_offset for c in casts] == [7]
            assert casts[0].is_special is False

    def test_bhava_aspects_coverage(self, reference_chart) -> None:
        """Validates all 12 Bhavas have aspect evaluations."""
        aspects_report = AspectsEngine.evaluate(reference_chart)
        assert len(aspects_report.bhava_aspects) == 12
        for b in aspects_report.bhava_aspects:
            assert 1 <= b.house_number <= 12
            assert b.lord != ""
            assert b.sign_name != ""
            assert b.net_influence in ("Fortified (Benefic)", "Afflicted (Malefic)", "Mixed Influences", "Neutral")


# =========================================================================
# 9. Classical Planetary Dignity Engine Tests
# =========================================================================

class TestDignityEngine:
    """Validates classical Parashari planetary dignities (Exaltation, Debilitation, Own Sign, Moolatrikona)."""

    def test_all_9_planets_exaltations(self) -> None:
        """Validates that all 9 planets correctly detect their classical exaltation signs."""
        from engines.dignity import DignityEngine, EXALTATION_SIGNS, DEEP_EXALTATION_DEGREES, DignityState
        from core.constants import PlanetEnum

        for planet, ex_sign in EXALTATION_SIGNS.items():
            deep_deg = DEEP_EXALTATION_DEGREES[planet]
            rep = DignityEngine.evaluate_planet_dignity(
                planet=planet,
                sign_id=ex_sign,
                sign_name="TestSign",
                degree_in_sign=deep_deg,
            )
            assert rep.is_exalted is True
            assert rep.is_debilitated is False
            assert rep.dignity == DignityState.EXALTED
            assert rep.dignity_short == "Ex"
            assert "Exalted" in rep.dignity_label
            assert "Deep Exaltation" in rep.dignity_desc or "Exalted in" in rep.dignity_desc

    def test_all_9_planets_debilitations(self) -> None:
        """Validates that all 9 planets correctly detect their classical debilitation signs."""
        from engines.dignity import DignityEngine, DEBILITATION_SIGNS, DEEP_DEBILITATION_DEGREES, DignityState
        from core.constants import PlanetEnum

        for planet, deb_sign in DEBILITATION_SIGNS.items():
            deep_deg = DEEP_DEBILITATION_DEGREES[planet]
            rep = DignityEngine.evaluate_planet_dignity(
                planet=planet,
                sign_id=deb_sign,
                sign_name="TestSign",
                degree_in_sign=deep_deg,
            )
            assert rep.is_debilitated is True
            assert rep.is_exalted is False
            assert rep.dignity == DignityState.DEBILITATED
            assert rep.dignity_short == "Deb"
            assert "Debilitated" in rep.dignity_label

    def test_neechabhanga_integration(self) -> None:
        """Validates that Neechabhanga cancellation is flagged on debilitated planets."""
        from engines.dignity import DignityEngine, DignityState
        from core.constants import PlanetEnum

        # Saturn in Aries (Sign 1) with Neechabhanga
        rep_nb = DignityEngine.evaluate_planet_dignity(
            planet=PlanetEnum.SATURN,
            sign_id=1,
            sign_name="Mesha",
            degree_in_sign=20.0,
            neechabhanga_planets={"Saturn"},
        )
        assert rep_nb.is_debilitated is True
        assert rep_nb.has_neechabhanga is True
        assert "[Cancelled]" in rep_nb.dignity_label
        assert "Neechabhanga" in rep_nb.dignity_desc

        # Saturn in Aries without Neechabhanga
        rep_plain = DignityEngine.evaluate_planet_dignity(
            planet=PlanetEnum.SATURN,
            sign_id=1,
            sign_name="Mesha",
            degree_in_sign=20.0,
            neechabhanga_planets=set(),
        )
        assert rep_plain.is_debilitated is True
        assert rep_plain.has_neechabhanga is False
        assert "[Cancelled]" not in rep_plain.dignity_label

    def test_own_sign_and_moolatrikona(self) -> None:
        """Validates Moolatrikona vs Own Sign distinction."""
        from engines.dignity import DignityEngine, DignityState
        from core.constants import PlanetEnum

        # Sun in Leo 10° is Moolatrikona (0°-20°)
        rep_sun_mt = DignityEngine.evaluate_planet_dignity(
            planet=PlanetEnum.SUN,
            sign_id=5,
            sign_name="Simha",
            degree_in_sign=10.0,
        )
        assert rep_sun_mt.is_moolatrikona is True
        assert rep_sun_mt.dignity == DignityState.MOOLATRIKONA
        assert rep_sun_mt.dignity_short == "MT"

        # Sun in Leo 25° is Own Sign (20°-30°)
        rep_sun_own = DignityEngine.evaluate_planet_dignity(
            planet=PlanetEnum.SUN,
            sign_id=5,
            sign_name="Simha",
            degree_in_sign=25.0,
        )
        assert rep_sun_own.is_own_sign is True
        assert rep_sun_own.dignity == DignityState.OWN_SIGN
        assert rep_sun_own.dignity_short == "Own"

        # Moon in Taurus: 2° is Exalted (0°-3°), 10° is Moolatrikona (3°-30°)
        rep_moon_ex = DignityEngine.evaluate_planet_dignity(
            planet=PlanetEnum.MOON,
            sign_id=2,
            sign_name="Vrishabha",
            degree_in_sign=2.0,
        )
        assert rep_moon_ex.is_exalted is True
        assert rep_moon_ex.dignity == DignityState.EXALTED

        rep_moon_mt = DignityEngine.evaluate_planet_dignity(
            planet=PlanetEnum.MOON,
            sign_id=2,
            sign_name="Vrishabha",
            degree_in_sign=10.0,
        )
        assert rep_moon_mt.is_moolatrikona is True
        assert rep_moon_mt.dignity == DignityState.MOOLATRIKONA

        # Mercury in Virgo: 10° is Exalted (0°-15°), 18° is Moolatrikona (15°-20°), 25° is Own Sign (20°-30°)
        rep_merc_ex = DignityEngine.evaluate_planet_dignity(
            planet=PlanetEnum.MERCURY,
            sign_id=6,
            sign_name="Kanya",
            degree_in_sign=10.0,
        )
        assert rep_merc_ex.is_exalted is True
        assert rep_merc_ex.dignity == DignityState.EXALTED

        rep_merc_mt = DignityEngine.evaluate_planet_dignity(
            planet=PlanetEnum.MERCURY,
            sign_id=6,
            sign_name="Kanya",
            degree_in_sign=18.0,
        )
        assert rep_merc_mt.is_moolatrikona is True
        assert rep_merc_mt.dignity == DignityState.MOOLATRIKONA

        rep_merc_own = DignityEngine.evaluate_planet_dignity(
            planet=PlanetEnum.MERCURY,
            sign_id=6,
            sign_name="Kanya",
            degree_in_sign=25.0,
        )
        assert rep_merc_own.is_own_sign is True
        assert rep_merc_own.dignity == DignityState.OWN_SIGN

    def test_reference_chart_dignities(self, reference_chart) -> None:
        """Validates dignities of planets in the standard reference chart."""
        from engines.dignity import DignityEngine, DignityState
        from core.constants import PlanetEnum

        mercury_pos = reference_chart.planets[PlanetEnum.MERCURY]
        rep_merc = DignityEngine.evaluate_planet_dignity(
            planet=PlanetEnum.MERCURY,
            sign_id=mercury_pos.sign.id,
            sign_name=mercury_pos.sign.sanskrit_name,
            degree_in_sign=mercury_pos.longitude % 30.0,
        )
        # Mercury in Virgo (Kanya, 6) is Exalted
        assert rep_merc.is_exalted is True
        assert rep_merc.dignity == DignityState.EXALTED
        assert rep_merc.dignity_short == "Ex"

    def test_rahu_ketu_dignity_standardization(self) -> None:
        """Validates Rahu and Ketu Parashari/Jaimini standardization:
        - Rahu Exalted in Taurus (2), Debilitated in Scorpio (8), Own in Aquarius (11).
        - Ketu Exalted in Scorpio (8), Debilitated in Taurus (2), Own in Scorpio (8) (aligned with Jaimini co-lordship).
        """
        from engines.dignity import DignityEngine, DignityState
        from core.constants import PlanetEnum

        # Rahu
        r_ex = DignityEngine.evaluate_planet_dignity(PlanetEnum.RAHU, 2, "Vrishabha", 15.0)
        assert r_ex.is_exalted is True and r_ex.dignity == DignityState.EXALTED
        r_deb = DignityEngine.evaluate_planet_dignity(PlanetEnum.RAHU, 8, "Vrishchika", 15.0)
        assert r_deb.is_debilitated is True and r_deb.dignity == DignityState.DEBILITATED
        r_own = DignityEngine.evaluate_planet_dignity(PlanetEnum.RAHU, 11, "Kumbha", 15.0)
        assert r_own.is_own_sign is True and r_own.dignity == DignityState.OWN_SIGN

        # Ketu
        k_ex = DignityEngine.evaluate_planet_dignity(PlanetEnum.KETU, 8, "Vrishchika", 15.0)
        assert k_ex.is_exalted is True and k_ex.is_own_sign is True and k_ex.dignity == DignityState.EXALTED
        k_deb = DignityEngine.evaluate_planet_dignity(PlanetEnum.KETU, 2, "Vrishabha", 15.0)
        assert k_deb.is_debilitated is True and k_deb.dignity == DignityState.DEBILITATED
        k_pisces = DignityEngine.evaluate_planet_dignity(PlanetEnum.KETU, 12, "Meena", 15.0)
        assert k_pisces.is_own_sign is False and k_pisces.dignity == DignityState.NEUTRAL

    def test_naisargika_maitri_canonical_rules(self) -> None:
        """Validates canonical BPHS Chapter 3 natural friendships rules."""
        from engines.friendships import FriendshipEngine
        from core.constants import PlanetEnum

        # Sun perspective
        rel, score = FriendshipEngine.get_natural_relationship(PlanetEnum.SUN, PlanetEnum.MOON)
        assert rel == "Friend" and score == 1
        rel, score = FriendshipEngine.get_natural_relationship(PlanetEnum.SUN, PlanetEnum.MERCURY)
        assert rel == "Neutral" and score == 0
        rel, score = FriendshipEngine.get_natural_relationship(PlanetEnum.SUN, PlanetEnum.SATURN)
        assert rel == "Enemy" and score == -1

        # Moon perspective: Moon has NO natural enemies
        for p in [PlanetEnum.MARS, PlanetEnum.JUPITER, PlanetEnum.VENUS, PlanetEnum.SATURN]:
            rel, score = FriendshipEngine.get_natural_relationship(PlanetEnum.MOON, p)
            assert rel == "Neutral" and score == 0
        rel, score = FriendshipEngine.get_natural_relationship(PlanetEnum.MOON, PlanetEnum.MERCURY)
        assert rel == "Friend" and score == 1

        # Asymmetric relationship: Mercury considers Moon enemy, but Moon considers Mercury friend
        rel_merc_to_moon, score_merc = FriendshipEngine.get_natural_relationship(PlanetEnum.MERCURY, PlanetEnum.MOON)
        assert rel_merc_to_moon == "Enemy" and score_merc == -1

    def test_tatkalika_and_compound_maitri(self) -> None:
        """Validates temporal (Tatkalika) and compound 5-fold (Pancha-Dha) rules."""
        from engines.friendships import FriendshipEngine, RelationshipType

        # Temporal friends: houses 2, 3, 4, 10, 11, 12
        for h in [2, 3, 4, 10, 11, 12]:
            rel, score = FriendshipEngine.get_temporal_relationship(h)
            assert rel == "Friend" and score == 1

        # Temporal enemies: houses 1, 5, 6, 7, 8, 9
        for h in [1, 5, 6, 7, 8, 9]:
            rel, score = FriendshipEngine.get_temporal_relationship(h)
            assert rel == "Enemy" and score == -1

        # Compound rules:
        # +1 + 1 = +2 (Great Friend / Adhi Mitra)
        rel_comp, sc = FriendshipEngine.compute_compound(1, 1)
        assert rel_comp == RelationshipType.GREAT_FRIEND and sc == 2

        # 0 + 1 = +1 (Friend / Mitra)
        rel_comp, sc = FriendshipEngine.compute_compound(0, 1)
        assert rel_comp == RelationshipType.FRIEND and sc == 1

        # -1 + 1 = 0 (Neutral / Sama)
        rel_comp, sc = FriendshipEngine.compute_compound(-1, 1)
        assert rel_comp == RelationshipType.NEUTRAL and sc == 0

        # 0 + (-1) = -1 (Enemy / Shatru)
        rel_comp, sc = FriendshipEngine.compute_compound(0, -1)
        assert rel_comp == RelationshipType.ENEMY and sc == -1

        # -1 + (-1) = -2 (Great Enemy / Adhi Shatru)
        rel_comp, sc = FriendshipEngine.compute_compound(-1, -1)
        assert rel_comp == RelationshipType.GREAT_ENEMY and sc == -2

    def test_pancha_dha_maitri_reference_chart(self, reference_chart) -> None:
        """Validates evaluation of full chart planetary friendships on reference chart."""
        from engines.friendships import FriendshipEngine

        report = FriendshipEngine.evaluate(reference_chart)
        assert len(report.profiles) == 9

        sun_profile = report.profiles["Sun"]
        assert sun_profile.planet == "Sun"
        assert len(sun_profile.relationships) == 8
        # Sun is in Virgo with Mercury (dispositor in same sign, offset 1 -> temporal enemy)
        # Natural: Sun to Mercury is Neutral (0). Temporal: -1. Compound: -1 (Shatru)
        assert "Shatru" in sun_profile.dispositor_kshetra

        moon_profile = report.profiles["Moon"]
        assert moon_profile.planet == "Moon"
        # Moon in Gemini (3) with dispositor Mercury in Virgo (6): offset 4 (temporal friend +1)
        # Natural: Moon to Mercury is Friend (+1). Temporal: +1. Compound: +2 (Adhi Mitra)
        assert "Adhi Mitra" in moon_profile.dispositor_kshetra


# =========================================================================
# 11. Functional Nature Engine (BPHS Chapter 34) Tests
# =========================================================================

class TestFunctionalNatureEngine:
    """Validates BPHS Chapter 34 Lagna-wise functional classifications."""

    def test_canonical_yogakarakas_and_badhakas_all_lagnas(self) -> None:
        """Verifies canonical Yogakarakas and Badhakas for all 12 Lagnas."""
        from engines.functional import BPHS_CH34_RULES
        from core.constants import ZODIAC_SIGNS

        # 6 Lagnas have canonical Yogakarakas (rules 4/5 or 5/10 or 4/9 or 9/10)
        # Taurus (2) -> Saturn
        assert BPHS_CH34_RULES[2][PlanetEnum.SATURN][3] is True
        # Cancer (4) -> Mars
        assert BPHS_CH34_RULES[4][PlanetEnum.MARS][3] is True
        # Leo (5) -> Mars
        assert BPHS_CH34_RULES[5][PlanetEnum.MARS][3] is True
        # Libra (7) -> Saturn
        assert BPHS_CH34_RULES[7][PlanetEnum.SATURN][3] is True
        # Capricorn (10) -> Venus
        assert BPHS_CH34_RULES[10][PlanetEnum.VENUS][3] is True
        # Aquarius (11) -> Venus
        assert BPHS_CH34_RULES[11][PlanetEnum.VENUS][3] is True

        # Modalities in ZODIAC_SIGNS
        for s in (1, 4, 7, 10):
            assert ZODIAC_SIGNS[s]["modality"] == "Movable"

        for s in (2, 5, 8, 11):
            assert ZODIAC_SIGNS[s]["modality"] == "Fixed"

        for s in (3, 6, 9, 12):
            assert ZODIAC_SIGNS[s]["modality"] == "Dual"

    def test_functional_nature_reference_chart(self, reference_chart) -> None:
        """Validates evaluation on reference chart (Capricorn Lagna)."""
        from engines.functional import FunctionalNatureEngine

        report = FunctionalNatureEngine.evaluate(reference_chart)
        assert report.lagna_sign_id == 10
        assert report.lagna_sign_name == "Makara"
        assert report.lagna_modality == "Movable"
        assert report.badhaka_house == 11
        assert report.badhaka_lord == "Mars"
        assert "Venus" in report.yogakaraka_planets
        assert "Moon" in report.maraka_planets

        # Venus profile check
        venus_prof = report.profiles["Venus"]
        assert venus_prof.is_yogakaraka is True
        assert "Yogakaraka" in venus_prof.badges

        # Mars profile check (Badhaka)
        mars_prof = report.profiles["Mars"]
        assert mars_prof.is_badhaka is True
        assert "Badhaka" in mars_prof.badges


# =========================================================================
# 12. Algorithmic Planetary Strength Index Tests
# =========================================================================

class TestPlanetaryStrengthEngine:
    """Validates composite Vedic Planetary Strength calculation."""

    def test_planetary_strength_reference_chart(self, reference_chart) -> None:
        from engines.ashtakavarga import AshtakavargaEngine
        from engines.aspects import AspectsEngine
        from engines.friendships import FriendshipEngine
        from engines.strength import PlanetaryStrengthEngine

        sav_report = AshtakavargaEngine.evaluate(reference_chart)
        aspects_report = AspectsEngine.evaluate(reference_chart)
        friendships_report = FriendshipEngine.evaluate(reference_chart)

        report = PlanetaryStrengthEngine.evaluate(
            chart=reference_chart,
            ashtakavarga_report=sav_report,
            aspects_report=aspects_report,
            friendships_report=friendships_report,
        )

        assert len(report.profiles) == 9
        for p_name, prof in report.profiles.items():
            assert 0.0 <= prof.total_score <= 100.0
            assert prof.grade in ("Very Strong", "Strong", "Moderate", "Weak", "Afflicted")
            # All factors non-negative in breakdown
            assert prof.breakdown.sthana_score >= 0.0
            assert prof.breakdown.dik_score >= 0.0
            assert prof.breakdown.bav_score >= 0.0
            assert prof.breakdown.drishti_score >= 0.0

        # Mars is in own sign Scorpio (26 pts sthana) -> high composite score
        mars_prof = report.profiles["Mars"]
        assert mars_prof.breakdown.sthana_score >= 25.0
        assert mars_prof.total_score >= 65.0


# =========================================================================
# 13. AI Ground-Truth Context Engine Tests
# =========================================================================

class TestAIContextEngine:
    """Validates generation of token-optimized AI dossier and prompt serialization."""

    def test_ai_dossier_generation(self, reference_chart) -> None:
        from engines.ashtakavarga import AshtakavargaEngine
        from engines.aspects import AspectsEngine
        from engines.friendships import FriendshipEngine
        from engines.functional import FunctionalNatureEngine
        from engines.gochar import GocharEngine
        from engines.parashari import VimshottariDashaEngine
        from engines.strength import PlanetaryStrengthEngine
        from engines.yogas import YogaDetectorEngine
        from engines.ai_context import AIContextEngine

        yogas_report = YogaDetectorEngine.evaluate(reference_chart)
        sav_report = AshtakavargaEngine.evaluate(reference_chart)
        moon_lon = reference_chart.planets[PlanetEnum.MOON].longitude
        dashas = VimshottariDashaEngine.generate_dasha_tree(reference_chart.utc_datetime, moon_lon)
        gochar_report = GocharEngine.evaluate(reference_chart, sav_report)
        aspects_report = AspectsEngine.evaluate(reference_chart)
        friendships_report = FriendshipEngine.evaluate(reference_chart)
        functional_report = FunctionalNatureEngine.evaluate(reference_chart)
        strength_report = PlanetaryStrengthEngine.evaluate(
            reference_chart, sav_report, aspects_report, friendships_report
        )

        dasha_summary = {
            "md": "Jupiter",
            "ad": "Saturn",
            "pd": "Mercury",
            "md_range": "2015 - 2031",
            "ad_range": "2023 - 2026",
            "pd_range": "2024",
        }

        dossier = AIContextEngine.generate(
            chart=reference_chart,
            yogas_report=yogas_report,
            ashtakavarga_report=sav_report,
            dashas=dashas,
            gochar_report=gochar_report,
            aspects_report=aspects_report,
            friendships_report=friendships_report,
            functional_report=functional_report,
            strength_report=strength_report,
            dasha_summary=dasha_summary,
            birth_city="Jaipur, India",
        )

        md = dossier.markdown_dossier
        assert "# TRINETRIAI VEDIC ASTROLOGICAL DOSSIER" in md
        assert "## 1. NATAL BASELINE & ASTRONOMICAL ANCHORS" in md
        assert "## 2. PLANETARY PLACEMENTS & VEDIC STRENGTH MATRIX" in md
        assert "## 3. ACTIVE CLASSICAL YOGAS & DOSHAS" in md
        assert "## 4. 12 BHAVAS (HOUSES) ASHTAKAVARGA & ENERGETIC MATRIX" in md
        assert "## 5. VIMSHOTTARI DASHA CHRONOLOGY" in md
        assert "## 6. ACTIVE REAL-TIME TRANSITS (GOCHAR)" in md

        # System prompt instructions
        prompt = dossier.system_prompt_recommendation
        assert "expert, highly authoritative Vedic Astrologer" in prompt
        assert "DO NOT hallucinate" in prompt

        # Structured JSON
        payload = dossier.structured_payload
        assert payload["baseline"]["lagna"] == "Makara"
        assert payload["baseline"]["d10_lagna"] == "Meena"
        assert len(payload["planets"]) >= 7
        assert "d10_sign" in payload["planets"][0]
        assert "gochar_transits" in payload

        # v2 Tier 1 + Tier 2 markdown sections
        assert "Chandra Lagna (Moon Anchor)" in md
        assert "Elemental Balance" in md
        assert "Ayurvedic Prakriti" in md
        assert "Lagna Kaksha" in md
        assert "| Avastha |" in md
        assert "### Planetary Condition, Strength Drivers & Lordship Map" in md
        assert "House-Lord Placement Map" in md
        assert "Dispositor Anchors" in md
        assert "### Planetary Aspects (Graha Drishti), Mutual Aspects & Conjunctions" in md
        assert "Mutual Aspects (Paraspara Drishti)" in md
        assert "Conjunctions (Yuti with Orb)" in md
        assert "### Ashtakavarga Summary & Shodya Pinda" in md
        assert "Shodya Pinda (Yoga / Reduced)" in md
        assert "### D9 Navamsha & D10 Dashamsha House Occupants" in md
        assert "### Active Dasha-Lord Activation Strip (MD / AD / PD)" in md
        assert "Own BAV:" in md
        assert "Kaksha:" in md
        assert "## 7. JAIMINI SUTRAS, KARAKAS, ARUDHAS & CHARA DASHA" in md
        assert "[Karakamsha]" in md
        assert "### 12 Arudha Padas & Key Axes" in md
        assert "2nd from UL" in md
        assert "AL–UL Axis" in md
        assert "### Key Jaimini Rashi Drishti (Sign Aspects)" in md
        assert "### Jaimini Chara Dasha Chronology (K.N. Rao System)" in md
        assert "## 8. KP 12 PLACIDUS HOUSE CUSPS, BHAVA CHALIT & PROMISE MATRIX" in md
        assert "### Placidus Bhava Chalit Shifts (Whole Sign vs. Placidus)" in md
        assert "CSL Promise (Star Lord → Self)" in md
        assert "### KP House-Centric Significators (Strong A/B vs Support C/D)" in md
        assert "## 9. TARGETED DIVISIONAL HIGHLIGHTS (D2, D3, D7, D12, D60)" in md
        assert "D2 Hora (Wealth)" in md
        assert "D60 Shashtyamsha (Deep Karma)" in md

        # v2 structured_payload parity & token budget guard
        for key in (
            "planetary_conditions",
            "houses_matrix",
            "aspects_and_conjunctions",
            "d9_d10_occupants",
            "active_dasha_activation",
            "shodya_pinda",
            "gochar_summary",
            "jaimini",
            "kp",
            "divisional_highlights",
        ):
            assert key in payload, f"Missing structured_payload key: {key}"
        assert len(payload["jaimini"]["chara_karakas_7"]) == 7
        assert len(payload["jaimini"]["arudha_padas"]) == 12
        assert len(payload["kp"]["cusps"]) == 12
        assert len(md) < 22000

    def test_ai_dossier_reference_dt_overrides_age(self, reference_chart) -> None:
        from datetime import datetime, timezone
        from engines.ashtakavarga import AshtakavargaEngine
        from engines.aspects import AspectsEngine
        from engines.friendships import FriendshipEngine
        from engines.functional import FunctionalNatureEngine
        from engines.gochar import GocharEngine
        from engines.parashari import VimshottariDashaEngine
        from engines.strength import PlanetaryStrengthEngine
        from engines.yogas import YogaDetectorEngine
        from engines.ai_context import AIContextEngine

        sav_report = AshtakavargaEngine.evaluate(reference_chart)
        dashas = VimshottariDashaEngine.generate_dasha_tree(
            reference_chart.utc_datetime,
            reference_chart.planets[PlanetEnum.MOON].longitude,
        )
        aspects_report = AspectsEngine.evaluate(reference_chart)
        friendships_report = FriendshipEngine.evaluate(reference_chart)
        ref_dt = datetime(2015, 6, 1, 12, 0, tzinfo=timezone.utc)

        dossier = AIContextEngine.generate(
            chart=reference_chart,
            yogas_report=YogaDetectorEngine.evaluate(reference_chart),
            ashtakavarga_report=sav_report,
            dashas=dashas,
            gochar_report=GocharEngine.evaluate(reference_chart, sav_report, transit_dt=ref_dt),
            aspects_report=aspects_report,
            friendships_report=friendships_report,
            functional_report=FunctionalNatureEngine.evaluate(reference_chart),
            strength_report=PlanetaryStrengthEngine.evaluate(
                reference_chart, sav_report, aspects_report, friendships_report
            ),
            dasha_summary={"md": "Jupiter", "ad": "Saturn", "pd": "Mercury", "md_range": "-", "ad_range": "-", "pd_range": "-"},
            reference_dt=ref_dt,
        )
        assert dossier.structured_payload["baseline"]["operating_cycle"] == 2015
        assert dossier.structured_payload["baseline"]["age"] == 19
        assert "(Operating Cycle: 2015)" in dossier.markdown_dossier


class TestClassicalAstroUtilsHelpers:
    """Unit tests for Baladi Avastha, Gandanta, Rashi Sandhi, and Graha Yuddha helpers."""

    def test_get_baladi_avastha_odd_and_even_signs(self) -> None:
        from core.astro_utils import get_baladi_avastha

        # Odd sign (Aries = 1): Bala -> Kumara -> Yuva -> Vriddha -> Mrita
        assert [get_baladi_avastha(1, d) for d in (1.0, 7.0, 15.0, 21.0, 27.0)] == [
            "Bala", "Kumara", "Yuva", "Vriddha", "Mrita"
        ]
        # Even sign (Taurus = 2): reversed
        assert [get_baladi_avastha(2, d) for d in (1.0, 7.0, 15.0, 21.0, 27.0)] == [
            "Mrita", "Vriddha", "Yuva", "Kumara", "Bala"
        ]

    def test_get_gandanta_status(self) -> None:
        from core.astro_utils import get_gandanta_status

        for water_sign in (4, 8, 12):
            assert get_gandanta_status(water_sign, 28.0) == "Gandanta (Water-end)"
            assert get_gandanta_status(water_sign, 15.0) is None
        for fire_sign in (1, 5, 9):
            assert get_gandanta_status(fire_sign, 1.5) == "Gandanta (Fire-start)"
            assert get_gandanta_status(fire_sign, 15.0) is None
        assert get_gandanta_status(2, 0.5) is None
        assert get_gandanta_status(6, 29.5) is None

    def test_is_rashi_sandhi(self) -> None:
        from core.astro_utils import is_rashi_sandhi

        assert is_rashi_sandhi(0.5) is True
        assert is_rashi_sandhi(29.5) is True
        assert is_rashi_sandhi(15.0) is False
        assert is_rashi_sandhi(1.0) is False
        assert is_rashi_sandhi(29.0) is False

    def test_detect_graha_yuddha(self) -> None:
        from types import SimpleNamespace
        from core.astro_utils import detect_graha_yuddha

        fake_planets = {
            PlanetEnum.SUN: SimpleNamespace(longitude=10.0, latitude=0.0, sign=SimpleNamespace(sanskrit_name="Mesha")),
            PlanetEnum.MOON: SimpleNamespace(longitude=10.2, latitude=5.0, sign=SimpleNamespace(sanskrit_name="Mesha")),
            PlanetEnum.MARS: SimpleNamespace(longitude=10.1, latitude=0.5, sign=SimpleNamespace(sanskrit_name="Mesha")),
            PlanetEnum.JUPITER: SimpleNamespace(longitude=10.6, latitude=1.8, sign=SimpleNamespace(sanskrit_name="Mesha")),
            PlanetEnum.SATURN: SimpleNamespace(longitude=12.5, latitude=2.0, sign=SimpleNamespace(sanskrit_name="Mesha")),
            PlanetEnum.RAHU: SimpleNamespace(longitude=10.3, latitude=0.0, sign=SimpleNamespace(sanskrit_name="Mesha")),
        }
        wars = detect_graha_yuddha(fake_planets)
        assert len(wars) == 1
        assert wars[0]["winner"] == "Jupiter"
        assert wars[0]["loser"] == "Mars"
        assert wars[0]["orb_deg"] == 0.5
        assert wars[0]["sign"] == "Mesha"


# =========================================================================
# 11. Codebase Fix Verification: Targeted Regression Tests
# =========================================================================

class TestOuterPlanetsExclusion:
    """Verifies modern outer planets (Uranus, Neptune, Pluto) are excluded from classical Vedic engines."""

    def test_aspects_engine_excludes_outer_planets(self, reference_chart):
        report = AspectsEngine.evaluate(reference_chart)
        outer_names = {"Uranus", "Neptune", "Pluto"}
        for p_name in outer_names:
            assert p_name not in report.planets_aspects

        for p_name, p_aspect in report.planets_aspects.items():
            for cast in p_aspect.aspects_cast:
                assert not any(op in cast.aspected_planets for op in outer_names)
            for rcv in p_aspect.aspects_received:
                assert rcv.from_planet not in outer_names
            for conj in p_aspect.conjunctions:
                assert conj not in outer_names

    def test_kp_engine_excludes_outer_planets(self, reference_chart):
        matrix = KPEngine.calculate_4fold_significators(reference_chart)
        outer_enums = {PlanetEnum.URANUS, PlanetEnum.NEPTUNE, PlanetEnum.PLUTO}

        for h_num, h_signifs in matrix.houses.items():
            assert not any(p in outer_enums for p in h_signifs.level_a)
            assert not any(p in outer_enums for p in h_signifs.level_b)
            assert not any(p in outer_enums for p in h_signifs.level_c)
            assert not any(p in outer_enums for p in h_signifs.level_d)

        for p in outer_enums:
            assert matrix.planets_significations[p]["A"] == []
            assert matrix.planets_significations[p]["B"] == []
            assert matrix.planets_significations[p]["C"] == []
            assert matrix.planets_significations[p]["D"] == []

    def test_jaimini_engine_excludes_outer_planets(self, reference_chart):
        arudhas = JaiminiEngine.calculate_arudha_padas(reference_chart)
        outer_enums = {PlanetEnum.URANUS, PlanetEnum.NEPTUNE, PlanetEnum.PLUTO}
        for ap in arudhas.padas:
            assert ap.sign_lord not in outer_enums

        drishti = JaiminiEngine.calculate_rashi_drishti(reference_chart)
        for p in outer_enums:
            assert p not in drishti.planets_aspecting_signs


class TestGocharTimezoneHandling:
    """Verifies GocharEngine.calculate_transit_chart does not double-shift transit_dt by birth timezone."""

    def test_transit_chart_uses_utc_timezone(self, reference_chart):
        transit_dt = datetime(2025, 6, 1, 12, 0, 0, tzinfo=ZoneInfo("UTC"))
        transit_chart = GocharEngine.calculate_transit_chart(reference_chart, transit_dt=transit_dt)

        assert transit_chart.input_data.location.timezone_str == "UTC"
        assert transit_chart.utc_datetime.year == 2025
        assert transit_chart.utc_datetime.month == 6
        assert transit_chart.utc_datetime.day == 1
        assert transit_chart.utc_datetime.hour == 12
        assert transit_chart.utc_datetime.minute == 0

    def test_transit_chart_handles_naive_transit_dt(self, reference_chart):
        transit_dt_naive = datetime(2025, 6, 1, 12, 0, 0)
        transit_chart = GocharEngine.calculate_transit_chart(reference_chart, transit_dt=transit_dt_naive)
        assert transit_chart.input_data.location.timezone_str == "UTC"
        assert transit_chart.utc_datetime.year == 2025
        assert transit_chart.utc_datetime.month == 6
        assert transit_chart.utc_datetime.day == 1
        assert transit_chart.utc_datetime.hour == 12


class TestTrinetriOrchestratorElementalAndDoshaBalance:
    """Verifies Jupiter Kapha points and elemental weight logic in TrinetriOrchestrator."""

    def test_jupiter_dosha_mapping_has_zero_vata_and_positive_kapha(self):
        from engines.trinetri_orchestrator import PLANET_NATURAL_DOSHA
        jup_dosha = PLANET_NATURAL_DOSHA["Jupiter"]
        assert jup_dosha["vata"] == 0.0
        assert jup_dosha["kapha"] == 0.8
        assert jup_dosha["pitta"] == 0.2

    def test_compute_constitutional_blueprint(self):
        from main import _compute_chart_and_visuals, ChartCalculationRequest
        req = ChartCalculationRequest()
        data = _compute_chart_and_visuals(req)
        blueprint = TrinetriOrchestrator.compute_constitutional_blueprint(data)
        assert "element_pcts" in blueprint
        assert "dosha_pcts" in blueprint
        assert blueprint["dosha_pcts"]["vata"] >= 0
        assert blueprint["dosha_pcts"]["pitta"] >= 0
        assert blueprint["dosha_pcts"]["kapha"] >= 0
        assert "prakriti_label" in blueprint
        assert "character_archetype" in blueprint
        assert "triad_tags" in blueprint
        assert "natural_instinct_tag" in blueprint["triad_tags"]
        assert "emotional_anchor_tag" in blueprint["triad_tags"]
        assert "core_drive_tag" in blueprint["triad_tags"]
        assert "deepest_hunger_tag" in blueprint["triad_tags"]
        assert "paradox" in blueprint
        assert "stress_response" in blueprint
        assert "growth_levers" in blueprint

        # Verify chart_signatures brief is populated with pure dossier facts
        cs = blueprint["chart_signatures"]
        for key in (
            "lagna_signature",
            "moon_signature",
            "sun_signature",
            "four_way_identity",
            "loudest_signals",
            "karmic_axis_facts",
            "kp_lagna_promise",
            "active_season_strip",
        ):
            assert key in cs, f"Missing chart_signatures key: {key}"
        assert cs["lagna_signature"]["nakshatra_essence"]
        assert cs["moon_signature"]["nakshatra_essence"]
        assert "mercury" in cs["mind_and_connection"]
        assert "venus" in cs["mind_and_connection"]
        assert len(cs["loudest_signals"]) >= 1

        gt = TrinetriOrchestrator.build_constitutional_ground_truth(data)
        assert "Mind & Connection Anchors" in gt
        assert "4-Way Identity Contrast" in gt
        assert "Loudest Chart Signatures" in gt
        assert "BESPOKE SYNTHESIS MANDATE" in gt
        assert "you MUST adopt this computed 'character_archetype'" not in gt

    def test_nakshatra_psych_essence_covers_all_27(self):
        from core.constants import NAKSHATRAS
        from engines.trinetri_orchestrator import NAKSHATRA_PSYCH_ESSENCE

        expected_names = {v["sanskrit_name"] for v in NAKSHATRAS.values()}
        assert set(NAKSHATRA_PSYCH_ESSENCE.keys()) == expected_names
        assert all(isinstance(val, str) and len(val) >= 15 for val in NAKSHATRA_PSYCH_ESSENCE.values())

    def test_constitutional_blueprint_diversity_across_charts(self):
        from main import _compute_chart_and_visuals, ChartCalculationRequest
        c1 = ChartCalculationRequest(year=1995, month=10, day=15, hour=14, minute=30, city="Jaipur, India")
        d1 = _compute_chart_and_visuals(c1)
        b1 = TrinetriOrchestrator.compute_constitutional_blueprint(d1)

        c2 = ChartCalculationRequest(year=1985, month=4, day=12, hour=8, minute=0, city="Berlin, Germany", latitude=52.52, longitude=13.405, timezone_str="Europe/Berlin")
        d2 = _compute_chart_and_visuals(c2)
        b2 = TrinetriOrchestrator.compute_constitutional_blueprint(d2)

        c3 = ChartCalculationRequest(year=1993, month=1, day=10, hour=18, minute=0, city="Mumbai, India", latitude=19.076, longitude=72.8777, timezone_str="Asia/Kolkata")
        d3 = _compute_chart_and_visuals(c3)
        b3 = TrinetriOrchestrator.compute_constitutional_blueprint(d3)

        # Ensure all character archetypes are distinct
        archetypes = {b1["character_archetype"], b2["character_archetype"], b3["character_archetype"]}
        assert len(archetypes) == 3

        # Ensure emotional anchor tags are distinct
        emotional_tags = {
            b1["triad_tags"]["emotional_anchor_tag"],
            b2["triad_tags"]["emotional_anchor_tag"],
            b3["triad_tags"]["emotional_anchor_tag"]
        }
        assert len(emotional_tags) == 3

        # Ensure paradox headlines are distinct
        paradox_heads = {
            b1["paradox"]["headline"],
            b2["paradox"]["headline"],
            b3["paradox"]["headline"]
        }
        assert len(paradox_heads) == 3


class TestVimshottariDashaTargetDateHandling:
    """Verifies VimshottariDashaEngine.get_current_dasha handles timezone-naive target_date."""

    def test_get_current_dasha_naive_and_aware(self, reference_chart):
        moon_lon = reference_chart.planets[PlanetEnum.MOON].longitude
        tree = VimshottariDashaEngine.generate_dasha_tree(reference_chart.utc_datetime, moon_lon)

        aware_target = datetime(2025, 1, 15, 10, 0, 0, tzinfo=ZoneInfo("UTC"))
        dasha_aware = VimshottariDashaEngine.get_current_dasha(tree, target_date=aware_target)
        assert dasha_aware is not None
        md, ad, pd = dasha_aware

        naive_target = datetime(2025, 1, 15, 10, 0, 0)
        dasha_naive = VimshottariDashaEngine.get_current_dasha(tree, target_date=naive_target)
        assert dasha_naive is not None
        md_n, ad_n, pd_n = dasha_naive

        assert md.lord == md_n.lord
        assert ad.lord == ad_n.lord
        assert pd.lord == pd_n.lord

    def test_neechabhanga_extracts_only_debilitated_planet(self):
        from main import _compute_chart_and_visuals, ChartCalculationRequest
        # Oct 24, 1995 has Sun debilitated in Libra with Neechabhanga via Venus (dispositor)
        req = ChartCalculationRequest(year=1995, month=10, day=24, hour=14, minute=30)
        data = _compute_chart_and_visuals(req)
        sun_detail = data["planet_details"]["Sun"]
        venus_detail = data["planet_details"]["Venus"]
        assert sun_detail["has_neechabhanga"] is True
        assert venus_detail["has_neechabhanga"] is False


class TestTrinetriOrchestratorVocationalBlueprint:
    """Verifies deterministic vocational engine and anti-hybrid alignment."""

    def test_compute_vocational_blueprint(self):
        from main import _compute_chart_and_visuals, ChartCalculationRequest
        req = ChartCalculationRequest()
        data = _compute_chart_and_visuals(req)
        v_blueprint = TrinetriOrchestrator.compute_vocational_blueprint(data)

        assert "recommended_path" in v_blueprint
        assert "Hybrid Path" not in v_blueprint["recommended_path"]
        assert v_blueprint["recommended_path"] in (
            "Building Your Own Independent Venture (Founder / Business Operator)",
            "Leading Within an Established Organization (Executive / Institutional Pillar)",
            "Specialized Independent Practice & Expert Advisory (Boutique Specialist / High-Trust Advisor)",
        )
        assert "vocation_archetype" in v_blueprint
        assert len(v_blueprint["vocation_archetype"]) > 3
        assert "craft_essence" in v_blueprint
        assert "wealth_channel" in v_blueprint
        assert "leak_headline" in v_blueprint
        assert "scores" in v_blueprint

        # Check ground truth formatting
        gt_text = TrinetriOrchestrator.build_vocational_ground_truth(data)
        assert "COMPUTED VOCATIONAL ENGINE & CAREER GROUND TRUTH" in gt_text
        assert "NEVER output 'Hybrid Path'" in gt_text
        assert f"- **Enterprise vs. Employment Verdict**: {v_blueprint['recommended_path']}" in gt_text
        assert "None" not in gt_text


class TestTrinetriOrchestratorRelationalBlueprint:
    """Verifies deterministic relational engine, Pushkara Navamsha, and zero banned words."""

    def test_canonical_24_pushkara_navamshas(self):
        """Verifies exactly 24 canonical Pushkara Navamshas across 108 zodiacal padas."""
        from core.astro_utils import is_pushkara_navamsha

        pushkara_count = 0
        for sign in range(1, 13):
            for pada in range(9):
                deg = pada * 3.3333333333333335 + 1.5
                if is_pushkara_navamsha(sign, deg):
                    pushkara_count += 1

        assert pushkara_count == 24

        # Test specific known canonical degrees
        # Fire signs (1, 5, 9): pada 7 (20°-23°20') and pada 9 (26°40'-30°)
        assert is_pushkara_navamsha(1, 21.0) is True
        assert is_pushkara_navamsha(1, 28.0) is True
        assert is_pushkara_navamsha(1, 5.0) is False

        # Earth signs (2, 6, 10): pada 3 (6°40'-10°) and pada 5 (13°20'-16°40')
        assert is_pushkara_navamsha(2, 7.5) is True
        assert is_pushkara_navamsha(2, 14.5) is True
        assert is_pushkara_navamsha(2, 22.0) is False

        # Air signs (3, 7, 11): pada 6 (16°40'-20°) and pada 8 (23°20'-26°40')
        assert is_pushkara_navamsha(7, 18.0) is True
        assert is_pushkara_navamsha(7, 24.5) is True
        assert is_pushkara_navamsha(7, 2.0) is False

        # Water signs (4, 8, 12): pada 1 (0°-3°20') and pada 3 (6°40'-10°)
        assert is_pushkara_navamsha(4, 1.5) is True
        assert is_pushkara_navamsha(4, 8.0) is True
        assert is_pushkara_navamsha(4, 15.0) is False

    def test_compute_relational_blueprint_structure_and_vocab(self):
        """Verifies full relational blueprint generation, zero fence-sitting, and zero banned words."""
        import json
        from main import _compute_chart_and_visuals, ChartCalculationRequest

        banned_words = [
            "twin flame", "divine masculine", "divine feminine", "soul contract",
            "trauma bonding", "holding space", "energetic container", "love language protocol",
            "attachment matrix", "emotional roi", "high-value partner", "relational bandwidth",
            "manifesting", "divorce yoga", "cursed", "sovereignty", "sovereign",
            "matrix", "operating console", "hybrid path",
        ]

        # Test across male and female configurations
        for gender in ("male", "female"):
            req = ChartCalculationRequest(gender=gender)
            data = _compute_chart_and_visuals(req)
            bp = TrinetriOrchestrator.compute_relational_blueprint(data)

            assert "relational_archetype" in bp
            assert "The " in bp["relational_archetype"]

            # Attachment wiring
            att = bp["attachment_wiring"]
            assert "emotional_safety_need" in att
            assert "devotion_language" in att
            assert "space_ratio" in att
            assert "sunday_kitchen_test" in att
            assert len(att["sunday_kitchen_test"]) > 10

            # Chemistry vs Permanence
            chem = bp["chemistry_vs_permanence"]
            assert "initial_spark" in chem
            assert "sustainable_anchor" in chem
            assert "attraction_bridge" in chem

            # Partner Blueprint
            partner = bp["partner_blueprint"]
            assert "character_presence" in partner
            assert "meeting_context" in partner
            assert "green_flags" in partner
            assert len(partner["green_flags"]) == 3
            assert "red_flags" in partner
            assert len(partner["red_flags"]) == 3
            assert "trajectory_d1_to_d9" in partner

            # Union Architecture
            union = bp["union_architecture"]
            assert union["recommended_structure"] in (
                "Heart & Mind Union (Equal Intellectual & Emotional Partnership)",
                "Rooted Values & Family Foundation (Traditional Shared-Duty & Domestic Sanctuary)",
                "High-Autonomy Interdependent Partnership (Two Independent Lives in Deep Alignment)",
            )
            assert "Hybrid" not in union["recommended_structure"]

            # Conflict & Intimacy
            conflict = bp["conflict_and_intimacy"]
            assert "stress_trigger" in conflict
            assert "defense_wall" in conflict
            assert "repair_reset" in conflict
            assert "step_1" in conflict["repair_reset"]
            assert "step_2" in conflict["repair_reset"]
            assert "step_3" in conflict["repair_reset"]
            assert "shared_boundaries" in conflict
            assert "trust_trap_and_antidote" in conflict

            # Timing & Horizons
            timing = bp["timing_weather_and_windows"]
            assert "current_chapter_headline" in timing
            for win_key in ("next_0_6m", "months_6_18", "year_2_ahead"):
                win = timing[win_key]
                assert "phase_title" in win
                assert "if_opening_to_love" in win
                assert "if_in_committed_bond" in win
                assert "caution" in win

            # Ground truth block
            gt = TrinetriOrchestrator.build_relational_ground_truth(data)
            assert "COMPUTED RELATIONAL ENGINE & SACRED PARTNERSHIP GROUND TRUTH" in gt
            assert "Relational Archetype" in gt
            assert "Recommended Union Structure" in gt
            assert "union_architecture.recommended_structure" in gt
            assert "chemistry_vs_permanence.attraction_bridge" in gt
            assert "conflict_and_repair.argument_cycle.three_step_repair" in gt
            assert "partnership_structure.recommended_structure" not in gt
            assert "chemistry_vs_peace.attraction_bridge" not in gt

            # Check that entire serialized blueprint contains zero banned words
            dumped_str = json.dumps(bp).lower() + " " + gt.lower()
            for bw in banned_words:
                assert bw not in dumped_str, f"Found banned vocabulary '{bw}' in relational blueprint/ground truth"

    def test_relationship_triangulated_confluence(self):
        """Verifies deterministic relationship confluence scoring across Parashari, KP, and Jaimini."""
        import copy
        from main import _compute_chart_and_visuals, ChartCalculationRequest

        req = ChartCalculationRequest()
        data = _compute_chart_and_visuals(req)
        conf = TrinetriOrchestrator.calculate_triangulated_confluence(data, pillar="relationships")

        assert 40 <= conf["score"] <= 98
        assert conf["level"] in ("Triple Confluence", "Double Confluence", "Karmic Tension")
        comps = conf["components"]
        assert 35 <= comps["parashari"] <= 95
        assert 35 <= comps["kp"] <= 95
        assert 35 <= comps["jaimini"] <= 95

        # Kuja Dosha "Absent" must not incur the active-dosha penalty
        data_absent = copy.deepcopy(data)
        data_absent.setdefault("yogas_summary", {})["kuja_dosha_status"] = "Absent"
        data_cancelled = copy.deepcopy(data)
        data_cancelled.setdefault("yogas_summary", {})["kuja_dosha_status"] = "Cancelled"
        data_high = copy.deepcopy(data)
        data_high.setdefault("yogas_summary", {})["kuja_dosha_status"] = "High"

        p_absent = TrinetriOrchestrator.calculate_triangulated_confluence(data_absent, pillar="relationships")["components"]["parashari"]
        p_cancelled = TrinetriOrchestrator.calculate_triangulated_confluence(data_cancelled, pillar="relationships")["components"]["parashari"]
        p_high = TrinetriOrchestrator.calculate_triangulated_confluence(data_high, pillar="relationships")["components"]["parashari"]

        assert p_absent == p_cancelled
        assert p_high < p_absent


class TestTrinetriOrchestratorTimingBlueprint:
    """Validates Pillar 4 deterministic timing engine and upgraded confluence scoring."""

    def test_compute_timing_blueprint_and_confluence(self) -> None:
        from main import ChartCalculationRequest, _compute_chart_and_visuals
        from engines.trinetri_orchestrator import TrinetriOrchestrator

        data = _compute_chart_and_visuals(ChartCalculationRequest())
        tp = TrinetriOrchestrator.compute_timing_blueprint(data)

        assert tp["season_archetype"].startswith("The Season of ")
        stance = tp["operating_posture"]["recommended_stance"]
        assert stance in (
            "Push Forward & Expand (High-Tailwind Execution Window)",
            "Consolidate & Fortify (Disciplined Foundation-Building Window)",
            "Recalibrate & Protect Energy (Strategic Pause & Pruning Window)",
        )
        assert set(tp["current_season_pulse"].keys()) == {"macro_era", "seasonal_chapter", "immediate_micro_dial"}
        assert set(tp["transit_weather"].keys()) == {"saturn", "jupiter", "rahu_ketu"}
        for d_key in ("career_and_craft", "money_and_assets", "love_and_home", "vitality_and_focus"):
            assert tp["domain_forecast"][d_key]["weather"] in ("Tailwind", "Steady Build", "Navigate With Care")
        assert len(tp["dated_windows"]) == 3
        assert set(tp["three_seasonal_anchors"].keys()) == {"golden_habit", "trap_to_avoid", "steady_nerves_mantra"}

        # Dasha & Career confluence scoring
        for pillar in ("dasha", "career"):
            conf = TrinetriOrchestrator.calculate_triangulated_confluence(data, pillar=pillar)
            assert 40 <= conf["score"] <= 98
            assert conf["level"] in ("Triple Confluence", "Double Confluence", "Karmic Tension")
            for comp_val in conf["components"].values():
                assert 35 <= comp_val <= 95

        gt_block = TrinetriOrchestrator.build_timing_ground_truth(data)
        assert "COMPUTED TIMING & DASHA ENGINE GROUND TRUTH" in gt_block
        assert stance in gt_block

        # Verify seasonal_chapter theme derives from AD lord rather than MD lord's sub-theme
        from datetime import datetime, timezone
        md_themes = {
            "Sun": "Authority & Self-Definition",
            "Moon": "Emotional Renewal & Sanctuary",
            "Mars": "Decisive Initiative & Breakthrough",
            "Mercury": "Craft, Strategy & Dealmaking",
            "Jupiter": "Dharmic Expansion & Wisdom",
            "Venus": "Harmony, Value & Connection",
            "Saturn": "Patient Architecture & Endurance",
            "Rahu": "Reinvention & Uncharted Reach",
            "Ketu": "Simplification & Inner Clarity",
        }
        ad_lord = tp["current_season_pulse"]["seasonal_chapter"]["lord"]
        if ad_lord in md_themes:
            assert tp["current_season_pulse"]["seasonal_chapter"]["theme"] == md_themes[ad_lord]


class TestPillars2To4AntiGenericOverhaul:
    """Verifies pure-fact Chart Signatures Briefs & contrasting-chart distinctiveness for Pillars 2, 3, and 4."""

    def test_signatures_present_and_contrasting_charts_diverge(self) -> None:
        from main import ChartCalculationRequest, _compute_chart_and_visuals
        from engines.trinetri_orchestrator import TrinetriOrchestrator

        data_a = _compute_chart_and_visuals(
            ChartCalculationRequest(
                year=1995, month=10, day=15, hour=14, minute=30, second=0.0,
                city="Jaipur, India", latitude=26.9124, longitude=75.7873, timezone_str="Asia/Kolkata",
            )
        )
        data_b = _compute_chart_and_visuals(
            ChartCalculationRequest(
                year=1989, month=4, day=22, hour=7, minute=15, second=0.0,
                city="Mumbai, India", latitude=19.0760, longitude=72.8777, timezone_str="Asia/Kolkata",
            )
        )

        # Signatures keys present
        vb_a = TrinetriOrchestrator.compute_vocational_blueprint(data_a)
        rb_a = TrinetriOrchestrator.compute_relational_blueprint(data_a)
        tb_a = TrinetriOrchestrator.compute_timing_blueprint(data_a)

        assert set(vb_a["vocational_signatures"].keys()) == {
            "tenth_house_profile", "d10_and_d2_anchors", "wealth_and_work_houses",
            "jaimini_career_axis", "kp_career_promise", "special_career_modifiers", "active_career_timing",
        }
        assert set(rb_a["relational_signatures"].keys()) == {
            "seventh_house_profile", "d9_navamsha_profile", "karaka_and_emotional_wiring",
            "jaimini_relational_axis", "kp_relational_promise", "conflict_and_trust_mechanics", "active_relational_timing",
        }
        assert set(tb_a["timing_signatures"].keys()) == {
            "md_activation", "ad_activation", "md_ad_axis", "pd_activation",
            "upcoming_shifts", "jaimini_timing_strip", "gochar_precision",
        }

        # Pure-fact briefs differ meaningfully, stay lean, and have zero 'None' literals
        for builder, label in (
            (TrinetriOrchestrator.build_vocational_ground_truth, "career"),
            (TrinetriOrchestrator.build_relational_ground_truth, "relationships"),
            (TrinetriOrchestrator.build_timing_ground_truth, "dasha"),
        ):
            gt_a = builder(data_a)
            gt_b = builder(data_b)
            assert gt_a != gt_b, f"{label} ground truth must diverge across contrasting charts"
            assert "None" not in gt_a and "None" not in gt_b, f"Found 'None' literal in {label} ground truth"
            assert len(gt_a) < 3800, f"{label} ground truth too large: {len(gt_a)} chars"
            assert len(gt_b) < 3800, f"{label} ground truth too large: {len(gt_b)} chars"

        # Zero static Pillar 3 boilerplate in ground truth
        rel_gt_a = TrinetriOrchestrator.build_relational_ground_truth(data_a)
        assert "preparing dinner without needing to fill the silence" not in rel_gt_a
        assert "Take a 10-minute pause to reset physical breathing" not in rel_gt_a
        assert "BESPOKE SYNTHESIS MANDATE" in rel_gt_a


def test_total_yogas_excludes_inactive_and_cancelled_and_tracks_evaluated(reference_chart) -> None:
    """total_yogas counts strictly active non-cancelled yogas; evaluated_count tracks all evaluated items."""
    rep = YogaDetectorEngine.evaluate(reference_chart)
    assert rep.summary.evaluated_count == len(rep.yogas)
    expected_active = sum(1 for y in rep.yogas if y.is_active and not y.is_cancelled)
    assert rep.summary.total_yogas == expected_active


def test_anshik_kaal_sarp_requires_outlier_on_nodal_axis(reference_chart) -> None:
    """Anshik (Partial) Kaal Sarp must NOT trigger when the lone outlier is outside the Rahu/Ketu signs."""
    from core.astro_utils import get_sign_placement

    def _move_planet(planet_model, lon: float):
        sp = get_sign_placement(lon)
        new_sign = planet_model.sign.model_copy(update={
            "id": sp["id"],
            "sanskrit_name": sp["sanskrit_name"],
            "english_name": sp["english_name"],
            "lord": sp["lord"],
            "intra_sign_degree": sp["intra_sign_degree"],
        })
        return planet_model.model_copy(update={"longitude": lon, "sign": new_sign})

    base_planets = dict(reference_chart.planets)
    base_planets[PlanetEnum.RAHU] = _move_planet(base_planets[PlanetEnum.RAHU], 15.0)     # Sign 1
    base_planets[PlanetEnum.KETU] = _move_planet(base_planets[PlanetEnum.KETU], 195.0)    # Sign 7
    base_planets[PlanetEnum.SUN] = _move_planet(base_planets[PlanetEnum.SUN], 45.0)       # Sign 2
    base_planets[PlanetEnum.MOON] = _move_planet(base_planets[PlanetEnum.MOON], 75.0)     # Sign 3
    base_planets[PlanetEnum.MERCURY] = _move_planet(base_planets[PlanetEnum.MERCURY], 105.0)  # Sign 4
    base_planets[PlanetEnum.JUPITER] = _move_planet(base_planets[PlanetEnum.JUPITER], 135.0)  # Sign 5
    base_planets[PlanetEnum.VENUS] = _move_planet(base_planets[PlanetEnum.VENUS], 165.0)      # Sign 6
    base_planets[PlanetEnum.SATURN] = _move_planet(base_planets[PlanetEnum.SATURN], 175.0)    # Sign 6

    # Case 1: Mars in sign 10 (outside Rahu->Ketu arc AND not conjunct Rahu or Ketu) -> NO Kaal Sarp
    planets_non_nodal = dict(base_planets)
    planets_non_nodal[PlanetEnum.MARS] = _move_planet(base_planets[PlanetEnum.MARS], 285.0)
    chart_non_nodal = reference_chart.model_copy(update={"planets": planets_non_nodal})
    rep_non_nodal = YogaDetectorEngine.evaluate(chart_non_nodal)
    assert not any("kaal_sarp" in y.id for y in rep_non_nodal.yogas)

    # Case 2: Mars in sign 1 at 10° (outside RK forward arc, conjunct Rahu sign 1) -> Anshik Kaal Sarp
    planets_nodal = dict(base_planets)
    planets_nodal[PlanetEnum.MARS] = _move_planet(base_planets[PlanetEnum.MARS], 10.0)
    chart_nodal = reference_chart.model_copy(update={"planets": planets_nodal})
    rep_nodal = YogaDetectorEngine.evaluate(chart_nodal)
    ks = [y for y in rep_nodal.yogas if "kaal_sarp" in y.id]
    assert len(ks) == 1
    assert "Anshik" in ks[0].name


def test_strength_engine_vargottama_bonus_and_combustion_penalty(reference_chart) -> None:
    """PlanetaryStrengthEngine awards Vargottama +4.0 Sthana bonus and penalizes non-Cazimi combustion."""
    from engines.friendships import FriendshipEngine
    from engines.strength import PlanetaryStrengthEngine

    av_rep = AshtakavargaEngine.evaluate(reference_chart)
    asp_rep = AspectsEngine.evaluate(reference_chart)
    fr_rep = FriendshipEngine.evaluate(reference_chart)

    base_strength = PlanetaryStrengthEngine.evaluate(reference_chart, av_rep, asp_rep, fr_rep)
    # In reference_chart, Sun is Vargottama (Virgo D1 & D9) -> Sthana includes +4.0 bonus above neutral/enemy base
    sun_prof = base_strength.profiles["Sun"]
    assert sun_prof.breakdown.sthana_score > 0.0

    # Compare identical chart with Mercury toggled combust (non-Cazimi, > 1.0° from Sun) vs non-combust
    merc = reference_chart.planets[PlanetEnum.MERCURY]
    sun_lon = reference_chart.planets[PlanetEnum.SUN].longitude
    # Place Mercury 4.0° away from Sun (combust, non-Cazimi) in both copies, only flipping is_combust flag
    merc_pos = merc.model_copy(update={"longitude": (sun_lon + 4.0) % 360.0, "is_combust": True})
    merc_clear = merc.model_copy(update={"longitude": (sun_lon + 4.0) % 360.0, "is_combust": False})

    chart_combust = reference_chart.model_copy(
        update={"planets": {**reference_chart.planets, PlanetEnum.MERCURY: merc_pos}}
    )
    chart_clear = reference_chart.model_copy(
        update={"planets": {**reference_chart.planets, PlanetEnum.MERCURY: merc_clear}}
    )
    str_combust = PlanetaryStrengthEngine.evaluate(chart_combust, av_rep, asp_rep, fr_rep)
    str_clear = PlanetaryStrengthEngine.evaluate(chart_clear, av_rep, asp_rep, fr_rep)
    assert str_combust.profiles["Mercury"].breakdown.sthana_score < str_clear.profiles["Mercury"].breakdown.sthana_score






