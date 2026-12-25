"""fetch.py - auction dates (US Treasury) and daily par yields (Federal Reserve) for the auction study. Runs in GitHub Actions.
Everything from 2022 on is cut off BEFORE saving: those years are reserved, so the study cannot peek."""
import io, json, os, urllib.parse, urllib.request
from datetime import datetime, timezone
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "data"); CUT = "2021-12-31"
API = "https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/od/auctions_query"
FED = "https://www.federalreserve.gov/data/yield-curve-tables/feds200628.csv"
COLS = ["cusip", "security_type", "security_term", "original_security_term", "reopening", "announcemt_date", "auction_date", "issue_date",
        "closing_time_comp", "inflation_index_security", "floating_rate", "offering_amt"]
YLD = ["SVENPY02", "SVENPY05", "SVENPY10", "SVENPY30"]


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research-script"}), timeout=120).read()


def main():
    os.makedirs(OUT, exist_ok=True); rows, page = [], 1
    while True:
        q = urllib.parse.urlencode({"filter": f"security_type:in:(Note,Bond),auction_date:lte:{CUT}", "sort": "auction_date",
                                    "page[size]": 1000, "page[number]": page}, safe=":,()[]")
        d = json.loads(get(f"{API}?{q}")); rows += d["data"]
        if page >= int(d["meta"]["total-pages"]): break
        page += 1
    A = pd.DataFrame(rows); missing = [c for c in COLS if c not in A]; A = A[[c for c in COLS if c in A]]
    A = A[A.auction_date <= CUT]; A.to_csv(os.path.join(OUT, "auctions.csv"), index=False)
    raw = get(FED).decode("utf-8", "replace"); start = next(i for i, l in enumerate(raw.splitlines()) if l.startswith("Date,"))
    Y = pd.read_csv(io.StringIO("\n".join(raw.splitlines()[start:])), usecols=["Date"] + YLD, na_values=["NA", -999.99])
    Y = Y[Y.Date <= CUT].dropna(how="all", subset=YLD); Y.to_csv(os.path.join(OUT, "yields.csv"), index=False)
    info = {"fetched": datetime.now(timezone.utc).isoformat(timespec="seconds"), "auctions": len(A), "auctions_first": A.auction_date.min(),
            "auctions_last": A.auction_date.max(), "yield_days": len(Y), "yields_first": Y.Date.min(), "yields_last": Y.Date.max(), "missing_columns": missing}
    json.dump(info, open(os.path.join(OUT, "fetch.json"), "w"), indent=1); print(info)


if __name__ == "__main__": main()
