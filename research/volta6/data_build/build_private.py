"""Private vendor bars -> one clean format, cut to the permitted years. New York time, stamp = START of the minute."""
import os, io, re, zipfile, glob, pandas as pd, numpy as np
P="/home/claude/private/"; U="/mnt/user-data/uploads/data/"
NY=pd.Timedelta(hours=1); M1=pd.Timedelta(minutes=1)
CUT={"ES":("2017-01-01","2019-01-01"),"YM":("2017-01-01","2019-01-01"),"ZN":("2017-01-01","2019-01-01"),"RTY":("2017-07-10","2020-01-01")}
def fmt(d,mk):
    d.columns=[c.lower() for c in d.columns]
    t=pd.to_datetime(d["date"].astype(str).str[:10]+" "+d["time"].astype(str))-M1+NY
    d=d.assign(ny=t)[["ny","open","high","low","close","volume"]]; a,b=CUT[mk]; d=d[(d.ny>=a)&(d.ny<b)&(d.ny.dt.dayofweek<6)]
    d=d.drop_duplicates("ny").sort_values("ny").reset_index(drop=True); d.to_parquet(P+mk+".parquet"); print(mk,len(d),d.ny.min(),d.ny.max(),"bad bars",int((d.high<d.low).sum()))
def chunks(src,mk,stop):
    out=[]
    for ch in pd.read_csv(src,chunksize=400_000):
        y=ch.iloc[:,0].astype(str).str[:10]; k=(y>="2016-12-30")&(y<=stop); 
        if k.any(): out.append(ch[k])
        if y.iloc[0]>stop: break
    fmt(pd.concat(out),mk); os.remove(src)
if os.path.exists(P+"raw_ES.parquet"):
    fmt(pd.read_parquet(P+"raw_ES.parquet"),"ES"); os.remove(P+"raw_ES.parquet")
for mk,src,stop in (("RTY",U+"futures_1min/RTY_1min.csv","2020-01-01"),("YM",U+"futures_small/YM_1min_to2018.csv.gz","2019-01-01"),("ZN",U+"futures_small/ZN_1min_to2018.csv.gz","2019-01-01")):
    if os.path.exists(src): chunks(src,mk,stop)
for z,n in (("TICK","TICK/5Min/5Min_Tick.csv"),("VIX","VIX/5Min/5Min_VIX.csv")):
    f=glob.glob(U+z+"-*.zip")
    if not f: continue
    r=zipfile.ZipFile(f[0]).open(n).read().decode().splitlines(); k=next(i for i,l in enumerate(r[:20]) if l.count(",")>=4 or l.count(";")>=4); sep="," if r[k].count(",")>=4 else ";"
    keep=[l for l in r[k:] if re.search(r"(2017|2018|2019)",l[:24])]; hdr=r[k] if not r[k][:1].isdigit() else None; del r
    print(z,"header",hdr,"rows",len(keep)); print("\n".join(keep[:2]+keep[len(keep)//2:len(keep)//2+2])); open(P+z+"_1719.csv","w").write("\n".join(([hdr] if hdr else [])+keep)); os.remove(f[0])
q=pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(U+"futures_small/nq_contracts/*.parquet"))]); q["ny"]=q.t+NY; q=q[(q.ny>="2017-01-01")&(q.ny<"2019-01-01")]
td=(q.ny+pd.Timedelta(hours=6)).dt.normalize(); v=q.groupby([td,"contract"]).volume.sum().unstack(fill_value=0)
exp=v.idxmax(axis=1).shift(1); exp.iloc[0]=v.iloc[0].idxmax()     # front contract = the busier one YESTERDAY, so no look-ahead
q=q[q.contract.values==exp.reindex(td).values].sort_values("ny").drop(columns="t").reset_index(drop=True); q.to_parquet(P+"NQ_flow.parquet"); print("NQ_flow",len(q),q.ny.min(),q.ny.max(),q.ny.duplicated().sum())
