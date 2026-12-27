# Team roles and defence plan (Assignment 1)

> Replace [Name 1] ... [Name 5] with your names, here and in the design document.
> The assignment says "Team of four"; this team has five members. Check the team size with the instructor.

| Member | Lead role | Prepares | Presents at the defence (about 2 min each) |
| --- | --- | --- | --- |
| [Name 1] | Design lead | Section A1-A4, final check of the whole document | Who decides, the action, the 60 s deadline, the two errors, the workload |
| [Name 5] | Data lead | Synthetic data (`data/`), B1, data contract B6-B7 | What one record is, how the data were generated, the JSON example |
| [Name 2] | Modelling lead | Target and metric A5, inputs and leakage B2 | Baseline 80%, target 95%, the excluded `bookings.status` field |
| [Name 3] | Deployment lead | Diagrams B3-B5, timing C1-C2 | Both diagrams, batch 40 s against online 105 s |
| [Name 4] | Monitoring lead | Validation B8, freshness and trade-off C3-C4, decision C5-C7 | Why batch, the drawback, when we would change the decision |

## Questions to prepare for

- **Why precision?** A wrong "free" disturbs a guest (a session is about 1,700 KZT); a wrong "busy" only wastes about 50 KZT of GPU time.
- **The data are synthetic. What do the numbers show?** That the method works and the numbers are consistent; with a real club we would measure again.
- **Why 60 minutes?** Loading an LLM takes minutes, so a job is only worth starting if the PC stays free for about an hour.
- **What if the batch job fails?** No new jobs start, all PCs stay with guests, and the administrator gets an alert.
