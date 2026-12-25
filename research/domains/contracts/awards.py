"""awards.py - contract announcements -> events.csv (release date, ticker, dollars). Input: the CC0 list pushbuild/us-defense-contract-awards.
python -m research.domains.contracts.awards <path to dod_contract_awards.csv>"""
import os, re, sys
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); CUT = "2021-12-31"
# name pattern, ticker as the price source spells it, first and last release date on which the unit belonged to that listed company. First match wins.
SKIP = r"JOINT VENTURE|JOINT PROJECT|BELL.?BOEING|JAVELIN|UNITED LAUNCH|LONGBOW|\bJV\b"
MAP = [
    (r"SIKORSKY", "RTX", "2014-01-01", "2015-11-05"), (r"SIKORSKY|LOCKHEED", "LMT", "2014-01-01", CUT), (r"BOEING|INSITU", "BA", "2014-01-01", CUT),
    (r"UNITED TECHNOLOGIES|PRATT ?(&|AND) ?WHITNEY|HAMILTON SUND|GOODRICH|COLLINS AEROSPACE", "RTX", "2014-01-01", CUT),
    (r"ROCKWELL COLLINS", "COL", "2014-01-01", "2018-11-23"), (r"ROCKWELL COLLINS", "RTX", "2018-11-26", CUT),
    (r"RAYTHEON", "RTN", "2014-01-01", "2020-04-01"), (r"RAYTHEON", "RTX", "2020-04-02", CUT),
    (r"^ORBITAL SCIENCES", "ORB", "2014-01-01", "2015-02-06"), (r"^ORBITAL|ALLIANT TECH|^ATK\b", "OA", "2014-01-01", "2018-06-04"), (r"^ORBITAL|ALLIANT TECH|^ATK\b", "NOC", "2018-06-06", CUT),
    (r"NORTHROP", "NOC", "2014-01-01", CUT), (r"^SRA INT|^CSRA", "CSRA", "2015-11-30", "2018-04-02"), (r"^SRA INT|^CSRA", "GD", "2018-04-03", CUT),
    (r"GENERAL DYNAMICS|ELECTRIC BOAT|BATH IRON|NASSCO|GULFSTREAM", "GD", "2014-01-01", CUT), (r"HUNTINGTON INGALLS", "HII", "2014-01-01", CUT),
    (r"^EXELIS SYSTEMS|^VECTRUS", "VVX", "2014-09-29", CUT), (r"^EXELIS", "XLS", "2014-01-01", "2015-05-28"), (r"^EXELIS", "LHX", "2015-06-01", CUT),
    (r"VERTEX", "LLL", "2014-01-01", "2018-06-28"), (r"VERTEX", None, "2018-06-29", CUT), (r"^L-?3 ?HARRIS|^HARRIS (CORP|INFO|IT)", "LHX", "2014-01-01", CUT),
    (r"^L-?3\b", "LLL", "2014-01-01", "2019-06-27"), (r"^L-?3\b", "LHX", "2019-06-28", CUT),
    (r"^ENGILITY", "EGL", "2014-01-01", "2019-01-10"), (r"^ENGILITY", "SAIC", "2019-01-14", CUT), (r"SCIENCE APPLICATIONS INT", "SAIC", "2014-01-01", CUT), (r"^LEIDOS", "LDOS", "2014-01-01", CUT),
    (r"KEYW", "KEYW", "2014-01-01", "2019-06-10"), (r"KEYW", "J", "2019-06-12", CUT), (r"^JACOBS", "J", "2014-01-01", CUT),
    (r"^PERSPECTA|^VENCORE", "PRSP", "2018-06-01", "2021-05-04"), (r"^PAE\b|PACIFIC ARCHITECTS", "PAE", "2020-02-11", CUT),
    (r"^CUBIC", "CUB", "2014-01-01", "2021-05-21"), (r"^MANTECH", "MANT", "2014-01-01", CUT), (r"^AEROJET", "AJRD", "2014-01-01", CUT), (r"^FLIR", "FLIR", "2014-01-01", "2021-05-12"), (r"^FLIR|^TELEDYNE", "TDY", "2014-01-01", CUT),
    (r"^NAVISTAR", "NAV", "2014-01-01", "2018-12-28"), (r"^CACI", "CACI", "2014-01-01", CUT), (r"^BOOZ", "BAH", "2014-01-01", CUT), (r"^OSHKOSH", "OSK", "2014-01-01", CUT),
    (r"TEXTRON|^AAI\b|BELL HELICOPTER", "TXT", "2014-01-01", CUT), (r"^HONEYWELL", "HON", "2014-01-01", CUT), (r"^GENERAL ELECTRIC|^GE AVIATION", "GE", "2014-01-01", CUT),
    (r"^GREAT LAKES DREDGE", "GLDD", "2014-01-01", CUT), (r"^VIASAT", "VSAT", "2014-01-01", CUT), (r"^KRATOS", "KTOS", "2014-01-01", CUT), (r"^AEROVIRONMENT", "AVAV", "2014-01-01", CUT), (r"^MERCURY (SYS|DEF|MISS)", "MRCY", "2014-01-01", CUT),
    (r"^PARSONS", "PSN", "2019-05-08", CUT), (r"^AECOM", "ACM", "2014-01-01", CUT), (r"^URS\b", "ACM", "2014-10-17", CUT), (r"^FLUOR", "FLR", "2014-01-01", CUT), (r"^KBR|^KELLOGG BROWN", "KBR", "2014-01-01", CUT), (r"^TETRA TECH", "TTEK", "2014-01-01", CUT),
    (r"^IRIDIUM", "IRDM", "2014-01-01", CUT), (r"^COMTECH", "CMTL", "2014-01-01", CUT), (r"^MOOG", "MOG-A", "2014-01-01", CUT), (r"^CURTISS", "CW", "2014-01-01", CUT), (r"^TRIUMPH", "TGI", "2014-01-01", CUT), (r"^KAMAN", "KAMN", "2014-01-01", CUT),
    (r"^DUCOMMUN", "DCO", "2014-01-01", CUT), (r"^VSE\b", "VSEC", "2014-01-01", CUT), (r"^AAR\b", "AIR", "2014-01-01", CUT), (r"^PALANTIR", "PLTR", "2020-09-30", CUT), (r"^EMERGENT (PROD|BIO)", "EBS", "2014-01-01", CUT), (r"^SPARTON", "SPA", "2014-01-01", "2019-03-01"),
    (r"^TUTOR", "TPC", "2014-01-01", CUT), (r"^GRANITE CONS", "GVA", "2014-01-01", CUT), (r"^ORION MARINE", "ORN", "2014-01-01", CUT), (r"^ASTRONICS", "ATRO", "2014-01-01", CUT)]


