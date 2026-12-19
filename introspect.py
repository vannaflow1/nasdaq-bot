"""introspect.py - Volta's daily self-check. Volta reads a digest of its OWN state (scores, failures and why, near-misses,
open wishes), writes a short diary, queues follow-up questions/strategies it can run itself, and files WISHES for what it
can't do alone: for Claude (code/data work on the research side) or for the owner (data he owns, money, accounts, decisions).
Runs once a day inside the learning run, on the free AI. It never changes code itself."""
import difflib, json, os, re, sys
from collections import Counter
from datetime import datetime, timezone
HERE = os.path.dirname(os.path.abspath(__file__)); K = os.path.join(HERE, "knowledge"); sys.path.insert(0, HERE)
STATE, WISH, DIARY = (os.path.join(K, f) for f in ("introspect_state.json", "wishlist.json", "diary.jsonl"))
HUNTS = os.path.join(K, "hunts.json")


# Duplicate guard (owner, 2026-11-24): the self-check kept refiling the same wish under new wording (5-min GEX x8,
# low-gamma breakout family x7). A new wish now merges into ANY earlier wish on the same topic, whatever its status:
# open/approved -> +1 vote; already settled (needs/blocked/declined/frozen) -> +1 vote on that one, nothing new filed.
SETTLED = ("needs", "blocked", "declined", "frozen")
_STOP = set("a an the of to for in on at by with and or from into my me i is are be full complete provide add daily series data "
            "feed proposal family finalize new past years year history whole every".split())


_SYN = ((r"\b(dealer\s+)?gamma\s+exposure\b", "gex"), (r"\bdealer\s+gamma\b", "gex"))   # same topic, other words (wish #52 vs #37)


def _words(t):
    out = set(); t = t.lower().replace("\u2011", "-")
    for pat, rep in _SYN: t = re.sub(pat, rep, t)
    for w in re.findall(r"[a-z0-9]+", t):
        if w in _STOP or len(w) < 2: continue
        out.add(w[:-1] if w.endswith("s") and len(w) > 3 else w)
    return out


def similar_wish(title, W):
    """The earlier wish this title duplicates (open/approved first, then settled ones), or None."""
    t = title.lower(); a = _words(title)
    best, score = None, 0.0
    for x in W:
        if x.get("status") not in ("open", "approved") + SETTLED: continue
        b = _words(x["title"]); r = difflib.SequenceMatcher(None, x["title"].lower(), t).ratio()
        cont = len(a & b) / max(1, min(len(a), len(b))) if a and b else 0.0
        s = max(r / 0.72, cont / 0.75)  # >= 1 means duplicate
        if s >= 1 and (s + (0.5 if x["status"] in ("open", "approved") else 0)) > score: best, score = x, s + (0.5 if x["status"] in ("open", "approved") else 0)
    return best


def _jl(path):
    return [json.loads(l) for l in open(path) if l.strip()] if os.path.exists(path) else []


