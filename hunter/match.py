"""Decide whether a listing is the car we want (RF + Grand Touring + manual + limits)."""
import math
import re

BAD_TITLE = re.compile(r"\b(salvage|rebuilt|reconstructed|flood|lemon|frame damage|hail)\b", re.I)


def _text(l: dict) -> str:
    return " ".join([l["heading"], l["model"], l["trim"], l["version"], l["body_type"]]).lower()


def is_rf(l: dict) -> bool:
    t = _text(l)
    return bool(re.search(r"\brf\b", t)) or "retractable" in t or "targa" in t


def is_gt(l: dict, keywords: list[str]) -> bool:
    t = _text(l)
    return any(k.lower() in t for k in keywords) or bool(re.search(r"\bgt\b", (l["trim"] or "").lower()))


def manual_status(l: dict, decode: dict | None = None) -> bool | None:
    """True = manual, False = automatic, None = unknown."""
    trans = (l["transmission"] or "").lower()
    if decode:
        trans += " " + (decode.get("TransmissionStyle") or "").lower()
    head = (l["heading"] + " " + l["version"]).lower()
    if "manual" in trans or re.search(r"\b(6mt|6-speed manual|manual|mt)\b", head):
        return True
    if "auto" in trans or re.search(r"\b(automatic|6at|auto)\b", head):
        return False
    return None


def distance(l: dict, home_lat: float, home_lon: float) -> float | None:
    if l.get("dist") is not None:
        return l["dist"]
    if l.get("lat") is None or l.get("lon") is None:
        return None
    r = 3958.8
    p1, p2 = math.radians(home_lat), math.radians(l["lat"])
    dp, dl = p2 - p1, math.radians(l["lon"] - home_lon)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def check(l: dict, cfg: dict, decode: dict | None = None) -> tuple[bool, list[str]]:
    """Returns (matches, flags). Flags note anything unverified."""
    s = cfg["search"]
    flags = []
    if not l["vin"] or l["price"] is None or l["miles"] is None or l["year"] is None:
        return False, ["missing data"]
    if l["price"] > s["price_max"] or l["miles"] > s["miles_max"] or l["year"] < s["year_min"]:
        return False, []
    if s["states"] and l["state"] and l["state"].upper() not in s["states"]:
        return False, []
    if s["require_rf"] and not is_rf(l):
        return False, []
    if s["trim_keywords"] and not is_gt(l, s["trim_keywords"]):
        return False, []
    if s["require_manual"]:
        m = manual_status(l, decode)
        if m is False:
            return False, []
        if m is None:
            flags.append("Transmission not stated - confirm manual")
    if BAD_TITLE.search(l["heading"]):
        flags.append("Branded title wording in listing")
    return True, flags
