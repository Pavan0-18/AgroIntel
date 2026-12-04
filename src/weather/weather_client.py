"""Open-Meteo Historical Weather Client with Local Caching and Offline Fallback."""

import json
import os
import urllib.parse
import urllib.request
from dataclasses import asdict, dataclass
from typing import Dict, List, Optional, Tuple
import pandas as pd


from AgroIntel.src import PROJECT_ROOT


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


class WeatherClient:
    """Client for retrieving historical daily weather with local cache and offline fallbacks."""

    def __init__(self, cache_file: Optional[str] = None):
        self.cache_file = cache_file or str(PROJECT_ROOT / "data" / "weather_cache.json")
        self.cache: Dict[str, dict] = self._load_cache()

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
            pass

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
            data = self.cache[cache_key]
            return SeasonalWeatherSummary(**data)

        if use_network:
            try:
                params = {
                    "latitude": round(latitude, 4),
                    "longitude": round(longitude, 4),
                    "start_date": start_date,
                    "end_date": end_date,
                    "daily": "temperature_2m_max,temperature_2m_min,temperature_2m_mean,precipitation_sum",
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
                
                # Compute seasonal statistics
                valid_t_mean = [t for t in t_mean if t is not None]
                valid_t_max = [t for t in t_max if t is not None]
                valid_t_min = [t for t in t_min if t is not None]
                valid_precip = [p for p in precip if p is not None]
                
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
                    mean_humidity=65.0,
                    heat_days_above_35=heat_days,
                    dry_spell_max_days=max_dry
                )
                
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
            dry_spell_max_days=18
        )
