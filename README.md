# MLops-AI
Архитектура AI-систем и MLOps

QAIRU AI+X Master's Programme, course "AI Systems Architecture and MLOps".

## Project: idle-PC forecast for background GPU jobs in a computer club

A club with 100 gaming PCs leaves its GPUs idle about half of the time. Every 15 minutes our service predicts which free
PCs will stay free for the next hour, so a scheduler can lend them to background LLM and data-processing jobs without
disturbing guests. The data are **synthetic** (generated in `data/`).

## Assignment 1 (Week 2): design document and ADR

- **Document:** [`docs/assignment1_design_adr.md`](docs/assignment1_design_adr.md) (design document + ADR-001, with Mermaid diagrams)
- **Submission file:** [`docs/submission/Assignment1_submission.md`](docs/submission/Assignment1_submission.md) and [PDF](docs/submission/Assignment1_submission.pdf), rebuilt with `python scripts/build_submission.py`
- **Team roles and defence plan:** [`docs/team_roles.md`](docs/team_roles.md)
- **AI-use declaration:** [`docs/ai_use_declaration.md`](docs/ai_use_declaration.md)
- **Data card:** [`data/README.md`](data/README.md)
- **Measured numbers:** [`results/metrics.json`](results/metrics.json), [`results/summary.md`](results/summary.md)

## Team

| Member | Lead role |
| --- | --- |
| Student 1 (name) | Design lead |
| Student 2 (name) | Modelling lead |
| Student 3 (name) | Deployment lead |
| Student 4 (name) | Monitoring lead |
| Student 5 (name) | Data lead |

## Repository layout

```
data/
  generate_club_data.py   synthetic data generator (seed 42)
  raw/                    pcs.csv, sessions.csv, bookings.csv
  sample/                 one day of the prediction table
  README.md               data card
scripts/
  build_snapshots.py      builds the prediction table (PC x 15-min slot)
  analyze.py              occupancy, baseline, feasibility check, freshness analysis
results/                  metrics.json, summary.md
docs/                     design document + ADR, team roles, AI-use declaration
```

## Reproduce

```bash
pip install -r requirements.txt
python data/generate_club_data.py --seed 42 --weeks 8
python scripts/build_snapshots.py
python scripts/analyze.py
```
