"""A town Google has no location for borrows the NEAREST town it carries, then
the county, and the state only after both.

Cecilia KY (~500 people) went straight to Kentucky statewide and "online banks"
read ~1,600/mo. Brendan flagged it (2026-12-21, Kiri).
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("DFS_LOGIN", "x")
os.environ.setdefault("DFS_PASSWORD", "x")
import app

ok = fail = 0
def check(name, got, want):
    global ok, fail
    if got == want:
        ok += 1
    else:
        fail += 1
        print(f"FAIL {name}: got {got!r} want {want!r}")

LOCS = [("Elizabethtown,Kentucky,United States", "City"),
        ("Louisville,Kentucky,United States", "City"),
        ("Hardin County,Kentucky,United States", "County"),
        ("Kentucky,United States", "State")]
app._LOCATIONS_CACHE["items"] = LOCS

order = app.nearer_fallback_locations("Cecilia, KY", "KY")
check("nearestFirst", order[:1], ["Elizabethtown,Kentucky,United States"])
check("louisvilleTooFar", "Louisville,Kentucky,United States" in order, False)
check("countyAfterTown", order[-1:], ["Hardin County,Kentucky,United States"])
check("noStateInList", any(o.startswith("Kentucky,") for o in order), False)

asked = []
def fake_post(path, payload, **kw):
    loc = (payload or [{}])[0].get("location_name", "")
    asked.append(loc)
    if loc.startswith("Elizabethtown,"):
        return {"tasks": [{"result": [{"keyword": "online banks",
                                       "search_volume": 20, "location_code": 1}]}]}
    if loc.startswith("Kentucky,"):
        return {"tasks": [{"result": [{"keyword": "online banks",
                                       "search_volume": 1600, "location_code": 2}]}]}
    raise RuntimeError("40501 location_name not found")

app.dfs_post = fake_post
with app.app.test_request_context("/"):
    totals, per_city, note = app.fetch_local_volume(["online banks"], ["Cecilia, KY"], "KY")

check("total.isTheTownNextDoor", totals.get("online banks"), 20)
check("stateNeverAsked", any(a.startswith("Kentucky,") for a in asked), False)
locs = per_city.get("__city_locs__") or {}
check("answeredBy", list(locs.values()), ["Elizabethtown,Kentucky,United States"])
check("stillFlaggedAsBorrowed", "cecilia" in (per_city.get("__fallback_cities__") or []), True)

# Nothing nearby answers: the county, then the state.
asked.clear()
def county_post(path, payload, **kw):
    loc = (payload or [{}])[0].get("location_name", "")
    asked.append(loc)
    if loc.startswith("Hardin County,"):
        return {"tasks": [{"result": [{"keyword": "online banks",
                                       "search_volume": 90, "location_code": 3}]}]}
    raise RuntimeError("40501 location_name not found")
app.dfs_post = county_post
with app.app.test_request_context("/"):
    totals, per_city, note = app.fetch_local_volume(["online banks"], ["Cecilia, KY"], "KY")
check("county.total", totals.get("online banks"), 90)
check("county.beforeState", any(a.startswith("Kentucky,") for a in asked), False)

print(f"ok={ok} failed={fail}")
sys.exit(1 if fail else 0)
