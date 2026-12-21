"""MarketCheck API source: active used-car inventory + optional price prediction."""
from .http import ApiError, get_json

BASE = "https://api.marketcheck.com/v2"
SANDBOX_BASE = "https://api.sandbox.marketcheck.com/v2"
ROWS = 50


class BudgetStop(Exception):
    """Raised instead of making a call that would exceed a spending guard."""


class Client:
    def __init__(self, api_key: str, log=print, sandbox: bool = False,
                 max_calls_this_run: int = 20, used_this_month: int = 0, monthly_budget: int = 400,
                 on_call=None):
        self.key = api_key
        self.base = SANDBOX_BASE if sandbox else BASE
        self.sandbox = sandbox
        self.calls = 0
        self.max_calls = max_calls_this_run
        self.used_before = used_this_month
        self.budget = monthly_budget
        self.on_call = on_call                     # persists each call immediately (survives crashes)
        self.quota_remaining: int | None = None   # from MarketCheck's Quota-Remaining header
        self.quota_limit: int | None = None
        self.log = log
        self.price_endpoint_ok = True
        self.warnings: list[str] = []

    def probe(self, cfg: dict) -> dict:
        """1 call: show how MarketCheck labels models/trims/bodies/transmissions in the region."""
        s = cfg["search"]
        return self._get("/search/car/active", {
            "make": "Mazda", "year_range": f"{s['year_min']}-2035", "car_type": "used",
            "state": ",".join(s["states"]), "rows": 1, "facets": "model|0|50,trim|0|50,body_type|0|50,transmission|0|50,state|0|20"})

    def can_call(self, reserve: int = 0) -> bool:
        if self.calls + reserve >= self.max_calls:
            return False
        if not self.sandbox:
            if self.used_before + self.calls + reserve >= self.budget:
                return False
            # MarketCheck's own counter: keep a safety margin of 50 below their limit
            if self.quota_remaining is not None and self.quota_remaining - reserve <= 50:
                return False
        return True

    def _get(self, path: str, params: dict):
        if not self.can_call():
            raise BudgetStop(f"call guard hit: {self.calls} this run, ~{self.used_before + self.calls} this month, "
                             f"MarketCheck says {self.quota_remaining} left")
        self.calls += 1
        if self.on_call:
            self.on_call()
        headers: dict = {}
        data = get_json(f"{self.base}{path}", {"api_key": self.key, **params}, headers_out=headers)
        try:
            before = self.quota_remaining
            self.quota_remaining = int(headers["quota-remaining"])
            self.log(f"    quota: {path.split('/')[2] if path.count('/') > 1 else path} -> "
                     f"{self.quota_remaining} left" + (f" (-{before - self.quota_remaining})" if before else ""))
            self.quota_limit = int(headers.get("quota-limit") or 0) or None
        except (KeyError, ValueError):
            pass
        return data

    def search(self, cfg: dict) -> list[dict]:
        s, comps = cfg["search"], cfg["comps"]
        base = {
            "make": "Mazda",
            "year_range": f"{s['year_min']}-2035",
            "miles_range": f"0-{comps['miles_max']}",
            "car_type": "used",
            "state": ",".join(s["states"]),
            "rows": ROWS,
            "sort_by": "price",
            "sort_order": "asc",
        }
        if s["radius_miles"] <= s.get("plan_radius_limit", 100):
            base.update(zip=s["home_zip"], radius=s["radius_miles"])
        listings = self._paged({**base, "model": "MX-5 Miata RF"}, comps["max_pages"])
        if not listings:
            self.warnings.append("Search for model 'MX-5 Miata RF' returned nothing - check logs")
        return listings

    def _paged(self, params: dict, max_pages: int) -> list[dict]:
        out: list[dict] = []
        try:
            first = self._get("/search/car/active", {**params, "start": 0})
        except ApiError as e:
            if e.status in (400, 403, 422) and "radius" in e.body.lower():
                self.log(f"  radius {params['radius']} rejected: {e.body[:250]}")
                self.log("  retrying with state filter only (distance computed locally)")
                params = {k: v for k, v in params.items() if k not in ("radius", "zip")}
                first = self._get("/search/car/active", {**params, "start": 0})
            else:
                raise
        total = first.get("num_found", 0)
        self.log(f"  model={params.get('model')!r}: num_found={total}")
        out.extend(first.get("listings", []))
        page = 1
        while len(out) < total and page < max_pages and self.can_call(reserve=1):
            data = self._get("/search/car/active", {**params, "start": page * ROWS})
            batch = data.get("listings", [])
            if not batch:
                break
            out.extend(batch)
            page += 1
        if total > len(out):
            w = f"Only {len(out)} of {total} listings fetched (page cap) - results may be incomplete; raise comps.max_pages"
            self.warnings.append(w)
            self.log("  WARNING: " + w)
        return out

    def listing_details(self, listing_id: str) -> dict:
        """1 call: full listing incl. options/features/packages and seller comments."""
        return self._get(f"/listing/car/{listing_id}", {})

    def predict_price(self, vin: str, miles: int, dealer_type: str | None, zip_code: str) -> float | None:
        if not self.price_endpoint_ok:
            return None
        try:
            data = self._get("/predict/car/us/marketcheck_price", {
                "vin": vin, "miles": miles, "zip": zip_code,
                "dealer_type": dealer_type if dealer_type in ("franchise", "independent") else "independent",
            })
        except ApiError as e:
            if e.status in (401, 403):
                self.log("  MarketCheck Price not on this plan; using local comps model only")
                self.price_endpoint_ok = False
            else:
                self.log(f"  price prediction failed for {vin}: {e}")
            return None
        p = data.get("marketcheck_price")
        return float(p) if p else None


