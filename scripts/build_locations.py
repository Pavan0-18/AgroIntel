"""Build data/reference/india_locations.json (states -> districts) for the API.

Merges a public list of Indian states and districts with the districts present
in the historical yield dataset (data/bronze/crop_prediction.csv). District
names are emitted in the spelling the yield model uses (Title Case of the
dataset name) whenever a match exists, so local yield history is used.

Each district also gets precomputed coordinates (lat/lon + coord_source) so the
API never depends on live geocoding for listed districts:
  verified table (src/weather/geo_mapping.py) -> Open-Meteo geocoding (district HQ
  or admin-2 match only) -> OpenStreetMap Nominatim (1 request/second).
Each state gets the mean of its district coordinates as its centre.

Usage (from the repo root):
    python scripts/build_locations.py <states-and-districts.json> [geocode-cache.json]

Source list: https://github.com/sab99r/Indian-States-And-Districts
(states-and-districts.json, format: {"states": [{"state": ..., "districts": [...]}]})
"""

from pathlib import Path
import html
import json
import re
import sys
import time
import urllib.parse
import urllib.request

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import src  # noqa: E402,F401  (registers the AgroIntel package alias)
from AgroIntel.src.weather.geo_mapping import (  # noqa: E402
    DISTRICT_COORDINATES,
    DISTRICT_COORDINATES_BY_STATE,
)

USER_AGENT = "india-district-geocoder/1.0 (offline reference build)"

REPO_ROOT = Path(__file__).resolve().parents[1]
OUT_PATH = REPO_ROOT / "data" / "reference" / "india_locations.json"
SOURCE_URL = "https://github.com/sab99r/Indian-States-And-Districts"

# Public-list spelling -> yield-dataset spelling, where they differ beyond case/brackets
DISTRICT_ALIASES = {
    ("Andhra Pradesh", "YSR Kadapa"): "Kadapa",
    ("Andhra Pradesh", "Nellore"): "Spsr Nellore",
    ("Andhra Pradesh", "Visakhapatnam"): "Visakhapatanam",
    ("Assam", "Morigaon"): "Marigaon",
    ("Assam", "Dima Hasao (North Cachar Hills)"): "Dima Hasao",
    ("Assam", "Kamrup Metropolitan"): "Kamrup Metro",
    ("Bihar", "East Champaran (Motihari)"): "Purbi Champaran",
    ("Bihar", "West Champaran"): "Pashchim Champaran",
    ("Bihar", "Kaimur (Bhabua)"): "Kaimur (Bhabua)",
    ("Chhattisgarh", "Janjgir-Champa"): "Janjgir-Champa",
    ("Chhattisgarh", "Dantewada (South Bastar)"): "Dantewada",
}

# Extra spellings to try when geocoding (current official / OSM names)
GEOCODE_NAMES = {
    ("Telangana", "Jayashankar Bhoopalpally"): ["Jayashankar Bhupalpally", "Bhupalpally"],
    ("Uttar Pradesh", "Shamali (Prabuddh Nagar)"): ["Shamli"],
    ("Andaman and Nicobar Islands", "Nicobars"): ["Nicobar"],
    ("Andaman and Nicobar Islands", "South Andamans"): ["South Andaman"],
}

STATE_RENAMES = {"Andaman and Nicobar Island (UT)": "Andaman and Nicobar Islands"}


def clean_state(name: str) -> str:
    name = STATE_RENAMES.get(name.strip(), name.strip())
    return re.sub(r"\s*\((UT|NCT)\)$", "", name).strip()


