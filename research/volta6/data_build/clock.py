import pandas as pd,numpy as np
P='/home/claude/private/'
nq=pd.concat(pd.read_parquet(f'/home/claude/nasdaq-bot/knowledge/data/nq_full/NQ_1m_{y}.parquet') for y in(2017,2018,2019)); nq['ny']=nq.ts+pd.Timedelta(hours=1); c=np.log(nq.set_index('ny').close); c=c[~c.index.duplicated()]
r1=c.diff().where(c.index.to_series().diff()==pd.Timedelta(minutes=1)); r1=r1.clip(-.005,.005)
for m in('ES','YM','RTY','ZN','NQ_flow'):
    d=pd.read_parquet(P+m+'.parquet').set_index('ny').close; x=np.log(d).diff().clip(-.005,.005)
    print(m,{s:round(r1.corr(x.shift(freq=f'{s}min')),3) for s in(-61,-60,-2,-1,0,1,2,60)})
g=c.resample('5min').last().diff().clip(-.01,.01)
for m,f in(('VX5',lambda d:np.log(d.close).diff()),('TICK5',lambda d:d.close.clip(-2500,2500))):
    d=pd.read_parquet(P+m+'.parquet').set_index('ny'); x=f(d).clip(-2500,2500)
    if m=='VX5': x=x.where(d.contract==d.contract.shift()).clip(-.03,.03)
    print(m,{s:round(g.corr(x.shift(freq=f'{s}min')),3) for s in(-65,-60,-55,-10,-5,0,5,55,60,65)})
d=pd.read_parquet(P+'TICK5.parquet'); print('bad tick',(d[['high','low','close','open']].abs().max(axis=1)>3000).sum(), d[d.close.abs()>3000].ny.dt.date.unique()[:8]); print(pd.read_parquet(P+'VX5.parquet').ny.dt.hour.value_counts().sort_index().to_dict())
for m in('ES','YM','RTY','ZN'):
    d=pd.read_parquet(P+m+'.parquet'); s=d[(d.ny.dt.time>=pd.Timestamp('09:30').time())&(d.ny.dt.time<pd.Timestamp('16:00').time())].groupby(d.ny.dt.date).size(); print(m,'days',len(s),'>=380 bars',(s>=380).sum())
