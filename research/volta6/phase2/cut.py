"""Cuts the owner's 1-minute files to the open years WHILE reading. Later rows are never parsed as prices: only their date is looked at. Output outside the repo."""
import sys, os, pandas as pd
SRC, OUT = "/mnt/user-data/uploads", os.environ.get("VOLTA_PRIVATE", "/home/claude/private")
SPAN = {"ES": ("2017-01-01", "2019-01-01"), "YM": ("2017-01-01", "2019-01-01"), "RTY": ("2017-07-10", "2020-01-01"), **{m: ("2017-01-01", "2019-01-01") for m in ("6E", "6B", "6J", "6A")}}
for m, (a, z) in SPAN.items():
    rows = []; first = last = None; n = 0
    with open(f"{SRC}/{m}_1min.csv", encoding="utf-8-sig") as f:
        head = f.readline().strip().lower().split(","); assert head == ["date", "time", "open", "high", "low", "close", "volume"], head
        for line in f:
            day = line[:10]; n += 1; first = first or day; last = day
            if a <= day < z: rows.append(line.rstrip("\n").split(","))
    d = pd.DataFrame(rows, columns=head); d["ny"] = pd.to_datetime(d.date + " " + d.time) + pd.Timedelta(minutes=59)      # Chicago, END of the minute -> New York, START
    for c in head[2:]: d[c] = d[c].astype(float)
    dup = int(d.ny.duplicated().sum()); bad = int(((d.high < d[["open", "close"]].max(axis=1)) | (d.low > d[["open", "close"]].min(axis=1)) | (d.low <= 0)).sum())
    d = d[(d.ny >= a) & (d.ny < z)].drop_duplicates("ny").sort_values("ny").reset_index(drop=True)[["ny", "open", "high", "low", "close", "volume"]]; d.to_parquet(f"{OUT}/{m}.parquet")
    mod = d.ny.dt.hour * 60 + d.ny.dt.minute; w = d[(mod >= 570) & (mod < 960) & (d.ny.dt.dayofweek < 5)]; c = w.groupby(w.ny.dt.normalize()).size(); v = d.groupby(mod).volume.median()
    print(f"{m}: file {n} rows {first} to {last} | cut {len(d)} rows {d.ny.min()} to {d.ny.max()} dup {dup} broken {bad} | day sessions {len(c)} full(385+) {(c >= 385).sum()} 351+ {(c >= 351).sum()} | median volume 08:19 {v.get(499, 0):.0f} 08:20 {v.get(500, 0):.0f} 08:29 {v.get(509, 0):.0f} 08:30 {v.get(510, 0):.0f} 09:29 {v.get(569, 0):.0f} 09:30 {v.get(570, 0):.0f}")
