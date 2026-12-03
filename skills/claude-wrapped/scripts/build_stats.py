#!/usr/bin/env python3
"""Build Claude Wrapped stats from a claude.ai data export.

Usage:
  python3 build_stats.py <export.zip | conversations.json> [--year 2026] [--out DIR]

Writes two files to DIR (default ~/.claude-wrapped/<year>/):
  stats.json   aggregate numbers only; this is what ends up in the slides
  sample.json  short local snippets for Claude to read when writing insights;
               never shipped in the deck
Standard library only. Makes no network calls.
"""
import argparse
import json
import re
import sys
import zipfile
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

READING_WPM = 238      # average adult silent reading speed
NOVEL_WORDS = 90_000   # a typical novel
MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

# Short human messages matching these look like "getting the AI to behave".
CORRECTIVE = re.compile(
    r"\b(don'?t|do not|stop|no,|nope|just|only|be (more )?concise|shorter|less|"
    r"without|again|i said|actually|instead|never|please (just|only|don'?t)|"
    r"not what i|too long|too formal|simpler|try again)\b",
    re.IGNORECASE,
)
CORRECTIVE_MAX_CHARS = 220
WORD_RE = re.compile(r"\S+")


def load_conversations(path: Path):
    if path.suffix == ".zip":
        with zipfile.ZipFile(path) as zf:
            names = [n for n in zf.namelist() if n.endswith("conversations.json")]
            if not names:
                sys.exit(f"No conversations.json inside {path}")
            with zf.open(names[0]) as fh:
                return json.load(fh)
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def message_text(m):
    """Prefer content text blocks; fall back to the flat text field."""
    parts = []
    for block in m.get("content") or []:
        if isinstance(block, dict) and block.get("type") == "text" and block.get("text"):
            parts.append(block["text"])
    if parts:
        return "\n".join(parts)
    return m.get("text") or ""


def parse_time(value):
    if not value:
        return None
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return dt.astimezone()  # local time, so "peak hour" matches the user's day


def words(text):
    return len(WORD_RE.findall(text))


def normalize(text):
    t = text.lower().strip()
    t = re.sub(r"\s+", " ", t)
    return re.sub(r"[^\w\s']+$", "", t)


def clip(text, n):
    text = re.sub(r"\s+", " ", text).strip()
    return text if len(text) <= n else text[: n - 1] + "…"


def persona(hour):
    if hour >= 21 or hour < 5:
        return "Night Owl"
    if hour < 9:
        return "Early Bird"
    if hour < 17:
        return "9-to-5 Collaborator"
    return "After-Hours Tinkerer"


def longest_streak(days):
    best = run = 0
    prev = None
    for d in sorted(days):
        run = run + 1 if prev and d - prev == timedelta(days=1) else 1
        best = max(best, run)
        prev = d
    return best


def build(convs, year):
    conv_count = 0
    human_msgs = assistant_msgs = 0
    human_words = assistant_words = 0
    by_month, by_weekday, by_hour = Counter(), Counter(), Counter()
    active_days = set()
    longest = {"messages": 0, "title": ""}
    first_prompts = []
    prompt_counts = Counter()
    prompt_example = {}
    corrections = Counter()
    correction_example = {}
    titles = []

    for conv in convs:
        if not isinstance(conv, dict):
            continue
        msgs = [m for m in conv.get("chat_messages") or [] if isinstance(m, dict)]
        msgs_in_year = []
        for m in msgs:
            when = parse_time(m.get("created_at")) or parse_time(conv.get("created_at"))
            if when and when.year == year:
                msgs_in_year.append((m, when))
        if not msgs_in_year:
            continue
        conv_count += 1
        title = (conv.get("name") or "").strip()
        if title:
            titles.append(title)
        if len(msgs_in_year) > longest["messages"]:
            longest = {"messages": len(msgs_in_year), "title": title}

        first_human = True
        for m, when in msgs_in_year:
            text = message_text(m)
            n = words(text)
            if m.get("sender") == "human":
                human_msgs += 1
                human_words += n
                by_month[when.month] += 1
                by_weekday[when.weekday()] += 1
                by_hour[when.hour] += 1
                active_days.add(when.date())
                key = normalize(text)
                if first_human and text.strip():
                    first_prompts.append({"title": title, "prompt": clip(text, 300),
                                          "conversation_messages": len(msgs_in_year)})
                    prompt_counts[key] += 1
                    prompt_example.setdefault(key, clip(text, 300))
                    first_human = False
                elif text.strip() and len(text) <= CORRECTIVE_MAX_CHARS and CORRECTIVE.search(text):
                    corrections[key] += 1
                    correction_example.setdefault(key, clip(text, CORRECTIVE_MAX_CHARS))
            elif m.get("sender") == "assistant":
                assistant_msgs += 1
                assistant_words += n

    if conv_count == 0:
        sys.exit(f"No conversations found in {year}. Try --year with another year.")

    peak_hour = by_hour.most_common(1)[0][0]
    reading_minutes = assistant_words / READING_WPM
    stats = {
        "year": year,
        "generated_at": date.today().isoformat(),
        "conversations": conv_count,
        "messages_sent": human_msgs,
        "replies_received": assistant_msgs,
        "words_you_typed": human_words,
        "words_generated": assistant_words,
        "reading_hours": round(reading_minutes / 60, 1),
        "novels_equivalent": round(assistant_words / NOVEL_WORDS, 1),
        "active_days": len(active_days),
        "longest_streak_days": longest_streak(active_days),
        "busiest_month": MONTHS[by_month.most_common(1)[0][0] - 1],
        "busiest_weekday": WEEKDAYS[by_weekday.most_common(1)[0][0]],
        "peak_hour": peak_hour,
        "persona": persona(peak_hour),
        "messages_by_month": [by_month.get(i, 0) for i in range(1, 13)],
        "longest_conversation_messages": longest["messages"],
    }

    # Longest threads first: those starters are the strongest "top prompt" candidates.
    first_prompts.sort(key=lambda p: p["conversation_messages"], reverse=True)
    sample = {
        "year": year,
        "note": "Local only. Raw snippets for writing insights. Do not publish.",
        "conversation_titles": titles,
        "longest_conversation_title": longest["title"],
        "repeated_prompts": [
            {"prompt": prompt_example[k], "count": c}
            for k, c in prompt_counts.most_common(15) if c > 1
        ],
        "longest_thread_starters": first_prompts[:25],
        "corrective_messages": [
            {"message": correction_example[k], "count": c}
            for k, c in corrections.most_common(40)
        ],
        "corrective_total": sum(corrections.values()),
    }
    return stats, sample


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    ap.add_argument("export", type=Path, help="claude.ai export zip or conversations.json")
    ap.add_argument("--year", type=int, default=date.today().year)
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args()

    if not args.export.exists():
        sys.exit(f"Not found: {args.export}")
    convs = load_conversations(args.export)
    if not isinstance(convs, list):
        sys.exit("Unexpected format: conversations.json should be a list.")
    stats, sample = build(convs, args.year)

    out = args.out or Path.home() / ".claude-wrapped" / str(args.year)
    out.mkdir(parents=True, exist_ok=True)
    (out / "stats.json").write_text(json.dumps(stats, indent=2))
    (out / "sample.json").write_text(json.dumps(sample, indent=2, ensure_ascii=False))
    print(json.dumps(stats, indent=2))
    print(f"\nWrote {out / 'stats.json'} and {out / 'sample.json'}")


if __name__ == "__main__":
    main()