def extract_details(d: dict) -> dict:
    """Pull options/features/packages out of a listing-details response, wherever they live."""
    pools = [d, d.get("extra") or {}, d.get("build") or {}]
    def grab(*keys):
        out = []
        for p in pools:
            for k in keys:
                v = p.get(k)
                if isinstance(v, str) and v.strip():
                    v = [x.strip() for x in v.replace("|", ",").split(",")]
                if isinstance(v, list):
                    out += [str(x.get("name") if isinstance(x, dict) else x).strip() for x in v if x]
        seen, uniq = set(), []
        for x in out:
            if x and x.lower() not in seen:
                seen.add(x.lower()); uniq.append(x)
        return uniq
    comments = ""
    for p in pools:
        comments = comments or (p.get("seller_comments") or p.get("description") or "")
    return {
        "packages": grab("options_packages", "packages", "option_packages"),
        "options": grab("options", "installed_options", "high_value_features"),
        "features": grab("features", "installed_features"),
        "comments": str(comments)[:1200],
        "keys": sorted(set(d.keys()) | {"extra." + k for k in (d.get("extra") or {}).keys()}),
    }


def normalize(raw: dict) -> dict:
    b = raw.get("build") or {}
    d = raw.get("dealer") or {}
    media = raw.get("media") or {}
    photos = media.get("photo_links_cached") or media.get("photo_links") or []

    def fnum(x):
        try:
            return float(x)
        except (TypeError, ValueError):
            return None

    return {
        "id": raw.get("id") or "",
        "vin": (raw.get("vin") or "").upper(),
        "interior_color": raw.get("interior_color") or raw.get("base_int_color") or "",
        "heading": raw.get("heading") or "",
        "price": fnum(raw.get("price")),
        "miles": fnum(raw.get("miles")),
        "year": int(b["year"]) if b.get("year") else None,
        "model": b.get("model") or "",
        "trim": b.get("trim") or "",
        "version": b.get("version") or "",
        "transmission": b.get("transmission") or "",
        "body_type": b.get("body_type") or "",
        "color": raw.get("exterior_color") or raw.get("base_ext_color") or "",
        "base_color": raw.get("base_ext_color") or "",
        "dealer_name": d.get("name") or "",
        "dealer_type": d.get("dealer_type"),
        "seller_type": raw.get("seller_type"),
        "city": d.get("city") or "",
        "state": d.get("state") or "",
        "zip": d.get("zip") or "",
        "lat": fnum(d.get("latitude")),
        "lon": fnum(d.get("longitude")),
        "dist": fnum(raw.get("dist")),
        "url": raw.get("vdp_url") or "",
        "photo": photos[0] if photos else "",
        # MarketCheck reports false when the dealer page just doesn't mention it, so false = unknown
        "carfax_clean_title": True if raw.get("carfax_clean_title") is True else None,
        "carfax_1_owner": True if raw.get("carfax_1_owner") is True else None,
        "dom": raw.get("dom"),
        "source": raw.get("source") or "",
    }
