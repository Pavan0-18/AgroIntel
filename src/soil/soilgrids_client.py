"""Topsoil pH estimates from ISRIC SoilGrids 2.0 (free, no key).

SoilGrids is a 250 m global model, so values are *estimates* to pre-fill the form;
a farmer's soil test should always take precedence.

API: https://rest.isric.org/soilgrids/v2.0/docs
Fair-use limit is ~5 requests/minute, so results are cached per location and
outgoing calls are throttled process-wide. When the budget is exhausted the
lookup returns "rate_limited" instead of waiting.
"""

from collections import deque
from dataclasses import dataclass
import json
import os
import threading
import time
import urllib.parse
import urllib.request
from typing import List, Optional, Tuple

from AgroIntel.src import PROJECT_ROOT
from AgroIntel.src.weather.geo_mapping import network_enabled

SOILGRIDS_URL = "https://rest.isric.org/soilgrids/v2.0/properties/query"
DEPTHS = ("0-5cm", "5-15cm")
MAX_CALLS_PER_MINUTE = 5
# Masked pixels (urban, water, rock) return null, so also try points ~3-6 km away
NEARBY_OFFSETS: List[Tuple[float, float]] = [(0.0, 0.0), (0.03, 0.03), (-0.03, -0.03), (0.06, -0.06)]
MAX_POINTS_PER_LOOKUP = 3
CACHE_MAX_ENTRIES = 2000


@dataclass
class SoilEstimate:
    ph: Optional[float]
    # soilgrids | cache | unavailable | rate_limited | offline
    source: str
    sampled_latitude: Optional[float] = None
    sampled_longitude: Optional[float] = None
    depth: str = "0-15 cm"


class SoilGridsClient:
    def __init__(self, cache_file: Optional[str] = None):
        self.cache_file = cache_file or str(PROJECT_ROOT / "data" / "soil_cache.json")
        self._lock = threading.Lock()
        self._calls: deque = deque()
        try:
            with open(self.cache_file, "r", encoding="utf-8") as f:
                self.cache = json.load(f)
        except Exception:
            self.cache = {}

    def _save_cache(self) -> None:
        try:
            os.makedirs(os.path.dirname(self.cache_file), exist_ok=True)
            with open(self.cache_file, "w", encoding="utf-8") as f:
                json.dump(self.cache, f)
        except Exception:
            pass  # Read-only filesystems just skip persistence

    def _take_call_slot(self) -> bool:
        """Sliding-window throttle shared by all requests in this process."""
        with self._lock:
            now = time.time()
            while self._calls and now - self._calls[0] > 60:
                self._calls.popleft()
            if len(self._calls) >= MAX_CALLS_PER_MINUTE:
                return False
            self._calls.append(now)
            return True

    @staticmethod
    def _query_ph(lat: float, lon: float) -> Optional[float]:
        params = [("lon", round(lon, 4)), ("lat", round(lat, 4)), ("property", "phh2o"), ("value", "mean")]
        params += [("depth", d) for d in DEPTHS]
        url = f"{SOILGRIDS_URL}?{urllib.parse.urlencode(params)}"
        req = urllib.request.Request(url, headers={"User-Agent": "AgroIntel/1.0", "Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=20) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        values = []
        for layer in payload.get("properties", {}).get("layers", []):
            if layer.get("name") != "phh2o":
                continue
            d_factor = layer.get("unit_measure", {}).get("d_factor", 10) or 10
            for depth in layer.get("depths", []):
                mean = depth.get("values", {}).get("mean")
                if mean is not None:
                    values.append(mean / d_factor)  # stored as pH * 10
        return round(sum(values) / len(values), 1) if values else None

    def get_topsoil_ph(self, latitude: float, longitude: float, use_network: bool = True) -> SoilEstimate:
        key = f"{round(latitude, 2)}_{round(longitude, 2)}"
        with self._lock:
            hit = self.cache.get(key)
        if hit:
            return SoilEstimate(ph=hit["ph"], source="cache", sampled_latitude=hit["lat"], sampled_longitude=hit["lon"])

        if not (use_network and network_enabled()):
            return SoilEstimate(ph=None, source="offline")

        for dlat, dlon in NEARBY_OFFSETS[:MAX_POINTS_PER_LOOKUP]:
            if not self._take_call_slot():
                return SoilEstimate(ph=None, source="rate_limited")
            lat, lon = latitude + dlat, longitude + dlon
            try:
                ph = self._query_ph(lat, lon)
            except Exception:
                return SoilEstimate(ph=None, source="unavailable")  # service error: don't burn more calls
            if ph is not None and 3.0 <= ph <= 10.0:
                with self._lock:
                    while len(self.cache) >= CACHE_MAX_ENTRIES:
                        self.cache.pop(next(iter(self.cache)))
                    self.cache[key] = {"ph": ph, "lat": round(lat, 4), "lon": round(lon, 4)}
                    self._save_cache()
                return SoilEstimate(ph=ph, source="soilgrids", sampled_latitude=round(lat, 4), sampled_longitude=round(lon, 4))
        return SoilEstimate(ph=None, source="unavailable")
