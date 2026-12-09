"""POISONED SERP PROTECTION IS SENT EXPLICITLY ON RANK READS.

DataForSEO turns resolve_poisoned_results on by default 2026-12-21. Rank
checks send it True (the Runza brand Not Found is a poisoned page); the
acronym check and the business-description read send False to keep their
old price and their tight timeouts.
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


p = app._live_serp_payload("runza menu lincoln ne", "Lincoln,Nebraska,United States", 50)[0]
check("rankPayloadOn", p.get("resolve_poisoned_results"), True)
app.CFG["serp_resolve_poisoned"] = False
p = app._live_serp_payload("x", "United States", 50)[0]
check("rankPayloadFollowsCfg", p.get("resolve_poisoned_results"), False)
app.CFG["serp_resolve_poisoned"] = True

sent = []
real = app.dfs_post
app.dfs_post = lambda path, payload=None, **k: (sent.append((path, payload)) or
                                                {"tasks": [{"status_code": 20000, "result": [{"items": []}]}]})
try:
    app.serp_top_domains("lacp", "United States")
except Exception:
    pass
app.dfs_post = real
check("acronymOptsOut", sent and sent[0][1][0].get("resolve_poisoned_results"), False)

src = open(os.path.join(os.path.dirname(HERE), "rep_scan.py")).read()
check("repScanOn", src.count('"resolve_poisoned_results": True'), 3)

if FAIL:
    print("FAILED:", FAIL)
    sys.exit(1)
print("all ok")
