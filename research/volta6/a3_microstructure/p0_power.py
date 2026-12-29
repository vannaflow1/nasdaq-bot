"""Before registration: counts and unconditional spreads only. No signal is compared with a later return here."""
from common import *
for m in SRC:
    g, b = blocks(m); print(m, "days", len(g["dates"]), "full+one contract", int((g["full"] & g["one_contract"]).sum()), "blocks", len(b), "corr flow-move same block %.2f" % np.corrcoef(b.Fz, b.rz)[0, 1])
    s = np.sign(b.Fz); ab = (b.Fz.abs() >= 1) & (s * b.rz <= .25); vac = (b.rz.abs() >= 1) & (np.sign(b.rz) * b.Fz <= .25)
    sd = b.rest.std(); print("  absorption", ab.sum(), "days", b[ab].i.nunique(), "vacuum", vac.sum(), "days", b[vac].i.nunique(), "sd rest of day %.0f bp" % sd, "seen at 80%%: abs %.1f vac %.1f bp" % (2.8 * sd / np.sqrt(b[ab].i.nunique()), 2.8 * sd / np.sqrt(b[vac].i.nunique())), "3x cost", 3 * data.COST[m])
    x = (g["open"][:, 959] / g["open"][:, 721] - 1)[g["full"]] * 1e4; print("  12:01-15:59 sd %.0f bp, slope per 1 sd seen %.1f bp" % (np.nanstd(x), 2.8 * np.nanstd(x) / np.sqrt(len(x) - 100)))
    v = g["volume"][g["full"]].mean(0); print("  busiest minutes", [f"{q//60:02d}:{q%60:02d}" for q in np.argsort(-v)[:6]])
t = data.bars("TICK5"); print(t.groupby(t.ny.dt.normalize()).size().value_counts().head(3).to_dict())
f = data.bars("NQ_flow"); q = f[(f.ny.dt.hour.between(10, 14))]; p = q.ny.dt.to_period("Q"); print(pd.DataFrame({"big share": q.groupby(p)[["buy_s10", "sell_s10"]].sum().sum(axis=1) / q.groupby(p).volume.sum(), "vol/order": q.groupby(p).volume.sum() / q.groupby(p).orders.sum(), "size sum/vol": q.groupby(p)[[c for c in q if "_s" in c]].sum().sum(axis=1) / q.groupby(p).volume.sum()}).round(3))
