# Assignment 1. Idle-PC forecast for a computer club

| | |
| --- | --- |
| **Programme** | QAIRU AI+X Master's Programme |
| **Course** | AI Systems Architecture and MLOps |
| **Instructor** | Ruslan Omirgaliyev |
| **Assignment** | Assignment 1. Designing an AI service (Week 2) |
| **Repository** | https://github.com/isek-ai/MLops-AI |
| **Document path** | `docs/submission/Assignment1_submission.md` (PDF copy next to it) |

## Team and leads

| Member | Lead role | Sections |
| --- | --- | --- |
| [Name 1] | Design lead | A |
| [Name 2] | Modelling lead | A5, B2 |
| [Name 3] | Deployment lead | B3-B5, C1-C2 |
| [Name 4] | Monitoring lead | B8, C3-C7 |
| [Name 5] | Data lead | B1, B6-B7 |

---

## Summary

Our computer club has 100 gaming PCs. They stand idle about half of the time (47% average occupancy, measured on
our synthetic data). We want to use the idle GPUs for background LLM and data-processing jobs without disturbing
guests. Every 15 minutes the service predicts which free PCs will stay free for the next hour.

**Decision: batch inference every 15 minutes.** It is ready in about 40 seconds. Online inference would need about
105 seconds for the same 100 PCs.

Numbers marked **(measured)** come from our synthetic data (`scripts/analyze.py`). Numbers marked **(estimate)** are
our assumptions.

---

## A. Decision and constraints

**A1. Who decides, what action, what deadline.**
The club's **job scheduler** (a program, supervised by the shift administrator) decides every 15 minutes, at :00, :15,
:30 and :45. For each free PC it either **gives the PC to a background job** for the next 15 minutes or **keeps it for
guests**. The forecast must be ready **within 60 seconds** of the start of each 15-minute cycle.

**A2. Target, unit and time horizon.**
- Target: **will this PC stay free for the next 60 minutes?** (yes / no, with a probability).
- Unit: one PC at one decision time.
- Horizon: 60 minutes, because loading an LLM onto the GPU takes several minutes, so a job is worth starting only
  if the PC is likely to stay free for about an hour.

**A3. Two types of error.**
- **We say "free", but a guest comes** (false free): the job must be stopped quickly, and the guest waits about
  30 seconds (estimate) or moves to another PC. At busy hours the club could lose a guest session, about 1,700 KZT
  on average (measured).
- **We say "busy", but nobody comes** (false busy): the GPU stays idle for 15 minutes, about 50 KZT of computing
  (estimate).

The first error is much worse, so we care most about being right when we say "free".

**A4. Workload and time limit.**
- 100 PCs, 96 decisions per day (every 15 minutes, the club is open 24/7).
- At most 100 PCs to check per cycle, on average 53 free PCs (measured), up to 9,600 predictions per day.
- Time limit: **60 seconds** from the start of the cycle to a forecast the scheduler can use.

**A5. Metric, baseline and target.**
- Metric: **precision for "free"**, which is the share of "free" predictions where no guest came in the next hour.
- Baseline: "free now means free for the next hour". It is right **80%** of the time (measured on the test weeks).
- Target: **at least 95% precision**, while still using **at least 65%** of the truly free time.
- A simple lookup table already reaches 95.7% precision using 60% of the free time (measured), so the target is
  realistic for a trained model.

---

## B. Data flow and interfaces

**B1. Data.**
- We **generated synthetic data** with `data/generate_club_data.py` (seed 42), because no real club data were
  available. The data imitate an export from a club management system: 8 weeks (2026-10-05 to 2026-11-29),
  100 PCs, 22,218 guest sessions and 6,622 bookings.
- It contains a daily cycle (quiet mornings, busy evenings), busier weekends, night packages until 08:00, group
  visits and bookings.
- **One record** for the model = **one PC at one 15-minute decision time**, with what was known at that moment and
  the answer (free for the next 60 minutes or not).
- Data cutoff, the same for both designs: only events up to the decision time are used. Weeks 1-6 are for
  training and weeks 7-8 for testing.

