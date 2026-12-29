from common import *
b = data.bars("CL"); m = b.ny.dt.hour * 60 + b.ny.dt.minute; w = b[(b.ny.dt.dayofweek == 2) & m.between(620, 640)]; print(w.groupby(m[w.index]).volume.median().to_dict())
for k in ("NQ", "ES", "RTY"): b = data.bars(k); m = b.ny.dt.hour * 60 + b.ny.dt.minute; print(k, b[m.between(568, 572)].groupby(m).volume.median().to_dict(), b[m.between(957, 962)].groupby(m).volume.median().to_dict())
# is the sign of the flow right, and does the crash definition find real falls?
f = data.bars("NQ_flow"); m = f.ny.dt.hour * 60 + f.ny.dt.minute; w = f[m.between(915, 974)]; a = w.groupby(w.ny.dt.normalize()).agg(o=("open", "first"), c=("close", "last"), b=("buy", "sum"), s=("sell", "sum")); print("closing flow against the move of the same hour, correlation", np.corrcoef((a.b - a.s) / (a.b + a.s), a.c / a.o - 1)[0, 1].round(2))
print("variants run", G.tried(ME))
