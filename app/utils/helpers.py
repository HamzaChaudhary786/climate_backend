from typing import Optional, List, Dict

# Official 37 districts available in PACIS dataset & model
PUNJAB_DISTRICTS: List[str] = [
    "Attock", "Bahawalnagar", "Bahawalpur", "Bhakkar", "Chakwal", "Chiniot",
    "D.G.Khan", "Faisalabad", "Gujranwala", "Gujrat", "Hafizabad", "Islamabad",
    "Jhang", "Jhelum", "Kasur", "Khanewal", "Khushab", "Lahore", "Layyah",
    "Lodhran", "Mandi Baha-ud-Din", "Mianwali", "Multan", "Muzaffargarh",
    "Nankana Sahib", "Narowal", "Okara", "Pakpattan", "Rahim Yar Khan",
    "Rajanpur", "Rawalpindi", "Sahiwal", "Sargodha", "Sheikhupura",
    "Sialkot", "T.T.Singh", "Vehari"
]

# District to Administrative Division Mapping
DISTRICT_DIVISIONS: Dict[str, str] = {
    "Attock": "Rawalpindi",
    "Rawalpindi": "Rawalpindi",
    "Islamabad": "Rawalpindi",
    "Jhelum": "Rawalpindi",
    "Chakwal": "Rawalpindi",
    "Gujranwala": "Gujranwala",
    "Gujrat": "Gujranwala",
    "Hafizabad": "Gujranwala",
    "Mandi Baha-ud-Din": "Gujranwala",
    "Narowal": "Gujranwala",
    "Sialkot": "Gujranwala",
    "Lahore": "Lahore",
    "Kasur": "Lahore",
    "Nankana Sahib": "Lahore",
    "Sheikhupura": "Lahore",
    "Faisalabad": "Faisalabad",
    "Chiniot": "Faisalabad",
    "Jhang": "Faisalabad",
    "T.T.Singh": "Faisalabad",
    "Sargodha": "Sargodha",
    "Bhakkar": "Sargodha",
    "Khushab": "Sargodha",
    "Mianwali": "Sargodha",
    "Multan": "Multan",
    "Khanewal": "Multan",
    "Lodhran": "Multan",
    "Vehari": "Multan",
    "Sahiwal": "Sahiwal",
    "Okara": "Sahiwal",
    "Pakpattan": "Sahiwal",
    "D.G.Khan": "D.G.Khan",
    "Layyah": "D.G.Khan",
    "Muzaffargarh": "D.G.Khan",
    "Rajanpur": "D.G.Khan",
    "Bahawalpur": "Bahawalpur",
    "Bahawalnagar": "Bahawalpur",
    "Rahim Yar Khan": "Bahawalpur"
}

# Aliases for robust user input matching
DISTRICT_ALIASES: Dict[str, str] = {
    "d.g. khan": "D.G.Khan",
    "dg khan": "D.G.Khan",
    "dgkhan": "D.G.Khan",
    "d g khan": "D.G.Khan",
    "dera ghazi khan": "D.G.Khan",
    "t.t. singh": "T.T.Singh",
    "tt singh": "T.T.Singh",
    "ttsingh": "T.T.Singh",
    "toba tek singh": "T.T.Singh",
    "mandi bahauddin": "Mandi Baha-ud-Din",
    "mandi baha ud din": "Mandi Baha-ud-Din",
    "m.b.din": "Mandi Baha-ud-Din",
    "rahimyar khan": "Rahim Yar Khan",
    "ryk": "Rahim Yar Khan",
    "nankana": "Nankana Sahib"
}

def normalize_district_name(name: str) -> Optional[str]:
    """
    Normalizes and validates a district name against the official list.
    Handles case variations, punctuation, and common aliases.
    """
    if not name:
        return None
    cleaned = name.strip()
    # Direct case-insensitive match
    for dist in PUNJAB_DISTRICTS:
        if dist.lower() == cleaned.lower():
            return dist
    # Alias lookup
    alias_match = DISTRICT_ALIASES.get(cleaned.lower())
    if alias_match:
        return alias_match
    return None
