#!/usr/bin/env python3
"""Refresh data/data.json (and the star avatar) for the PrettyLitter leaderboard from Euka.

Needs one environment variable: EUKA_MCP_TOKEN (an Euka MCP access token).
Never put the token in this file or in the repo; store it as a GitHub Actions secret.
Standard library only. Run build.py afterwards to regenerate index.html.
"""
import datetime as dt
import json
import os
import sys
import urllib.request

MCP_URL = "https://app.euka.ai/api/mcp"
BRAND_ID = "a190b532-1b13-4293-a6a2-1115b92bacc8"   # Pretty Litter
ALL_TIME_START = "2023-01-01"
MIN_ROWS = 20          # safety: refuse to overwrite data if far fewer creators come back
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def parse_sse(raw):
    last = None
    for block in raw.replace("\r\n", "\n").split("\n\n"):
        data = "\n".join(l[5:].lstrip(" ") for l in block.split("\n") if l.startswith("data:"))
        if not data.strip():
            continue
        try:
            msg = json.loads(data)
        except ValueError:
            continue
        if isinstance(msg, dict) and "id" in msg and ("result" in msg or "error" in msg):
            last = msg
    return last


class Mcp:
    def __init__(self, token):
        self.token, self.sid, self.n = token, None, 0
        self._post({"jsonrpc": "2.0", "id": self._id(), "method": "initialize",
                    "params": {"protocolVersion": "2025-03-26", "capabilities": {},
                               "clientInfo": {"name": "pl-leaderboard-updater", "version": "1"}}})
        self._post({"jsonrpc": "2.0", "method": "notifications/initialized"})

    def _id(self):
        self.n += 1
        return self.n

    def _post(self, body):
        req = urllib.request.Request(MCP_URL, data=json.dumps(body).encode(), method="POST")
        req.add_header("Content-Type", "application/json")
        req.add_header("Accept", "application/json, text/event-stream")
        req.add_header("Authorization", "Bearer " + self.token)
        if self.sid:
            req.add_header("Mcp-Session-Id", self.sid)
        with urllib.request.urlopen(req, timeout=120) as r:
            self.sid = r.headers.get("Mcp-Session-Id") or self.sid
            raw = r.read().decode()
            ctype = r.headers.get("Content-Type", "")
        if not raw.strip():
            return None
        if "text/event-stream" in ctype or raw.lstrip().startswith(("event:", "data:", ":")):
            return parse_sse(raw)
        return json.loads(raw)

    def call(self, tool, args):
        resp = self._post({"jsonrpc": "2.0", "id": self._id(), "method": "tools/call",
                           "params": {"name": tool, "arguments": args}})
        if not resp or "error" in resp:
            raise RuntimeError("%s failed: %s" % (tool, (resp or {}).get("error")))
        res = resp["result"]
        if res.get("isError"):
            raise RuntimeError("%s error: %s" % (tool, json.dumps(res)[:500]))
        if res.get("structuredContent") is not None:
            return res["structuredContent"]
        return json.loads("".join(c.get("text", "") for c in res.get("content", []) if c.get("type") == "text"))


# ---- pure transforms (unit-testable) ---------------------------------------------------

def creators(resp, n=50):
    rows = [[a["handle"], round(float(a.get("totalGmv") or 0), 2), int(a.get("videoCount") or 0)]
            for a in resp.get("affiliates", []) if a.get("handle")]
    return rows[:n]


def videos(resp, window):
    out = []
    for it in resp.get("items", []):
        h = (it.get("creator") or {}).get("handle")
        p = it.get("performance") or {}
        if window:
            g = (((p.get("commerce") or {}).get("attributedGmv")) or {}).get("amount")
        else:
            g = ((p.get("attributedGmv")) or {}).get("amount")
        if not h or g is None:
            continue
        out.append([h, it["videoId"], (it.get("postedAt") or "")[:10], round(float(g), 2),
                    int(p.get("itemsSold") or ((p.get("commerce") or {}).get("itemsSold")) or 0),
                    int(p.get("views") or 0), int(it.get("durationSeconds") or 0)])
    return out[:30]


