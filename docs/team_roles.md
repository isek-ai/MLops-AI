# Team roles, work split and defence plan (Assignment 1)

> Replace "Student 1" ... "Student 5" with your names, here and in the design document.
> The assignment says "Team of four" and asks for leads for design, modelling, deployment and monitoring.
> This team has five members: the four required leads plus a data lead. Confirm the team size with the instructor.

## Who does what

| Member | Lead role | Work to do before submission | Files they own |
| --- | --- | --- | --- |
| Student 1 | **Design lead** | Write and defend A1-A4: who decides, the action, the 15-min deadline, error costs, workload. Keep user, target, cutoff and workload identical across the document. Final read-through against the rubric. | `docs/assignment1_design_adr.md` (sections Summary, A1-A4, rubric map), `README.md` |
| Student 2 | **Modelling lead** | Define the target and the unit, choose the metric, run the baseline and the lookup-table check, set the numeric target (A5). Check the feature list for leakage (B2). | A2, A5, B2; `scripts/analyze.py` (metrics part) |
| Student 3 | **Deployment lead** | Draw the batch and online diagrams with the service boundary (B3-B5). Make the timing tables (C1-C2) and check each step estimate. Confirm the diagrams render on GitHub. | B3-B5, C1-C2; diagrams |
| Student 4 | **Monitoring lead** | Validation rule and failure response (B8). Freshness and the operational trade-off (C3-C4). Drawback and revisit triggers (C6-C7). Draft the list of metrics to monitor in later weeks. | B8, C3-C7 |
| Student 5 | **Data lead** | Generate the synthetic data, write the data card, build the prediction table, write the data contract and its example (B1, B6-B7). Make the repository reproducible. | B1, B6-B7; `data/`, `scripts/build_snapshots.py`, `requirements.txt` |

Shared by everyone: the decision in C5 and the AI-use declaration (each student fills in their own rows).

## Defence plan (about 12 minutes + questions)

| Order | Speaker | Time | What they present | Rubric points they cover |
| --- | --- | --- | --- | --- |
| 1 | Student 1, design lead | 2.5 min | The club, the idle GPUs (46.6% occupancy, about 1,280 idle PC-hours a day), the scheduler and administrator, the 15-min decision with a 60 s limit, why a false "free" costs about 30x more than a false "busy", workload 100 PCs x 96 cycles | A1, A3, A4 |
| 2 | Student 5, data lead | 2 min | Why synthetic data, what one record is, what patterns the generator contains, how to reproduce it, the data contract example | B1, B6, B7 |
| 3 | Student 2, modelling lead | 2.5 min | Target "free for the next 60 min", baseline precision 0.798 (330 interruptions a day), target precision ≥ 0.95 at recall ≥ 0.65, lookup-table check 0.957 at 0.602, the excluded `bookings.status` field | A2, A5, B2 |
| 4 | Student 3, deployment lead | 2.5 min | Both diagrams step by step with the service boundary, batch 38 s vs online 105 s | B3, B4, B5, C1, C2 |
| 5 | Student 4, monitoring lead | 2.5 min | Validation rule and fallback, freshness (only 1.8% of errors from late bookings), CMS load (96 vs up to 9,600 calls a day), decision, drawback, revisit triggers | B8, C3-C7 |

## Questions to prepare for

| Likely question | Who answers | Short answer |
| --- | --- | --- |
| Why precision and not accuracy or F1? | Student 2 | A false "free" interrupts a guest and can cost a session (about 1,719 KZT); a false "busy" costs about 50 KZT of idle GPU. |
| The data are synthetic. What do your numbers prove? | Student 5 | They show the method and that the numbers are consistent. Measured values are marked [M]; real-club values must be re-measured. |
| Why 60 minutes if the lease is 15 minutes? | Student 1 | A job is only worth loading if the PC is likely free for an hour; the lease lets us reconsider four times. |
| Why not run online requests in parallel? | Student 3 | The CMS allows 1 request per second (assumption to confirm), so parallel calls do not help. With 4 req/s online would take 21 s, which is a revisit trigger. |
| What if the batch job fails? | Student 4 | No new leases; running jobs stop at `valid_until_ts`; the administrator is alerted; the next run is in 15 minutes. |
| Walk-ins cause 77% of errors. How do you handle them? | Student 4 | No design sees them in advance; the model lowers the risk by time of day and occupancy, and the safety stop frees the PC within 30 s. |
| Where is leakage possible? | Student 2 | `bookings.status` and any booking or session information created after *t*. |