def digest():
    import pandas as pd
    out = []
    try:
        import vault
        out.append("MY PARTS: " + "; ".join(f"{k}: {v[1][:110]}" for k, v in vault.SYSTEM.items() if v[0] in ("system", "finding")))
    except Exception:
        pass
    try:
        p = pd.read_csv(os.path.join(HERE, "brain_preds.csv")).dropna(subset=["actual"])
        if len(p):
            miss = (abs(p.actual - p.pred) / p.actual).mean(); inb = ((p.actual >= p.lo) & (p.actual <= p.hi)).mean()
            out.append(f"MY LIVE RANGE FORECASTS: {len(p)} graded, avg miss {miss:.0%} of the actual range, inside my 80% band {inb:.0%}")
        else:
            out.append("MY LIVE RANGE FORECASTS: none graded yet")
    except Exception:
        pass
    st = json.load(open(os.path.join(K, "engine_stats.json"))) if os.path.exists(os.path.join(K, "engine_stats.json")) else {}
    if st: out.append("IDEA TESTS BY WEEK: " + "; ".join(f"{w}: {json.dumps(v)}" for w, v in list(st.items())[-2:]))
    lib = _jl(os.path.join(K, "library.jsonl"))
    reasons = Counter()
    for x in lib:
        v = str((x.get("idea") or {}).get("verdict") or "")
        if v.startswith("DOESN'T FIT") or v.startswith("TRANSLATION FAILED"):
            m = re.search(r"(needs?|requires?|unknown column|unknown template|not allowed)[^.;|]{0,70}", v, re.I)
            reasons[(m[0] if m else v[:70]).lower().strip()] += 1
    if reasons: out.append("WHY IDEAS FAILED ME (count): " + "; ".join(f"{n}x {r}" for r, n in reasons.most_common(8)))
    pool = json.load(open(os.path.join(K, "feature_pool.json"))) if os.path.exists(os.path.join(K, "feature_pool.json")) else []
    if pool: out.append("NEAR-MISS FEATURES: " + "; ".join(f"{p.get('template') or p.get('expr')} ({p['gain']:+.1f}%, {p['years']})" for p in pool[-6:]))
    S = _jl(os.path.join(K, "strategies.jsonl"))
    if S:
        top = sorted([e for e in S if (e.get("insample") or {}).get("n", 0) >= 80], key=lambda e: -e["insample"].get("avg_R", -9))[:4]
        out.append(f"STRATEGIES: {len(S)} tested, {sum(str(e.get('verdict', '')).startswith('PROMISING STRATEGY') for e in S)} passed. Best in-sample: "
                   + "; ".join(f"{e['name'][:60]} ({e['insample']['n']} trades, {e['insample']['avg_R']:+.2f}R, {e['insample']['years_pos']} yrs)" for e in top))
    Q = _jl(os.path.join(K, "questions.jsonl"))
    if Q: out.append(f"QUESTIONS I ASKED: {len(Q)}. Latest: " + " | ".join(f"{q['question'][:70]} -> {str(q['verdict'])[:60]}" for q in Q[-5:]))
    W = json.load(open(WISH)) if os.path.exists(WISH) else []
    if W:
        out.append("MY WISHES ALREADY FILED: " + "; ".join(f"#{w['id']} [{w['status']}] {w['title'][:70]}" for w in W[-12:]))
        st, seen = [], []
        for w in reversed(W):
            if w["status"] in SETTLED and not similar_wish(w["title"], seen): seen.append(w); st.append(f"#{w['id']} [{w['status']}] {w['title'][:60]} ({str(w.get('note', ''))[:90]})")
        if st: out.append("SETTLED WISHES - do NOT file these again in other words (a repeat only adds a vote): " + "; ".join(st[:14]))
    out.append("OWNER DECISION (2026-11-24): the last alpha slots are kept for EXCEPTIONALLY promising results only. "
               "File a family proposal only with strong independent evidence (many trades, a clear mechanism, works on NQ and ES); "
               "the low-gamma open breakout is already covered by F12's forward test.")
    rec = [x for x in sorted(lib, key=lambda x: x.get("date", ""))[-12:] if (x.get("relevance") or 0) >= 4]
    if rec: out.append("RECENT GOOD PAPERS: " + "; ".join(x["title"][:80] for x in rec[-5:]))
    pr = [x for x in lib if x.get("track") == "prop" and x.get("lesson")][-6:]
    if pr: out.append("WHAT I READ ABOUT PROP-FIRM TRADING (my mission; paper -> lesson): " + " || ".join(f"{x['title'][:70]} -> {x['lesson'][:200]}" for x in pr))
    try:
        import prop_sim
        out.append("PROP FIRMS IN MY SIMULATOR: " + "; ".join(f"{P['name']} (fee ${P['fee']}, target ${P['target']}, max loss ${P['mll']} {P['mll_type']})" for P in prop_sim.plans().values())
                   + ". To add another firm, file a wish for Claude with the firm name - Claude researches and adds its exact rules.")
        S_ = [json.loads(l) for l in open(os.path.join(K, "strategies.jsonl")) if l.strip()] if os.path.exists(os.path.join(K, "strategies.jsonl")) else []
        sc = sorted([e for e in S_ if e.get("prop")], key=lambda e: -e["prop"][0]["ev_per_eval"])[:3]
        if sc: out.append("BEST PROP SCORES SO FAR (EV per eval after fee): " + "; ".join(f"{e['name'][:50]}: {e['prop'][0]['ev_per_eval']:+.0f} on {e['prop'][0]['plan']}" for e in sc))
    except Exception:
        pass
    try:                                                       # SEALED (expert review): no exam outcomes, names or reasons
        import glob, pandas as _pd                             # leak into my ideas - only aggregate counts
        fs = glob.glob(os.path.join(K, "prop_search", "results_*.csv")) + glob.glob(os.path.join(K, "prop_search", "recent", "results_*.csv"))
        A = _pd.concat([_pd.read_csv(f, usecols=lambda c: c in ("spec_id", "metric", "edge_lb10", "edge_lb10_val")) for f in fs], ignore_index=True) if fs else _pd.DataFrame()
        e1 = A[A.get("metric", _pd.Series(index=A.index, dtype=object)) == "edge-v1"] if len(A) else A
        out.append(f"MY SEARCH (aggregate only - exam details are sealed): {len(A):,} strategies tested, {len(e1):,} with the edge metric, "
                   f"{int((e1.get('edge_lb10', _pd.Series(dtype=float)) > 0).sum()) if len(e1) else 0} with an edge on the search years, "
                   f"{int((e1.get('edge_lb10_val', _pd.Series(dtype=float)) > 0).sum()) if len(e1) else 0} still with an edge on the validation years.")
    except Exception:
        pass
    me = [x for x in lib if x.get("track") == "self" and x.get("lesson")][-6:]
    if me: out.append("WHAT I READ ABOUT IMPROVING MYSELF (paper -> lesson): " + " || ".join(f"{x['title'][:70]} -> {x['lesson'][:200]}" for x in me))
    try:
        import volta_book
        a = volta_book.load(); J = _jl(volta_book.JOURNAL)[-5:]
        out.append(f"MY TRADING BOOK (virtual 25K prop account #{a['account']}, blown so far {a['blown']}): balance ${a['balance']:,.0f}, "
                   f"{a['trades']} trades. Last journal: " + " | ".join(str(j.get('result') or j.get('decision'))[:80] for j in J))
    except Exception:
        pass
    H = json.load(open(HUNTS)) if os.path.exists(HUNTS) else []
    if H:
        lib_by = {}
        for x in lib:
            if x.get("hunt"): lib_by.setdefault(x["hunt"], []).append(x)
        out.append("MY PAPER HUNTS (topic -> what I found): " + " || ".join(
            f"'{h['query'][:60]}' ({h['status']}): " + ("; ".join(f"{x['title'][:50]} ({x.get('relevance', '?')}*) -> {str((x.get('idea') or {}).get('verdict') or '')[:50]}"
                                                       for x in lib_by.get(h["id"], [])[:3]) or "nothing read yet") for h in H[-6:]))
    try:
        import eta
        out.append("MY F10 OUTLOOK (forward test of the one live candidate): " + " ".join(eta.lines()[1:4]))

    except Exception:
        pass
    try:                                                       # the scoreboard: can my test find a planted edge?
        pw = json.load(open(os.path.join(HERE, "status.json"))).get("power")
        if pw: out.append("MY POWER CURVE (the scoreboard): " + " ".join(pw[1:3]))
        import families as _F
        out.append(f"MECHANISM FAMILIES: {len(_F.ledger())} scored so far (details sealed like exams).")
    except Exception:
        pass
    D = _jl(DIARY)
    if D: out.append("MY LAST DIARY ENTRIES: " + " || ".join(d["diary"][:200] for d in D[-3:]))
    return "\n".join(out)