def norm(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", name.lower())


def aliases(name: str) -> list:
    """'Ballari (Bellary)' -> ['Ballari (Bellary)', 'Ballari', 'Bellary']."""
    out = [name]
    m = re.match(r"^(.*?)\s*\((.*?)\)\s*(.*)$", name)
    if m:
        head, inner, tail = (g.strip() for g in m.groups())
        out += [f"{head} {tail}".strip(), f"{inner} {tail}".strip()]
    return out


def _get_json(url: str):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept-Language": "en"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def geocode_open_meteo(name: str, state: str):
    """Only accepts a district headquarters or a place whose admin-2 area is the district."""
    q = urllib.parse.urlencode({"name": name, "count": 20, "countryCode": "IN", "language": "en"})
    for r in _get_json(f"https://geocoding-api.open-meteo.com/v1/search?{q}").get("results") or []:
        if norm(r.get("admin1", "")) != norm(state):
            continue
        if norm(r.get("admin2", "")) == norm(name) or (
            norm(r.get("name", "")) == norm(name) and r.get("feature_code") in ("PPLA", "PPLA2", "PPLC")
        ):
            return round(r["latitude"], 4), round(r["longitude"], 4)
    return None


_last_nominatim = [0.0]


def geocode_nominatim(name: str, state: str):
    """OpenStreetMap Nominatim, respecting its 1 request/second usage policy."""
    for query in (f"{name} district, {state}, India", f"{name}, {state}, India"):
        wait = 1.1 - (time.time() - _last_nominatim[0])
        if wait > 0:
            time.sleep(wait)
        q = urllib.parse.urlencode({"q": query, "format": "jsonv2", "limit": 3, "addressdetails": 1, "countrycodes": "in"})
        results = _get_json(f"https://nominatim.openstreetmap.org/search?{q}")
        _last_nominatim[0] = time.time()
        for r in results:
            addr = r.get("address", {})
            # 'Daman and Diu' now sits inside 'Dadra and Nagar Haveli and Daman and Diu'
            if norm(state) in norm(addr.get("state", "")) or norm(addr.get("state_district", "")) == norm(state):
                return round(float(r["lat"]), 4), round(float(r["lon"]), 4)
    return None


def locate(state: str, district: dict, cache: dict):
    """Returns (lat, lon, source) or (None, None, None)."""
    table = DISTRICT_COORDINATES_BY_STATE.get(state, {})
    names = [district["name"]] + [a for a in aliases(district["label"]) if a != district["name"]]
    names += [n for n in GEOCODE_NAMES.get((state, district["label"]), []) if n not in names]
    for n in names:
        if n.title() in table:
            lat, lon = table[n.title()]
            return lat, lon, "verified_table"
    key = f"{state}|{district['name']}"
    if key in cache:
        return tuple(cache[key])
    result = (None, None, None)
    for source, fn in (("open_meteo", geocode_open_meteo), ("nominatim", geocode_nominatim)):
        for n in names:
            try:
                coords = fn(n, state)
            except Exception as exc:
                print(f"  ! {source} failed for {n}, {state}: {exc}")
                coords = None
            if coords:
                result = (coords[0], coords[1], source)
                break
        if result[0] is not None:
            break
    cache[key] = list(result)
    return result


def main(src_path: str, cache_path: str = "") -> None:
    public = json.loads(Path(src_path).read_text(encoding="utf-8"))["states"]

    yield_df = pd.read_csv(REPO_ROOT / "data" / "bronze" / "crop_prediction.csv")
    yield_df = yield_df.assign(
        State_Name=yield_df["State_Name"].str.strip(),
        District_Name=yield_df["District_Name"].str.strip().str.title(),
    )
    history = {
        s: sorted(g["District_Name"].unique()) for s, g in yield_df.groupby("State_Name")
    }

    states = {}
    for entry in public:
        state = clean_state(entry["state"])
        hist = history.get(state, [])
        hist_by_norm = {norm(d): d for d in hist}
        used = set()
        districts = []
        for label in entry["districts"]:
            label = html.unescape(label).strip()
            target = DISTRICT_ALIASES.get((state, label))
            match = None
            if target and norm(target) in hist_by_norm:
                match = hist_by_norm[norm(target)]
            else:
                for a in aliases(label):
                    if norm(a) in hist_by_norm:
                        match = hist_by_norm[norm(a)]
                        break
            if match:
                used.add(match)
                districts.append({"name": match, "label": label, "has_yield_history": True})
            else:
                # Prefer a spelling that has verified coordinates, else the former/common name
                known = [a for a in aliases(label) if a in DISTRICT_COORDINATES]
                name = known[0] if known else aliases(label)[-1]
                districts.append({"name": name, "label": label, "has_yield_history": False})
        # Yield-history districts the public list does not contain (renamed/split since)
        for d in hist:
            if d not in used:
                districts.append({"name": d, "label": d, "has_yield_history": True})
                print(f"  added from yield data: {state} / {d}")
        states[state] = districts

    for state, hist in history.items():
        if state not in states:
            states[state] = [{"name": d, "label": d, "has_yield_history": True} for d in hist]
            print(f"  added state from yield data: {state}")

    cache = {}
    if cache_path and Path(cache_path).exists():
        cache = json.loads(Path(cache_path).read_text(encoding="utf-8"))
    for i, (state, districts) in enumerate(sorted(states.items())):
        for d in districts:
            d["lat"], d["lon"], d["coord_source"] = locate(state, d, cache)
        if cache_path:
            Path(cache_path).write_text(json.dumps(cache), encoding="utf-8")
        missing = [d["label"] for d in districts if d["lat"] is None]
        print(f"  [{i + 1}/{len(states)}] {state}: {len(districts) - len(missing)}/{len(districts)} located"
              + (f"; missing {missing}" if missing else ""))

    def centre(districts):
        pts = [(d["lat"], d["lon"]) for d in districts if d["lat"] is not None]
        if not pts:
            return None, None
        return round(sum(p[0] for p in pts) / len(pts), 4), round(sum(p[1] for p in pts) / len(pts), 4)

    result = {
        "source": SOURCE_URL,
        "coordinates": "verified table, Open-Meteo geocoding, OpenStreetMap Nominatim (ODbL)",
        "states": [
            {
                "state": s,
                "lat": centre(states[s])[0],
                "lon": centre(states[s])[1],
                "districts": sorted(states[s], key=lambda d: d["label"].lower()),
            }
            for s in sorted(states)
        ],
    }
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(result, indent=1, ensure_ascii=False), encoding="utf-8")
    n_d = sum(len(s["districts"]) for s in result["states"])
    n_h = sum(d["has_yield_history"] for s in result["states"] for d in s["districts"])
    n_c = sum(d["lat"] is not None for s in result["states"] for d in s["districts"])
    print(f"Wrote {OUT_PATH}: {len(result['states'])} states, {n_d} districts, "
          f"{n_h} with yield history, {n_c} with coordinates")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "")
