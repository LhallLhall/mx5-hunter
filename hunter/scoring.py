"""S-F tier scoring. Each component returns a 0..1 fraction multiplied by its weight."""
import re

from . import match


def _lin(x, x0, x1):
    """0 at x0, 1 at x1, clamped (works for either direction)."""
    if x1 == x0:
        return 1.0
    return max(0.0, min(1.0, (x - x0) / (x1 - x0)))


def score(l: dict, fair: float | None, dist: float | None, cfg: dict, flags: list[str]) -> dict:
    w, s, dcfg, tiers = cfg["weights"], cfg["search"], cfg["distance"], cfg["tiers"]
    parts, notes = {}, []

    # Value: -10% over market -> 0, 15% under market -> full
    if fair:
        deal = (fair - l["price"]) / fair
        parts["value"] = _lin(deal, -0.10, 0.15)
    else:
        deal = None
        parts["value"] = 0.5
        notes.append("No fair-price estimate")

    # Year: preferred years (CarPlay) score high, newest best
    y, pref = l["year"], s["preferred_year_min"]
    if y >= pref:
        parts["year"] = min(1.0, 0.85 + 0.05 * (y - pref))
    else:
        parts["year"] = max(0.2, 0.5 - 0.15 * (pref - 1 - y))
        notes.append(f"Pre-{pref} (check CarPlay)")

    parts["miles"] = _lin(l["miles"], s["miles_max"], 10000)

    # History from dealer-reported Carfax flags (None = not stated)
    clean, one = l.get("carfax_clean_title"), l.get("carfax_1_owner")
    parts["history"] = (0.6 if clean is True else 0.25 if clean is None else 0.0) + \
                       (0.4 if one is True else 0.2 if one is None else 0.25)
    if clean is None:
        notes.append("Title/accident status unknown - pull history")

    parts["distance"] = _lin(dist, dcfg["zero_score_at"], dcfg["full_score_within"]) if dist is not None else 0.4

    if w.get("color"):
        c = cfg.get("colors", {})
        text = f"{l.get('color', '')} {l.get('base_color', '')}".lower()
        has = lambda words: any(re.search(rf"\b{re.escape(x)}\b", text) for x in words)
        parts["color"] = 1.0 if has(c.get("liked", [])) else \
            c.get("neutral_fraction", 0.4) if has(c.get("neutral", [])) else 0.0

    total = sum(parts[k] * w[k] for k in parts)
    cap = None
    if match.BAD_TITLE.search(l["heading"]):
        cap = "F"  # dashboard already shows the title warning
    elif any("Transmission" in f for f in flags):
        cap = "B"

    tier = next((t for t in ("S", "A", "B", "C", "D") if total >= tiers[t]), "F")
    order = "SABCDF"
    if cap and order.index(tier) < order.index(cap):
        tier = cap
    return {"score": round(total, 1), "tier": tier, "deal_pct": deal,
            "parts": {k: round(v * w[k], 1) for k, v in parts.items()}, "notes": notes}
