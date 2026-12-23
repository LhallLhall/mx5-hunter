# MX-5 RF Hunter

Daily sweep for a **2019+ Mazda MX-5 Miata RF Grand Touring, manual, ≤ $26k, < 75k mi** within KY and its
bordering states, ranked S–F.

## Setup (once)
1. Get a free API key at https://www.marketcheck.com (free plan: 500 calls/month). Searches use ~1–6 calls/run; the first runs also spend up to 15 on price lookups for new cars (cached 7 days, paused near the monthly budget).
2. `copy .env.example .env` and paste the key after `MARKETCHECK_API_KEY=`.
3. First check labels (1 call): `python run_hunt.py --probe`, then test: `python run_hunt.py --open`
4. Schedule daily 8 AM: `powershell -ExecutionPolicy Bypass -File install_task.ps1` (add `-Time 7:30AM` to change)

Try it without a key: `python run_hunt.py --demo --open` (fake listings).

## What each run does
1. Pulls every used MX-5 RF listing in the region (aggregates dealer sites, Cars.com, Autotrader, CarGurus etc. via MarketCheck).
2. Learns local fair market value from all of them (year, miles, trim, transmission), blended with MarketCheck Price when your plan has it.
3. Keeps only RF + Grand Touring + manual (+ your price/mile/year limits); decodes each VIN with NHTSA.
4. Scores 0–100 → tier: value 35 · history 20 · year 15 (2021+ preferred) · miles 15 · distance 10 · color 5 (red/gray 5, black/white/silver 2).
   Branded/unclean title → forced F. Transmission not stated → capped at B until you confirm.
5. Tracks history in `data/hunter.db`: NEW, PRICE DROP, and SOLD/REMOVED badges.
6. Writes `output/dashboard.html`, sends a desktop notification for new/dropped cars at tier B or better, and (if email
   is set up) emails a summary after every real run, including days with no changes.

Tune everything in `config.toml`. Log: `logs/hunt.log`.

## Limits
- Accident history: listings only report dealer-stated Carfax "clean title" / "1 owner". Before buying, pull a
  full Carfax/AutoCheck (or a VinAudit report) on your shortlist - the dashboard flags cars whose status is unknown.
- Private-party sellers (Facebook Marketplace, Craigslist) are mostly not covered.
- Distances are straight-line miles.
