"""District to Geographical Coordinates Mapping for Indian Agricultural Regions.

Resolution order (see resolve_district_location):
1. Verified coordinate table below
2. Local geocode cache (data/geocode_cache.json)
3. Open-Meteo Geocoding API (free, no key), constrained to India and the given state
4. State centroid (table, then geocoded state name)
5. Geographic centre of India
"""

import json
import os
import re
import threading
import urllib.parse
import urllib.request
from typing import Dict, Optional, Tuple

from AgroIntel.src import PROJECT_ROOT

# Verified coordinates (Latitude, Longitude) for major agricultural districts, keyed by state
DISTRICT_COORDINATES_BY_STATE: Dict[str, Dict[str, Tuple[float, float]]] = {
    "Andhra Pradesh": {
        "Anantapur": (14.6819, 77.6006),
        "Chittoor": (13.2172, 79.1003),
        "East Godavari": (16.9891, 82.2475),
        "Guntur": (16.3067, 80.4365),
        "Krishna": (16.1875, 81.1389),
        "Kurnool": (15.8281, 78.0373),
        "Prakasam": (15.5057, 80.0499),
        "Srikakulam": (18.2949, 83.8938),
        "Visakhapatanam": (17.6868, 83.2185),
        "Vizianagaram": (18.1067, 83.3956),
        "West Godavari": (16.7107, 81.0952),
        "Y.S.R.": (14.4673, 78.8242),
        "Kadapa": (14.4673, 78.8242),
        "Spsr Nellore": (14.4426, 79.9865),
        "Visakhapatnam": (17.6868, 83.2185),
    },
    "Karnataka": {
        "Bagalkot": (16.1691, 75.6615),
        "Bangalore Rural": (13.2382, 77.5753),
        "Belgaum": (15.8497, 74.4977),
        "Bellary": (15.1394, 76.9214),
        "Bidar": (17.9104, 77.5199),
        "Bijapur": (16.8302, 75.7100),
        "Chamarajanagar": (11.9261, 76.9437),
        "Chikballapur": (13.4325, 77.7275),
        "Chikmagalur": (13.3153, 75.7754),
        "Chitradurga": (14.2251, 76.3980),
        "Dakshina Kannada": (12.8703, 75.2479),
        "Davanagere": (14.4644, 75.9218),
        "Dharwad": (15.4589, 75.0078),
        "Gadag": (15.4319, 75.6355),
        "Gulbarga": (17.3297, 76.8343),
        "Hassan": (13.0072, 76.1032),
        "Haveri": (14.7954, 75.3991),
        "Kodagu": (12.3375, 75.8069),
        "Kolar": (13.1367, 78.1291),
        "Koppal": (15.3456, 76.1558),
        "Mandya": (12.5242, 76.8958),
        "Mysore": (12.2958, 76.6394),
        "Raichur": (16.2120, 77.3439),
        "Ramanagara": (12.7159, 77.2814),
        "Shimoga": (13.9299, 75.5681),
        "Tumkur": (13.3392, 77.1017),
        "Udupi": (13.3409, 74.7421),
        "Uttara Kannada": (14.7953, 74.5574),
        "Yadgir": (16.7621, 77.1442),
    },
    "Maharashtra": {
        "Ahmednagar": (19.0952, 74.7496),
        "Akola": (20.7002, 77.0082),
        "Amravati": (20.9374, 77.7796),
        "Aurangabad": (19.8762, 75.3433),
        "Beed": (18.9891, 75.7601),
        "Bhandara": (21.1711, 79.6543),
        "Buldhana": (20.5312, 76.1843),
        "Chandrapur": (19.9615, 79.2961),
        "Dhule": (20.9042, 74.7749),
        "Gadchiroli": (20.1809, 80.0039),
        "Gondia": (21.4598, 80.1961),
        "Hingoli": (19.7196, 77.1491),
        "Jalgaon": (21.0077, 75.5626),
        "Jalna": (19.8410, 75.8864),
        "Kolhapur": (16.7050, 74.2433),
        "Latur": (18.4088, 76.5604),
        "Nagpur": (21.1458, 79.0882),
        "Nanded": (19.1383, 77.3210),
        "Nandurbar": (21.3697, 74.2389),
        "Nashik": (19.9975, 73.7898),
        "Osmanabad": (18.1856, 76.0419),
        "Palghar": (19.6967, 72.7699),
        "Parbhani": (19.2611, 76.7767),
        "Pune": (18.5204, 73.8567),
        "Raigad": (18.5158, 73.1822),
        "Ratnagiri": (16.9902, 73.3120),
        "Sangli": (16.8524, 74.5815),
        "Satara": (17.6805, 73.9997),
        "Sindhudurg": (16.1189, 73.6993),
        "Solapur": (17.6599, 75.9064),
        "Thane": (19.2183, 72.9781),
        "Wardha": (20.7453, 78.6022),
        "Washim": (20.1110, 77.1350),
        "Yavatmal": (20.3888, 78.1204),
    },
    "Tamil Nadu": {
        "Coimbatore": (11.0168, 76.9558),
        "Cuddalore": (11.7480, 79.7714),
        "Dharmapuri": (12.1211, 78.1582),
        "Dindigul": (10.3673, 77.9803),
        "Erode": (11.3410, 77.7172),
        "Madurai": (9.9252, 78.1198),
        "Nagapattinam": (10.7656, 79.8424),
        "Salem": (11.6643, 78.1460),
        "Thanjavur": (10.7870, 79.1378),
        "Tiruchirappalli": (10.7905, 78.7047),
        "Vellore": (12.9165, 79.1325),
    },
}

