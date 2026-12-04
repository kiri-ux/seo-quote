"""LIVE RANK CHECKS ASK DATAFORSEO TO RESOLVE GOOGLE'S GOTO LINKS.

Runza, 2026-12-02: "runza lincoln ne" read runza.com #1 at 11 AM and Not Found
at 6 PM. The live SERP left goto links unresolved, so a client result could
come back with no readable site. The task path already asked for them to be
resolved; the live path did not.

A refused field must not walk the location ladder (it is a 40501 too), and a
Not Found with hidden results says what was hidden.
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


def ok(items):
    return {"tasks": [{"status_code": 20000, "result": [{"items": items}]}]}


def run(replies):
    seen = []
    real, real_sleep = app.dfs_post, app.time.sleep
    app.time.sleep = lambda *a, **k: None

    def fake(path, payload, timeout=None, **kw):
        seen.append(dict(payload[0]))
        return replies[min(len(seen) - 1, len(replies) - 1)]
    app.dfs_post = fake
    app.dfs_cache_clear()
    try:
        try:
            out = app._serp_one("runza lincoln ne", "runza.com",
                                ["Lincoln, NE"], "NE", "Runza", 100,
                                deadline=app.time.time() + 25)
        except Exception as e:                            # noqa: BLE001
            out = e
    finally:
        app.dfs_post, app.time.sleep = real, real_sleep
    return out, seen


ORG = [{"type": "organic", "rank_group": i, "domain": f"site{i}.com"}
       for i in range(1, 11)]

# 0. Off by default: asking for it made depth-100 live calls time out.
app._LIVE_GOTO_OK[0] = True
out, seen = run([ok(ORG)])
check("live payload leaves goto resolution off by default",
      "resolve_goto_urls" in seen[0], False)

# 1. When turned on, the field is sent, and a resolved client result ranks.
app.CFG["serp_live_resolve_goto"] = True
out, seen = run([ok([{"type": "organic", "rank_group": 1,
                      "domain": "www.runza.com"}] + ORG)])
check("live payload asks for goto links resolved",
      seen[0].get("resolve_goto_urls"), True)
check("resolved client result ranks #1", out[0], 1)

# 2. One hidden result among readable ones: still Not Found, but reported.
hidden = {"type": "organic", "rank_group": 1, "domain": "google.com",
          "url": "https://www.google.com/goto?url=abc", "breadcrumb": "Runza",
          "title": "Runza Restaurant"}
out, seen = run([ok([hidden] + ORG)])
check("hidden result leaves Not Found", out[0], None)
check("hidden result is reported",
      app._SERP_BLIND.get("runza lincoln ne"),
      [{"rank": 1, "breadcrumb": "Runza", "title": "Runza Restaurant"}])

# 3. A refused field is dropped and asked again at the SAME location.
out, seen = run([
    {"tasks": [{"status_code": 40501,
                "status_message": "Invalid Field: 'resolve_goto_urls'.",
                "result": None}]},
    ok([{"type": "organic", "rank_group": 3, "domain": "runza.com"}] + ORG)])
check("refused field: two calls", len(seen), 2)
check("refused field: same location both times",
      seen[0]["location_name"] == seen[1]["location_name"], True)
check("refused field: second call drops it",
      "resolve_goto_urls" in seen[1], False)
check("refused field: rank still read", out[0], 3)
check("refused field: stays off", app._LIVE_GOTO_OK[0], False)
app._LIVE_GOTO_OK[0] = True
app.CFG["serp_live_resolve_goto"] = False

print(f"\n{'all ok' if not FAIL else str(len(FAIL)) + ' failed'}")
sys.exit(1 if FAIL else 0)