**B2. Inputs and one leakage risk.**
- Inputs known at decision time: PC id and zone, hour and day of week, is the PC free now, minutes since the last
  guest left, how busy the club is now, minutes to the next known booking, and how often this PC was free at the
  same time in the last 4 weeks.
- **Excluded field: `bookings.status`** (fulfilled, no-show or cancelled). We only learn whether a guest actually came
  after the booking time, so this field would give the model the answer. For the same reason, we only use bookings
  that already existed at decision time.

**B3-B5. Diagrams.**
The dashed box is the service boundary. Everything outside it (the club management system, the job scheduler, the
program on each PC and the administrator) belongs to other people.

**Batch path**

```mermaid
flowchart TB
    T(["Trigger: timer every 15 min"]) --> GET
    CMS[("Club management system<br/>sessions and bookings")] -- "input" --> GET
    subgraph S["SERVICE BOUNDARY: batch job"]
        GET["1. Get snapshot of all 100 PCs"] --> CHK{"2. Check data"}
        CHK -- ok --> PRED["3. Predict for each free PC"]
        PRED --> SAVE[("4. Save forecast table")]
    end
    SAVE -- "output" --> SCH["Job scheduler"]
    SCH -- "action: give PC to a job<br/>or keep for guests" --> PC["Program on each PC"]
    CHK -- fail --> NO["No new jobs this cycle<br/>alert to administrator"]
    style S stroke-dasharray: 6 4
```

**Online path**

```mermaid
flowchart TB
    T(["Trigger: scheduler asks about one PC"]) --> REQ
    CMS[("Club management system<br/>live data of one PC")] -- "input" --> READ
    subgraph S["SERVICE BOUNDARY: online API"]
        REQ["1. Receive request"] --> READ["2. Read live data of this PC"]
        READ --> CHK{"3. Check data"}
        CHK -- ok --> PRED["4. Predict"]
        PRED --> ANS["5. Send answer"]
    end
    ANS -- "output" --> SCH["Job scheduler"]
    SCH -- "action: give PC to a job<br/>or keep for guests" --> PC["Program on each PC"]
    CHK -- fail --> NO["Error: PC is kept for guests"]
    style S stroke-dasharray: 6 4
```

**B6-B7. Data contract.**
Times are ISO 8601 in Astana time (`+05:00`), durations are in minutes, and shares and probabilities are from 0 to 1.

Input (one PC, real row from our data):

```json
{
  "pc_id": "PC001",
  "as_of_ts": "2026-11-20T10:00:00+05:00",
  "hour": 10,
  "day_of_week": 4,
  "is_free_now": true,
  "minutes_idle": 533,
  "club_occupancy_now": 0.05,
  "minutes_to_next_known_booking": 240,
  "hist_free_rate_same_slot_4w": 0.75
}
```

Output:

```json
{
  "pc_id": "PC001",
  "as_of_ts": "2026-11-20T10:00:00+05:00",
  "p_free_next_60m": 0.95,
  "decision": "give_to_job",
  "valid_until_ts": "2026-11-20T10:15:00+05:00"
}
```

| Field | Type | Unit |
| --- | --- | --- |
| `pc_id` | string | `PC001` to `PC100` |
| `as_of_ts`, `valid_until_ts` | string | timestamp, +05:00 |
| `hour`, `day_of_week` | integer | 0-23; 0-6, 0 = Monday |
| `is_free_now` | boolean | |
| `minutes_idle`, `minutes_to_next_known_booking` | integer | minutes (240 = no booking in the next 4 hours) |
| `club_occupancy_now`, `hist_free_rate_same_slot_4w`, `p_free_next_60m` | number | share, 0-1 |
| `decision` | string | `give_to_job` or `keep_for_guests` |

Delivery:
- **Batch:** the service writes 100 rows to a forecast table and sends a "forecast ready" message to the scheduler.
- **Online:** the scheduler calls `POST /predict` for one PC and gets this JSON back.

**B8. Validation rule.**
- **Rule:** the snapshot must contain all 100 PCs and must be no more than 2 minutes old.
- **If it fails:** no new jobs are started in this cycle, so all PCs stay available for guests. Running jobs stop at
  `valid_until_ts`.
