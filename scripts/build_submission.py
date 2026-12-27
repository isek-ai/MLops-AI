"""Build the single-file submission for Assignment 1 (Markdown and PDF).

Sources (edit these, then rerun this script):
  docs/assignment1_design_adr.md   design document + ADR
  docs/ai_use_declaration.md       AI-use declaration (added as an appendix)
  docs/diagrams/*.dot              diagrams for the PDF (Graphviz)

Outputs:
  docs/submission/Assignment1_submission.md   (Mermaid diagrams, renders on GitHub)
  docs/submission/Assignment1_submission.pdf  (Graphviz diagrams as SVG)

Needs: pandoc, graphviz (dot) and `pip install weasyprint`.
Run:   python scripts/build_submission.py
"""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
OUT = DOCS / "submission"
REPO = "https://github.com/isek-ai/MLops-AI"
BLOB = f"{REPO}/blob/main"

COVER = f"""# Assignment 1. Idle-PC forecast for a computer club

| | |
| --- | --- |
| **Programme** | QAIRU AI+X Master's Programme |
| **Course** | AI Systems Architecture and MLOps |
| **Instructor** | Ruslan Omirgaliyev |
| **Assignment** | Assignment 1. Designing an AI service (Week 2) |
| **Repository** | {REPO} |
| **Document path** | `docs/submission/Assignment1_submission.md` (PDF copy next to it) |

## Team and leads

| Member | Lead role | Sections |
| --- | --- | --- |
| [Name 1] | Design lead | A |
| [Name 2] | Modelling lead | A5, B2 |
| [Name 3] | Deployment lead | B3-B5, C1-C2 |
| [Name 4] | Monitoring lead | B8, C3-C7 |
| [Name 5] | Data lead | B1, B6-B7 |
"""


def body_from_design_doc() -> str:
    text = (DOCS / "assignment1_design_adr.md").read_text()
    # Drop the original title block and team section; the cover replaces them.
    start = text.index("## Summary")
    text = text[start:]
    # Absolute links so they work outside the repository.
    text = text.replace("](../", f"]({BLOB}/")
    text = text.replace("](team_roles.md)", f"]({BLOB}/docs/team_roles.md)")
    # The AI declaration becomes an appendix.
    text = re.sub(r"## Use of AI tools\n\nSee \[`ai_use_declaration.md`\]\(ai_use_declaration.md\)\.\n?", "", text)
    return text.rstrip() + "\n"


def appendix() -> str:
    """Only the entries table goes into the submission; the notes are for the team."""
    decl = (DOCS / "ai_use_declaration.md").read_text()
    table = decl[decl.index("| Student |"):decl.index("## Notes for the team")].rstrip()
    return ("## Appendix. Declaration of generative AI use (policy A2)\n\n"
            "No personal or confidential data were given to AI tools: the club data are synthetic. "
            "Each student lists their own substantive AI use.\n\n" + table + "\n")


def build_markdown() -> str:
    md = COVER + "\n---\n\n" + body_from_design_doc() + "\n---\n\n" + appendix()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "Assignment1_submission.md").write_text(md)
    return md


def build_pdf(md: str) -> None:
    for name in ("batch_path", "online_path"):
        subprocess.run(["dot", "-Tsvg", str(DOCS / "diagrams" / f"{name}.dot"),
                        "-o", str(DOCS / "diagrams" / f"{name}.svg")], check=True)
    uri = {n: (DOCS / "diagrams" / f"{n}.svg").as_uri() for n in ("batch_path", "online_path")}
    both = ('<div class="figpair"><div><img src="%s"/></div><div><img src="%s"/></div></div>\n'
            % (uri["batch_path"], uri["online_path"]))
    # Both diagrams side by side in place of the two Mermaid blocks (their titles are inside the images).
    pdf_md = re.sub(r"\*\*Batch path\*\*\n\n```mermaid\n.*?```\n", both, md, count=1, flags=re.S)
    pdf_md = re.sub(r"\*\*Online path\*\*\n\n```mermaid\n.*?```\n", "", pdf_md, count=1, flags=re.S)
    # Bold-only lines become small headings so they stay with what follows.
    pdf_md = re.sub(r"(?m)^\*\*([^*\n]+)\*\*$", r"#### \1", pdf_md)
    pdf_md = pdf_md.replace("## Appendix.", '<div class="pagebreak"></div>\n\n## Appendix.')
    html = subprocess.run(["pandoc", "-f", "gfm", "-t", "html5", "--standalone",
                           "--metadata", "title=Assignment 1",
                           "--css", str(ROOT / "scripts" / "submission.css")],
                          input=pdf_md, capture_output=True, text=True, check=True).stdout
    html = html.replace('<header id="title-block-header">\n<h1 class="title">Assignment 1</h1>\n</header>\n', "")
    from weasyprint import HTML
    HTML(string=html, base_url=str(ROOT)).write_pdf(OUT / "Assignment1_submission.pdf")


if __name__ == "__main__":
    md = build_markdown()
    build_pdf(md)
    print("written:", *sorted(p.name for p in OUT.iterdir()))
