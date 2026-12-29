import pandas as pd,numpy as np,sys
sys.path.insert(0,'/home/claude/nasdaq-bot')
P='/home/claude/private/'
for z in('TICK','VIX'):
    r=pd.read_csv(P+z+'_1719.csv',sep=';',skiprows=1,header=None,names=['t','sym','close','open','high','low','volume'],dtype=str)
    d=pd.DataFrame({'ny':pd.to_datetime(r.t,format='%m/%d/%Y %I:%M %p'),'contract':r.sym})
    for c in('open','high','low','close'): d[c]=r[c].str.replace('.','').str.replace(',','.').astype(float)
    d['volume']=pd.to_numeric(r.volume.str.replace('.','').str.replace(',','.'))
    if z=='TICK':
        for c in('open','high','low','close'): d[c]-=10000
    d=d.sort_values('ny').drop_duplicates('ny').reset_index(drop=True); d.to_parquet(P+('TICK5' if z=='TICK' else 'VX5')+'.parquet'); print(z,len(d),d.ny.min(),d.ny.max(),d.close.describe()[['min','50%','max']].tolist())
nq=pd.concat(pd.read_parquet(f'/home/claude/nasdaq-bot/knowledge/data/nq_full/NQ_1m_{y}.parquet') for y in(2017,2018,2019)); print(nq.head(2).to_string(),nq.columns.tolist(),nq.dtypes.to_string())
