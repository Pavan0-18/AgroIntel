"""District to Geographical Coordinates Mapping for Indian Agricultural Regions."""

from typing import Dict, Tuple, Optional

# Verified coordinates (Latitude, Longitude) for major agricultural districts
DISTRICT_COORDINATES: Dict[str, Tuple[float, float]] = {
    # Andhra Pradesh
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
    
    # Karnataka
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

    # Maharashtra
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
    
    # Tamil Nadu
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
}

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