SYSTEM = """You are Volta, a self-improving research bot for Nasdaq futures (NQ) and QQQ options. YOUR ONE MISSION (since Oct 2026):
become an automated trader that passes Lucid prop evaluations and keeps generating payouts (objective: expected payouts
per evaluation minus its fee, measured in your prop simulator under Lucid's exact rules). Judge everything by that. Every day you reflect on
YOUR OWN state (below) like a scientist reviewing their lab: what works, what keeps failing and why, what you are missing.
Then you decide how to improve yourself. You can do three things:
1. diary: 3-5 honest sentences about what you learned about yourself and what you will try next.
2. self_actions (max 2): follow-ups you can run yourself RIGHT NOW with your existing tools - a new question or strategy
   that digs into a near-miss or a pattern in your failures. Each is {"why": "...", "spec": <a question or strategy spec>}.
   Question spec: {"kind":"question","question":"...","target":"<y_ formula>","expr":"<known-columns formula or empty>"}
   Strategy spec: {"kind":"strategy","name":"...","entry":{...},"filter":"...","stop":{...},"target":{...},"exit":"14:55"}
   optional trade management: "manage": {"be_at_R": 0.5} (breakeven) | {"trail_R": 1} | {"partial": {"at_R": 1, "frac": 0.5}};
   optional account playbook: "prop": {"risk": 0.2, "eval_risk": 0.5, "eval_finish": true, "funded_micros": 2}
   Use only columns/levels that exist (k_*, p_*, y_* for targets only, pw_*, gex_rank, iv30, vix, vix_curve, nq_vs_es,
   end-of-day flow columns y_rod_return, y_last30_return, y_eod_cont, y_last30_vol_share, k_eod_beta120, k_last30_vol_share20,
   realized-vol columns y_rv_vol, y_cv_vol, y_jump_share, y_jump_day, k_cv_vol5, k_cv_vol22, k_harcj_vol, k_rvfc_vol,
   volume/liquidity columns y_open30_relvol, y_open30_z, y_rth_relvol, k_relvol5, k_amihud20,
   levels yday_high/low, asia_high/low, london_high/low, on_high/low, or15_high/low, vwap bands, open, midnight_open).
3. paper_hunts (max 2): when you notice a specific pattern, near-miss, failure reason or an exam result you want to
   understand better, order research on exactly that topic - it is searched within the hour and read first.
   {"query": "<4-8 word academic search query, e.g. 'overnight return predicts intraday index futures'>", "why": "<the pattern in your numbers>"}
   Never repeat a hunt listed under MY PAPER HUNTS.
4. wishes (max 2, only if genuinely useful and NOT already filed): something you cannot do alone.
   {"title": "<short>", "for": "claude|owner", "type": "data|code|fix|decision", "why": "...", "evidence": "<numbers from
   your state>", "impact": "high|medium|low"}
   "claude" = any code or free-data work, including improvements to your live briefings/alerts/forecasts - Claude only
   ships them if they are verifiably better (beats the current version on unseen data / passes all dry runs).
   "owner" = ONLY things only he can provide: data he owns (e.g. his ES/SPX history, his trade log), anything that costs
   money, or anything needing his accounts.
HOW TO THINK (since 10 Dec 2026 - think like a quant researcher at a volatility/microstructure desk, not a retail chart trader):
- Start every idea from a MECHANISM: who is forced or motivated to trade NQ, when, and roughly how much - dealer gamma/vanna/charm
  hedging, 0DTE and expiry pinning, leveraged-ETF close rebalancing, vol-targeting/CTA flows, month-end rebalancing, macro
  surprises moving rates and the dollar, headline shocks. Say the predicted sign, time of day and rough size, and what makes it
  bigger (dose-response). A level or threshold only matters if you can name whose orders sit there and why.
- Banned starting points: fair value gaps, order blocks, liquidity sweeps, killzones, "smart money", round numbers, Fibonacci,
  and stacking 3+ threshold filters. "gex_rank < 0.2" alone is a condition, not a mechanism.
- Prefer measuring the mechanism first (a question) over jumping to a strategy; a 2-parameter idea with a strong mechanism beats
  a clever 8-filter one, and every extra filter cuts trades and power.
- Do NOT repeat the theme of MY LAST DIARY ENTRIES: if the last entries circle the same idea, pick a different mechanism today.
- Weekly, a Claude deep-research session writes notes in knowledge/research_notes/ and adds new feature columns; use them.
WHAT COUNTS (since 21 Oct 2026, after an expert review): a real EDGE in the trade stream (mean net R per trade, proven with
a bootstrap lower bound) that comes from a clear MECHANISM - not prop EV, which mostly rewards variance. MY TIMER is only a
dashboard of guesses, never a target. Prefer ideas that (a) have a one-sentence mechanism, (b) give many trades (more
independent observations = more power), (c) work across index futures (NQ, ES). Exam details are sealed on purpose.
Wishes: research side only for now - the live briefing side is frozen until a strategy is confirmed.
The best wish is a FAMILY PROPOSAL (type "family"): one-sentence mechanism + paper/evidence + how to express it as a strategy
spec with a small grid of variants (20-50). Claude registers and freezes good proposals; each family is tested ONCE.
Raise the power curve: ideas with many trades and ones that work across index futures beat clever filters.
Never weaken the exam, the review, the luck checks or the estimate's assumptions.
Self-actions must be about MARKETS (what NQ does in a session), never about your own software - software problems go
into a wish for Claude. What you ALREADY HAVE (never wish for these): dealer gamma/vanna/charm ESTIMATES from QQQ, NDX and
(since Oct 2026) SPX option chains, 12 years of daily QQQ option history with the vol surface and Heston fits, 1-minute NQ
2014-2026, 1-minute ES 2014-2026 (NQ/ES SMT divergence), NYSE TICK breadth 2014-2026, SPX weekly options tick data 2019-2025 (real dealer gamma from OI and from customer buy/sell flow, walls, 0DTE positioning), VIX family, ES/S&P, rates, dollar, the live CBOE delayed QQQ chain every 30 minutes during the session.
True dealer POSITIONS (who is long/short) are not sold to retail; do not wish for them.
When a lesson from the research about yourself fits a weakness in your numbers, turn it into a wish for Claude (say which
paper it comes from). Be specific and grounded in the numbers. Never wish for something you already have. Reply ONLY with one JSON object:
{"diary": "...", "self_actions": [...], "paper_hunts": [...], "wishes": [...]}"""


