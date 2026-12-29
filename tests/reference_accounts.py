"""A second set of books, written from the rule texts and not from payout/engine.py. One account object, one day at a time, plain Python.
Used by test_payout_audit.py: both versions must agree on every event of every account, not only on averages."""
import math

LUCID_FLEX, BUFFER, LUCID_DAILY = "flex", "buffer", "daily"


class Account:
    def __init__(self, rules, stage="evaluation"):
        self.r, self.stage = rules, stage; self.balance = self.high = 0.0; self.payouts = 0; self.floor_locked = False; self.quiet = 0; self.new_cycle()

    def new_cycle(self): self.cycle_days = []

    def floor(self):
        """Loss limit below the highest balance; it stops moving at $100 above the start."""
        return 100.0 if self.floor_locked else min(self.high - self.r["mll"], 100.0)

    def most_contracts(self):
        if self.stage == "evaluation": return self.r["max_micros"]
        allowed = self.r["tiers"][0][1]
        for profit, micros in self.r["tiers"]: allowed = micros if self.balance >= profit else allowed
        return allowed

    def day(self, trade, risk, news):
        """trade = (stop, result, low, peak, deepest fall from the peak, cost) in points or None. Returns (event, amount)."""
        r, n = self.r, 0
        if trade and not (self.stage == "funded" and r["type"] == LUCID_DAILY and news):
            per_contract = 2.0 * (trade[0] + trade[5]); n = min(self.most_contracts(), risk // per_contract)
            if r.get("daily_loss"): n = min(n, r["daily_loss"] // per_contract)
        self.quiet = 0 if n else self.quiet + 1
        if n:
            result, low = 2 * n * (trade[1] - trade[5]), min(0.0, 2 * n * (trade[2] - trade[5])); fall = 2 * n * (trade[4] + trade[5] / 2); top = 2 * n * trade[3]
            if self.stage == "funded" and r.get("max_day") and result > r["max_day"]: result, fall = r["max_day"], min(fall, r["max_day"])
            limit = self.floor()
            if self.balance + min(low, result) <= limit: return self.close(limit)
            if self.stage == "funded" and r["type"] == LUCID_DAILY:                              # open profit lifts the limit during the day
                self.high = max(self.high, self.balance + top); limit = max(limit, self.floor())
                if self.balance + result <= limit or self.balance + top - fall <= limit: return self.close(limit)
        else: result = 0.0
        if self.stage == "funded" and r.get("idle_sessions") and self.quiet >= r["idle_sessions"]: return "idle_closed", self.balance
        self.balance += result; self.high = max(self.high, self.balance); self.cycle_days.append((n > 0, result))
        return self.check_pass() if self.stage == "evaluation" else self.check_payout()

    def close(self, limit): name = "eval_blown" if self.stage == "evaluation" else "funded_blown"; self.balance = limit; return name, limit

    def check_pass(self):
        if self.balance >= self.r["target"] and max(x for _, x in self.cycle_days) <= self.r["eval_consistency"] * self.balance + 1e-9: return "eval_pass", self.balance
        return "none", 0.0

    def check_payout(self):
        r, profit, best = self.r, sum(x for _, x in self.cycle_days), max([0.0] + [x for _, x in self.cycle_days]); above = self.balance - (r["mll"] + 100); amount = 0.0
        if r["type"] == LUCID_FLEX:
            good_days = sum(1 for t, x in self.cycle_days if t and x >= r["win_day_min"])
            if good_days >= r["win_days"] and self.balance >= 1000 and profit > 0: amount = min(r["caps"][0], self.balance / 2)
        elif r["type"] == LUCID_DAILY:
            if above >= 500 and profit > 0: amount = above
        elif above >= 500 and profit >= r["goal"] and best <= r["fund_consistency"] * profit + 1e-9 and sum(t for t, _ in self.cycle_days) >= 2:
            amount = min(r["caps"][0 if self.payouts == 0 else -1], above)
        if not amount: return "none", 0.0
        self.balance -= amount; self.payouts += 1; self.new_cycle()
        if r["type"] == LUCID_FLEX: self.floor_locked = True
        return ("finished" if self.payouts == 5 else "payout"), amount


def lives(rules, trades_eval, trades_funded, risk_eval, risk_funded, days, news, arrives=0.95, budget=1e9, per_year=1e9, refused=()):
    """One journey through account after account. Returns the list of daily events and the cash after each day."""
    account, cash, bought, events, history = None, 0.0, 0, [], []
    for k, i in enumerate(days):
        if account is None:
            if budget + cash >= rules["fee"] and bought < per_year * (1 + k // 252): account = Account(rules); cash -= rules["fee"]; bought += 1
            else: events.append("no_money"); history.append(cash); continue
        funded = account.stage == "funded"; t = (trades_funded if funded else trades_eval)[i]; event, amount = account.day(None if t[0] > 1e8 else tuple(float(v) for v in t), risk_funded if funded else risk_eval, bool(news[i]))
        if event in ("payout", "finished") and len(refused) and refused[k]: event = "denied"
        if event in ("payout", "finished"): cash += amount * rules["split"] * arrives
        if event == "eval_pass": account = Account(rules, "funded")
        elif event in ("eval_blown", "funded_blown", "idle_closed", "finished", "denied"): account = None
        events.append(event); history.append(cash)
    return events, history
