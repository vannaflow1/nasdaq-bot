"""Harness check with invented bars: a stop between two ticks is filled at a price that cannot trade."""
from common import *
t = pd.date_range("2017-03-01 10:00", periods=60, freq="min"); b = pd.DataFrame(dict(ny=t, open=5000., high=5000., low=5000., close=5000.)); b.loc[10, ["low"]] = 4992.75
x = H.simulate(b, pd.DataFrame(dict(signal=[t[0]], side=[1], stop=[7.10], target=[np.inf], exit=[t[50]]))); print("harness fill", x.price[0] + x.points[0], "- first tradable price at or below it is 4992.75")
