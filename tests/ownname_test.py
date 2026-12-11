"""RUNZA WAS QUOTED ITS OWN NAME.

Runza Restaurant (runza.com), Lincoln NE: "runza menu" came into the grid from
their own site's keyword pool, because is_brand_term wants every brand word and
"restaurant" was absent. Its rank read was the least reliable one in the quote
(a poisoned SERP showed it Not Found while real Google had them #1). The build
now drops a service carrying the client's lead name word -- unless someone
typed it. (2026-12-11, Kiri)
"""
import importlib.util
import os
import sys

os.environ.setdefault("DFS_LOGIN", "x")
os.environ.setdefault("DFS_PASSWORD", "x")
HERE = os.path.dirname(os.path.abspath(__file__))
SRCDIR = os.path.dirname(HERE)
sys.path.insert(0, SRCDIR)
spec = importlib.util.spec_from_file_location("app", os.path.join(SRCDIR, "app.py"))
app = importlib.util.module_from_spec(spec)
sys.modules["app"] = app
spec.loader.exec_module(app)

FAIL = []


def check(label, got, want):
    ok = got == want
    print(("  ok   " if ok else "  FAIL ") + label)
    if not ok:
        print("         got  %r\n         want %r" % (got, want))
        FAIL.append(label)


typed = ["burgers", "crinkle-cut fries", "onion rings", "shakes", "takeout"]
svcs = [{"service": s} for s in ["burgers", "shakes", "runza menu",
                                 "original runza sandwich", "fast food"]]
keep, dropped = app.drop_own_name_services(svcs, "Runza Restaurant",
                                           "runza.com", typed)
check("runza terms the build added are dropped", dropped,
      ["runza menu", "original runza sandwich"])
check("everything else stays", [x["service"] for x in keep],
      ["burgers", "shakes", "fast food"])

keep, dropped = app.drop_own_name_services(
    svcs, "Runza Restaurant", "runza.com", typed + ["runza menu"])
check("a typed name term stays, and vouches for the word", dropped, [])

keep, dropped = app.drop_own_name_services(
    [{"service": "gutter guards"}, {"service": "gutter cleaning"}],
    "Gutter Pros", "gutterpros.com", ["gutter guards"])
check("a trade word in the name is not a name", dropped, [])

keep, dropped = app.drop_own_name_services(svcs, "Runza Restaurant", "", typed)
check("no domain, no drop", dropped, [])

keep, dropped = app.drop_own_name_services(
    [{"service": "runza menu"}], "Runza Restaurant", "runza.com", [])
check("never empties the list", len(keep), 1)

pool = [{"keyword": "runza menu lincoln ne", "volume": 30000},
        {"keyword": "fast food lincoln ne", "volume": 25000},
        {"keyword": "tacos lincoln ne", "volume": 20}]
_, added = app.backfill_services([{"service": "burgers"}], pool, 2,
                                 ["Lincoln"], "Nebraska", "Runza Restaurant",
                                 domain="runza.com", typed=typed)
check("backfill skips the name word too", [a[0] for a in added],
      ["fast food"])

print("\nall ok" if not FAIL else "\nFAILED: %s" % FAIL)
sys.exit(1 if FAIL else 0)
