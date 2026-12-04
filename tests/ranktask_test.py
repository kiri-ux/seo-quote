"""RANK CHECKS READ A QUEUED SERP, NOT THE LIVE ONE.

Runza, 2026-12-03: "runza menu lincoln ne" from Lincoln. The live endpoint
returned a page with no runza.com in 50 results, a different page on every
call. The queued task (and its screenshot) had runza.com #1 and #2, which is
what Brendan saw by hand and in two rank tools.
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


DONE = {"tasks": [{"status_code": 20000, "result": [{"items": [
    {"type": "organic", "rank_group": 1, "domain": "google.com",
     "url": "https://google.com/goto?url=x",
     "breadcrumb": "https://www.runza.com › menu"}]}]}]}
POSTED = {"tasks": [{"status_code": 20100, "id": "t-1"}]}
QUEUED = {"tasks": [{"status_code": 40602, "status_message": "Task In Queue."}]}


def run(replies, budget=25):
    calls = []
    real, real_sleep = app.dfs_post, app.time.sleep
    app.time.sleep = lambda *a, **k: None

    def fake(path, payload, timeout=None, **kw):
        calls.append((path, payload))
        return replies[min(len(calls) - 1, len(replies) - 1)]
    app.dfs_post = fake
    app.dfs_cache_clear()
    try:
        try:
            out = app._serp_one("runza menu lincoln ne", "runza.com",
                                ["Lincoln, NE"], "NE", "Runza", 100,
                                deadline=app.time.time() + budget)
        except Exception as e:                            # noqa: BLE001
            out = e
    finally:
        app.dfs_post, app.time.sleep = real, real_sleep
    return out, calls


app.CFG["serp_rank_via_task"] = True
out, calls = run([POSTED, QUEUED, DONE])
check("posts a queued task, not a live call",
      calls[0][0], "/serp/google/organic/task_post")
check("at high priority", calls[0][1][0].get("priority"), 2)
check("polls until it lands", [c[0] for c in calls[1:]],
      ["/serp/google/organic/task_get/regular/t-1"] * 2)
check("reads runza.com #1 from the queued page", out[0], 1)

out, calls = run([POSTED, QUEUED], budget=6)
check("a task that never lands is an error, not Not Found",
      isinstance(out, Exception), True)

# Google hands the crawler a page without the client about half the time.
# A Not Found is asked again, page one only; the page that has them wins.
NOCLIENT = {"tasks": [{"status_code": 20000, "result": [{"items": [
    {"type": "organic", "rank_group": 1, "domain": "order.online"}]}]}]}
out, calls = run([POSTED, NOCLIENT, POSTED, DONE])
check("Not Found is re-asked and the page with the client wins", out[0], 1)
check("the re-ask is page one only", calls[2][1][0].get("depth"), 10)
out, calls = run([POSTED, NOCLIENT])
check("still Not Found after the re-asks", out[0], None)
check("two re-asks, no more",
      sum(1 for c in calls if c[0].endswith("task_post")), 3)

app.CFG["serp_rank_via_task"] = False
out, calls = run([DONE])
check("switch off: live endpoint", calls[0][0],
      "/serp/google/organic/live/regular")
app.CFG["serp_rank_via_task"] = True

print(f"\n{'all ok' if not FAIL else str(len(FAIL)) + ' failed'}")
sys.exit(1 if FAIL else 0)