- **Who takes over:** the shift administrator gets an alert and can manage PCs by hand. The deployment lead fixes the
  data export. The next cycle tries again in 15 minutes.

---

## C. Architecture decision record (ADR-001: batch or online)

Both designs use the same user, target, data cutoff and workload (100 PCs every 15 minutes).

**C1. Batch time (estimate).**
Start the job 10 s + get the data in one request 10 s + predict 100 PCs 5 s + save and notify 5 s + the scheduler
waits up to 10 s to read it = **40 s**. This is under 60 s, so it **meets** the limit.

**C2. Online time (estimate).**
The club management system answers **1 request per second** (estimate), and each request is one PC.
100 PCs x 1 s + 5 s to collect the answers = **105 s**. This is over 60 s, so it **does not meet** the limit.

| Design | Time for 100 PCs | Meets 60 s? |
| --- | --- | --- |
| Batch | 10 + 10 + 5 + 5 + 10 = 40 s | Yes |
| Online | 100 x 1 + 5 = 105 s | No |

**C3. Data freshness.**
With batch, the data are up to 15 minutes old by the end of a cycle. With online, the data are about 1 second old.
This difference matters little: only about **2%** of the baseline's wrong "free" predictions were caused by bookings
made after the forecast (measured). Most mistakes, 77% (measured), are walk-in guests that no design can see in advance.

**C4. Operational trade-off.**
The club management system also serves the front desk (check-in, payments). Batch makes **1 request per cycle**,
96 per day. Online makes **one request per free PC**, up to 9,600 per day. That could slow down guest check-in at
the start of every cycle, and the online service must run all day and night.

**C5. Decision.**
**We choose batch every 15 minutes.** It meets the 60-second limit (40 s against 105 s), it gives the same prediction
quality because the model is the same, and it puts much less load on the club system.

**C6. Main drawback and how we handle it.**
- **Drawback:** the forecast can be up to 15 minutes old, so a guest can arrive at a PC that runs a job.
- **How we handle it:** when a guest logs in, the club system tells the program on that PC, and the program saves
  the job and stops it within 30 seconds (estimate), without waiting for the model. Jobs save their progress every
  5 minutes, so little work is lost.

**C7. When we would change the decision.**
We will consider online inference again if:
- more than **5%** of guest interruptions in a week are caused by bookings made after the forecast, or
- the club system starts to allow **4 or more requests per second**, so that online would take about
  100 / 4 + 5 = 30 s.

---

## How to reproduce the numbers

```bash
pip install -r requirements.txt
python data/generate_club_data.py --seed 42 --weeks 8
python scripts/build_snapshots.py
python scripts/analyze.py      # results/metrics.json
```

---

## Appendix. Declaration of generative AI use (policy A2)

No personal or confidential data were given to AI tools: the club data are synthetic. Each student lists their own substantive AI use.

| Student | Tool | Date | Purpose | Key prompts | Advice used or rejected | How it was verified |
| --- | --- | --- | --- | --- | --- | --- |
| Student who sent the prompts (name) | Claude (Anthropic), in the Claude Duet app | 2026-12-27 | Drafting the first version of the design document and ADR, the synthetic data generator, the analysis scripts, the diagrams and the team role split | "Complete the whole assignment based on the attached file, split the work among 5 people, assign who defends what, generate the club data yourself for 100 PCs, create the needed files in my repository" (translated from Russian). Earlier: the choice of the computer club topic and the idea of using idle PCs for LLM and data jobs came from the team. | To fill in: which parts the team kept, changed or rejected | To fill in, for example: reran `data/generate_club_data.py`, `scripts/build_snapshots.py`, `scripts/analyze.py` and checked that `results/metrics.json` matches the numbers in the document; checked that the Mermaid diagrams render on GitHub; checked step-time estimates |
| Student 2 (name) | | | | | | |
| Student 3 (name) | | | | | | |
| Student 4 (name) | | | | | | |
| Student 5 (name) | | | | | | |
