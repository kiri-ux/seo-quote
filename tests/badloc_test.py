"""A LOCATION DATAFORSEO REFUSED IS NOT ASKED AGAIN.

2026-12-21: a Cecilia, KY quote sent every keyword through "Cecilia,Kentucky"
and then "stephensburg,Kentucky", one 40501 Invalid Field: 'location_name'
each, and DataForSEO emailed Kiri about the pile of errors.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ.setdefault("DFS_LOGIN", "x")
os.environ.setdefault("DFS_PASSWORD", "x")
import app

FAIL = []


def check(label, got, want):
    ok = got == want
    print(("  ok   " if ok else "  FAIL ") + label)
    if not ok:
        print("         got  %r\n         want %r" % (got, want))
        FAIL.append(label)


BAD = {"tasks": [{"status_code": 40501,
                  "status_message": "Invalid Field: 'location_name'."}]}
DONE = {"tasks": [{"status_code": 20000, "result": [{"items": [
    {"type": "organic", "rank_group": 1, "domain": "example.com",
     "url": "https://example.com/"}]}]}]}

asked = []


def fake_get(payload, timeout, deadline=None):
    loc = payload[0]["location_name"]
    asked.append(loc)
    return DONE if loc.startswith("Kentucky") else BAD


real = app._serp_get
app._serp_get = fake_get
app._SERP_BAD_LOC.clear()
try:
    for kw in ("bank cecilia ky", "checking account cecilia ky"):
        app._serp_one(kw, "example.com", ["Cecilia, KY"], "KY", "", 10,
                      deadline=app.time.time() + 25)
finally:
    app._serp_get = real

first = asked[:asked.index("Kentucky,United States") + 1]
second = asked[len(first):]
check("first keyword walks the ladder", first[-1], "Kentucky,United States")
check("first keyword hit at least one refusal", len(first) > 1, True)
check("second keyword goes straight to what worked",
      second, ["Kentucky,United States"])
check("the country is never marked bad",
      app.country_name() in app._SERP_BAD_LOC, False)

if FAIL:
    print("\n%d FAILED" % len(FAIL))
    sys.exit(1)
print("\nall ok")
