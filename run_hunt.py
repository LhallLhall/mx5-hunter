"""Daily MX-5 RF hunt: search -> verify -> value -> score -> track -> dashboard -> alert.

  python run_hunt.py            real run (needs MARKETCHECK_API_KEY in .env)
  python run_hunt.py --demo     fake listings, separate DB, no network calls
  python run_hunt.py --open     open the dashboard when done
"""
import argparse
import json
import os
import sys
import webbrowser
from datetime import date, datetime
from pathlib import Path

from hunter import dashboard, marketcheck, match, nhtsa, notify, scoring
from hunter.settings import ROOT, load_config, load_env
from hunter.store import Store
from hunter.valuation import FairPriceModel

TIER_ORDER = "SABCDF"


def log(msg: str):
    line = f"[{datetime.now():%Y-%m-%d %H:%M}] {msg}"
    print(line)
    (ROOT / "logs").mkdir(exist_ok=True)
    with open(ROOT / "logs" / "hunt.log", "a", encoding="utf-8") as f:
        f.write(line + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--open", action="store_true")
    ap.add_argument("--no-notify", action="store_true")
    ap.add_argument("--offline", action="store_true", help="re-score last saved listings, 0 API calls")
    ap.add_argument("--sandbox", action="store_true", help="use MarketCheck sandbox (fake data, never billed)")
    ap.add_argument("--out", help="dashboard output path (cloud run writes docs/index.html)")
    ap.add_argument("--probe", action="store_true", help="1 API call: print MarketCheck model/trim labels")
    args = ap.parse_args()

    load_env()
    cfg = load_config()
    s = cfg["search"]
    db_name = "demo.db" if args.demo else "sandbox.db" if args.sandbox else "hunter.db"
    store = Store(ROOT / "data" / db_name)

    # 1. Pull listings
    client = None
    last_raw = ROOT / "data" / "last_listings.json"
    if args.demo:
        raw = json.loads((ROOT / "fixtures" / "sample_listings.json").read_text(encoding="utf-8"))
    elif args.offline:
        raw = json.loads(last_raw.read_text(encoding="utf-8"))
    else:
        key_name = "SANDBOX_MARKETCHECK_API_KEY" if args.sandbox else "MARKETCHECK_API_KEY"
        key = os.environ.get(key_name)
        if not key:
            log(f"ERROR: {key_name} missing - add it to .env (local) or repo secrets (cloud).")
            sys.exit(2)
        v = cfg["valuation"]
        client = marketcheck.Client(key, log, sandbox=args.sandbox,
                                    max_calls_this_run=v["max_calls_per_run"],
                                    used_this_month=store.calls_this_month(),
                                    monthly_budget=v["monthly_call_budget"],
                                    on_call=store.record_call)
        if args.probe:
            # quota test: two identical tiny calls, then one 50-row page, logging the quota after each
            client.probe(cfg)
            client.probe(cfg)
            client._get("/search/car/active", {"make": "Mazda", "model": "MX-5 Miata RF", "car_type": "used",
                                               "state": ",".join(s["states"]), "rows": 50, "start": 0})
            data = client.probe(cfg)
            print(f"num_found={data.get('num_found')}")
            for name, items in (data.get("facets") or {}).items():
                print(f"\n{name}:", ", ".join(f"{i.get('item')} ({i.get('count')})" for i in items))
            return
        log(f"Searching MarketCheck ({client_month(store)} calls used this month)...")
        raw = client.search(cfg)
        if not args.sandbox:
            last_raw.write_text(json.dumps(raw), encoding="utf-8")
    listings = [marketcheck.normalize(r) for r in raw]
    listings = list({l["vin"]: l for l in listings if l["vin"]}.values())  # dedupe by VIN
    log(f"{len(listings)} RF/MX-5 listings in region (used for market comps)")

    # 2. Fair-value model from all comps
    model = FairPriceModel(listings, s["trim_keywords"])
    log(f"Valuation model: {model.describe()}")

    # 3. Filter to target cars, verify with NHTSA decode
    rows, alerts = [], []
    price_calls = details_calls = 0
    for l in listings:
        ok, _ = match.check(l, cfg)
        if not ok:
            continue
        decode = store.get_decode(l["vin"])
        if decode is None and not args.demo:
            try:
                decode = nhtsa.decode_vin(l["vin"])
                store.put_decode(l["vin"], decode)
            except Exception as e:
                log(f"  VIN decode failed {l['vin']}: {e}")
        ok, flags = match.check(l, cfg, decode)
        if not ok:
            continue
        if decode and decode.get("Model") and "MX-5" not in decode["Model"].upper():
            flags.append(f"VIN decodes as {decode['Model']}")
        if not l["trim"] and decode and decode.get("Trim"):
            l["trim"] = decode["Trim"]

        # Options / packages: 1 call per car, cached forever (a car's options never change)
        details = store.get_details(l["vin"])
        if details is None and client and l.get("id") and cfg["details"]["enabled"] \
                and details_calls < cfg["details"]["max_calls_per_run"] and client.can_call(reserve=5):
            try:
                details = marketcheck.extract_details(client.listing_details(l["id"]))
                details_calls += 1
                if details_calls == 1:
                    log(f"  details fields: {details['keys']}")
                store.put_details(l["vin"], details)
            except marketcheck.ApiError as e:
                log(f"  details failed for {l['vin']}: {e}")
        l["details"] = details

        # 4. Fair price: local model, blended with MarketCheck Price if available
        local = model.predict(l)
        mc = None
        if cfg["valuation"]["use_marketcheck_price"]:
            cached, mc = store.get_mc_price(l["vin"], max_age_days=7 if client else 3650)
            if client and not cached and price_calls < cfg["valuation"]["max_price_calls_per_run"] \
                    and client.price_endpoint_ok and client.can_call(reserve=5):
                mc = client.predict_price(l["vin"], int(l["miles"]), l["dealer_type"], s["home_zip"])
                price_calls += 1
                if client.price_endpoint_ok:
                    store.put_mc_price(l["vin"], mc)
        fair = (local + mc) / 2 if (local and mc) else (local or mc)

        dist = match.distance(l, s["home_lat"], s["home_lon"])
        sc = scoring.score(l, fair, dist, cfg, flags)
        track = store.upsert(l)
        days = (date.today() - date.fromisoformat(track["first_seen"])).days
        row = {**l, **sc, **track, "fair": fair, "fair_local": local, "fair_mc": mc, "dist": dist,
               "flags": flags, "days": l["dom"] if l["dom"] is not None else days, "gone": False,
               "recall_url": nhtsa.recall_lookup_url(l["vin"])}
        rows.append(row)
        if track["status"] in ("new", "price_drop") and \
                TIER_ORDER.index(sc["tier"]) <= TIER_ORDER.index(cfg["alerts"]["min_tier"]):
            alerts.append(row)

    # 5. Cars that disappeared since last run (likely sold)
    for g in store.mark_gone({r["vin"] for r in rows}):
        g.update({"gone": True, "tier": "F", "score": 0, "parts": {}, "notes": ["No longer listed or no longer matches (sold, repriced, or relisted)"],
                  "flags": [], "status": "gone", "deal_pct": None, "fair": None, "days": None,
                  "first_seen": "", "recall_url": nhtsa.recall_lookup_url(g["vin"])})
        rows.append(g)

    calls = client.calls if client else 0
    store.log_run(0, len([r for r in rows if not r["gone"]]), "demo" if args.demo else "")
    if client:
        log(f"API usage: {calls} calls this run | ~{store.calls_this_month()} this month (local count) | "
            f"MarketCheck reports {client.quota_remaining} of {client.quota_limit} remaining")
    store.commit()

    # 6. Dashboard
    meta = {"warnings": client.warnings if client else [], "run_at": f"{datetime.now():%b %d %Y %I:%M %p}", "model": model.describe(),
            "criteria": f"{s['year_min']}+ · ≤${s['price_max']:,} · ≤{s['miles_max']:,} mi · "
                        f"{', '.join(s['states'])} from {s['home_zip']}"}
    out_path = Path(args.out) if args.out else ROOT / "output" / ("demo_dashboard.html" if args.demo else "dashboard.html")
    out = dashboard.write(out_path, rows, meta, demo=args.demo or args.sandbox)
    active = [r for r in rows if not r["gone"]]
    tiers = {t: sum(1 for r in active if r["tier"] == t) for t in TIER_ORDER}
    log(f"{len(active)} matching cars | tiers {tiers} | {len(alerts)} alerts | {calls} API calls | {out}")

    # 7. Alerts: desktop toast only when there's news; email summary after every real run
    alerts.sort(key=lambda r: -r["score"])
    if not (args.no_notify or args.sandbox or args.demo):
        if alerts and cfg["alerts"]["toast"]:
            top = alerts[0]
            notify.toast(f"MX-5 RF: {len(alerts)} new/price-drop match{'es' if len(alerts) > 1 else ''}",
                         f"Best: [{top['tier']}] {top['year']} ${top['price']:,.0f}, {top['miles']:,.0f} mi, "
                         f"{top['city']} {top['state']}")
        if cfg["alerts"]["email"] or os.environ.get("SMTP_PASSWORD"):
            try:
                body = dashboard.email_html(rows, alerts, os.environ.get("DASHBOARD_URL") or out, meta["warnings"])
                sent = notify.email(dashboard.email_subject(rows, alerts), body)
                log("Email sent" if sent else "Email skipped - SMTP settings missing in .env")
            except Exception as e:
                log(f"Email failed: {e}")
    if args.open:
        webbrowser.open(out.as_uri())


def client_month(store: Store) -> int:
    return store.calls_this_month()


def guarded_main():
    """Under the scheduler there is no console: log every crash and show a toast so failures aren't silent."""
    try:
        main()
    except SystemExit:
        raise
    except Exception:
        import traceback
        log("RUN FAILED:\n" + traceback.format_exc())
        try:
            notify.toast("MX-5 RF Hunter failed", "See logs\\hunt.log in the mx5-hunter folder.")
        except Exception:
            pass
        sys.exit(1)


if __name__ == "__main__":
    guarded_main()