# Flat view kept for backward compatibility (first state wins on duplicate names)
DISTRICT_COORDINATES: Dict[str, Tuple[float, float]] = {}
for _districts in DISTRICT_COORDINATES_BY_STATE.values():
    for _name, _coords in _districts.items():
        DISTRICT_COORDINATES.setdefault(_name, _coords)


# State-level fallbacks if district is unmapped
STATE_CENTROIDS: Dict[str, Tuple[float, float]] = {
    "Andhra Pradesh": (15.9129, 79.7400),
    "Karnataka": (15.3173, 75.7139),
    "Maharashtra": (19.7515, 75.7139),
    "Tamil Nadu": (11.1271, 78.6569),
    "Uttar Pradesh": (26.8467, 80.9462),
    "Madhya Pradesh": (22.9734, 78.6569),
    "Gujarat": (22.2587, 71.1924),
    "Punjab": (31.1471, 75.3412),
    "Haryana": (29.0588, 76.0856),
    "West Bengal": (22.9868, 87.8550),
}


def get_district_coordinates(district: str, state: Optional[str] = None) -> Tuple[float, float]:
    """Resolves latitude and longitude for a given district, with state fallback."""
    clean_dist = district.strip().title()
    if clean_dist in DISTRICT_COORDINATES:
        return DISTRICT_COORDINATES[clean_dist]
    
    if state:
        clean_state = state.strip().title()
        if clean_state in STATE_CENTROIDS:
            return STATE_CENTROIDS[clean_state]
            
    # Default to Central India geographical centroid
    return (20.5937, 78.9629)


INDIA_CENTROID: Tuple[float, float] = (20.5937, 78.9629)
GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
_GEOCODE_CACHE_FILE = str(PROJECT_ROOT / "data" / "geocode_cache.json")
_geocode_lock = threading.Lock()
_geocode_cache: Optional[Dict[str, list]] = None
# Bounds for live geocoding of names that are NOT in the reference list (public, unauthenticated input)
MAX_GEOCODE_NAME_LEN = 80
GEOCODE_CACHE_MAX_ENTRIES = 1000
_negative_lookups: set = set()  # in-memory only, bounded, never persisted


def network_enabled() -> bool:
    """Online lookups can be disabled (tests, air-gapped runs) with AGROINTEL_OFFLINE=1."""
    return os.getenv("AGROINTEL_OFFLINE", "").strip().lower() not in ("1", "true", "yes")


def _norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", (text or "").lower())


def _load_geocode_cache() -> Dict[str, list]:
    global _geocode_cache
    if _geocode_cache is None:
        try:
            with open(_GEOCODE_CACHE_FILE, "r", encoding="utf-8") as f:
                _geocode_cache = json.load(f)
        except Exception:
            _geocode_cache = {}
    return _geocode_cache