def ticker(name, day):
    n = re.sub(r"\s+", " ", str(name).upper().replace(".", "").replace("*", "")).strip(); n = re.sub(r"^THE ", "", n)
    if re.search(SKIP, n): return None
    for p, t, a, b in MAP:
        if a <= day <= b and re.search(p, n): return t
    return None


def build(path):
    d = pd.read_csv(path, dtype=str); d = d[d.releaseDate <= CUT].drop_duplicates(); d["usd"] = pd.to_numeric(d.amount, errors="coerce")
    d = d[d.usd.between(1e6, 5e10)].copy(); d["ticker"] = [ticker(n, x) for n, x in zip(d.contractor, d.releaseDate)]
    return d, d.dropna(subset=["ticker"]).groupby(["releaseDate", "ticker"], as_index=False).usd.sum().rename(columns={"releaseDate": "date"})


if __name__ == "__main__":
    d, e = build(sys.argv[1]); e.to_csv(os.path.join(HERE, "events.csv"), index=False, float_format="%.0f"); print(len(d), "awards,", int(d.ticker.notna().sum()), "matched,", len(e), "events,", e.ticker.nunique(), "tickers", e.date.min(), e.date.max())
    for t, g in d.groupby("ticker"): print(t, len(g), "|", "; ".join(g.contractor.str.strip().value_counts().index[:7]))
