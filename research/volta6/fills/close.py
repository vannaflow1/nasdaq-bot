# every session: how far does the price move right after 15:55:00 and other full 5 minutes? sizes only
import re; src=open(__import__('os').path.dirname(__import__('os').path.abspath(__file__))+'/measure.py').read().split('mi = T.astype')[0]; exec(src)
S=lambda v: np.timedelta64(int(v*1e6),'us'); D=pd.bdate_range('2026-03-16','2026-06-12')
for hm in (930,940,1000,1100,1400,1545,1550,1553,1554,1555,1556,1557,1558):
    r=[];hs=[]
    for d in D:
        t=np.datetime64(d+pd.Timedelta(minutes=hm//100*60+hm%100),'us'); i=np.searchsorted(T,t); k=np.searchsorted(T,t+S(1))
        if i>=len(T) or T[i]-t>S(5): continue
        r.append(np.abs(P[i:k+1]-P[i]).max()); n=np.searchsorted(T,t+S(.5))-1; hs.append(A[n]-B[n])
    r=np.array(r); print(hm,'n',len(r),'largest move in 1 s: median %.2f mean %.2f 95%% %.2f max %.2f | spread mean %.2f'%(np.median(r),r.mean(),np.quantile(r,.95),r.max(),np.mean(hs)))
