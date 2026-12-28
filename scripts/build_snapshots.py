"""Build the prediction table: one row per (PC, 15-minute decision time t).

Only information with a timestamp <= t is used for features. The target looks
60 minutes ahead and is used only for training and evaluation.

Run:  python scripts/build_snapshots.py   -> data/processed/snapshots.csv.gz
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
STEP, HORIZON = 15, 60            # minutes


def load():
    pcs = pd.read_csv(RAW / "pcs.csv")
    ses = pd.read_csv(RAW / "sessions.csv", parse_dates=["start_ts", "end_ts"])
    bk = pd.read_csv(RAW / "bookings.csv", parse_dates=["created_ts", "slot_start_ts", "slot_end_ts", "cancelled_ts"])
    return pcs, ses, bk


def main() -> pd.DataFrame:
    pcs, ses, bk = load()
    start = ses.start_ts.min().normalize()
    weeks = 8
    n_min = weeks * 7 * 24 * 60
    total = n_min + 24 * 60
    pc_index = {p: i for i, p in enumerate(pcs.pc_id)}
    n_pc = len(pcs)
    m = lambda ts: ((ts - start).dt.total_seconds() // 60).astype(int)

    # Minute-level busy matrix built from the session log.
    busy = np.zeros((n_pc, total), dtype=bool)
    s_pc = ses.pc_id.map(pc_index).to_numpy()
    s0, s1 = m(ses.start_ts).to_numpy(), np.minimum(m(ses.end_ts).to_numpy(), total)
    for p, a, b in zip(s_pc, s0, s1):
        busy[p, a:b] = True

    slots = np.arange(0, n_min - HORIZON + 1, STEP)          # decision times t
    is_free_now = ~busy[:, slots]                             # (pc, slot)
    # Target: no guest session overlaps [t, t+60).
    cum = np.concatenate([np.zeros((n_pc, 1), int), busy.cumsum(axis=1)], axis=1)
    busy_next = cum[:, slots + HORIZON] - cum[:, slots]
    target = (busy_next == 0)

    # Minutes since the PC was last occupied (known at t).
    idle_min = np.zeros_like(busy_next)
    for p in range(n_pc):
        b = busy[p]
        # index of last busy minute <= t, vectorised via running maximum
        idx = np.where(b, np.arange(total), -10**6)
        runmax = np.maximum.accumulate(idx)
        idle_min[p] = np.where(b[slots], 0, np.minimum(slots - runmax[slots], 24 * 60))

    occ_club = busy[:, slots].mean(axis=0)
    std = (pcs.zone == "standard").to_numpy()
    occ_zone = np.where(std[:, None], busy[std][:, slots].mean(axis=0), busy[~std][:, slots].mean(axis=0))

    # Bookings known at t: created <= t and not cancelled by t; slot start within [t, t+60).
    b_pc = bk.pc_id.map(pc_index).to_numpy()
    b_created, b_start = m(bk.created_ts).to_numpy(), m(bk.slot_start_ts).to_numpy()
    b_cancel = np.where(bk.cancelled_ts.notna(), m(bk.cancelled_ts.fillna(bk.created_ts)), 10**9)
    min_to_booking = np.full(busy_next.shape, 240, dtype=np.int32)       # capped at 240 min
    for p, c, s, x in zip(b_pc, b_created, b_start, b_cancel):
        lo = np.searchsorted(slots, max(c, s - 240))          # slots where the booking is known and <= 240 min away
        hi = np.searchsorted(slots, min(s, x), side="right")  # until the slot starts or it is cancelled
        if hi <= lo:
            continue
        sl = slice(lo, hi)
        cand = s - slots[sl]
        ok = (cand >= 0) & (slots[sl] >= c) & (slots[sl] < x)
        cur = min_to_booking[p, sl]
        min_to_booking[p, sl] = np.where(ok, np.minimum(cur, cand), cur)

    # Historical free rate of this PC at the same weekday+time slot in the previous 4 weeks.
    per_week = 7 * 24 * 60 // STEP
    hist = np.full(target.shape, np.nan)
    for w in range(1, 5):
        prev = np.full(target.shape, np.nan)
        prev[:, w * per_week:] = target[:, : target.shape[1] - w * per_week]
        hist = np.where(np.isnan(hist), prev, np.where(np.isnan(prev), hist, hist + prev))
    count = sum((np.arange(target.shape[1]) >= w * per_week).astype(int) for w in range(1, 5))
    hist = hist / np.maximum(count, 1)
    hist[:, count == 0] = np.nan

    ts = start + pd.to_timedelta(slots, unit="m")
    df = pd.DataFrame({
        "ts": np.tile(ts, n_pc),
        "pc_id": np.repeat(pcs.pc_id.to_numpy(), len(slots)),
        "zone": np.repeat(pcs.zone.to_numpy(), len(slots)),
        "is_free_now": is_free_now.ravel(),
        "minutes_idle": idle_min.ravel(),
        "zone_occupancy_now": occ_zone.ravel().round(3),
        "club_occupancy_now": np.tile(occ_club, n_pc).round(3),
        "minutes_to_next_known_booking": min_to_booking.ravel(),
        "hist_free_rate_same_slot_4w": hist.ravel().round(3),
        "target_free_next_60m": target.ravel(),
    })
    df["hour"] = df.ts.dt.hour
    df["dow"] = df.ts.dt.dayofweek
    df["week"] = ((df.ts - start).dt.days // 7) + 1
    OUT.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT / "snapshots.csv.gz", index=False)
    print(f"rows={len(df)} free_rows={int(df.is_free_now.sum())}")
    return df


if __name__ == "__main__":
    main()
