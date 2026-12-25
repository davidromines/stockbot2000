"""Wider live stops (owner 2026-12-07, `slots.wide_stop`): ATR stops on medium-term slot positions are lifted to at least
6x ATR for the strategies whose 6x cell was adoptable in `stop_width_slots_v1`. Open positions widen when checked; no
stop is ever tightened; other rules and out-of-scope strategies are untouched; the list in config matches the
experiment's own result."""
import runtime  # noqa: F401

import slot_trader as st
import stop_plans
import risk_sweep as rsw
from universe import load_config

FAILS = []
def check(name, ok):
    print(("  PASS  " if ok else "  FAIL  ") + name)
    if not ok: FAILS.append(name)

TESTED = "fx_kf_quality_53c233da03"
cfg = {"slots": {"wide_stop": {"atr_multiple": 6.0, "scope": "tested", "tested": [f"{TESTED}@v1"]}}}
plan = [{"type": "atr", "atr_multiple": 3.0}, {"type": "time", "max_hold_days": 21}, {"type": "strategy"}]
pos = {"strategy_key": TESTED, "version": 1}

w = st._widen(plan, pos, cfg)
check("a tested strategy's 3x ATR stop becomes 6x", w[0] == {"type": "atr", "atr_multiple": 6.0})
check("the other rules are untouched", w[1:] == plan[1:])
check("the stored plan is not modified", plan[0]["atr_multiple"] == 3.0)
check("the level moves from entry - 3 ATR to entry - 6 ATR",
      stop_plans.stop_price(plan, 100.0, atr=2.0) == 94.0 and stop_plans.stop_price(w, 100.0, atr=2.0) == 88.0)

check("an untested strategy keeps its stop",
      st._widen(plan, {"strategy_key": "fx_kf_fundamental_83270aca06", "version": 1}, cfg) == plan)
check("another version of a tested strategy keeps its stop", st._widen(plan, {"strategy_key": TESTED, "version": 2}, cfg) == plan)
cfg_all = {"slots": {"wide_stop": {"atr_multiple": 6.0, "scope": "all"}}}
check("scope all widens every holder",
      st._widen(plan, {"strategy_key": "fx_kf_fundamental_83270aca06", "version": 1}, cfg_all)[0]["atr_multiple"] == 6.0)
check("never tightens: an 8x stop stays 8x",
      st._widen([{"type": "atr", "atr_multiple": 8.0}], pos, cfg)[0]["atr_multiple"] == 8.0)
check("atr_multiple null turns it off", st._widen(plan, pos, {"slots": {"wide_stop": {"atr_multiple": None}}}) == plan)
check("no wide_stop section changes nothing", st._widen(plan, pos, {}) == plan and st._widen(plan, pos, None) == plan)
fixed = [{"type": "atr", "atr_multiple": 3.0}, {"type": "fixed_pct", "pct": 5.0}]
check("a fixed stop still applies (tightest wins)",
      stop_plans.stop_price(st._widen(fixed, pos, cfg), 100.0, atr=2.0) == 95.0)
check("the widened plan is still a valid stop plan", stop_plans.validate(w)[0])

# _plan_now applies it to an open position's stored plan; with no cfg it is the old behaviour.
pos_open = {"strategy_key": TESTED, "version": 1, "stop_plan": plan + [{"type": "take_profit", "pct": 20.0}]}
check("_plan_now widens an open position", st._plan_now(None, pos_open, cfg)[0]["atr_multiple"] == 6.0)
check("_plan_now without cfg is unchanged", st._plan_now(None, pos_open)[0]["atr_multiple"] == 3.0)

pin_cfg = {"slots": {"wide_stop": {"atr_multiple": 6.0, "scope": "all", "skip_pinned": True},
                     "pinned": [{"slot": 2, "key": "paper:x", "version": 1}]}}
check("skip_pinned: a pinned slot keeps its own tested stop",
      st._widen(plan, {"strategy_key": "paper:x", "version": 1, "slot_id": 2}, pin_cfg) == plan)
check("skip_pinned: an unpinned slot is still widened",
      st._widen(plan, {"strategy_key": "fx_y", "version": 1, "slot_id": 3}, pin_cfg)[0]["atr_multiple"] == 6.0)

# slots.stop_overrides (owner 2026-12-12): a width that passed a registered test, for one strategy version.
ov_cfg = {"slots": {**pin_cfg["slots"], "pinned": [{"slot": 1, "key": "pair:n", "version": 1}],
                    "stop_overrides": {"pair:n@v1": 10.0}}}
n_pos = {"strategy_key": "pair:n", "version": 1, "slot_id": 1}
check("override: lifts a pinned slot's ATR stop although skip_pinned keeps wide_stop off it",
      st._widen(plan, n_pos, ov_cfg)[0]["atr_multiple"] == 10.0)
check("override: never tightens a wider stop", st._widen([{"type": "atr", "atr_multiple": 12.0}], n_pos, ov_cfg)[0]["atr_multiple"] == 12.0)
check("override: another version or strategy is untouched",
      st._widen(plan, {**n_pos, "version": 2}, ov_cfg) == plan and st._widen(plan, {**n_pos, "strategy_key": "pair:m"}, ov_cfg) == plan)
check("override: a non-ATR rule is untouched and applies to an open position via _plan_now",
      st._widen(fixed, n_pos, ov_cfg) == [{"type": "atr", "atr_multiple": 10.0}, fixed[1]]
      and st._plan_now(None, {**n_pos, "stop_plan": plan}, ov_cfg)[0]["atr_multiple"] == 10.0)
check("live config: the Nasdaq GHM slot's stop is 10x (slot_stops_wide_v1)",
      (load_config()["slots"].get("stop_overrides") or {}).get("pair:nasdaq_ghm@v1") == 10.0)

live = (load_config().get("slots") or {}).get("wide_stop") or {}
want = sorted(r["strategy"] for r in rsw.rows()
              if (r.get("stops") or {}).get("6.0") and rsw.stop_verdict(r["stops"]["6.0"]))
check("config lists exactly the strategies whose 6x cell was adoptable", sorted(live.get("tested") or []) == want and len(want) == 17)
check("config is 6x for every unpinned holder (owner 2026-12-07/08)", live.get("atr_multiple") == 6.0
      and live.get("scope") == "all" and live.get("skip_pinned") is True)

print("\n  ALL PASS" if not FAILS else f"\n  FAILED: {FAILS}")
raise SystemExit(1 if FAILS else 0)