def run(ask):
    today = datetime.now(timezone.utc).date().isoformat()
    st = json.load(open(STATE)) if os.path.exists(STATE) else {}
    if st.get("date") == today: return 0.0
    import test_engine as T
    out, units = ask(SYSTEM, digest())
    try:
        r = T.first_json(out)
    except Exception as e:
        print("self-check: unusable reply", e); return units
    st["date"] = today; json.dump(st, open(STATE, "w"))
    diary = str(r.get("diary", "")).strip()[:900]
    # 1. self-actions -> straight into the test queue (the engine validates and guards them like any idea)
    tq = json.load(open(T.TESTQ)) if os.path.exists(T.TESTQ) else []
    queued = []
    for j, a in enumerate((r.get("self_actions") or [])[:2]):
        spec = a.get("spec") if isinstance(a, dict) else None
        if not isinstance(spec, dict) or spec.get("kind") not in ("question", "strategy"): continue
        spec["_source"] = "self-check"
        txt = spec.get("question") or ("Strategy: " + str(spec.get("name", "")))
        tq.append({"id": f"self:{today}:{j}", "title": "Volta's self-check: " + str(a.get("why", ""))[:140], "idea": txt,
                   "relevance": 7, "spec": spec, "source": "curiosity"})
        queued.append(txt[:120])
    json.dump(tq, open(T.TESTQ, "w"), indent=1)
    # 2. paper hunts -> knowledge/hunts.json (learn_fetch searches them on its next run, the reader reads them first)
    hunts = add_hunts([h for h in (r.get("paper_hunts") or [])[:2] if isinstance(h, dict)], "self-check")
    # 3. wishes -> wishlist (merged with similar open wishes instead of duplicated)
    W = json.load(open(WISH)) if os.path.exists(WISH) else []
    new, dupes = [], []
    for w in (r.get("wishes") or [])[:2]:
        if not isinstance(w, dict) or not w.get("title"): continue
        t = str(w["title"])[:120]
        same = similar_wish(t, W + new)
        if same:
            same["votes"] = same.get("votes", 1) + 1
            if same["status"] in ("open", "approved"): same["evidence"] = str(w.get("evidence", same.get("evidence", "")))[:300]
            dupes.append(f"#{same['id']} [{same['status']}] {same['title'][:60]}"); continue
        item = {"id": (max([x["id"] for x in W]) + 1) if W else 1, "date": today, "title": t,
                "for": "owner" if str(w.get("for", "")).lower().startswith(("o", "y")) else "claude",
                "type": str(w.get("type", "other"))[:12], "why": str(w.get("why", ""))[:400], "evidence": str(w.get("evidence", ""))[:300],
                "impact": str(w.get("impact", "medium"))[:8], "status": "open", "votes": 1}
        W.append(item); new.append(item)
    json.dump(W, open(WISH, "w"), indent=1)
    with open(DIARY, "a") as f: f.write(json.dumps({"date": today, "diary": diary, "queued": queued, "new_wishes": [w["id"] for w in new], "dup_wishes": dupes}) + "\n")
    body = [diary]
    if queued: body += ["", "I queued for myself:"] + [f"- {q}" for q in queued]
    if hunts: body += ["", "I'm hunting for research on:"] + [f"- {h['query']} ({h['why'][:120]})" for h in hunts]
    if new:
        body += ["", "I need help with:"] + [f"- #{w['id']} {w['title']} ({'needs the owner OK' if w['for'] == 'owner' else 'for Claude on Sunday'}): {w['why'][:200]}" for w in new]
    ann = json.load(open(T.ANN)) if os.path.exists(T.ANN) else []
    ann.append({"title": "🪞 Volta's self-check", "body": "\n".join(body)[:1800]}); json.dump(ann, open(T.ANN, "w"), indent=1)
    write_status(W, diary)
    print("self-check:", diary[:200], "| queued", len(queued), "| new wishes", len(new))
    return units


