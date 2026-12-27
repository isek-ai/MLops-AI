"""Generate a SYNTHETIC dataset for a 100-PC computer club.

All records are artificial. No real club, guest or price data is used.
The generator is deterministic: the same seed gives the same files.

Outputs (CSV, local time Asia/Almaty-style offset +05:00, Astana):
  data/raw/pcs.csv       one row per PC
  data/raw/sessions.csv  one row per guest session on one PC
  data/raw/bookings.csv  one row per booked PC (a group booking spans several rows)

Run:  python data/generate_club_data.py --seed 42 --weeks 8
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

TZ = "+05:00"
START = pd.Timestamp("2026-10-05 00:00")  # Monday, local time
N_STD, N_VIP = 80, 20
N_PC = N_STD + N_VIP

# Expected number of guest GROUPS arriving per hour on a Monday-Thursday (estimate).
BASE_RATE = np.array([
    3.5, 2.5, 1.8, 1.2, 0.6, 0.5, 0.5, 1.0, 1.4, 2.4, 3.6, 5.4,   # 00-11
    7.2, 9.6, 12.0, 13.2, 15.0, 17.0, 19.0, 19.5, 18.0, 16.0, 13.0, 8.5,  # 12-23
])

# Prices in KZT (estimates for the synthetic world, not real tariffs).
PRICE = {
    ("standard", "hourly"): 700, ("vip", "hourly"): 1200,       # per hour
    ("standard", "package_3h"): 1800, ("vip", "package_3h"): 3000,
    ("standard", "night"): 2500, ("vip", "night"): 4000,
}


def day_multiplier(dow: int, hour: int) -> float:
    """Weekly seasonality. dow: 0=Mon ... 6=Sun."""
    if dow == 4 and hour >= 17:          # Friday evening
        return 1.30
    if dow == 5:                          # Saturday (00-05 is Friday night)
        return 1.60 if hour < 5 else 1.40
    if dow == 6:                          # Sunday (00-05 is Saturday night)
        return 1.50 if hour < 5 else (1.20 if hour < 18 else 0.90)
    return 1.0


def sample_group_size(rng) -> int:
    return int(rng.choice([1, 2, 3, 4, 5], p=[0.50, 0.25, 0.10, 0.07, 0.08]))


def sample_tariff_and_minutes(rng, arrival: pd.Timestamp) -> tuple[str, int]:
    h = arrival.hour
    if (h >= 20 or h < 2) and rng.random() < 0.35:
        # Night package: lasts until 08:00 next morning.
        end = (arrival + pd.Timedelta(days=1 if h >= 20 else 0)).normalize() + pd.Timedelta(hours=8)
        return "night", int((end - arrival).total_seconds() // 60)
    if rng.random() < 0.20:
        # 3-hour package; 25% leave early.
        mins = 180 if rng.random() > 0.25 else int(rng.integers(90, 180))
        return "package_3h", mins
    mins = int(np.clip(rng.lognormal(np.log(105), 0.5), 30, 360))
    return "hourly", mins


def main(seed: int, weeks: int, out_dir: Path) -> None:
    rng = np.random.default_rng(seed)
    total_min = weeks * 7 * 24 * 60
    horizon = total_min + 24 * 60                 # sessions may run past the last day
    busy = np.zeros((N_PC, horizon), dtype=bool)

    pcs = pd.DataFrame({
        "pc_id": [f"PC{i:03d}" for i in range(1, N_PC + 1)],
        "zone": ["standard"] * N_STD + ["vip"] * N_VIP,
        "gpu_model": ["RTX 4060 Ti 8GB"] * N_STD + ["RTX 4080 16GB"] * N_VIP,
        "gpu_vram_gb": [8] * N_STD + [16] * N_VIP,
    })
    zone_idx = {"standard": np.arange(N_STD), "vip": np.arange(N_STD, N_PC)}
    # Seat popularity: some PCs (near the screen, by the window) are chosen more often.
    popularity = rng.gamma(shape=4.0, scale=0.25, size=N_PC)

    # ---- 1. Draw guest groups (arrival time, zone, size, tariff, booking intent).
    groups = []
    for hour_i in range(weeks * 7 * 24):
        ts = START + pd.Timedelta(hours=hour_i)
        lam = BASE_RATE[ts.hour] * day_multiplier(ts.dayofweek, ts.hour)
        for _ in range(rng.poisson(lam)):
            arrival = ts + pd.Timedelta(minutes=int(rng.integers(0, 60)))
            evening_weekend = ts.dayofweek in (4, 5) and ts.hour >= 17
            zone = "vip" if rng.random() < (0.30 if evening_weekend else 0.18) else "standard"
            size = sample_group_size(rng)
            tariff, minutes = sample_tariff_and_minutes(rng, arrival)
            p_book = 0.12 + (0.25 if zone == "vip" else 0) + (0.15 if evening_weekend else 0) \
                + (0.15 if size >= 3 else 0)
            groups.append(dict(arrival=arrival, zone=zone, size=size, tariff=tariff,
                               minutes=minutes, wants_booking=rng.random() < p_book))
    groups = pd.DataFrame(groups)
    groups["group_id"] = [f"G{i:06d}" for i in range(1, len(groups) + 1)]
    lead = 15 + rng.exponential(180, len(groups))                    # minutes before arrival
    groups["booking_created"] = groups["arrival"] - pd.to_timedelta(np.minimum(lead, 3 * 24 * 60).round(), unit="m")
    groups["no_show"] = rng.random(len(groups)) < 0.10

    def minute_of(ts: pd.Timestamp) -> int:
        return int((ts - START).total_seconds() // 60)

    sessions, bookings = [], []

    def pick(cands, free_run, k):
        w = popularity[cands] * np.where(free_run >= free_run.max(), 3.0, 1.0)
        return rng.choice(cands, size=k, replace=False, p=w / w.sum())

    # ---- 2. Booked groups reserve PCs first, in booking-creation order.
    booked = groups[groups.wants_booking].sort_values("booking_created")
    for g in booked.itertuples():
        t0, dur = minute_of(g.arrival), g.minutes
        cands = zone_idx[g.zone]
        cands = cands[~busy[cands, t0:t0 + dur].any(axis=1)]
        if len(cands) < g.size:
            groups.loc[groups.group_id == g.group_id, "wants_booking"] = False  # becomes walk-in
            continue
        chosen = pick(cands, np.full(len(cands), dur), g.size)
        bid = "B" + g.group_id[1:]
        status = "no_show" if g.no_show else "fulfilled"
        for pc in chosen:
            bookings.append(dict(booking_id=bid, group_id=g.group_id, pc_id=pcs.pc_id[pc], zone=g.zone,
                                 created_ts=g.booking_created, slot_start_ts=g.arrival,
                                 slot_end_ts=g.arrival + pd.Timedelta(minutes=dur),
                                 status=status, cancelled_ts=pd.NaT))
            if not g.no_show:
                busy[pc, t0:t0 + dur] = True
                sessions.append(dict(group_id=g.group_id, pc_id=pcs.pc_id[pc], zone=g.zone,
                                     start_ts=g.arrival, end_ts=g.arrival + pd.Timedelta(minutes=dur),
                                     tariff=g.tariff, booking_id=bid))

    # Cancelled bookings: never turn into sessions, but were visible while active.
    n_cancel = int(0.06 * len(bookings))
    for _ in range(n_cancel):
        g = groups.sample(1, random_state=int(rng.integers(1e9))).iloc[0]
        created = g.arrival - pd.Timedelta(minutes=int(rng.integers(30, 600)))
        cancelled = created + (g.arrival - created) * float(rng.uniform(0.1, 0.9))
        pc = int(rng.choice(zone_idx[g.zone]))
        bookings.append(dict(booking_id=f"BX{len(bookings):06d}", group_id=None, pc_id=pcs.pc_id[pc], zone=g.zone,
                             created_ts=created, slot_start_ts=g.arrival,
                             slot_end_ts=g.arrival + pd.Timedelta(minutes=g.minutes),
                             status="cancelled", cancelled_ts=cancelled.floor("min")))

    # ---- 3. Walk-in groups take PCs that are free now, in arrival order.
    lost = 0
    for g in groups[~groups.wants_booking].sort_values("arrival").itertuples():
        t0, dur = minute_of(g.arrival), g.minutes
        zones = [g.zone] + (["standard"] if g.zone == "vip" and rng.random() < 0.5 else [])
        placed = False
        for z in zones:
            cands = zone_idx[z]
            seg = busy[cands, t0:t0 + dur]
            free_run = np.where(seg.any(axis=1), seg.argmax(axis=1), dur)
            ok = free_run >= 30          # the PC must be free now for at least 30 min
            if ok.sum() < g.size:
                continue
            chosen = pick(cands[ok], free_run[ok], g.size)
            for pc in chosen:
                run = int(free_run[np.where(cands == pc)[0][0]])  # cut short by an upcoming booking
                busy[pc, t0:t0 + run] = True
                sessions.append(dict(group_id=g.group_id, pc_id=pcs.pc_id[pc], zone=z,
                                     start_ts=g.arrival, end_ts=g.arrival + pd.Timedelta(minutes=run),
                                     tariff=g.tariff, booking_id=None))
            placed = True
            break
        lost += not placed

    sessions = pd.DataFrame(sessions).sort_values(["start_ts", "pc_id"]).reset_index(drop=True)
    sessions.insert(0, "session_id", [f"S{i:07d}" for i in range(1, len(sessions) + 1)])
    hours = (sessions.end_ts - sessions.start_ts).dt.total_seconds() / 3600
    unit = [PRICE[(z, t)] for z, t in zip(sessions.zone, sessions.tariff)]
    sessions["amount_kzt"] = np.where(sessions.tariff == "hourly", np.round(hours * unit, -1), unit).astype(int)
    bookings = pd.DataFrame(bookings).sort_values(["created_ts", "pc_id"]).reset_index(drop=True)

    def fmt(df, cols):
        df = df.copy()
        for c in cols:
            df[c] = df[c].dt.strftime("%Y-%m-%dT%H:%M:00" + TZ).where(df[c].notna(), "")
        return df

    out_dir.mkdir(parents=True, exist_ok=True)
    pcs.to_csv(out_dir / "pcs.csv", index=False)
    fmt(sessions, ["start_ts", "end_ts"]).to_csv(out_dir / "sessions.csv", index=False)
    fmt(bookings, ["created_ts", "slot_start_ts", "slot_end_ts", "cancelled_ts"]).to_csv(out_dir / "bookings.csv", index=False)
    print(f"groups={len(groups)} sessions={len(sessions)} booking_rows={len(bookings)} lost_walkin_groups={lost}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--weeks", type=int, default=8)
    ap.add_argument("--out", type=Path, default=Path(__file__).parent / "raw")
    a = ap.parse_args()
    main(a.seed, a.weeks, a.out)
