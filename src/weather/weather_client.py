"""Open-Meteo Historical Weather Client with Local Caching and Offline Fallback."""

from dataclasses import asdict, dataclass, replace
from datetime import date, timedelta
import json
import os
import threading
import urllib.parse
import urllib.request
from typing import Dict, Optional, Tuple

from AgroIntel.src import PROJECT_ROOT
from AgroIntel.src.weather.geo_mapping import network_enabled

# ERA5 field capacity for medium-texture soil (m3/m3); used to express volumetric soil
# moisture as "% of field capacity", the scale of the climate-risk thresholds
ERA5_FIELD_CAPACITY = 0.347

# Upper bound on cached seasonal summaries (oldest evicted first)
WEATHER_CACHE_MAX_ENTRIES = 2000

# Open-Meteo's archive (ERA5) lags real time by a few days
ARCHIVE_LAG_DAYS = 7

# Indian cropping seasons as (start_month, start_day, end_month, end_day); end may fall in the next year
SEASON_WINDOWS: Dict[str, Tuple[int, int, int, int]] = {
    "kharif": (6, 1, 10, 31),
    "rabi": (11, 1, 3, 31),
    "summer": (3, 1, 5, 31),
    "zaid": (3, 1, 5, 31),
    "autumn": (9, 1, 11, 30),
    "winter": (12, 1, 2, 28),
}


def latest_season_window(season: str, today: Optional[date] = None) -> Tuple[str, str]:
    """Returns (start, end) ISO dates of the most recent *completed* occurrence of a season
    that the weather archive already covers. Unknown seasons (e.g. 'Whole Year') use the last 365 days."""
    cutoff = (today or date.today()) - timedelta(days=ARCHIVE_LAG_DAYS)
    window = SEASON_WINDOWS.get((season or "").strip().lower())
    if window is None:
        return (cutoff - timedelta(days=364)).isoformat(), cutoff.isoformat()

    sm, sd, em, ed = window
    for start_year in range(cutoff.year, cutoff.year - 3, -1):
        end_year = start_year + 1 if (em, ed) < (sm, sd) else start_year
        start, end = date(start_year, sm, sd), date(end_year, em, ed)
        if end <= cutoff:
            return start.isoformat(), end.isoformat()
    raise ValueError(f"No completed window found for season {season!r}")


@dataclass
class SeasonalWeatherSummary:
    latitude: float
    longitude: float
    start_date: str
    end_date: str
    mean_temperature: float
    min_temperature: float
    max_temperature: float
    total_rainfall: float
    mean_humidity: float
    heat_days_above_35: int
    dry_spell_max_days: int
    # Root-zone (0-28 cm) soil moisture as % of field capacity; None when unavailable
    mean_soil_moisture: Optional[float] = None
    # open_meteo_archive (live) | cache | offline_estimate
    source: str = "open_meteo_archive"


