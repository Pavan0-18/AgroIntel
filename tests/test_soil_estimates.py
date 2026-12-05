"""Tests for SoilGrids pH estimates and Open-Meteo soil-moisture conversion (no network)."""

import json

import AgroIntel.src.soil.soilgrids_client as sg
from AgroIntel.src.api.main import get_district_soil
from AgroIntel.src.soil.soilgrids_client import SoilGridsClient
import AgroIntel.src.weather.weather_client as wcm


def _client(tmp_path, monkeypatch, answers):
    """Client whose SoilGrids queries return successive values from `answers`."""
    monkeypatch.setenv("AGROINTEL_OFFLINE", "0")
    calls = []

    def fake_query(lat, lon):
        calls.append((lat, lon))
        return answers[len(calls) - 1] if len(calls) <= len(answers) else None

    monkeypatch.setattr(SoilGridsClient, "_query_ph", staticmethod(fake_query))
    return SoilGridsClient(cache_file=str(tmp_path / "soil.json")), calls


def test_masked_pixel_falls_back_to_nearby_point_and_caches(tmp_path, monkeypatch):
    client, calls = _client(tmp_path, monkeypatch, [None, 6.3])
    est = client.get_topsoil_ph(16.17, 75.66)
    assert est.ph == 6.3 and est.source == "soilgrids"
    assert len(calls) == 2 and calls[1] != (16.17, 75.66)
    # Second lookup is served from cache without new calls
    again = client.get_topsoil_ph(16.17, 75.66)
    assert again.ph == 6.3 and again.source == "cache" and len(calls) == 2


def test_no_data_anywhere_reports_unavailable(tmp_path, monkeypatch):
    client, calls = _client(tmp_path, monkeypatch, [])
    est = client.get_topsoil_ph(10.0, 77.0)
    assert est.ph is None and est.source == "unavailable"
    assert len(calls) == sg.MAX_POINTS_PER_LOOKUP


def test_throttle_returns_rate_limited_instead_of_waiting(tmp_path, monkeypatch):
    client, calls = _client(tmp_path, monkeypatch, [7.0] * 20)
    results = [client.get_topsoil_ph(10.0 + i, 77.0).source for i in range(sg.MAX_CALLS_PER_MINUTE + 2)]
    assert results.count("soilgrids") == sg.MAX_CALLS_PER_MINUTE
    assert results[-1] == "rate_limited"
    assert len(calls) == sg.MAX_CALLS_PER_MINUTE


def test_cache_is_bounded(tmp_path, monkeypatch):
    client, _ = _client(tmp_path, monkeypatch, [7.0] * 50)
    monkeypatch.setattr(sg, "CACHE_MAX_ENTRIES", 3)
    monkeypatch.setattr(sg, "MAX_CALLS_PER_MINUTE", 100)
    for i in range(10):
        client.get_topsoil_ph(10.0 + i, 77.0)
    assert len(client.cache) == 3


def test_endpoint_skips_lookup_for_unlocated_district():
    res = get_district_soil("Not A Real Place", state="Not A State")
    assert res["ph"] is None and res["ph_source"] == "location_unknown"


def test_soil_moisture_converted_to_percent_of_field_capacity(tmp_path, monkeypatch):
    payload = {
        "daily": {
            "temperature_2m_mean": [25.0, 27.0],
            "temperature_2m_max": [30.0, 36.0],
            "temperature_2m_min": [20.0, 21.0],
            "precipitation_sum": [0.0, 10.0],
            "relative_humidity_2m_mean": [60.0, 70.0],
            "soil_moisture_0_to_7cm_mean": [0.20, 0.20],
            "soil_moisture_7_to_28cm_mean": [0.30, 0.30],
        }
    }

    class FakeResp:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self):
            return json.dumps(payload).encode()

    monkeypatch.setenv("AGROINTEL_OFFLINE", "0")
    monkeypatch.setattr(wcm.urllib.request, "urlopen", lambda *a, **k: FakeResp())
    client = wcm.WeatherClient(cache_file=str(tmp_path / "w.json"))
    s = client.get_seasonal_weather(10.0, 77.0, "2026-06-01", "2026-06-02")
    # 0.25*0.20 + 0.75*0.30 = 0.275 m3/m3 -> 0.275 / 0.347 = 79.3 %
    assert s.mean_soil_moisture == 79.3
    assert s.mean_humidity == 65.0 and s.source == "open_meteo_archive"
