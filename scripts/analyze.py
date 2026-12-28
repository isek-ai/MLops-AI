"""Measure the synthetic data: occupancy, idle capacity, the persistence baseline,
a simple feasibility check for the quality target, and how many baseline errors
fresher data could have avoided (batch vs online freshness).

Run after build_snapshots.py:  python scripts/analyze.py
Writes results/metrics.json and results/summary.md.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW, RES = ROOT / "data" / "raw", ROOT / "results"
TEST_WEEKS, TRAIN_WEEKS = (7, 8), (2, 6)     # week 1 has no history for the 4-week feature


def lookup_scores(train: pd.DataFrame, test: pd.DataFrame) -> np.ndarray:
    """Feasibility check only: P(free for 60 min) from a lookup table built on training weeks."""
    def f(x):
        return pd.DataFrame({
            "dow": x.dow.values, "hour": x.hour.values, "zone": x.zone.values,
            "idle": pd.cut(x.minutes_idle, [-1, 15, 60, 180, 10**5], labels=False).values,
            "occ": pd.cut(x.zone_occupancy_now, [-1, .3, .6, .8, 1.01], labels=False).values,
            "bk": (x.minutes_to_next_known_booking < 60).astype(int).values})
    keys = ["dow", "hour", "zone", "idle", "occ", "bk"]
    F = f(train); F["y"] = train.target_free_next_60m.values
    tab = F.groupby(keys).y.agg(["mean", "count"]).reset_index()
    fb = F.groupby(["dow", "hour", "bk"]).y.mean().rename("fb").reset_index()
    T = f(test).merge(tab, on=keys, how="left").merge(fb, on=["dow", "hour", "bk"], how="left")
    return np.where(T["count"].fillna(0) >= 20, T["mean"], T["fb"]).astype(float)


def pr(y: np.ndarray, pred: np.ndarray) -> dict:
    tp = int((pred & y).sum())
    return {"precision": round(tp / max(pred.sum(), 1), 4), "recall": round(tp / max(y.sum(), 1), 4),
            "dispatched_share": round(float(pred.mean()), 4)}


def main() -> None:
    df = pd.read_csv(ROOT / "data/processed/snapshots.csv.gz", parse_dates=["ts"])
    ses = pd.read_csv(RAW / "sessions.csv", parse_dates=["start_ts", "end_ts"])
    bk = pd.read_csv(RAW / "bookings.csv", parse_dates=["created_ts", "slot_start_ts", "cancelled_ts"])
    days = df.ts.dt.normalize().nunique()
    M: dict = {"rows": len(df), "days": int(days),
               "sessions": len(ses), "booking_rows": len(bk),
               "booked_session_share": round(float(ses.booking_id.notna().mean()), 4)}

    busy = ~df.is_free_now
    M["mean_occupancy"] = round(float(busy.mean()), 4)
    M["occupancy_by_zone"] = busy.groupby(df.zone).mean().round(3).to_dict()
    wk = df.dow < 5
    M["occupancy_by_hour_weekday"] = busy[wk].groupby(df.hour[wk]).mean().round(2).to_dict()
    M["occupancy_by_hour_weekend"] = busy[~wk].groupby(df.hour[~wk]).mean().round(2).to_dict()
    free = df.groupby("ts").is_free_now.sum()
    M["free_pcs_per_slot"] = {"mean": round(float(free.mean()), 1), "p95": float(free.quantile(.95)),
                              "max": int(free.max()), "min": int(free.min())}
    M["idle_pc_hours_per_day"] = round(float(df.is_free_now.sum() * 0.25 / days), 1)

    f = df[df.is_free_now]
    test = f[f.week.between(*TEST_WEEKS)]
    train = f[f.week.between(*TRAIN_WEEKS)]
    y = test.target_free_next_60m.to_numpy()
    M["test_free_rows"] = int(len(test))
    M["baseline_persistence"] = pr(y, np.ones_like(y, bool))
    band = pd.cut(test.hour, [-1, 7, 11, 16, 23], labels=["00-08", "08-12", "12-17", "17-24"])
    M["baseline_precision_by_band"] = test.target_free_next_60m.groupby(band, observed=True).mean().round(3).to_dict()
    M["rule_free_and_no_known_booking"] = pr(y, (test.minutes_to_next_known_booking >= 60).to_numpy())
    s = lookup_scores(train, test)
    M["feasibility_lookup_table"] = {str(th): pr(y, s >= th) for th in (0.80, 0.85, 0.90, 0.93, 0.95)}

    # Where do the baseline's false "free" calls come from?  Take the first session that
    # starts on that PC within (t, t+60] and check when its booking (if any) was created.
    ses = ses.sort_values(["pc_id", "start_ts"])
    first_cause = []
    bk_created = bk.drop_duplicates("booking_id").set_index("booking_id").created_ts
    fails = test[~test.target_free_next_60m.astype(bool)]
    by_pc = {p: g for p, g in ses.groupby("pc_id")}
    for pc, t in zip(fails.pc_id, fails.ts):
        g = by_pc[pc]
        i = g.start_ts.searchsorted(t, side="left")
        row = g.iloc[i]
        if pd.isna(row.booking_id):
            first_cause.append("walk_in")
        else:
            c = bk_created[row.booking_id]
            first_cause.append("booking_known_at_t" if c <= t else
                               "booking_created_within_15_min_after_t" if c <= t + pd.Timedelta(minutes=15)
                               else "booking_created_later")
    M["baseline_false_free_causes"] = pd.Series(first_cause).value_counts(normalize=True).round(3).to_dict()
    M["baseline_false_free_count_test"] = len(first_cause)

    # Daily view for the user story (test weeks). A job holds a PC until the next
    # 15-minute decision; a guest who sits down while a job holds the PC forces an
    # urgent stop ("interruption"). GPU-hours = PC-slots given to jobs x 0.25 h.
    tdays = test.ts.dt.normalize().nunique()
    M["test_days"] = int(tdays)
    t0, t1 = test.ts.min(), test.ts.max() + pd.Timedelta(minutes=15)
    st = ses[(ses.start_ts > t0) & (ses.start_ts <= t1)]
    last_decision = (st.start_ts - pd.Timedelta(minutes=1)).dt.floor("15min")
    key = pd.MultiIndex.from_arrays([test.pc_id, test.ts])
    policies = {"baseline_persistence": np.ones(len(test), bool),
                "lookup_table_0.85": s >= 0.85, "lookup_table_0.90": s >= 0.90}
    daily = {}
    for name, pred in policies.items():
        given = pd.Series(pred, index=key)
        hit = given.reindex(pd.MultiIndex.from_arrays([st.pc_id, last_decision])).fillna(False)
        daily[name] = {"gpu_hours_per_day": round(float(pred.sum()) * 0.25 / tdays, 1),
                       "guest_interruptions_per_day": round(float(hit.sum()) / tdays, 1)}
    M["daily_policy_view_test"] = daily
    M["guest_sessions_per_day_test"] = round(len(st) / tdays, 1)

    RES.mkdir(exist_ok=True)
    (RES / "metrics.json").write_text(json.dumps(M, indent=2, default=str))
    lines = ["# Measured on the synthetic data (seed 42)", "",
             "All values below are measurements on SYNTHETIC data produced by `data/generate_club_data.py`.", ""]
    for k, v in M.items():
        lines.append(f"- **{k}**: `{json.dumps(v, default=str)}`")
    (RES / "summary.md").write_text("\n".join(lines) + "\n")
    print(json.dumps(M, indent=2, default=str))


if __name__ == "__main__":
    main()
