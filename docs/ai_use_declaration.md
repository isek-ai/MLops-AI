# Declaration of generative AI use (Assignment 1, policy A2)

The assignment allows AI tools for explaining concepts and exploring alternatives, and requires the team to
produce its own diagrams, analysis and decision. Each student lists their own substantive AI use below.
Before submission, every student must review the parts they present, rerun the scripts and change anything they
do not agree with. Record those changes in the "Advice used or rejected" column.

No personal or confidential data were given to AI tools: the club data are synthetic.

## Entries

| Student | Tool | Date | Purpose | Key prompts | Advice used or rejected | How it was verified |
| --- | --- | --- | --- | --- | --- | --- |
| Student who sent the prompts (name) | Claude (Anthropic), in the Claude Duet app | 2026-12-27 | Drafting the first version of the design document and ADR, the synthetic data generator, the analysis scripts, the diagrams and the team role split | "Complete the whole assignment based on the attached file, split the work among 5 people, assign who defends what, generate the club data yourself for 100 PCs, create the needed files in my repository" (translated from Russian). Earlier: the choice of the computer club topic and the idea of using idle PCs for LLM and data jobs came from the team. | To fill in: which parts the team kept, changed or rejected | To fill in, for example: reran `data/generate_club_data.py`, `scripts/build_snapshots.py`, `scripts/analyze.py` and checked that `results/metrics.json` matches the numbers in the document; checked that the Mermaid diagrams render on GitHub; checked step-time estimates |
| Student 2 (name) | | | | | | |
| Student 3 (name) | | | | | | |
| Student 4 (name) | | | | | | |
| Student 5 (name) | | | | | | |

## Notes for the team

- Every number marked [M] can be reproduced with the commands in the design document. Numbers marked [E] are estimates
  that the team chose or accepted and should be able to defend.
- The CMS rate limit (1 request per second), the step times in C1-C2, the 30 s stop time and the 200 KZT per GPU-hour value
  are assumptions. Check them or replace them with your own before submission.
