import json, urllib.request, urllib.error, time
def go(host, sym, q):
    u = f"https://{host}/v8/finance/chart/{sym}?interval=1m&{q}&includePrePost=true"
    try:
        r = json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=30).read())["chart"]; x = (r.get("result") or [{}])[0]; t = x.get("timestamp") or []; m = x.get("meta", {})
        return f"bars {len(t)} {time.strftime('%m-%d %H:%M', time.gmtime(t[0])) if t else ''} .. {time.strftime('%m-%d %H:%M', time.gmtime(t[-1])) if t else ''} | {m.get('symbol')} {m.get('exchangeName')} last {m.get('regularMarketTime')} ranges {m.get('validRanges')} err {r.get('error')}"
    except urllib.error.HTTPError as e: return f"HTTP {e.code} {e.read()[:150]}"
    except Exception as e: return type(e).__name__
for s in ("NQ%3DF", "NQH27.CME", "MNQ%3DF", "ESH27.CME", "RTYH27.CME", "YMH27.CBT", "GCG27.CMX", "CLG27.NYM", "QQQ"): print("PROBE", s, go("query1.finance.yahoo.com", s, "range=5d"), flush=True); time.sleep(1)
for h, s, q in (("query2.finance.yahoo.com", "NQ%3DF", "range=5d"), ("query1.finance.yahoo.com", "NQ%3DF", "range=1d")): print("PROBE", h, s, q, go(h, s, q), flush=True)
