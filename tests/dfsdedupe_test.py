"""NO DUPLICATE DATAFORSEO TASKS.

DataForSEO flagged a high share of duplicate tasks (12/03). The in-memory
caches were emptied by every deploy and every Render sleep, and two identical
requests at once each sent their own copy. dfs_post now answers a repeatable
call from a stored copy inside its TTL, waits on an identical call already in
flight, and never stores a refusal. The Not Found recheck still asks again on
purpose.
"""
import os
import sys
import threading
import time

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


OK = {"status_code": 20000, "tasks": [{"status_code": 20000,
                                       "result": [{"items": []}]}]}
REFUSED = {"status_code": 20000, "tasks": [{"status_code": 40202,
                                            "status_message": "rate limit"}]}
LABS = "/dataforseo_labs/google/keyword_overview/live"
CALLS = []
real_inner = app._dfs_post_inner


def answer(reply, delay=0.0):
    def fake(path, payload, timeout=None, method="POST", retries=1):
        CALLS.append(path)
        if delay:
            time.sleep(delay)
        return reply
    return fake


def reset(reply, delay=0.0):
    app.dfs_cache_clear()
    CALLS.clear()
    app._dfs_post_inner = answer(reply, delay)


body = [{"keywords": ["plumber"], "location_code": 2840}]

reset(OK)
app.dfs_post(LABS, body)
app.dfs_post(LABS, body)
check("same labs call twice is sent once", len(CALLS), 1)

app.dfs_post(LABS, [{"keywords": ["roofer"], "location_code": 2840}])
check("a different payload is its own call", len(CALLS), 2)

reset(REFUSED)
app.dfs_post(LABS, body)
app.dfs_post(LABS, body)
check("a refusal is never stored", len(CALLS), 2)

reset(OK)
app.dfs_post("/serp/google/organic/task_post", body)
app.dfs_post("/serp/google/organic/task_post", body)
check("a task_post is never answered from storage", len(CALLS), 2)

reset(OK, delay=0.3)
out = []
ts = [threading.Thread(target=lambda: out.append(app.dfs_post(LABS, body)))
      for _ in range(4)]
for t in ts:
    t.start()
for t in ts:
    t.join()
check("four identical calls at once send one", len(CALLS), 1)
check("and all four get the answer", len(out), 4)

reset(OK)
app.dfs_post(LABS, body)
with app.dfs_fresh():
    app.dfs_post(LABS, body)
check("a fresh ask goes out even when stored", len(CALLS), 2)

# Queued rank SERPs: the post/get pair is stored on the posted body.
app._dfs_post_inner = real_inner
real_post, real_sleep = app.dfs_post, app.time.sleep
POSTED = {"tasks": [{"status_code": 20100, "id": "t1"}]}
seen = []


def fake_post(path, payload, timeout=None, method="POST", **kw):
    seen.append(path)
    return POSTED if "task_post" in path else OK


app.dfs_post, app.time.sleep = fake_post, (lambda *a, **k: None)
was = app.CFG.get("serp_rank_via_task")
app.CFG["serp_rank_via_task"] = True
try:
    app.dfs_cache_clear()
    q = [{"keyword": "runza", "location_name": "Lincoln", "depth": 10}]
    app._serp_get(q, 20)
    app._serp_get(q, 20)
    check("same queued SERP twice is posted once",
          sum("task_post" in p for p in seen), 1)
    with app.dfs_fresh():
        app._serp_get(q, 20)
    check("the Not Found recheck still posts",
          sum("task_post" in p for p in seen), 2)
finally:
    app.dfs_post, app.time.sleep = real_post, real_sleep
    app.CFG["serp_rank_via_task"] = was
    app.dfs_cache_clear()

print("\nall ok" if not FAIL else "\nFAILED: %s" % FAIL)
sys.exit(1 if FAIL else 0)