def _save_geocode_cache() -> None:
    try:
        os.makedirs(os.path.dirname(_GEOCODE_CACHE_FILE), exist_ok=True)
        with open(_GEOCODE_CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump(_geocode_cache, f, indent=1)
    except Exception:
        pass  # Read-only filesystems just skip persistence


def _geocode_online(name: str, state: Optional[str]) -> Optional[Tuple[float, float]]:
    """Queries Open-Meteo geocoding for an Indian place, requiring a state match when given."""
    params = urllib.parse.urlencode(
        {"name": name, "count": 20, "language": "en", "format": "json", "countryCode": "IN"}
    )
    req = urllib.request.Request(f"{GEOCODE_URL}?{params}", headers={"User-Agent": "AgroIntel/1.0"})
    with urllib.request.urlopen(req, timeout=6) as resp:
        results = json.loads(resp.read().decode("utf-8")).get("results") or []

    if state:
        results = [r for r in results if _norm(r.get("admin1", "")) == _norm(state)]
    if not results:
        return None
    # Prefer the district itself (admin2 match), then the most populous place of that name
    target = _norm(name)
    results.sort(
        key=lambda r: (
            _norm(r.get("admin2", "")) != target,
            _norm(r.get("name", "")) != target,
            -(r.get("population") or 0),
        )
    )
    return round(float(results[0]["latitude"]), 4), round(float(results[0]["longitude"]), 4)


def _cached_geocode(name: str, state: Optional[str], use_network: bool) -> Optional[Tuple[float, float]]:
    key = f"{_norm(state or '')}|{_norm(name)}"
    with _geocode_lock:
        cache = _load_geocode_cache()
        hit = cache.get(key)
        if hit:
            return hit[0], hit[1]
        if key in _negative_lookups:
            return None
    if not (use_network and network_enabled()):
        return None
    try:
        coords = _geocode_online(name, state)
    except Exception:
        return None  # Network failure: do not cache, retry next time
    with _geocode_lock:
        if coords:
            cache = _load_geocode_cache()
            # Bounded: evict the oldest entries (dicts keep insertion order)
            while len(cache) >= GEOCODE_CACHE_MAX_ENTRIES:
                cache.pop(next(iter(cache)))
            cache[key] = list(coords)
            _save_geocode_cache()
        else:
            if len(_negative_lookups) >= GEOCODE_CACHE_MAX_ENTRIES:
                _negative_lookups.clear()
            _negative_lookups.add(key)
    return coords


_REFERENCE_FILE = PROJECT_ROOT / "data" / "reference" / "india_locations.json"
_reference: Optional[dict] = None


def get_reference_locations() -> dict:
    """States -> districts list with precomputed coordinates (built by scripts/build_locations.py)."""
    global _reference
    if _reference is None:
        try:
            with open(_REFERENCE_FILE, "r", encoding="utf-8") as f:
                _reference = json.load(f)
        except Exception:
            _reference = {"states": []}
    return _reference


def _reference_lookup(district: str, state: Optional[str]) -> Tuple[Optional[dict], Optional[dict]]:
    """Returns (state_entry, district_entry) from the reference list, matching name or label."""
    target = _norm(district)
    for st in get_reference_locations().get("states", []):
        if state and _norm(st["state"]) != _norm(state):
            continue
        for d in st["districts"]:
            if target in (_norm(d["name"]), _norm(d.get("label", ""))):
                return st, d
        if state:
            return st, None
    return None, None


def _name_variants(name: str) -> list:
    """'Kaimur (Bhabua)' -> ['Kaimur (Bhabua)', 'Kaimur', 'Bhabua']."""
    out = [name]
    m = re.match(r"^(.*?)\s*\((.*?)\)\s*(.*)$", name)
    if m:
        head, inner, tail = (g.strip() for g in m.groups())
        out += [f"{head} {tail}".strip(), f"{inner} {tail}".strip()]
    return out


def resolve_district_location(
    district: str, state: Optional[str] = None, use_network: bool = True
) -> Tuple[float, float, str]:
    """Returns (latitude, longitude, source) for a district.

    source is one of: verified_table, reference_list, geocoded, state_centroid, india_centroid.
    """
    clean_dist = (district or "").strip()
    clean_state = (state or "").strip()

    # 1. Verified table (state-aware, so same-named districts in different states don't collide)
    if clean_state:
        table = next(
            (v for k, v in DISTRICT_COORDINATES_BY_STATE.items() if _norm(k) == _norm(clean_state)), {}
        )
    else:
        table = DISTRICT_COORDINATES
    if clean_dist.title() in table:
        lat, lon = table[clean_dist.title()]
        return lat, lon, "verified_table"

    # 2. Precomputed coordinates from the reference locations list
    st_entry, d_entry = _reference_lookup(clean_dist, clean_state or None)
    if d_entry and d_entry.get("lat") is not None:
        return d_entry["lat"], d_entry["lon"], "reference_list"

    # 3. Live geocoding (cached), trying both the model spelling and the common label.
    # Only for a known state and a sane name length, since this input is public.
    if clean_dist and len(clean_dist) <= MAX_GEOCODE_NAME_LEN and st_entry is not None:
        names = _name_variants(clean_dist)
        if d_entry and d_entry.get("label"):
            names += [n for n in _name_variants(d_entry["label"]) if n not in names]
        for cand in names:
            coords = _cached_geocode(cand, clean_state or None, use_network)
            if coords:
                return coords[0], coords[1], "geocoded"

    # 4. State centre
    if clean_state:
        for k, v in STATE_CENTROIDS.items():
            if _norm(k) == _norm(clean_state):
                return v[0], v[1], "state_centroid"
        if st_entry and st_entry.get("lat") is not None:
            return st_entry["lat"], st_entry["lon"], "state_centroid"

    return INDIA_CENTROID[0], INDIA_CENTROID[1], "india_centroid"
