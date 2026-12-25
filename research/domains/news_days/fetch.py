"""fetch.py - scheduled Fed meetings (federalreserve.gov) and daily US market returns (Kenneth French library). Runs in Actions.
Everything from 2022 on is cut off BEFORE saving. market.csv must never be committed: the library forbids passing its data on
(only summary results may be shared). It is in .gitignore; the study needs it only while it runs."""
import io, json, os, re, time, urllib.request, zipfile
from datetime import datetime, timezone
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "data"); CUT = "2021-12-31"
FF = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Research_Data_Factors_daily_CSV.zip"
FED = "https://www.federalreserve.gov/monetarypolicy/fomchistorical{}.htm"
HEAD = re.compile(r"((?:January|February|March|April|May|June|July|August|September|October|November|December|Jan/|Apr/|Jul/|Oct/)[^<>]{0,60}?"
                  r"(?:Meeting|Conference Calls?|\(unscheduled\)|\(cancelled\))[^<>]{0,40}?-\s*(\d{4}))")
MON = {m: i + 1 for i, m in enumerate("January February March April May June July August September October November December".split())}
MON.update({k[:3]: v for k, v in list(MON.items())})


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research-script"}), timeout=120).read()


def meeting(text, year):
    """'April 30-May 1 Meeting - 2013' -> (last day, scheduled?)"""
    head = re.split(r"Meeting|Conference|\(", text)[0]; mon = re.findall(r"[A-Z][a-z]+", head); day = re.findall(r"\d+", head)
    if not mon or not day or mon[-1] not in MON: return None
    ok = "Meeting" in text and not re.search(r"unscheduled|cancel|conference", text, re.I)
    return f"{year}-{MON[mon[-1]]:02d}-{int(day[-1]):02d}", ok


def main():
    os.makedirs(OUT, exist_ok=True); rows = []
    for y in range(1994, 2021):
        page = re.sub(r"&nbsp;|&#160;", " ", get(FED.format(y)).decode("utf-8", "replace")).replace("\u2013", "-"); seen = set()
        for text, yy in HEAD.findall(page):
            text = " ".join(text.split()); m = meeting(text, int(yy)) if int(yy) == y else None
            if m and text not in seen: seen.add(text); rows.append((m[0], m[1], text))
        time.sleep(1)
    F = pd.DataFrame(rows, columns=["date", "scheduled", "heading"]).sort_values("date").reset_index(drop=True)
    d = pd.to_datetime(F.date); F.loc[(d.shift(-1) - d).dt.days.eq(1) & F.scheduled & F.scheduled.shift(-1, fill_value=False), "scheduled"] = False   # first of two meetings on consecutive days: no decision
    F.to_csv(os.path.join(OUT, "fomc.csv"), index=False)
    z = zipfile.ZipFile(io.BytesIO(get(FF))); raw = z.read(z.namelist()[0]).decode("latin-1").splitlines()
    r = [l.split(",") for l in raw if re.match(r"^\s*\d{8}\s*,", l)]; R = pd.DataFrame({"date": [x[0].strip() for x in r], "mkt_rf": [float(x[1]) for x in r]})
    R["date"] = pd.to_datetime(R.date).dt.strftime("%Y-%m-%d"); R = R[(R.date >= "1990-01-01") & (R.date <= CUT)]
    R.to_csv(os.path.join(OUT, "market.csv"), index=False)
    info = {"fetched": datetime.now(timezone.utc).isoformat(timespec="seconds"), "meetings": len(F), "scheduled_per_year": F[F.scheduled].groupby(F.date.str[:4]).size().to_dict(),
            "return_days": len(R), "first": R.date.min(), "last": R.date.max()}
    json.dump(info, open(os.path.join(OUT, "fetch.json"), "w"), indent=1); print(info)


if __name__ == "__main__": main()
