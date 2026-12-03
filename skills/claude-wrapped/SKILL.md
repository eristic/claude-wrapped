---
name: claude-wrapped
description: Build a "Claude Wrapped" year-in-review slide deck from the user's claude.ai chat export (Top Prompt, total generated words read, top 5 commands to get the AI to behave, probable job title) and export it as a LinkedIn PDF carousel with a caption. Use when the user asks for their Claude Wrapped, a Claude year in review, or a LinkedIn post about their Claude usage.
---

# Claude Wrapped

Turns a claude.ai data export into an 8-slide, 1080×1350 deck that downloads as a PDF for a LinkedIn document post. Scripts are standard-library Python and make no network calls. Everything stays in `~/.claude-wrapped/<year>/`.

Scripts live next to this file: `scripts/build_stats.py`, `scripts/render.py`.

## 1. Get the export
claude.ai chats aren't stored on this computer, so the input is the official export:
claude.ai → Settings → Privacy → **Export data**. An email arrives with a zip that contains `conversations.json`.

Ask the user for the path. If they don't have it, look for a likely zip:
`ls -t ~/Downloads/*.zip | head` and check with `unzip -l <zip> | grep conversations.json`.
If there is no export yet, explain how to request one and stop.

## 2. Compute stats
```bash
python3 <skill>/scripts/build_stats.py <export.zip> --year <year>
```
Default year is the current one. If the user's year has little data, say so and offer `--year` with the previous year.
This writes `stats.json` (aggregates) and `sample.json` (local snippets for you only).

## 3. Write insights.json
Read `~/.claude-wrapped/<year>/sample.json` and `stats.json`, then write `~/.claude-wrapped/<year>/insights.json`:

```json
{
  "top_prompt": {"text": "...", "why": "..."},
  "behave_commands": [{"command": "...", "count": 0, "quip": "..."}],
  "job_title": {"title": "...", "evidence": ["...", "...", "..."]},
  "caption": "..."
}
```

- **top_prompt**: the prompt that best defines the year. Weigh `repeated_prompts` (how often) and `longest_thread_starters` (how deep). Paraphrase to ≤ 120 characters as a first-person request. `why` is one short line with the evidence, e.g. "Asked 6 times."
- **behave_commands**: exactly 5, from `corrective_messages`. Merge near-duplicates and add their counts, e.g. "shorter", "too long" and "be concise". Phrase each as a short imperative (≤ 45 characters) and keep the real count. Add a dry one-line quip of ≤ 40 characters. If fewer than 5 real patterns exist, use the strongest ones and set `count` to 0 for filler.
- **job_title**: infer from `conversation_titles` and thread starters. Make it specific and a little funny, with an optional parenthetical side hustle, ≤ 50 characters. Give 2–3 evidence bullets of ≤ 55 characters each.
- **caption**: LinkedIn post text, ≤ 700 characters. Use the headline numbers from stats.json, the top prompt, the #1 behave command and the job title. End with a question to readers and `#ClaudeWrapped`. Write in plain first person with no em dashes.

**Privacy (required):** the deck and caption get published. Leave out people's names, emails, company or client names, product codenames, URLs, numbers that identify anything, health, legal or money details, and anything that looks like a secret. Paraphrase; never quote a long prompt verbatim. When in doubt, generalize, e.g. "a client pitch" instead of the client's name.

Show the user the insights in a short list and ask whether to change anything before rendering.

## 4. Render
```bash
python3 <skill>/scripts/render.py ~/.claude-wrapped/<year>
```
This opens `wrapped.html` in the browser. Tell the user:
- Arrow keys or click to move between slides.
- **Download PDF for LinkedIn** saves `claude-wrapped-<year>.pdf`, one 1080×1350 page per slide. Use **Print → Save as PDF** if offline.
- **Copy caption** copies the post text.
- On LinkedIn: Start a post → **Add a document** (the "…" menu if it's hidden) → upload the PDF → give it a title → paste the caption → Post.
