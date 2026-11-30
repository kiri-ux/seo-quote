"""GOOGLE'S GOTO LINKS ARE NOT A CLIENT WHO DOES NOT RANK. (2026-11-30)

From 2026-10-30 Google wraps result links in google.com/goto?url=<token>, and
DataForSEO reports domain "google.com" for each. Every quote since read
"ranking for 0 of N" with google.com as the only rival, which drew the full
zero-ranking uplift and the 74% AI Search share (Park Side Credit Union #57461).
"""
import importlib.util
import os
import sys

os.environ.setdefault("DFS_LOGIN", "x")
os.environ.setdefault("DFS_PASSWORD", "x")
HERE = os.path.dirname(os.path.abspath(__file__))
SRCDIR = os.path.dirname(HERE)
sys.path.insert(0, SRCDIR)
SRC = os.path.join(SRCDIR, "app.py")
spec = importlib.util.spec_from_file_location("app", SRC)
app = importlib.util.module_from_spec(spec)
sys.modules["app"] = app
spec.loader.exec_module(app)

FAIL, RUN = [], []


def check(label, got, want):
    ok = got == want
    RUN.append(label)
    print(("  ok   " if ok else "  FAIL ") + label)
    if not ok:
        print("         got  %r\n         want %r" % (got, want))
        FAIL.append(label)


def goto(rank, crumb):
    return {"type": "organic", "rank_group": rank, "rank_absolute": rank,
            "domain": "google.com", "url": "https://www.google.com/goto?url=CAESaQHr",
            "breadcrumb": crumb}


# 1. breadcrumb names the site behind the goto link
items = [goto(1, "https://www.glacierbank.com › personal"),
         goto(2, "https://www.parksidefcu.com › locations › kalispell"),
         goto(3, "https://www.yelp.com › search")]
pos, _q, doms = app._serp_parse_items(items, "parksidefcu.com", "")
check("the client is found through the breadcrumb", pos, 2)
check("rivals are real sites, not google.com", doms, ["glacierbank.com", "yelp.com"])

# 2. client absent, links readable -> Not Found is real
pos, _q, doms = app._serp_parse_items(items, "amazon.com", "")
check("an absent client is still Not Found when the page was readable", pos, None)

# 3. page we could not read -> unmeasured, not Not Found
blind = [goto(i, "") for i in range(1, 11)]
try:
    app._serp_parse_items(blind, "parksidefcu.com", "")
    check("an unreadable page raises", False, True)
except app.SerpUnreadable:
    check("an unreadable page raises", True, True)

# 4. one Reddit-style breadcrumb among nine readable ones is fine
mixed = [goto(i, f"https://site{i}.com › x") for i in range(1, 10)] + [goto(10, "230+ comments")]
pos, _q, doms = app._serp_parse_items(mixed, "client.com", "")
check("one unreadable result does not void the page", (pos, len(doms)), (None, 9))

# 5. plain (unwrapped) results still work
plain = [{"type": "organic", "rank_group": 4, "domain": "www.client.com",
          "url": "https://www.client.com/"}]
pos, _q, _d = app._serp_parse_items(plain, "client.com", "")
check("an unwrapped result keeps working", pos, 4)

check("host parse", app._host_of("https://www.Glacierbank.com › personal"), "glacierbank.com")
check("non-site breadcrumb", app._host_of("230+ comments"), "")

print("\n%d/%d passed" % (len(RUN) - len(FAIL), len(RUN)))
sys.exit(1 if FAIL else 0)
