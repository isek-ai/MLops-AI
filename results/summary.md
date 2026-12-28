# Measured on the synthetic data (seed 42)

All values below are measurements on SYNTHETIC data produced by `data/generate_club_data.py`.

- **rows**: `537300`
- **days**: `56`
- **sessions**: `22218`
- **booking_rows**: `6622`
- **booked_session_share**: `0.2521`
- **mean_occupancy**: `0.4663`
- **occupancy_by_zone**: `{"standard": 0.486, "vip": 0.389}`
- **occupancy_by_hour_weekday**: `{"0": 0.59, "1": 0.52, "2": 0.48, "3": 0.45, "4": 0.44, "5": 0.42, "6": 0.41, "7": 0.41, "8": 0.04, "9": 0.05, "10": 0.1, "11": 0.15, "12": 0.22, "13": 0.29, "14": 0.35, "15": 0.44, "16": 0.5, "17": 0.57, "18": 0.65, "19": 0.72, "20": 0.73, "21": 0.72, "22": 0.73, "23": 0.71}`
- **occupancy_by_hour_weekend**: `{"0": 0.73, "1": 0.69, "2": 0.64, "3": 0.61, "4": 0.57, "5": 0.55, "6": 0.53, "7": 0.51, "8": 0.05, "9": 0.08, "10": 0.11, "11": 0.15, "12": 0.24, "13": 0.35, "14": 0.46, "15": 0.54, "16": 0.59, "17": 0.65, "18": 0.72, "19": 0.73, "20": 0.78, "21": 0.77, "22": 0.74, "23": 0.71}`
- **free_pcs_per_slot**: `{"mean": 53.4, "p95": 95.0, "max": 100, "min": 2}`
- **idle_pc_hours_per_day**: `1280.2`
- **test_free_rows**: `71427`
- **baseline_persistence**: `{"precision": 0.7977, "recall": 1.0, "dispatched_share": 1.0}`
- **baseline_precision_by_band**: `{"00-08": 0.949, "08-12": 0.925, "12-17": 0.685, "17-24": 0.443}`
- **rule_free_and_no_known_booking**: `{"precision": 0.8354, "recall": 0.9969, "dispatched_share": 0.9519}`
- **feasibility_lookup_table**: `{"0.8": {"precision": 0.9327, "recall": 0.7947, "dispatched_share": 0.6797}, "0.85": {"precision": 0.9472, "recall": 0.7086, "dispatched_share": 0.5967}, "0.9": {"precision": 0.9569, "recall": 0.6021, "dispatched_share": 0.5019}, "0.93": {"precision": 0.9656, "recall": 0.511, "dispatched_share": 0.4222}, "0.95": {"precision": 0.972, "recall": 0.4048, "dispatched_share": 0.3322}}`
- **baseline_false_free_causes**: `{"walk_in": 0.769, "booking_known_at_t": 0.213, "booking_created_within_15_min_after_t": 0.011, "booking_created_later": 0.007}`
- **baseline_false_free_count_test**: `14451`
- **test_days**: `14`
- **daily_policy_view_test**: `{"baseline_persistence": {"gpu_hours_per_day": 1275.5, "guest_interruptions_per_day": 329.5}, "lookup_table_0.85": {"gpu_hours_per_day": 761.1, "guest_interruptions_per_day": 41.1}, "lookup_table_0.90": {"gpu_hours_per_day": 640.2, "guest_interruptions_per_day": 26.3}}`
- **guest_sessions_per_day_test**: `394.4`
