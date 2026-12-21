"""Free NHTSA APIs: VIN decode (vPIC) and model-year recall list."""
from functools import lru_cache

from .http import get_json


def decode_vin(vin: str) -> dict:
    data = get_json(f"https://vpic.nhtsa.dot.gov/api/vehicles/DecodeVinValues/{vin}", {"format": "json"}, timeout=30)
    r = (data.get("Results") or [{}])[0]
    keep = ("Make", "Model", "ModelYear", "Trim", "Series", "BodyClass", "TransmissionStyle",
            "TransmissionSpeeds", "DisplacementL", "ErrorCode")
    return {k: r.get(k) or "" for k in keep}


@lru_cache(maxsize=None)
def recalls_for_year(year: int) -> list[dict]:
    try:
        data = get_json("https://api.nhtsa.gov/recalls/recallsByVehicle",
                        {"make": "MAZDA", "model": "MX-5", "modelYear": year}, timeout=30)
    except Exception:
        return []
    return [{"id": r.get("NHTSACampaignNumber"), "component": r.get("Component"),
             "summary": (r.get("Summary") or "")[:300]} for r in data.get("results", [])]


def recall_lookup_url(vin: str) -> str:
    return f"https://www.nhtsa.gov/recalls?vin={vin}"
