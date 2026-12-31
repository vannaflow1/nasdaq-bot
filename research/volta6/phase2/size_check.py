from size import *
a = play(BASE, .5, F.ID, 8000, 77); z = F.life(T, "builder_active", (1000., 1000., 5, 1.5, 1300., True), .5, F.ID, 8000, 77, 252)
print("my simulator / old simulator, same paths: average year", a[:, 1].mean().round(1), z[:, 2].mean().round(1), "identical accounts", (np.abs(a[:, 1] - z[:, 2]) < 1e-6).mean().round(4), "accounts", a[:, 2].mean(), z[:, 3].mean())
for sh, nm in ((1., "+0.25R"), (.3, "+0.075R"), (0., "no edge")): print(nm, "net R by target 5 / 1.5:", [round(sum(w * v.mean() for w, v in zip((F.mix(T, t, sh, F.ID), 1 - F.mix(T, t, sh, F.ID)), F.raw(T, t))), 3) for t in (5, 1.5)])
