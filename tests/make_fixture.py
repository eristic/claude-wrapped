"""Generate a synthetic claude.ai export (conversations.json) for development.

Shape mirrors the claude.ai "Export data" file: a list of conversations, each
with chat_messages carrying sender, text, content blocks and created_at.
Deterministic (seeded) so stats can be checked by hand.
"""
import json
import random
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

random.seed(7)

TOPICS = [
    ("Q3 product roadmap", "Help me prioritize these roadmap items for next quarter: onboarding revamp, billing v2, mobile app."),
    ("Stakeholder update email", "Draft a stakeholder update email about the launch slipping two weeks."),
    ("User interview synthesis", "Summarize these 6 user interview notes into themes and opportunities."),
    ("PRD for search feature", "Write a PRD for a new search feature in our B2B dashboard."),
    ("Sourdough troubleshooting", "Why is my sourdough so dense? 70% hydration, 4 hour bulk."),
    ("LinkedIn post ideas", "Give me 10 LinkedIn post ideas about shipping products faster."),
    ("SQL for retention", "Write a SQL query for 30-day retention by signup cohort."),
    ("Conference talk outline", "Outline a 20 minute conference talk on AI-assisted product discovery."),
    ("Trip to Lisbon", "Plan a 4 day trip to Lisbon with good food and not too much walking."),
    ("OKR drafting", "Turn these goals into OKRs with measurable key results."),
]
CORRECTIONS = [
    "Don't use bullet points, write it as prose.",
    "Shorter please.",
    "No, that's not what I meant. Just give me the list.",
    "Stop apologizing and just fix it.",
    "Be concise.",
    "Don't use em dashes.",
    "Only change the second paragraph.",
    "Again, without the intro.",
    "Shorter please.",
    "Don't use em dashes.",
]
FILLER = "This is a generated assistant reply with several words to count for testing purposes. "


def ts(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def msg(sender, text, when):
    return {
        "uuid": str(uuid.UUID(int=random.getrandbits(128))),
        "text": text,
        "content": [{"type": "text", "text": text}],
        "sender": sender,
        "created_at": ts(when),
        "updated_at": ts(when),
        "attachments": [],
        "files": [],
    }


def main():
    convs = []
    start = datetime(2026, 1, 5, tzinfo=timezone.utc)
    for i in range(60):
        name, first = TOPICS[i % len(TOPICS)]
        day = start + timedelta(days=i * 5 + random.randint(0, 3))
        hour = random.choice([9, 10, 14, 22, 23, 23, 22, 11])
        when = day.replace(hour=hour, minute=random.randint(0, 59))
        msgs = [msg("human", first, when)]
        for t in range(random.randint(1, 6)):
            when += timedelta(minutes=2)
            msgs.append(msg("assistant", FILLER * random.randint(3, 20), when))
            when += timedelta(minutes=3)
            if t % 2 == 0:
                msgs.append(msg("human", random.choice(CORRECTIONS), when))
            else:
                msgs.append(msg("human", "Thanks, can you expand on the second point?", when))
        convs.append({
            "uuid": str(uuid.UUID(int=random.getrandbits(128))),
            "name": name,
            "created_at": msgs[0]["created_at"],
            "updated_at": msgs[-1]["created_at"],
            "account": {"uuid": "00000000-0000-0000-0000-000000000000"},
            "chat_messages": msgs,
        })
    # One conversation from the previous year, to check year filtering.
    old = datetime(2025, 12, 20, 12, tzinfo=timezone.utc)
    convs.append({"uuid": "old", "name": "Last year", "created_at": ts(old), "updated_at": ts(old),
                  "chat_messages": [msg("human", "Old prompt", old), msg("assistant", "Old reply", old)]})
    out = Path(__file__).parent / "fixtures" / "conversations.sample.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(convs, indent=1))
    print(f"wrote {out} ({len(convs)} conversations)")


if __name__ == "__main__":
    main()
