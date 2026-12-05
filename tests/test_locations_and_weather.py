"""Tests for the location reference list, district geocoding fallbacks and season windows."""

from datetime import date

from AgroIntel.src.api.main import get_district_weather, list_locations
from AgroIntel.src.weather.geo_mapping import resolve_district_location
from AgroIntel.src.weather.weather_client import latest_season_window


def test_latest_season_window_picks_most_recent_completed_season():
    today = date(2026, 12, 5)
    assert latest_season_window("Kharif", today) == ("2026-06-01", "2026-10-31")
    # Rabi spans the new year; Rabi 2026-27 is not over yet, so 2025-26 is used
    assert latest_season_window("Rabi", today) == ("2025-11-01", "2026-03-31")
    assert latest_season_window("Summer", today) == ("2026-03-01", "2026-05-31")
    # Kharif 2026 is not finished in September 2026 -> previous year's Kharif
    assert latest_season_window("Kharif", date(2026, 9, 15)) == ("2025-06-01", "2025-10-31")


def test_unknown_season_uses_last_365_days():
    start, end = latest_season_window("Whole Year", date(2026, 12, 5))
    assert (date.fromisoformat(end) - date.fromisoformat(start)).days == 364


def test_resolve_district_location_fallback_order():
    # Verified table
    assert resolve_district_location("Bagalkot", "Karnataka")[2] == "verified_table"
    # Unknown district offline -> state centroid -> India centroid
    assert resolve_district_location("Nowhere District", "Karnataka", use_network=False)[2] == "state_centroid"
    assert resolve_district_location("Nowhere District", None, use_network=False)[2] == "india_centroid"


def test_locations_list_covers_india_and_yield_history():
    data = list_locations()
    states = {s["state"]: s["districts"] for s in data["states"]}
    assert len(states) >= 30
    assert any(d["name"] == "Bagalkot" for d in states["Karnataka"])
    with_history = [d for ds in states.values() for d in ds if d["has_yield_history"]]
    assert len(with_history) == 112


def test_weather_endpoint_offline_reports_source():
    res = get_district_weather("Bagalkot", state="Karnataka", season="Kharif")
    assert res["geocoded"] is True
    assert res["location_source"] == "verified_table"
    assert res["weather"].source in ("cache", "offline_estimate", "open_meteo_archive")


def test_live_geocoding_rejects_unknown_state_and_oversized_names(monkeypatch):
    import AgroIntel.src.weather.geo_mapping as gm

    def _fail(*_args, **_kwargs):
        raise AssertionError("live geocoder must not be called for untrusted input")

    monkeypatch.setenv("AGROINTEL_OFFLINE", "0")
    monkeypatch.setattr(gm, "_geocode_online", _fail)
    assert gm.resolve_district_location("Somewhere", "Not A State")[2] == "india_centroid"
    assert gm.resolve_district_location("x" * 500, "Karnataka")[2] == "state_centroid"


def test_geocode_cache_is_bounded(monkeypatch, tmp_path):
    import AgroIntel.src.weather.geo_mapping as gm

    monkeypatch.setenv("AGROINTEL_OFFLINE", "0")
    monkeypatch.setattr(gm, "_GEOCODE_CACHE_FILE", str(tmp_path / "geo.json"))
    monkeypatch.setattr(gm, "_geocode_cache", {})
    monkeypatch.setattr(gm, "GEOCODE_CACHE_MAX_ENTRIES", 5)
    monkeypatch.setattr(gm, "_geocode_online", lambda name, state: (10.0, 77.0))
    for i in range(20):
        gm._cached_geocode(f"place{i}", "Karnataka", use_network=True)
    assert len(gm._geocode_cache) == 5