def stats(funnel, products, tiers):
    posted = int(funnel["posted"])
    orders = sum(int(p.get("affiliateOrders") or 0) for p in products.get("products", []))
    with_sales = sum(int(t.get("videoCreators") or 0) for t in tiers.get("tiers", []))
    return {"posted": posted, "orders": orders, "with_sales": with_sales}


def avatar_url(handle, *video_resps):
    for resp in video_resps:
        for it in resp.get("items", []):
            c = it.get("creator") or {}
            if c.get("handle") == handle and c.get("profileImageUrl"):
                return c["profileImageUrl"]
    return None


# ---- main ------------------------------------------------------------------------------

def main():
    token = os.environ.get("EUKA_MCP_TOKEN", "").strip()
    if not token:
        sys.exit("EUKA_MCP_TOKEN is not set")
    m = Mcp(token)
    asof = dt.datetime.now(dt.timezone.utc).date() - dt.timedelta(days=1)
    start30 = asof - dt.timedelta(days=29)
    a, s30 = asof.isoformat(), start30.isoformat()
    rng30 = {"startDate": s30, "endDate": a}
    rngall = {"startDate": ALL_TIME_START, "endDate": a}

    top30 = creators(m.call("get_dashboard_top_creators_by_gmv", {
        "brandId": BRAND_ID, "postedDateRange": rng30, "limit": 50, "compareTo": {"type": "none"}}))
    topall = creators(m.call("get_dashboard_top_creators_by_gmv", {
        "brandId": BRAND_ID, "postedDateRange": rngall, "limit": 50, "compareTo": {"type": "none"}}))
    if len(top30) < MIN_ROWS or len(topall) < MIN_ROWS:
        sys.exit("Euka returned too few creators (%d / %d); keeping the old data" % (len(top30), len(topall)))

    v30_resp = m.call("search_videos", {"brandId": BRAND_ID, "pageSize": 30, "scope": {
        "kind": "commerceWindow", "dateRange": rng30, "sort": {"field": "attributedGmv", "direction": "desc"}}})
    vall_resp = m.call("search_videos", {"brandId": BRAND_ID, "pageSize": 30, "scope": {
        "kind": "lifetime", "sort": {"field": "attributedGmv", "direction": "desc"}}})
    v30, vall = videos(v30_resp, True), videos(vall_resp, False)
    if not v30 or not vall:
        sys.exit("Euka returned no videos; keeping the old data")

    st = stats(
        m.call("get_dashboard_affiliate_funnel", {"brandId": BRAND_ID, "startDate": ALL_TIME_START, "endDate": a}),
        m.call("get_dashboard_products_performance", {"brandId": BRAND_ID, "postedDateRange": rngall,
                                                      "channel": "affiliate", "pageSize": 100,
                                                      "compareTo": {"type": "none"}}),
        m.call("get_dashboard_creator_level_breakdown", {"brandId": BRAND_ID, "postedDateRange": rngall}))

    path = os.path.join(ROOT, "data", "data.json")
    old = json.load(open(path)) if os.path.exists(path) else {}
    data = {"asof": a, "stats": st, "top30_gmv": top30, "top_all_gmv": topall,
            "top_videos_30d": v30, "top_videos_all": vall}

    # the January-star card shows the #1 creator's profile photo; refresh it when #1 changes
    leader = top30[0][0]
    data["star_handle"] = leader
    if leader != old.get("star_handle"):
        url = avatar_url(leader, v30_resp, vall_resp)
        if url:
            try:
                img = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "pl-leaderboard"}), timeout=60).read()
                if len(img) > 500:
                    with open(os.path.join(ROOT, "img", "av.webp"), "wb") as f:
                        f.write(img)
            except Exception as e:  # keep the old photo, never fail the whole update for it
                print("avatar not updated:", e)
        else:
            print("avatar not updated: no profile photo found for", leader)

    json.dump(data, open(path, "w"), indent=1)
    print("data.json updated through", a, "| #1 30d:", leader, "| stats:", st)


if __name__ == "__main__":
    main()