class WeatherClient:
    """Client for retrieving historical daily weather with local cache and offline fallbacks."""

    def __init__(self, cache_file: Optional[str] = None):
        self.cache_file = cache_file or str(PROJECT_ROOT / "data" / "weather_cache.json")
        self.cache: Dict[str, dict] = self._load_cache()
        self._lock = threading.Lock()

    def _load_cache(self) -> Dict[str, dict]:
        if os.path.exists(self.cache_file):
            try:
                with open(self.cache_file, "r") as f:
                    return json.load(f)
            except Exception:
                return {}
        return {}

    def _save_cache(self):
        try:
            os.makedirs(os.path.dirname(self.cache_file), exist_ok=True)
            with open(self.cache_file, "w") as f:
                json.dump(self.cache, f, indent=2)
        except Exception:
            pass  # Read-only filesystems just skip persistence

    def get_seasonal_weather(
        self,
        latitude: float,
        longitude: float,
        start_date: str,
        end_date: str,
        district_name: Optional[str] = None,
        use_network: bool = True
    ) -> SeasonalWeatherSummary:
        """Retrieves seasonal weather summary, querying cache first, then API, then fallback."""
        cache_key = f"{round(latitude, 2)}_{round(longitude, 2)}_{start_date}_{end_date}"

        if cache_key in self.cache:
            data = dict(self.cache[cache_key])
            data.pop("source", None)
            return replace(SeasonalWeatherSummary(**data), source="cache")

        if use_network and network_enabled():
            try:
                params = {
                    "latitude": round(latitude, 4),
                    "longitude": round(longitude, 4),
                    "start_date": start_date,
                    "end_date": end_date,
                    "daily": "temperature_2m_max,temperature_2m_min,temperature_2m_mean,precipitation_sum,relative_humidity_2m_mean,"
                    "soil_moisture_0_to_7cm_mean,soil_moisture_7_to_28cm_mean",
                    "timezone": "auto"
                }
                query_string = urllib.parse.urlencode(params)
                url = f"https://archive-api.open-meteo.com/v1/archive?{query_string}"
                
                req = urllib.request.Request(url, headers={"User-Agent": "AgroIntel/1.0"})
                with urllib.request.urlopen(req, timeout=8) as resp:
                    payload = json.loads(resp.read().decode("utf-8"))
                    
                daily = payload.get("daily", {})
                t_mean = daily.get("temperature_2m_mean", [])
                t_max = daily.get("temperature_2m_max", [])
                t_min = daily.get("temperature_2m_min", [])
                precip = daily.get("precipitation_sum", [])
                humidity = [h for h in daily.get("relative_humidity_2m_mean", []) if h is not None]
                sm_top = [v for v in daily.get("soil_moisture_0_to_7cm_mean", []) if v is not None]
                sm_sub = [v for v in daily.get("soil_moisture_7_to_28cm_mean", []) if v is not None]
                soil_moisture_pct = None
                if sm_top and sm_sub:
                    # Thickness-weighted 0-28 cm mean (7 cm + 21 cm layers), as % of field capacity
                    theta = 0.25 * (sum(sm_top) / len(sm_top)) + 0.75 * (sum(sm_sub) / len(sm_sub))
                    soil_moisture_pct = round(min(100.0, max(0.0, theta / ERA5_FIELD_CAPACITY * 100)), 1)
                
                # Compute seasonal statistics
                valid_t_mean = [t for t in t_mean if t is not None]
                valid_t_max = [t for t in t_max if t is not None]
                valid_t_min = [t for t in t_min if t is not None]
                valid_precip = [p for p in precip if p is not None]
                
                if not valid_t_mean or not valid_precip:
                    raise ValueError("Open-Meteo returned no daily data for this window")
                mean_temp = float(sum(valid_t_mean) / len(valid_t_mean)) if valid_t_mean else 27.5
                max_temp = float(max(valid_t_max)) if valid_t_max else 36.0
                min_temp = float(min(valid_t_min)) if valid_t_min else 18.0
                total_rain = float(sum(valid_precip)) if valid_precip else 650.0
                
                heat_days = sum(1 for t in valid_t_max if t > 35.0)
                
                # Compute consecutive dry days (rain < 2.5mm)
                cur_dry = 0
                max_dry = 0
                for p in valid_precip:
                    if p < 2.5:
                        cur_dry += 1
                        max_dry = max(max_dry, cur_dry)
                    else:
                        cur_dry = 0

                summary = SeasonalWeatherSummary(
                    latitude=latitude,
                    longitude=longitude,
                    start_date=start_date,
                    end_date=end_date,
                    mean_temperature=round(mean_temp, 2),
                    min_temperature=round(min_temp, 2),
                    max_temperature=round(max_temp, 2),
                    total_rainfall=round(total_rain, 2),
                    mean_humidity=round(sum(humidity) / len(humidity), 1) if humidity else 65.0,
                    heat_days_above_35=heat_days,
                    dry_spell_max_days=max_dry,
                    mean_soil_moisture=soil_moisture_pct,
                )
                
                with self._lock:
                    while len(self.cache) >= WEATHER_CACHE_MAX_ENTRIES:
                        self.cache.pop(next(iter(self.cache)))
                    self.cache[cache_key] = asdict(summary)
                    self._save_cache()
                return summary
            except Exception:
                pass  # Fall back to agronomic regional estimate

        # Agronomic offline fallback (realistic Indian semi-arid / tropical climate model)
        return SeasonalWeatherSummary(
            latitude=latitude,
            longitude=longitude,
            start_date=start_date,
            end_date=end_date,
            mean_temperature=27.2,
            min_temperature=19.4,
            max_temperature=34.8,
            total_rainfall=742.0,
            mean_humidity=62.5,
            heat_days_above_35=14,
            dry_spell_max_days=18,
            source="offline_estimate",
        )
