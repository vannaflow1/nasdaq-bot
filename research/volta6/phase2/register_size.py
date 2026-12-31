"""Bet size by account state, written BEFORE the run (31 Dec 2026). Entries, stops and signals of the frozen original are untouched; only dollars per trade change."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3]))
from volta6 import registry as G
G.register("m_phase2", "P2-SIZE", mechanism="A lost evaluation costs only its fee, a lost funded account costs the payouts that would have followed. So the best bet should differ between evaluation, funded before the first payout, and funded with a cushion; and near the loss limit a full bet can only lose what is left",
 hypothesis="Bets that depend on the account's state bring more net payouts a year than $1,000 on every trade", instrument="NQ", dataset="volta6.data", sample_period="2017-2019, already used",
 entry="trades of the frozen original", exit="as in the fast-payout plan of 30 Dec: evaluation closes at the goal or 5R; funded closes at the target or the day cap", known_at_decision="the account's own balance",
 baseline="$1,000 every trade, funded 1.5R and $1,300 day cap (plan of 30 Dec 2026)", costs="2 points at 28,128; 5% of each payout refused; fee $107", variants=["state_sizing"], sample_unit="account year",
 test="grid of evaluation bet, evaluation bet after a loss, funded bet low / before payout / cushion, funded target, day cap. Chosen on one half of the 20-day blocks for the average year, mean of the +0.25R and +0.075R cases, averaged with neighbouring settings; judged on the other half, both ways, with other random paths",
 multiple_testing="one family; only the judged half counts", validation="none left in the past",
 rejection="Better only if on the judged halves the average year is higher than the baseline in BOTH the +0.25R and the +0.075R case, in both halves separately for the +0.25R case, the bad year (1 in 10) is not more than $300 worse, and it stays higher at a $153 fee. Otherwise the $1,000 plan stays",
 forward_plan="account rule for a later evaluation; needs the firm's written answers first")
print("registered")
