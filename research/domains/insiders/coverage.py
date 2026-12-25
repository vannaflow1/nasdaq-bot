"""coverage.py - NOT YET RUN on real data (see PRICES.md). Can free SEC files price insider purchases, dead companies included? Counts only. NO returns are computed here.
Purchases: SEC insider data sets (Forms 4). Prices: SEC fails-to-deliver files, which carry the previous day's close of every security with an
open fail that day. Nothing from 2022 on is used. Raw files stay in memory; only coverage.json is saved."""
import io, json, os, time, urllib.error, urllib.request, zipfile
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); UA = {"User-Agent": "nasdaq-bot research nasdaq-bot@users.noreply.github.com"}
INS = "https://www.sec.gov/files/structureddata/data/insider-transactions-data-sets/{}q{}_form345.zip"
FTD = ["https://www.sec.gov/files/data/fails-deliver-data/cnsfails{}.zip",
       "https://www.sec.gov/files/data/frequently-requested-foia-document-fails-deliver-data/cnsfails{}.zip"]


def get(url):
    time.sleep(0.25); return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120).read()


def table(z, name, cols):
    n = next(x for x in z.namelist() if x.upper().endswith(name)); return pd.read_csv(z.open(n), sep="\t", dtype=str, usecols=cols, encoding="latin-1", on_bad_lines="skip")


def purchases(years):
    out = []
    for y in years:
        for q in range(1, 5):
            z = zipfile.ZipFile(io.BytesIO(get(INS.format(y, q))))
            s = table(z, "SUBMISSION.TSV", ["ACCESSION_NUMBER", "FILING_DATE", "DOCUMENT_TYPE", "ISSUERCIK", "ISSUERTRADINGSYMBOL"])
            t = table(z, "NONDERIV_TRANS.TSV", ["ACCESSION_NUMBER", "TRANS_DATE", "TRANS_CODE", "TRANS_SHARES", "TRANS_PRICEPERSHARE"])
            o = table(z, "REPORTINGOWNER.TSV", ["ACCESSION_NUMBER", "RPTOWNERCIK", "RPTOWNER_RELATIONSHIP"]).drop_duplicates("ACCESSION_NUMBER")
            t = t[t.TRANS_CODE == "P"].merge(s[s.DOCUMENT_TYPE == "4"], on="ACCESSION_NUMBER").merge(o, on="ACCESSION_NUMBER", how="left"); out.append(t)
    P = pd.concat(out, ignore_index=True)
    P["filed"] = pd.to_datetime(P.FILING_DATE, format="mixed", errors="coerce"); P["traded"] = pd.to_datetime(P.TRANS_DATE, format="mixed", errors="coerce")
    P["price"] = pd.to_numeric(P.TRANS_PRICEPERSHARE, errors="coerce"); P["usd"] = P.price * pd.to_numeric(P.TRANS_SHARES, errors="coerce")
    P["sym"] = P.ISSUERTRADINGSYMBOL.fillna("").str.upper().str.replace(r"^[A-Z]+:|[^A-Z]", "", regex=True); return P[P.filed.notna() & (P.sym != "") & (P.sym != "NONE") & (P.price > 0)]


def fails(years):
    out, missing = [], []
    for y in years:
        for m in range(1, 13):
            for h in "ab":
                tag = f"{y}{m:02d}{h}"; raw = None
                for u in FTD:
                    try: raw = get(u.format(tag)); break
                    except urllib.error.HTTPError as e:
                        if e.code != 404: raise
                if raw is None: missing.append(tag); continue
                z = zipfile.ZipFile(io.BytesIO(raw)); d = pd.read_csv(z.open(z.namelist()[0]), sep="|", dtype=str, encoding="latin-1", on_bad_lines="skip", quoting=3)
                d.columns = [c.strip().upper() for c in d.columns]; d = d[["SETTLEMENT DATE", "SYMBOL", "PRICE"]].copy(); d["PRICE"] = pd.to_numeric(d.PRICE, errors="coerce")
                out.append(d[d.PRICE > 0])
    F = pd.concat(out, ignore_index=True); F["day"] = pd.to_datetime(F["SETTLEMENT DATE"], format="%Y%m%d", errors="coerce")
    F["sym"] = F.SYMBOL.fillna("").str.upper().str.replace(r"[^A-Z]", "", regex=True); return F.dropna(subset=["day"])[["day", "sym", "PRICE"]].drop_duplicates(["day", "sym"]), missing


def main(years=range(2010, 2022)):
    P = purchases(years); F, missing = fails(years); days = np.sort(F.day.unique()); last = F.groupby("sym").day.max(); by = {s: g.day.to_numpy() for s, g in F.groupby("sym")}
    E = P.groupby(["ISSUERCIK", "sym", "filed"]).agg(usd=("usd", "sum"), price=("price", "median")).reset_index(); E = E[(E.usd >= 10000) & (E.filed <= "2021-11-15")]
    P = P.sort_values("filed"); C = {c: (g.filed.to_numpy(), g.RPTOWNERCIK.to_numpy()) for c, g in P.groupby("ISSUERCIK")}
    def owners(c, d): f, o = C[c]; return len(set(o[(f <= d) & (f > d - np.timedelta64(30, "D"))]))
    def seen(s, a, b): x = by.get(s); return x is not None and bool(((x >= a) & (x <= b)).any())
    D = lambda n: np.timedelta64(n, "D"); f = E.filed.to_numpy()
    E["cluster"] = [owners(c, d) >= 3 for c, d in zip(E.ISSUERCIK, f)]
    E["entry"] = [seen(s, d + D(2), d + D(8)) for s, d in zip(E.sym, f)]; E["exit"] = [seen(s, d + D(30), d + D(38)) for s, d in zip(E.sym, f)]
    E["any"] = E.sym.isin(by.keys()); E["both"] = E.entry & E.exit
    E["gone"] = E.sym.map(last).lt(pd.Timestamp("2021-07-01")); E["size"] = pd.cut(E.price, [0, 1, 5, 20, 1e9], labels=["under $1", "$1-5", "$5-20", "over $20"]).astype(str)
    sh = lambda g: {"events": len(g), "ticker_found": round(float(g["any"].mean()), 3), "entry_price": round(float(g.entry.mean()), 3), "exit_price": round(float(g.exit.mean()), 3), "both": round(float(g.both.mean()), 3)}
    nxt = {d: days[i + 1] for i, d in enumerate(days[:-1])}                       # a record of day s holds the close of the trading day before
    V = P[["sym", "traded", "price"]].copy(); V["day"] = V.traded.map(nxt); V = V.dropna(subset=["day"]).merge(F, on=["day", "sym"]); r = (V.PRICE / V.price - 1).abs()
    R = {"years": [min(years), max(years)], "purchase_rows": len(P), "price_rows": len(F), "missing_files": missing, "all": sh(E), "clusters_3plus": sh(E[E.cluster]),
         "company_later_gone": sh(E[E.gone]), "by_price": {k: sh(g) for k, g in E.groupby("size")}, "by_year": {str(k): sh(g)["both"] for k, g in E.groupby(E.filed.dt.year)},
         "price_check": {"pairs": len(V), "median_gap": round(float(r.median()), 4), "within_5pct": round(float((r < .05).mean()), 3), "over_30pct": round(float((r > .30).mean()), 3)}}
    json.dump(R, open(os.path.join(HERE, "coverage.json"), "w"), indent=1); print(json.dumps(R, indent=1))


if __name__ == "__main__": main()
