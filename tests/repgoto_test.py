"""ORM scan reads the real site behind Google's goto links (2026-12-02).

Since 2026-10-30 DataForSEO reports domain "google.com" for goto-wrapped
results, so the reputation scan tagged nothing as owned and routed Yelp/BBB
pages as generic google.com rows."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import rep_scan

fails = 0
def check(name, got, want):
    global fails
    ok = got == want
    fails += 0 if ok else 1
    print(("  ok   " if ok else "  FAIL ") + name + ("" if ok else f": {got!r} != {want!r}"))

g = lambda bc: {"type": "organic", "domain": "google.com",
                "url": "https://www.google.com/goto?url=CAES", "breadcrumb": bc}
check("goto yelp", rep_scan._item_domain(g("https://m.yelp.com › biz › runza")), "m.yelp.com")
check("goto www", rep_scan._item_domain(g("https://www.runza.com › menu")), "runza.com")
check("goto non-site", rep_scan._item_domain(g("230+ comments")), "")
check("plain", rep_scan._item_domain({"domain": "www.bbb.org", "url": "https://www.bbb.org/x"}), "bbb.org")

calls = []
def fake_post(path, payload, timeout=None):
    calls.append(payload)
    return {"tasks": [{"result": [{"items": [
        dict(g("https://www.runza.com"), rank_group=1, title="Runza"),
        dict(g("https://www.yelp.com › biz › runza"), rank_group=2, title="Runza Reviews - Yelp"),
    ]}]}]}
rep_scan._post = fake_post
try:
    res = rep_scan.scan_serp("Runza", domain="runza.com", location="Lincoln,Nebraska,United States")
    org = res.get("organic") or []
    check("owned tagged", [r["owned"] for r in org[:2]], [True, False])
    check("yelp domain", org[1]["domain"] if len(org) > 1 else None, "yelp.com")
    check("yelp tactic", org[1]["tactic"] if len(org) > 1 else None,
          rep_scan.route_tactic("yelp.com", False, title="Runza Reviews - Yelp"))
except Exception as e:
    fails += 1
    print("  FAIL scan_serp raised", repr(e))
print(f"\n{'all passed' if not fails else str(fails)+' failed'}")
sys.exit(1 if fails else 0)