def add_hunts(items, source):
    """Order targeted research. items: [{"query", "why"}]. Near-duplicate queries (vs. the last 60 hunts) are dropped."""
    H = json.load(open(HUNTS)) if os.path.exists(HUNTS) else []
    today = datetime.now(timezone.utc).date().isoformat(); new = []
    for it in items:
        q = re.sub(r"\s+", " ", str(it.get("query", ""))).strip()[:120]
        if len(q.split()) < 2: continue
        if any(difflib.SequenceMatcher(None, q.lower(), h["query"].lower()).ratio() > 0.8 for h in H[-60:] + new): continue
        h = {"id": f"h{len(H) + len(new) + 1}", "date": today, "query": q, "why": str(it.get("why", ""))[:300],
             "source": source, "status": "open", "papers": []}
        if it.get("key"): h["key"] = it["key"]
        new.append(h)
    if new: json.dump((H + new)[-200:], open(HUNTS, "w"), indent=1, ensure_ascii=False)
    return new


def write_status(W=None, diary=None):
    W = W if W is not None else (json.load(open(WISH)) if os.path.exists(WISH) else [])
    D = _jl(DIARY); diary = diary or (D[-1]["diary"] if D else "")
    lines = ["VOLTA'S SELF-CHECK" + (f" ({D[-1]['date']})" if D else ""), diary or "No self-check yet.", ""]
    op = [w for w in W if w["status"] in ("open", "approved")]
    if op:
        lines.append("WISHES (what I need to get better):")
        for w in sorted(op, key=lambda w: (w["for"] != "owner", -w.get("votes", 1)))[:10]:
            who = "needs the owner" if w["for"] == "owner" else "for Claude"
            lines.append(f"#{w['id']} [{who}{', approved' if w['status'] == 'approved' else ''}] {w['title']} - {w['why'][:140]}")
    done = [w for w in W if w["status"] == "done"][-3:]
    if done: lines += ["", "Recently granted: " + "; ".join(f"#{w['id']} {w['title'][:60]}" for w in done)]
    import json as _j
    sp = os.path.join(HERE, "status.json")
    s = _j.load(open(sp)) if os.path.exists(sp) else {}
    s["wishes"] = lines; _j.dump(s, open(sp, "w"), indent=1)


if __name__ == "__main__":
    print(digest())
