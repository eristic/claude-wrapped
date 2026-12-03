#!/usr/bin/env python3
"""Render the Claude Wrapped slide deck.

Usage:
  python3 render.py [DIR] [--no-open]

DIR holds stats.json and insights.json (default ~/.claude-wrapped/<this year>/).
Writes DIR/wrapped.html: one self-contained page with the slides, a
"Download PDF for LinkedIn" button and a "Copy caption" button.
sample.json is never read here, so raw snippets never reach the deck.
"""
import argparse
import json
import subprocess
import sys
from datetime import date
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parent.parent / "assets" / "template.html"
PLACEHOLDER = "/*__DATA__*/null"


def check_insights(ins):
    problems = []
    if not ins.get("top_prompt", {}).get("text"):
        problems.append("top_prompt.text is missing")
    cmds = ins.get("behave_commands") or []
    if len(cmds) < 5 or not all(c.get("command") for c in cmds[:5]):
        problems.append("behave_commands needs 5 items with a command")
    if not ins.get("job_title", {}).get("title"):
        problems.append("job_title.title is missing")
    if not ins.get("caption"):
        problems.append("caption is missing")
    return problems


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dir", nargs="?", type=Path,
                    default=Path.home() / ".claude-wrapped" / str(date.today().year))
    ap.add_argument("--no-open", action="store_true")
    args = ap.parse_args()

    stats = json.loads((args.dir / "stats.json").read_text())
    insights = json.loads((args.dir / "insights.json").read_text())
    problems = check_insights(insights)
    if problems:
        sys.exit("insights.json is incomplete: " + "; ".join(problems))

    data = json.dumps({"stats": stats, "insights": insights}, ensure_ascii=False)
    data = data.replace("</", "<\\/")  # keep the JSON from closing the <script> tag
    html = TEMPLATE.read_text()
    if PLACEHOLDER not in html:
        sys.exit("Template is missing the data placeholder.")
    out = args.dir / "wrapped.html"
    out.write_text(html.replace(PLACEHOLDER, data, 1))
    print(f"Wrote {out}")
    if not args.no_open and sys.platform == "darwin":
        subprocess.run(["open", str(out)], check=False)


if __name__ == "__main__":
    main()
